from language import tr
from devices import Devices, symbol
"""Navigation for the extended layouts. The existing playlist panel owns edits."""
from dashboard import Dashboard
from media_library import Catalog
from PyQt6.QtCore import Qt, QSize, QPropertyAnimation
from PyQt6.QtGui import QIcon, QPixmap, QColor, QPainter, QLinearGradient
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
                             QListWidget, QListWidgetItem, QPushButton, QGraphicsOpacityEffect)



class Columns(QLabel):
    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setPen(self.palette().windowText().color())
        for x, label in ((12, "#"), (80, tr("Titolo")), (80 + int((self.width()-175)*.54), tr("Artista")),
                         (self.width()-59, tr("Durata"))):
            painter.drawText(x, 14, label)
        painter.end()


class Navigation:
    def __init__(self, win, layout):
        self.win = win
        self.panel = p = win.pl_panel
        self.enabled = False
        self.rail = QWidget()
        self.shelf = QWidget()
        win.centralWidget().layout().insertWidget(0, self.rail)
        layout.insertWidget(0, self.shelf)
        self.catalogs = {"Musica": Catalog(win, False), "Video": Catalog(win, True), "Dispositivi": Devices(win)}
        for catalog in self.catalogs.values():
            layout.insertWidget(1, catalog, 1)
        self.shelf.setFixedWidth(246)
        nav = QHBoxLayout(self.rail)
        nav.setContentsMargins(12, 0, 12, 4)
        nav.setSpacing(6)
        self.links = {}
        for icon, label in (("⌂", "Home"), ("♫", "Playlist"), ("♪", "Musica"), ("▷", "Video"), ("▯", "Dispositivi")):
            b = QPushButton()
            b.setCheckable(True)
            b.setToolTip(tr(label))
            b.clicked.connect(lambda _, name=label: self.open(name))
            self.links[label] = (b, icon)
            nav.addWidget(b)
        nav.addStretch()
        nav.addWidget(win._button("ⓘ", tr("Diagnostica (Ctrl+I)"), win.diagnostics.show))
        settings = win._button("", tr("Impostazioni"), win._theme_menu)
        self.links["Impostazioni"] = (settings, "⚙")
        nav.addWidget(settings)
        col = QVBoxLayout(self.shelf)
        col.setContentsMargins(14, 28, 14, 18)
        col.setSpacing(12)
        top = QHBoxLayout()
        heading = QLabel("♫  Playlist")
        heading.setStyleSheet("font-size:19px;font-weight:bold")
        top.addWidget(heading, 1)
        add = win._button(tr("+ Nuova"), tr("Crea playlist"), lambda: p._name("Nuova"))
        add.setObjectName("add")
        top.addWidget(add)
        col.addLayout(top)
        self.search = QLineEdit()
        self.search.setPlaceholderText(tr("Cerca playlist…"))
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.filter)
        col.addWidget(self.search)
        self.lists = QListWidget()
        self.lists.setIconSize(QSize(36, 36))
        self.lists.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.lists.itemClicked.connect(self.choose)
        self.lists.itemActivated.connect(self.choose)
        col.addWidget(self.lists)
        self.play = win._button("▶", tr("Riproduci risultati"), self.play_visible)
        self.play.setFixedSize(36, 36)
        p.head.insertWidget(3, self.play)
        self.columns = Columns()
        p.layout().insertWidget(p.layout().indexOf(p.list), self.columns)
        self.fade = QGraphicsOpacityEffect(self.lists)
        self.lists.setGraphicsEffect(self.fade)
        self.fade.setOpacity(1)
        self.animation = QPropertyAnimation(self.fade, b"opacity", self.lists)
        self.animation.setDuration(145)
        self.animation.setStartValue(.55)
        self.animation.setEndValue(1.)
        self.active = "Home"
        self.home = Dashboard(self)
        layout.insertWidget(1, self.home, 1)

    def play_visible(self):
        p = self.panel
        if p.proxy.rowCount():
            if p.view == "queue":
                p.play_row(p.proxy.index(0, 0))
            else:
                p.play_results()

    def open(self, name):
        self.active = name
        if name == "Home":
            self.home.fade.start()
        self.resize()
        if name in self.catalogs:
            self.catalogs[name].scan()
            return
        self.panel.proxy.extensions = None
        self.panel.switch("playlist")
        self.animation.start()
        if name == "Home":
            self.search.clear()
            self.panel.list.scrollToTop()

    def choose(self, item):
        self.active = "Playlist"
        self.panel.proxy.extensions = None
        self.panel._select(self.panel.selector.findData(item.data(Qt.ItemDataRole.UserRole)))

    def filter(self):
        query = self.search.text().casefold().strip()
        for row in range(self.lists.count()):
            item = self.lists.item(row)
            item.setHidden(query not in item.toolTip().casefold())

    def sync(self):
        if not self.enabled:
            return
        p = self.panel
        if self.active in self.catalogs:
            return
        scroll = self.lists.verticalScrollBar()
        offset = scroll.value()
        self.lists.clear()
        for row, (key, entry) in enumerate(p.lib.entries.items()):
            icon = p.selector.itemIcon(row)
            if icon.isNull():
                pix = QPixmap(40, 40)
                pix.fill(Qt.GlobalColor.transparent)
                painter = QPainter(pix)
                painter.setRenderHint(QPainter.RenderHint.Antialiasing)
                gradient = QLinearGradient(0, 0, 40, 40)
                gradient.setColorAt(0, QColor.fromHsv((260 + row * 73) % 360, 165, 235))
                gradient.setColorAt(1, QColor("#1a1640"))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(gradient)
                painter.drawRoundedRect(0, 0, 40, 40, 7, 7)
                painter.setPen(QColor("white"))
                painter.drawText(pix.rect(), Qt.AlignmentFlag.AlignCenter, "♫")
                painter.end()
                icon = QIcon(pix)
            name = entry["name"]
            title = self.lists.fontMetrics().elidedText(name, Qt.TextElideMode.ElideRight, 142)
            item = QListWidgetItem(icon, f"{title}\n{len(entry['items'])}{tr(' brani')}")
            item.setToolTip(name)
            item.setData(Qt.ItemDataRole.UserRole, key)
            self.lists.addItem(item)
            if key == p.lib.active and p.view == "playlist":
                self.lists.setCurrentItem(item)
                p.title.setToolTip(name)
                p.title.setText(p.title.fontMetrics().elidedText(name, Qt.TextElideMode.ElideRight, 164))
                p.icon.setPixmap(icon.pixmap(48, 48))
                p.icon.show()
        self.filter()
        self.home.refresh()
        scroll.setValue(offset)

    def resize(self):
        if not self.enabled:
            return
        for label, (button, icon) in self.links.items():
            button.setText(tr(label) if label == "Dispositivi" else f"{icon}   {tr(label)}")
            button.setChecked(label == self.active)
        browsing = self.active != "Playlist"
        self.home.setVisible(self.active == "Home")
        video = self.active == "Video"
        self.win.root_view.setVisible(not video and self.win.theme_mode != "barra")
        self.win.bar.setVisible(not video and self.win.theme_mode == "barra")
        self.win.update()
        for label, catalog in self.catalogs.items():
            catalog.setVisible(label == self.active)
        self.panel.setVisible(not browsing)
        if browsing:
            self.shelf.hide()
            return
        shelf = self.win.width() >= 968
        self.shelf.setVisible(shelf)
        self.panel.selector.setVisible(not shelf)
        self.columns.setVisible(self.panel.width() >= 418 and self.win.width() >= 900)

    def apply(self):
        w, p = self.win, self.panel
        enabled = w.expanded
        changed = enabled != self.enabled
        self.catalogs["Dispositivi"].restyle()
        self.links["Dispositivi"][0].setIcon(symbol("phone", QColor(*w.th[3])))
        for catalog in self.catalogs.values():
            catalog.hide()
        p.setVisible(enabled and self.active not in self.catalogs)
        self.enabled = enabled
        self.home.hide()
        self.rail.setVisible(enabled)
        self.shelf.setVisible(enabled and self.active not in self.catalogs)
        self.play.setVisible(enabled)
        self.columns.setVisible(enabled)
        for button in (*p.tabs.values(), p.close_btn, p.selector):
            button.hide()
        p.icon.setFixedSize(48 if enabled else 38, 48 if enabled else 38)
        p.setMinimumWidth(338 if enabled else 300)
        p.setMaximumWidth(16777215 if enabled else 300)
        width = 250 if w.theme_mode == "ipod_nano" else 310
        margins = (18, 16, 18, 18) if w.dial.wheel else (34, 18, 34, 22)
        w.root_view.setMaximumWidth(width if enabled else 16777215)
        w.root_view.layout().setContentsMargins(*((16, 16, 16, 18) if enabled else margins))
        w.centralWidget().layout().setContentsMargins(*((4, 4, 4, 4) if enabled else (0, 0, 0, 0)))
        if not enabled:
            w.root_view.layout().insertWidget(0, w.titlebar)
            w.titlebar.layout().setContentsMargins(0, 0, 0, 0)
            p.title.setToolTip("")
            p.selector.setStyleSheet("")
            return
        accent, on = w.th[5:]
        fg = w._rgba(255)
        faint = w._rgba(24)
        selected = QColor(accent)
        tint = f"rgba({selected.red()},{selected.green()},{selected.blue()},90)"
        css = f"""
            QWidget {{color:{fg};font-size:13px}}
            QPushButton {{text-align:left;padding:10px;border:1px solid transparent;border-radius:7px}}
            QPushButton:hover, QListWidget::item:hover {{background:{faint}}}
            QPushButton:checked, QListWidget::item:selected {{background:{tint};border:1px solid {accent};color:{fg}}}
            QPushButton#add {{background:{accent};color:{on};padding:6px;font-weight:bold}}
            QLineEdit {{border:1px solid {w._rgba(48)};border-radius:8px;background:{faint};padding:7px}}
            QListWidget {{background:transparent;border:none;outline:none}}
            QListWidget::item {{padding:7px;border-radius:7px;border:1px solid transparent}}
        """
        for widget in (self.rail, self.shelf, *self.catalogs.values()):
            widget.setStyleSheet(css)
        self.home.setStyleSheet(css + f"""
            #hero {{border-radius:18px;background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 {tint},stop:1 {faint})}}
            QPushButton#stat, QListWidget::item {{background:{faint};border-radius:12px;font-weight:bold}}
            QPushButton#stat:hover, QListWidget::item:hover {{background:{tint}}}
        """)
        for catalog in self.catalogs.values():
            catalog.scan()
        self.play.setStyleSheet(f"background:{accent};color:{on};border-radius:18px")
        p.selector.setStyleSheet(f"QComboBox{{color:{fg};background:{faint};padding:4px}}")
        self.columns.setFixedHeight(23)
        w.centralWidget().layout().insertWidget(0, w.titlebar)
        w.titlebar.layout().setContentsMargins(16, 7, 16, 7)
        w.brand.setStyleSheet(f"color:{fg};font-weight:bold;font-size:14px")
        self.columns.setStyleSheet(f"color:{w._rgba(195)};font-size:12px;padding-bottom:7px;border-bottom:1px solid {faint}")
        for label in (w.lt, w.la, w.lb):
            label.setMinimumWidth(0)
        self.resize()
        if changed and self.active not in self.catalogs:
            p.refresh()


def surface(win):
    """Use a single backing surface, including the translucent window edge."""
    base = QColor(*win.th[2])
    if not win.dial.wheel:
        return base
    gradient = QLinearGradient(0, 0, 0, win.height())
    gradient.setColorAt(0, base.lighter(112))
    gradient.setColorAt(.32, base)
    gradient.setColorAt(1, base.darker(112))
    return gradient
