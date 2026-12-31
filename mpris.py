from PyQt6.QtCore import QMetaType, pyqtClassInfo, pyqtProperty, pyqtSlot
from PyQt6.QtDBus import QDBusConnection, QDBusAbstractAdaptor, QDBusMessage, QDBusObjectPath, QDBusArgument
@pyqtClassInfo("D-Bus Interface", "org.mpris.MediaPlayer2")
class MprisRootAdaptor(QDBusAbstractAdaptor):
    def __init__(self, p): super().__init__(p); self.p = p
    @pyqtSlot()
    def Raise(self): self.p.show(); self.p.raise_(); self.p.activateWindow()
    @pyqtSlot()
    def Quit(self): self.p.close()
    @pyqtProperty(str)
    def Identity(self): return "DrakoWave"
    @pyqtProperty(str)
    def DesktopEntry(self): return "drakowave"
    @pyqtProperty(bool)
    def CanQuit(self): return True
    @pyqtProperty(bool)
    def CanRaise(self): return True
    @pyqtProperty(bool)
    def HasTrackList(self): return False
    @pyqtProperty("QStringList")
    def SupportedUriSchemes(self): return ["file"]
    @pyqtProperty("QStringList")
    def SupportedMimeTypes(self): return ["audio/mpeg", "audio/flac", "audio/ogg", "video/mp4"]

@pyqtClassInfo("D-Bus Interface", "org.mpris.MediaPlayer2.Player")
class MprisPlayerAdaptor(QDBusAbstractAdaptor):
    def __init__(self, p): super().__init__(p); self.p = p
    @pyqtSlot()
    def Next(self): self.p.next()
    @pyqtSlot()
    def Previous(self): self.p.prev()
    @pyqtSlot()
    def PlayPause(self): self.p.toggle()
    @pyqtSlot()
    def Pause(self):
        if self.p.play_requested: self.p.toggle()
    @pyqtSlot()
    def Play(self):
        if not self.p.play_requested and self.p.has_tracks: self.p.toggle()
    @pyqtSlot()
    def Stop(self): self.Pause()
    @pyqtProperty(str)
    def PlaybackStatus(self): return self.p.mpris_status()
    @pyqtProperty("QVariantMap")
    def Metadata(self): return self.p.mpris_metadata()
    @pyqtProperty(bool)
    def CanGoNext(self): return self.p.has_tracks
    @pyqtProperty(bool)
    def CanGoPrevious(self): return self.p.has_tracks
    @pyqtProperty(bool)
    def CanPlay(self): return self.p.has_tracks
    @pyqtProperty(bool)
    def CanPause(self): return True
    @pyqtProperty(bool)
    def CanSeek(self): return False
    @pyqtProperty(bool)
    def CanControl(self): return True


class MprisMixin:
    def mpris_status(self):
        return "Playing" if self.playing else "Paused" if self._loaded else "Stopped"
    def mpris_metadata(self):
        if not self._loaded or not self.queue.current: return {}
        return {"mpris:trackid": QDBusObjectPath(f"/org/beatframe/track/{self.queue.current.id}"), "xesam:title": self.lt.text(), "xesam:artist": QDBusArgument([self.la.text()], QMetaType.Type.QStringList.value)}
    def _sync_mpris(self):
        if not getattr(self, "_mpris_ok", False): return
        state = (self.mpris_status(), self.lt.text(), self.la.text(), self.queue.current, self.has_tracks)
        if state == self._last_mpris_state: return
        self._last_mpris_state = state
        m = QDBusMessage.createSignal("/org/mpris/MediaPlayer2", "org.freedesktop.DBus.Properties", "PropertiesChanged")
        m.setArguments(["org.mpris.MediaPlayer2.Player", {"PlaybackStatus": state[0], "Metadata": self.mpris_metadata(),
                        "CanPlay": self.has_tracks, "CanGoNext": self.has_tracks,
                        "CanGoPrevious": self.has_tracks}, QDBusArgument([], QMetaType.Type.QStringList.value)])
        self._mpris_bus.send(m)
