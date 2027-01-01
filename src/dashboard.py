"""Extended player landing page. Catalogs remain the owners of scan results."""
from language import tr
from branding import logo as full_logo
from PyQt6.QtCore import Qt, QSize, QTimer, QPropertyAnimation
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
                             QListWidget, QListWidgetItem, QGraphicsOpacityEffect, QMessageBox)
from updates import VERSION


class Dashboard(QWidget):
    def __init__(self, nav):
        super().__init__()
        self.nav = nav
        layout = QVBoxLayout(self)
        layout.setSpacing(14)
        hero = QWidget(objectName="hero")
        banner = QHBoxLayout(hero)
        logo = QPushButton(icon=full_logo(), toolTip=tr("Informazioni"))
        logo.setIconSize(QSize(84, 84))
        logo.clicked.connect(self.about)
        banner.addWidget(logo)
        self.welcome = QLabel(self.greeting())
        banner.addWidget(self.welcome, 1)
        layout.addWidget(hero)
        row = QHBoxLayout()
        layout.addLayout(row)
        self.buttons = {}
        for name in ("Playlist", "Musica", "Video"):
            button = QPushButton(objectName="stat")
            button.clicked.connect(lambda _, page=name: nav.open(page))
            row.addWidget(button)
            self.buttons[name] = button
        self.heading = QLabel()
        layout.addWidget(self.heading)
        self.cards = QListWidget()
        self.cards.setViewMode(QListWidget.ViewMode.IconMode)
        self.cards.setMovement(QListWidget.Movement.Static)
        self.cards.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.cards.setIconSize(QSize(88, 72))
        self.cards.setGridSize(QSize(150, 128))
        self.cards.itemClicked.connect(self.visit)
        self.cards.itemActivated.connect(self.visit)
        layout.addWidget(self.cards)
        self.cards.setSpacing(5)
        self.timer = QTimer(self, singleShot=True, interval=300)
        self.timer.timeout.connect(self.refresh)
        effect = QGraphicsOpacityEffect(hero)
        hero.setGraphicsEffect(effect)
        self.fade = QPropertyAnimation(effect, b"opacity", self)
        self.fade.setDuration(180)
        self.fade.setStartValue(.65)
        self.fade.setEndValue(1.)
        effect.setOpacity(1.)

    @staticmethod
    def greeting():
        return tr("Benvenuto in") + f"<br><span style='font-size:26px'><b>DrakoWave</b></span><br>{VERSION}"

    def about(self):
        box = QMessageBox(self)
        box.setWindowTitle(tr("Informazioni"))
        box.setIconPixmap(full_logo().pixmap(128, 128))
        box.setText(f"DrakoWave {VERSION}\nGPL-3.0-only\nitsryu10 · OpenAI ChatGPT · Codex")
        box.exec()

    def visit(self, item):
        page, value = item.data(Qt.ItemDataRole.UserRole)
        self.nav.open(page)
        if page == "Playlist":
            panel = self.nav.panel
            panel._select(panel.selector.findData(value))
        else:
            self.nav.catalogs[page].search.setText(value)

    def schedule(self):
        if not self.timer.isActive():
            self.timer.start()

    def refresh(self):
        if self.isHidden():
            return
        nav = self.nav
        music, videos = nav.catalogs["Musica"], nav.catalogs["Video"]
        for name, count in zip(self.buttons, (nav.lists.count(), music.list.count(), videos.list.count())):
            self.buttons[name].setText(f"{tr(name)}\n{count}")
        self.heading.setText(f"{tr('In evidenza   ·   ')}{len(music.albums)} album")
        self.cards.clear()

        def add(icon, title, page, value):
            label = self.cards.fontMetrics().elidedText(title, Qt.TextElideMode.ElideRight, 122)
            card = QListWidgetItem(icon, f"{label}\n{tr(page)}")
            card.setToolTip(title)
            card.setData(Qt.ItemDataRole.UserRole, (page, value))
            self.cards.addItem(card)

        for i in range(min(6, nav.lists.count())):
            item = nav.lists.item(i)
            add(item.icon(), item.toolTip(), "Playlist", item.data(Qt.ItemDataRole.UserRole))
        from itertools import islice
        for album in islice(music.albums, 6):
            add(nav.win.windowIcon(), album, "Musica", album)
        for i in range(min(6, videos.list.count())):
            item = videos.list.item(i)
            title = item.text().splitlines()[0]
            add(item.icon(), title, "Video", title)
