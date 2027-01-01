from language import tr
from PyQt6.QtWidgets import QApplication, QMenu, QSystemTrayIcon


class TrayMixin:
    def _init_tray(self):
        if not QSystemTrayIcon.isSystemTrayAvailable(): self.tray=None; return
        ic = self.windowIcon()
        self.tray = QSystemTrayIcon(ic, self); self.tray.setToolTip("DrakoWave")
        m = QMenu(self); m.addAction(tr("Play / Pausa"), self.toggle); m.addAction(tr("Precedente"), self.prev); m.addAction(tr("Successivo"), self.next)
        m.addSeparator(); m.addAction(tr("Mostra / Nascondi"), self._show_hide); m.addSeparator(); m.addAction(tr("Esci"), self._quit)
        self.tray.setContextMenu(m)
        self.tray.activated.connect(lambda r: self._show_hide() if r == QSystemTrayIcon.ActivationReason.Trigger else None)
        self.tray.show()
    def _show_hide(self):
        if self.isVisible() and not self.isMinimized(): self.hide()
        else: self.showNormal(); self.raise_(); self.activateWindow()
    def _quit(self):
        if self.close():
            QApplication.quit()
