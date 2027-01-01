"""Run with PYTHONPATH=src under a live Wayland or XWayland desktop."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from PyQt6.QtCore import Qt, QObject, QEvent
from PyQt6.QtTest import QTest


class IdleInput(QObject):
    """Keep live desktop pointer activity out of the synthetic idle interval."""
    def eventFilter(self, obj, event):
        return event.spontaneous() and event.type() in (
            QEvent.Type.MouseMove, QEvent.Type.MouseButtonPress,
            QEvent.Type.MouseButtonDblClick, QEvent.Type.MouseButtonRelease,
            QEvent.Type.Wheel)


def check(root):
    os.environ["HOME"] = str(root)
    import player
    player.QApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
    app = player.QApplication([])
    video = root / "Spectrum.mkv"
    captions = root / "sample.srt"
    captions.write_text("1\n00:00:00,000 --> 00:00:11,000\nDrakoWave\n")
    chapters = root / "chapters"
    chapters.write_text(";FFMETADATA1\n" + "".join(
        f"[CHAPTER]\nTIMEBASE=1/1\nSTART={i}\nEND={i+6}\ntitle={title}\n"
        for i, title in [(0, "Red"), (6, "Blue")]))
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i",
                    "color=red:s=320x180:d=6[r];color=blue:s=320x180:d=6[b];[r][b]concat=n=2",
                    "-f", "lavfi", "-i", "anullsrc=d=12", "-i", captions, "-i", chapters,
                    "-map", "0", "-map", "1", "-map", "1", "-map", "2", "-map_chapters", "3",
                    "-c:v", "libx264", "-c:a", "aac", "-c:s", "srt", video], check=True)
    w = player.MediaPlayer()
    w.show()
    try:
        w.resize(1100, 720)
        w.prefs["video_folders"] = [str(root)]
        w.navigation.catalogs["Video"].scan(True)
        w._append_tracks([str(video)])
        QTest.qWait(1700)
        print(app.platformName(), w.p.current_vo, w.p.hwdec_current, w.vw.gl_renderer, w._mpris_ok, bool(w.tray))
        assert w.video.isVisible() and w.p.current_vo == "libmpv"
        assert w.video.audio.count() == 3 and w.video.subs.count() == 2
        assert w.video.chapters.count() == 2
        for box, index in [(w.video.audio, 2), (w.video.subs, 1)]:
            box.setCurrentIndex(index)
            box.activated.emit(index)
        w.vs.setValue(37)
        window = w.video
        original = window.size()
        assert window.windowFlags() & Qt.WindowType.FramelessWindowHint
        for step in range(3):
            QTest.qWait(750)
            image = w.vw.grabFramebuffer()
            color = image.pixelColor(image.rect().center())
            print(step, image.size(), color.name(), w.p.time_pos, w.p.avsync)
            assert (color.blue() if step else color.red()) > 210
            assert w.video.isFullScreen() == (step == 1)
            assert w.p.volume == 37 and w.p.aid == 2 and w.p.sid == 1
            assert w.vw.geometry() == window.rect()
            if step == 1:
                assert window.size() == window.screen().geometry().size()
                if image.width() * 9 == image.height() * 16:
                    assert image.pixelColor(0, 0).blue() > 210
                    assert image.pixelColor(image.width()-1, image.height()-1).blue() > 210
            if step == 0:
                w._seek_to_val(650)
            else:
                assert w.p.chapter == 1
            if step < 2:
                QTest.mouseDClick(w.vw, Qt.MouseButton.LeftButton)
        assert window.size() == original
        w._seek_to_val(100)
        QTest.qWait(400)
        window.full()
        QTest.qWait(550)
        window.reveal()
        before = w.p.time_pos
        dropped = w.p.frame_drop_count
        idle = IdleInput()
        app.installEventFilter(idle)
        try:
            QTest.qWait(3500)
        finally:
            app.removeEventFilter(idle)
        print("Fade playback", before, w.p.time_pos, "frame drops", dropped, w.p.frame_drop_count)
        assert w.p.time_pos > before + 2.8
        assert window.controls.isHidden()
        assert w.vw.cursor().shape() == Qt.CursorShape.BlankCursor
        QTest.mouseMove(w.vw, w.vw.rect().center())
        QTest.qWait(250)
        assert window.controls.isVisible() and window.effect.opacity() == 1
        assert w.vw.cursor().shape() != Qt.CursorShape.BlankCursor
        w._seek_to_val(650)
        QTest.qWait(350)
        w.p.pause = True
        QTest.keyClick(window, Qt.Key.Key_Escape)
        QTest.qWait(500)
        assert not window.isFullScreen() and window.size() == original
        for slider in (window.seek, window.volume):
            slider.setSliderDown(True)
            window.conceal()
            assert window.fade.state() == window.fade.State.Stopped
            slider.setSliderDown(False)
        window.play.setDown(True)
        window.conceal()
        assert window.fade.state() == window.fade.State.Stopped
        window.play.setDown(False)
        window.audio.showPopup()
        QTest.qWait(150)
        assert window.audio.view().isVisible()
        window.conceal()
        assert window.fade.state() == window.fade.State.Stopped
        window.audio.hidePopup()
        window.resize(520, 390)
        QTest.qWait(350)
        assert window.audio.y() > window.play.y()
        frame = w.vw.grabFramebuffer()
        assert frame.pixelColor(frame.rect().center()).blue() > 210
        assert frame.pixelColor(frame.width()//2, 0).blue() < 15
        window.resize(original)
        QTest.qWait(350)
        window.reveal()
        for theme in ("ipod_classic", "ipod_nano", "barra", "vetro"):
            w._on_theme_changed(theme)
            QTest.qWait(100)
            assert w.th[5] in window.controls.styleSheet()
            assert w.vw.grabFramebuffer().pixelColor(image.rect().center()).blue() > 210
        print("Overlay, cursor, Esc, restoration, sliders and skins OK")
        if len(sys.argv) > 1:
            w.grab().save(sys.argv[1])
            w.video.reveal()
            QTest.qWait(120)
            w.video.grab().save(str(Path(sys.argv[1]).with_name("video.png")))
        w.toggle_rep()
        window.full()
        w._seek_to_val(960)
        w.p.pause = False
        for _ in range(40):
            QTest.qWait(100)
            if not w.has_session:
                break
        print("EOF", w.p.time_pos, w.p.loop_file, w.has_session, window.isVisible(), window.isFullScreen())
        QTest.qWait(1700)
        assert not window.isVisible() and not window.isFullScreen()
        assert not w.has_session and w.navigation.active == "Video"
        assert player.settings.read(player.SETTINGS_PATH).get("video_geometry")
        print("Fullscreen EOF with repeat and saved geometry OK")
    finally:
        w.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        check(Path(directory))
