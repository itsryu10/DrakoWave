"""Navigation for the extended layouts. The existing playlist panel owns edits."""
from PyQt6.QtCore import Qt, QSize, QPropertyAnimation
from PyQt6.QtGui import QIcon, QPixmap, QColor, QPainter, QLinearGradient
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
                             QListWidget, QListWidgetItem, QPushButton, QGraphicsOpacityEffect)

EXTENDED = {"draco_default", "dark_neon", "retro_wave", "ipod_classic", "ipod_nano"}


class Columns(QLabel):
    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setPen(self.palette().windowText().color())
        for x, label in ((12, "#"), (80, "Titolo"), (80 + int((self.width()-175)*.54), "Artista"),
                         (self.width()-82, "Durata")):
            painter.drawText(x, 14, label)
        painter.end()


class Navigation:
    def __init__(self, win, layout, audio, video):
        self.win = win
        self.panel = p = win.pl_panel
        self.enabled = False
        self.rail = QWidget()
        self.shelf = QWidget()
        layout.insertWidget(0, self.rail)
        layout.insertWidget(1, self.shelf)
        self.shelf.setFixedWidth(246)
        nav = QVBoxLayout(self.rail)
        nav.setContentsMargins(10, 26, 10, 20)
        nav.setSpacing(4)
        self.links = {}
        for icon, label, view, types in (
                ("⌂", "Home", "playlist", None), ("♫", "Playlist", "playlist", None),
                ("♪", "Musica", "playlist", audio), ("▷", "Video", "playlist", video),
                ("♡", "Preferiti", "favorites", None), ("◷", "Recenti", "history", None),
                ("☷", "Coda", "queue", None)):
            b = QPushButton()
            b.setCheckable(True)
            b.setToolTip(label)
            b.clicked.connect(lambda _, v=view, t=types, name=label: self.open(v, t, name))
            self.links[label] = (b, icon)
            nav.addWidget(b)
        nav.addStretch()
        self.logo = QLabel()
        self.logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.logo.setPixmap(win.windowIcon().pixmap(104, 104))
        effect = QGraphicsOpacityEffect(self.logo)
        effect.setOpacity(.34)
        self.logo.setGraphicsEffect(effect)
        nav.addWidget(self.logo)
        nav.addStretch()
        settings = win._button("", "Impostazioni", win._theme_menu)
        self.links["Impostazioni"] = (settings, "⚙")
        nav.addWidget(settings)
        col = QVBoxLayout(self.shelf)
        col.setContentsMargins(14, 28, 14, 18)
        col.setSpacing(12)
        top = QHBoxLayout()
        heading = QLabel("♫  Playlist")
        heading.setStyleSheet("font-size:19px;font-weight:bold")
        top.addWidget(heading, 1)
        add = win._button("+ Nuova", "Crea playlist", lambda: p._name("Nuova"))
        add.setObjectName("add")
        top.addWidget(add)
        col.addLayout(top)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Cerca playlist…")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.filter)
        col.addWidget(self.search)
        self.lists = QListWidget()
        self.lists.setIconSize(QSize(36, 36))
        self.lists.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.lists.itemClicked.connect(self.choose)
        self.lists.itemActivated.connect(self.choose)
        col.addWidget(self.lists)
        self.play = win._button("▶", "Riproduci risultati", self.play_visible)
        self.play.setFixedSize(36, 36)
        p.head.insertWidget(3, self.play)
        p.head.insertWidget(4, p.manage)
        self.columns = Columns()
        p.layout().insertWidget(p.layout().indexOf(p.list), self.columns)
        self.fade = QGraphicsOpacityEffect(self.lists)
        self.lists.setGraphicsEffect(self.fade)
        self.fade.setOpacity(1)
        self.animation = QPropertyAnimation(self.fade, b"opacity", self.lists)
        self.animation.setDuration(145)
        self.animation.setStartValue(.55)
        self.animation.setEndValue(1.)
        self.active = "Playlist"

    def play_visible(self):
        p = self.panel
        if p.proxy.rowCount():
            if p.view == "queue":
                p.play_row(p.proxy.index(0, 0))
            else:
                p.play_results()

    def open(self, view, types=None, name="Playlist"):
        self.active = name
        self.panel.proxy.extensions = types
        self.panel.switch(view)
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
        if p.view != "playlist":
            p.title.setToolTip("")
            self.active = dict(queue="Coda", favorites="Preferiti", history="Recenti")[p.view]
        elif not p.proxy.extensions and self.active != "Home":
            self.active = "Playlist"
        for label, (button, _) in self.links.items():
            button.setChecked(label == self.active)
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
            item = QListWidgetItem(icon, f"{title}\n{len(entry['items'])} brani")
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
        scroll.setValue(offset)

    def resize(self):
        if not self.enabled:
            return
        wide = self.win.width() >= 1090
        self.rail.setFixedWidth(150 if wide else 64)
        self.logo.setVisible(wide)
        for label, (button, icon) in self.links.items():
            button.setText(f"{icon}   {label}" if wide else icon)
        shelf = self.win.width() >= 968
        self.shelf.setVisible(shelf)
        self.panel.selector.setVisible(not shelf)
        self.columns.setVisible(self.panel.width() >= 418 and self.win.width() >= 900)

    def apply(self):
        w, p = self.win, self.panel
        enabled = w.theme_mode in EXTENDED
        if self.enabled and not enabled:
            p.proxy.extensions = None
            p.filter()
            p.setVisible(self.previous)
        if enabled and not self.enabled:
            self.previous = not p.isHidden()
        self.enabled = enabled
        self.rail.setVisible(enabled)
        self.shelf.setVisible(enabled)
        self.play.setVisible(enabled)
        self.columns.setVisible(enabled)
        for button in (*p.tabs.values(), p.close_btn, p.selector):
            button.setVisible(not enabled)
        p.icon.setFixedSize(48 if enabled else 38, 48 if enabled else 38)
        p.setMinimumWidth(338 if enabled else 300)
        p.setMaximumWidth(16777215 if enabled else 300)
        w.root_view.setMaximumWidth(310 if enabled else 16777215)
        w.root_view.layout().setContentsMargins(*( (16, 16, 16, 18) if enabled else (34, 18, 34, 22)))
        w.centralWidget().layout().setContentsMargins(*((4, 4, 4, 4) if enabled else (0, 0, 0, 0)))
        if not enabled:
            w.root_view.layout().insertWidget(0, w.titlebar)
            w.titlebar.layout().setContentsMargins(0, 0, 0, 0)
            p.title.setToolTip("")
            p.controls.addWidget(p.manage)
            p.manage.setStyleSheet("")
            p.selector.setStyleSheet("")
            p.refresh()
            return
        p.head.insertWidget(4, p.manage)
        p.show()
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
        for widget in (self.rail, self.shelf):
            widget.setStyleSheet(css)
        self.play.setStyleSheet(f"background:{accent};color:{on};border-radius:18px")
        p.manage.setStyleSheet(f"QPushButton{{color:{fg};background:{faint};border-radius:7px;padding:7px 16px 7px 7px}}")
        p.selector.setStyleSheet(f"QComboBox{{color:{fg};background:{faint};padding:4px}}")
        self.columns.setFixedHeight(23)
        w.centralWidget().layout().insertWidget(0, w.titlebar)
        w.titlebar.layout().setContentsMargins(16, 7, 16, 7)
        w.brand.setStyleSheet(f"color:{fg};font-weight:bold;font-size:14px")
        for slider in (w.sl, w.vs):
            slider.setStyleSheet(slider.styleSheet().replace(w._rgba(235), accent))
        self.columns.setStyleSheet(f"color:{w._rgba(195)};font-size:12px;padding-bottom:7px;border-bottom:1px solid {faint}")
        w.bplay.setStyleSheet(f"background:{accent};color:{on};border-radius:{42 if w.dial.wheel else 34}px;font-size:23px")
        if w.dial.wheel:
            w.dial.fill = QColor("#ffffff" if w.theme_mode == "ipod_classic" else "#57103b")
        w.btheme.setText("Temi")
        for label in (w.lt, w.la, w.lb):
            label.setMinimumWidth(0)
        self.resize()
        p.refresh()


def surface(win):
    """Use a single backing surface, including the translucent window edge."""
    base = QColor(*win.th[2])
    if win.theme_mode not in EXTENDED:
        return base
    gradient = QLinearGradient(0, 0, 0, win.height())
    top, bottom = {
        "retro_wave": ("#652067", "#10092d"),
        "dark_neon": ("#00303e", "#020c14"),
        "draco_default": ("#1e1d36", "#0c0b1a"),
        "ipod_classic": ("#fafafa", "#b8bec9"),
        "ipod_nano": ("#c93eaa", "#81226e"),
    }[win.theme_mode]
    gradient.setColorAt(0, QColor(top))
    gradient.setColorAt(.07, base)
    gradient.setColorAt(1, QColor(bottom))
    return gradient
