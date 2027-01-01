"""libmpv event handling and resume lifecycle for the Qt player."""
from language import tr
import locale
import math
from pathlib import Path
import stat
import sys
import time

import mpv
from PyQt6.QtCore import Qt, QTimer, pyqtSlot

from library_store import ResumePoint

CHECKPOINT_SECONDS = 10


def load_options(commands, options):
    """mpv 0.38 inserted a playlist index before the loadfile options."""
    if not options:
        return ()
    for command in commands or ():
        if command["name"] == "loadfile" and len(command["args"]) == 3:
            return (options,)
    return (-1, options)


class PlaybackMixin:
    def _mpv(self):
        locale.setlocale(locale.LC_NUMERIC, "C")
        self.p = mpv.MPV(vo="libmpv", hwdec="auto-safe", keep_open="no", input_default_bindings=False, input_vo_keyboard=False)
        self._commands = [c for c in self.p.command_list if c["name"] == "loadfile"]
        # Let mpv probe the available hardware for each stream and retry in
        # software after decoder errors. Older mpv builds keep their default.
        try:
            self.p.hwdec_software_fallback = 3
        except (AttributeError, ValueError, mpv.PropertyUnavailableError):
            pass
        from PyQt6.QtWidgets import QApplication
        if QApplication.platformName() in ("wayland", "xcb", "wayland-egl"):
            # Create the render context before the first load, even for a hidden window.
            self.video.winId()
            self.vw.engine = self.p
            self.vw.grabFramebuffer()
        self.p.volume = 80
        from preferences import apply_engine
        for key in ("gapless_audio", "audio_spdif", "target_trc", "tone_mapping", "video_sync", "audio_device", "normalize", "bass", "mid", "high", "replaygain", "hwdec", "video_aspect_override", "sub_visibility", "alang", "slang"):
            if key in self.prefs:
                try:
                    apply_engine(self.p, self.prefs, key)
                except Exception as exc:
                    print(f"MPV: {key}: {exc}", file=sys.stderr)
        self._playback_event.connect(self._handle_playback, Qt.ConnectionType.QueuedConnection)

        self._audio_outputs.connect(self._route_audio, Qt.ConnectionType.QueuedConnection)

        @self.p.property_observer("audio-device-list")
        def changed(_, devices):
            self._audio_outputs.emit(devices)

        # Only the MPV event thread touches this ID. FILE_LOADED has no payload.
        started_id = None

        @self.p.event_callback("start-file", "file-loaded", "end-file")
        def _on_playback(ev):
            nonlocal started_id
            kind = ev.event_id.value
            if kind == mpv.MpvEventID.START_FILE:
                started_id = ev.data.playlist_entry_id
            elif kind == mpv.MpvEventID.FILE_LOADED:
                self._playback_event.emit((started_id, None, None, None))
            else:
                data = ev.data
                if data.playlist_entry_id == started_id:
                    started_id = None
                # Copy native values before MPV reuses the event buffer.
                self._playback_event.emit((data.playlist_entry_id, data.reason,
                                           data.error, data.playlist_insert_id))

    def _route_audio(self, devices):
        if self._closing or not isinstance(devices, list):
            return
        selected = self.prefs.get("audio_device", "auto")
        if selected == "auto":
            return
        available = any(item.get("name") == selected for item in devices)
        target = selected if available else "auto"
        try:
            if self.p.audio_device != target:
                self.p.audio_spdif = ""
                self.p.audio_device = target
                if available:
                    self.p.audio_spdif = self.prefs.get("audio_spdif", "")
        except Exception as exc:
            print(tr("MPV: uscita audio: ") + str(exc), file=sys.stderr)

    @staticmethod
    def _stamp(path):
        try:
            info = Path(path).stat()
            if stat.S_ISREG(info.st_mode):
                return info.st_size, info.st_mtime_ns
        except (OSError, ValueError):
            return None

    def _checkpoint(self, final=False):
        # Do not let a paused decoder's frame rounding move the bookmark on each launch.
        if self._restored_idle or not self._loaded or not self._file_stamp or not self.queue.current:
            return
        now = time.monotonic()
        if not final and now < self._checkpoint_due:
            return
        self._checkpoint_due = now + CHECKPOINT_SECONDS
        try:
            if self.p.seeking:
                if not final or self._seek_target is None:
                    self._checkpoint_due = now + 1
                    return
                pos = self._seek_target
            elif self.p.eof_reached:
                pos = 0
            else:
                pos = self.p.time_pos
                self._seek_target = None
            duration = self.p.duration
        except Exception:
            return
        if not all(isinstance(v, (int, float)) and math.isfinite(v) for v in (pos, duration)):
            return
        if duration <= 0 or pos < 0:
            return
        point = None
        if 0 < pos < duration:
            point = ResumePoint(self.queue.current.id, pos, *self._file_stamp)
        if point != self.library.resume or self._save_error:
            self.library.resume = point
            self._autosave()

    def _restore_loaded(self):
        target = self._resume_target
        self._resume_target = None
        try:
            duration = self.p.duration
            if (self.p.seekable and duration and math.isfinite(duration)
                    and 0 < target < duration):
                self.p.command("seek", str(target), "absolute+exact")
            else:
                self.library.resume = None
                self._autosave()
        except Exception as exc:
            print(tr("MPV: ripristino posizione non riuscito: ") + str(exc), file=sys.stderr)
        self._restored_idle = not self._resume_play
        self.p.pause = not self._resume_play
        self.bplay.setText("⏸" if self._resume_play else "▶")

    _playing_video = False

    def _invalidate_playback(self):
        self._playing_video = False
        self._start_after_show = False
        if self.video.isFullScreen():
            self.video.exit_full()
        self.video.hide()
        self._resume_target = None
        self._restored_idle = False
        self._seek_target = None
        self._generation += 1
        self._active_entry_id = None
        self._loading = self._loaded = False

    def _playback_failed(self, error):
        self._invalidate_playback()
        print(f"MPV: {error}", file=sys.stderr)
        if self._automatic:
            self._failed_indices.add(self.queue.index)
            if len(self._failed_indices) < len(self.queue.items):
                generation = self._generation
                def skip_failed():
                    if not self._closing and generation == self._generation:
                        self._advance(1, automatic=True)
                QTimer.singleShot(0, skip_failed)
                return
        self.library.end_preview()
        self.bplay.setText("▶")
        self.pl_panel.list.viewport().update()
        self.sl.setValue(0)
        self.le.setText("0:00")
        self.lr.setText("-0:00")
        self._sync_mpris()

    @pyqtSlot(object)
    def _handle_playback(self, event):
        entry_id, reason, error, inserted_id = event
        if self._closing or entry_id is None or entry_id != self._active_entry_id:
            return
        if reason is None:  # FILE_LOADED
            self._loading = False
            self._loaded = True
            self.video.loaded()
            if self._start_after_show:
                self._start_after_show = False
                self.p.pause = False
            if getattr(self, "tray", None) and self.tray.isVisible() and self.prefs.get("notifications") and not self._restored_idle:
                self.tray.showMessage("DrakoWave", self.lt.text())
            duration = self.p.duration
            self._short_track = isinstance(duration, (int, float)) and 0 < duration < 5
            if self._resume_target is not None:
                self._restore_loaded()
            self._checkpoint_due = time.monotonic() + CHECKPOINT_SECONDS
            self._sync_mpris()
            return

        if reason == mpv.MpvEventEndFile.EOF and self._loaded and not self._restored_idle:
            if self._playing_video or self.library.external_root:
                external = self.library.external_root
                self.stop_playback()
                if self.expanded and not external:
                    self.navigation.open("Video")
                return
            self.record_listen(eof=True)

        # No automatic advance while preparing a paused startup frame, even on EOF.
        idle = self._restored_idle
        # Consume the ID before any action that can start a new load.
        self._invalidate_playback()
        end = mpv.MpvEventEndFile
        if reason == end.ERROR:
            self._playback_failed(error)
        elif reason == end.REDIRECT and inserted_id:
            self._active_entry_id = inserted_id
            self._loading = True
        elif reason == end.EOF and idle:
            self.library.resume = None
            self._autosave()
            self._sync_mpris()
        elif reason == end.EOF and self.queue.current:
            self._failed_indices.clear()
            if self.rep and not self.queue.detached:
                # loop-file normally loops internally. Repeat may have been
                # enabled after the final EOF was already queued.
                self._play_current(automatic=True)
            else:
                self._advance(1, automatic=True)
        else:
            self.bplay.setText("▶")
            self._sync_mpris()
