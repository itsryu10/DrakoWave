"""Playlist sidebar and commands shared by the four collection views."""
from language import tr
from dataclasses import replace
from datetime import datetime
import os
from pathlib import Path
from threading import Event

from PyQt6.QtCore import (QBuffer, QEvent, QIODevice, QItemSelection, QItemSelectionModel, QThreadPool,
                          QTimer, Qt, pyqtSignal)
from PyQt6.QtGui import QColor, QIcon, QKeySequence, QPainter, QPixmap, QShortcut
from PyQt6.QtWidgets import (QComboBox, QFileDialog, QHBoxLayout, QInputDialog, QLabel,
                             QLineEdit, QMenu, QMessageBox, QPushButton, QVBoxLayout, QWidget)

from covers import decode
from playback_queue import PlaybackQueue
from playlist_models import Filter, IDENTITY, MIME, PATH, TrackView, Tracks, moved


class PlaylistPanel(QWidget):
    imported = pyqtSignal(object, object, object, int)

    def __init__(self, win, parent, delegate, extensions):
        super().__init__(parent); self.win = win
        self.lib = win.library
        self.extensions = extensions
        self.view = "playlist"
        self.drag = self.undo = self.scan = None
        self.import_result = None
        self._locations = {}
        self.favorites = set()
        self.timestamps = {}
        self.imported.connect(self._finish_import)
        lay = QVBoxLayout(self); lay.setContentsMargins(24, 16, 24, 24); lay.setSpacing(12)
        head = QHBoxLayout(); names = QVBoxLayout(); names.setSpacing(2)
        t = QLabel("Playlist"); t.setStyleSheet("color:#fff;font-size:20px;font-weight:bold;")
        self.count = QLabel(); self.count.setStyleSheet("color:rgba(255,255,255,160);font-size:12px;")
        names.addWidget(t); names.addWidget(self.count); head.addLayout(names); head.addStretch()
        self.icon = QLabel()
        self.icon.setFixedSize(38, 38)
        self.icon.hide()
        head.insertWidget(0, self.icon)
        x = QPushButton("\u2715"); x.setFixedSize(26, 26); x.setToolTip(tr("Chiudi la playlist (Esc)"))
        x.setStyleSheet("QPushButton{background:rgba(255,255,255,28);color:rgba(255,255,255,210);border:none;border-radius:13px;}QPushButton:hover{background:rgba(255,255,255,55);}")
        x.clicked.connect(win.toggle_playlist); head.addWidget(x, alignment=Qt.AlignmentFlag.AlignTop); lay.addLayout(head)
        controls = QHBoxLayout()
        self.head, self.controls = head, controls
        self.selector = QComboBox()
        self.selector.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.selector.activated.connect(self._select)
        controls.addWidget(self.selector, 1)
        lay.addLayout(controls)
        tabs = QHBoxLayout()
        tabs.setSpacing(3)
        self.tabs = {}
        for key, label in (("playlist", tr("Liste")), ("queue", tr("Coda")), ("favorites", tr("Preferiti")), ("history", tr("Cronologia"))):
            button = QPushButton(label)
            button.setCheckable(True)
            button.setMinimumWidth(0)
            button.setFixedHeight(26)
            button.clicked.connect(lambda _, k=key: self.switch(k))
            self.tabs[key] = button
            tabs.addWidget(button)
        lay.addLayout(tabs)
        self.search = QLineEdit()
        self.search.setPlaceholderText(tr("Cerca titolo, artista, album o file"))
        self.search.setClearButtonEnabled(True)
        self.search.setFixedHeight(30)
        lay.addWidget(self.search)
        self.tracks = Tracks(self)
        self.proxy = Filter(self.tracks)
        self.list = TrackView(self)
        self.list.setModel(self.proxy)
        self.list.setItemDelegate(delegate(win, self.list))
        self.search_timer = QTimer(self)
        self.search_timer.setSingleShot(True)
        self.search_timer.timeout.connect(self.filter)
        self.search.textChanged.connect(lambda: self.search_timer.start(150))
        self.search.returnPressed.connect(self.filter)
        self.list.selectionModel().selectionChanged.connect(self.update_count)
        self.proxy.rowsInserted.connect(self.update_count)
        self.proxy.rowsRemoved.connect(self.update_count)
        self.proxy.modelReset.connect(self.update_count)
        self.setAcceptDrops(True)
        for target in (self.selector, *self.tabs.values()):
            target.setAcceptDrops(True)
            target.installEventFilter(self)
        self.list.verticalScrollBar().valueChanged.connect(win.covers.scrolled)
        self.list.setStyleSheet("QListView{background:transparent;border:none;outline:none;}QScrollBar:vertical{background:transparent;width:6px;margin:0;}QScrollBar::handle:vertical{background:rgba(255,255,255,70);border-radius:3px;min-height:30px;}QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{height:0;}QScrollBar::add-page:vertical,QScrollBar::sub-page:vertical{background:transparent;}")
        self.list.doubleClicked.connect(self.play_row)
        lay.addWidget(self.list, stretch=1)
        self.empty = QLabel(tr("La playlist \u00e8 vuota.\nTrascina qui audio o video.")); self.empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty.setParent(self.list.viewport()); self.empty.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.list.viewport().installEventFilter(self)
        self.save = QPushButton(tr("Salva playlist")); self.save.setFixedHeight(38)
        self.save.setStyleSheet("QPushButton{background:rgba(255,255,255,32);color:#fff;border:none;border-radius:19px;font-size:13px;font-weight:bold;}QPushButton:hover{background:rgba(255,255,255,58);}")
        self.save.clicked.connect(self._save); self.remove = QPushButton(tr("Rimuovi brano")); self.remove.setFixedHeight(38); self.remove.setStyleSheet(self.save.styleSheet())
        self.remove.setToolTip(tr("Toglie il brano selezionato dalla playlist (Canc). Il file resta sul disco."))
        self.remove.clicked.connect(self._remove)
        foot = QHBoxLayout(); foot.setSpacing(10); foot.addWidget(self.remove); foot.addWidget(self.save); lay.addLayout(foot)
        QShortcut(QKeySequence(Qt.Key.Key_Delete), self.list, context=Qt.ShortcutContext.WidgetShortcut).activated.connect(self._remove)
        self.title, self.close_btn = t, x
        for key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            QShortcut(QKeySequence(key), self.list, context=Qt.ShortcutContext.WidgetShortcut).activated.connect(lambda: self.play_row(self.list.currentIndex()))
        QShortcut(QKeySequence(Qt.Key.Key_Escape), self, context=Qt.ShortcutContext.WidgetWithChildrenShortcut).activated.connect(self.escape)
        for key, callback in (("Ctrl+Z", self.undo_remove), ("Alt+Up", lambda: self.nudge(-1)),
                              ("Alt+Down", lambda: self.nudge(1)), ("Ctrl+Return", self.play_selected)):
            QShortcut(QKeySequence(key), self.list, context=Qt.ShortcutContext.WidgetShortcut).activated.connect(callback)
        QShortcut(QKeySequence("Ctrl+F"), win).activated.connect(self.focus_search)
        self.hide()
    def restyle(self):
        rgb = self.win._rgba
        self.title.setStyleSheet(f"color:{rgb(255)};font-size:20px;font-weight:bold;")
        self.count.setStyleSheet(f"color:{rgb(170)};font-size:12px;"); self.empty.setStyleSheet(f"color:{rgb(180)};font-size:13px;")
        for b, r in ((self.close_btn, 13), (self.save, 19), (self.remove, 19)):
            b.setStyleSheet(f"QPushButton{{background:{rgb(30)};color:{rgb(255)};border:none;border-radius:{r}px;font-size:13px;font-weight:bold;}}QPushButton:hover{{background:{rgb(58)};}}")
        for key, button in self.tabs.items():
            button.setChecked(key == self.view)
            button.setStyleSheet(f"QPushButton{{border:none;border-radius:8px;font-size:11px;color:{rgb(230)};background:{rgb(18)};padding:1px;}}QPushButton:checked{{background:{rgb(70)};font-weight:bold;}}")
        self.search.setStyleSheet(f"QLineEdit{{background:{rgb(22)};color:{rgb(255)};border-radius:9px;padding:0 8px;}}")
        self.list.viewport().update()
    def _select(self, row):
        key = self.selector.itemData(row)
        library = self.win.library
        if key not in library.entries:
            return
        self.switch("playlist")
        if key != library.active:
            library.active = key
            self.win.playlist_changed()

    def _name(self, action):
        library = self.win.library
        name = library.current["name"]
        if action == "Duplica":
            name = library.suggest(name + tr(" - copia"))
        elif action != "Rinomina":
            name = library.suggest()
        while True:
            name, ok = QInputDialog.getText(self, tr(action), tr("Nome della playlist"), text=name)
            if not ok:
                return
            try:
                if action == "Rinomina":
                    library.rename(name)
                else:
                    library.create(name, duplicate=action == "Duplica")
            except ValueError as exc:
                QMessageBox.warning(self, tr(action), str(exc))
                continue
            self.switch("playlist")
            self.win.playlist_changed()
            return

    def _delete(self):
        library = self.win.library
        buttons = QMessageBox.StandardButton
        answer = QMessageBox.question(self, tr("Elimina playlist"),
            tr("Eliminare «") + library.current["name"] + tr("»? I file resteranno sul disco."),
            buttons.Yes | buttons.No, buttons.No)
        if answer == buttons.Yes:
            library.delete()
            self.win.playlist_changed()

    def _export(self):
        path, _ = QFileDialog.getSaveFileName(self, tr("Esporta playlist"), "DrakoWave.json", "JSON (*.json)")
        if path:
            try:
                self.win.library.export(Path(path))
            except (OSError, ValueError) as exc:
                QMessageBox.warning(self, tr("Esportazione non riuscita"), str(exc))

    def refresh_selector(self):
        library = self.win.library
        self.selector.clear()
        for key, entry in library.entries.items():
            image = library.collections.artwork.get(("playlist", key))
            if image:
                pix = QPixmap()
                pix.loadFromData(image)
                self.selector.addItem(QIcon(pix), entry["name"], key)
            else:
                self.selector.addItem(entry["name"], key)
        self.selector.setCurrentIndex(self.selector.findData(library.active))
        self.selector.setToolTip(library.current["name"])

    def _save(self):
        if not self.win.save_playlist(): return
        self.save.setText(tr("Salvata \u2713"))
    def paintEvent(self, e):
        p = QPainter(self); p.fillRect(self.width() - 1, 16, 1, self.height() - 32, QColor(*self.win.th[3], 40)); p.end()

    def destination(self):
        return (self.view, self.lib.active if self.view == "playlist" else None)

    def rows(self):
        if self.view == "playlist":
            entry = self.lib.current
            return list(zip(entry["ids"], entry["items"]))
        if self.view == "queue":
            return [(item.id, item.path) for item in self.win.queue.visible]
        if self.view == "favorites":
            return [(path, path) for path in self.lib.collections.favorites]
        return [(event.id, event.path) for event in self.lib.collections.history]

    def switch(self, view):
        if view != "playlist":
            self.proxy.extensions = None
        self.view = view
        for key, button in self.tabs.items():
            button.setChecked(key == view)
        self.search.clear()
        self.filter()
        self.refresh()

    def focus_search(self):
        if not self.win.expanded:
            self.win.toggle_playlist()
        nav = self.win.navigation
        field = nav.catalogs.get(nav.active, self).search
        field.setFocus()
        field.selectAll()

    def escape(self):
        if self.search.text():
            self.search.clear()
            self.filter()
        elif self.scan:
            self.scan.set()
            self.scan = None
            self.update_count()
        else:
            self.win.toggle_playlist()

    def filter(self):
        self.search_timer.stop()
        self.proxy.search(self.search.text())
        if self.proxy.words and not self.tracks.indexing:
            self.tracks.index_local(self.win.covers.tracks)
        self.update_count()

    def selected(self):
        indexes = sorted(self.list.selectionModel().selectedRows(), key=lambda idx: idx.row())
        return [(idx.data(IDENTITY), idx.data(PATH)) for idx in indexes if idx.isValid()]

    def show_import_result(self, added, skipped):
        self.import_result = added, skipped
        self.count.setText(f"{added}{tr(' aggiunti · ')}{skipped}{tr(' ignorati')}")

    def update_count(self, *_):
        self.import_result = None
        count = self.proxy.rowCount()
        selected = len(self.list.selectionModel().selectedRows())
        text = f"{count}{tr(' di ')}{len(self.tracks.rows)}" if self.proxy.words or self.proxy.extensions else str(count)
        if selected:
            text += f" · {selected}{tr(' selez.')}"
        self.count.setText(tr("Importazione… Esc") if self.scan else text + (tr(" brani") if not selected else ""))
        self.remove.setEnabled(bool(selected))
        self.remove.setText(tr("Rimuovi") + (f" ({selected})" if selected > 1 else ""))
        empty = {"playlist": tr("Trascina qui audio o video"), "queue": tr("La coda è vuota"),
                 "favorites": tr("Nessun preferito"), "history": tr("Nessun ascolto") if self.lib.collections.enabled
                 else tr("Cronologia disattivata\nAttivala dal menu contestuale")}
        self.empty.setText(tr("Nessun risultato") if self.proxy.words or self.proxy.extensions else empty[self.view])
        self.empty.setVisible(not count)

    def current(self, index):
        item = self.win.queue.current
        if not item or not self.win.has_session:
            return False
        if self.view == "queue":
            return item.id == index.data(IDENTITY)
        if self.view == "favorites":
            return item.path == index.data(PATH)
        return item.source == index.data(IDENTITY)

    def refresh(self):
        self.favorites = set(self.lib.collections.favorites)
        if self.view == "history":
            self.timestamps = {e.id: datetime.fromisoformat(e.started).astimezone().strftime("%d/%m %H:%M")
                               for e in self.lib.collections.history}
        dest = self.destination()
        self.title.setText("Playlist" if self.view == "playlist" else self.tabs[self.view].text())
        art = self.lib.collections.artwork.get(dest)
        self.icon.setVisible(bool(art))
        if art:
            pix = QPixmap()
            pix.loadFromData(art)
            self.icon.setPixmap(pix.scaled(38, 38, transformMode=Qt.TransformationMode.SmoothTransformation))
        scroll = self.list.verticalScrollBar()
        selection = {uid for uid, _ in self.selected()}
        previous = getattr(self, "_last_view", None)
        if previous:
            self._locations[previous] = (selection, scroll.value())
        self._last_view = dest
        if hasattr(self.win, "navigation"):
            self.win.navigation.sync()
        rows = self.rows()
        if self.tracks.replace(rows) or previous != dest:
            selection, offset = self._locations.get(dest, (set(), 0))
            sm = self.list.selectionModel()
            batch = QItemSelection()
            start = end = None
            if selection:
                for index, (uid, _) in enumerate(rows):
                    if uid not in selection:
                        continue
                    proxy = self.proxy.mapFromSource(self.tracks.index(index))
                    if not proxy.isValid():
                        continue
                    if end is None or proxy.row() != end.row() + 1:
                        if end is not None:
                            batch.select(start, end)
                        start = proxy
                    end = proxy
                if end is not None:
                    batch.select(start, end)
            sm.select(batch, QItemSelectionModel.SelectionFlag.ClearAndSelect)
            if batch:
                sm.setCurrentIndex(self.proxy.index(batch[0].top(), 0),
                                   QItemSelectionModel.SelectionFlag.NoUpdate)
            scroll.setValue(offset)
            if self.proxy.words:
                self.tracks.index_local(self.win.covers.tracks)
        self.update_count()
        self.list.viewport().update()

    def save_changes(self):
        self.win.playlist_changed()

    def populate(self, menu):
        menu.clear()
        pairs = self.selected()
        if pairs:
            menu.addAction(f"{tr('Riproduci (')}{len(pairs)})", self.play_selected)
            move = menu.addMenu(tr("Sposta in playlist")) if self.view == "playlist" else None
            copy = menu.addMenu(tr("Copia in playlist"))
            for key, entry in self.lib.entries.items():
                if move and key != self.lib.active:
                    move.addAction(entry["name"], lambda checked=False, k=key: self.move_to(k, pairs))
                copy.addAction(entry["name"], lambda checked=False, k=key: self.copy_to(("playlist", k), pairs))
            paths = [path for _, path in pairs]
            menu.addAction(tr("Informazioni sul brano"), lambda: self.track_info(paths[0]))
            menu.addAction(tr("Modifica copertina…"), lambda: self.choose_art("track", paths))
            menu.addAction(tr("Ripristina copertina brani"), lambda: self.set_art("track", paths, None))
            if self.view in ("playlist", "queue") and not self.search.text():
                menu.addAction(tr("Sposta su"), lambda: self.nudge(-1))
                menu.addAction(tr("Sposta giù"), lambda: self.nudge(1))
            menu.addAction(tr("Rimuovi dalla playlist") if self.view == "playlist" else tr("Rimuovi selezione"), self._remove)
            menu.addSeparator()
        if self.undo and self.undo[:2] == (self.destination(), self.tracks.rows):
            menu.addAction(tr("Annulla rimozione"), self.undo_remove)
        if self.proxy.words and self.proxy.rowCount():
            menu.addAction(tr("Riproduci risultati"), self.play_results)
        if self.view == "queue" and self.win.has_session:
            menu.addAction(tr("Ferma riproduzione"), self.win.stop_playback)
        if self.view == "queue" and self.tracks.rows:
            menu.addAction(tr("Svuota coda"), self.clear_view)
        if self.view == "history":
            menu.addAction(tr("Disattiva cronologia") if self.lib.collections.enabled
                           else tr("Attiva cronologia"), self.toggle_history)
            if self.tracks.rows:
                menu.addAction(tr("Cancella cronologia"), self.clear_view)
        menu.addSeparator()
        menu.addAction(tr("Nuova playlist…"), lambda: self._name("Nuova playlist"))
        if self.view == "playlist":
            menu.addAction(tr("Aggiungi brani…"), self.win.add_tracks)
            menu.addAction(tr("Rinomina…"), lambda: self._name("Rinomina"))
            menu.addAction(tr("Duplica…"), lambda: self._name("Duplica"))
            menu.addAction(tr("Copertina playlist…"), lambda: self.choose_art("playlist", [self.lib.active]))
            menu.addAction(tr("Rimuovi copertina playlist"), lambda: self.set_art("playlist", [self.lib.active], None))
            menu.addAction(tr("Esporta JSON…"), self._export)
            menu.addAction(tr("Elimina playlist…"), self._delete)

    def context_menu(self, pos):
        menu = QMenu(self.list)
        self.populate(menu)
        menu.exec(self.list.viewport().mapToGlobal(pos))
        menu.deleteLater()

    def locate(self):
        self.switch("queue")
        q = self.win.queue
        if q.current and not q.detached:
            self.list.setCurrentIndex(self.proxy.index(q.index, 0))

    def play_row(self, index):
        if not index.isValid():
            return
        pos = self.proxy.mapToSource(index).row()
        if self.view == "queue":
            self.win.queue.select(pos)
            self.win._play_current()
        else:
            if self.proxy.extensions:
                self.play_pairs([(self.proxy.index(i, 0).data(IDENTITY), self.proxy.index(i, 0).data(PATH))
                                 for i in range(self.proxy.rowCount())], index.row())
            else:
                self.play_pairs(self.tracks.rows, pos)

    def play_selected(self):
        self.play_pairs(self.selected())

    def play_results(self):
        self.play_pairs([(idx.data(IDENTITY), idx.data(PATH))
                         for idx in (self.proxy.index(i, 0) for i in range(self.proxy.rowCount()))])

    def source_pairs(self, pairs):
        if self.view != "queue":
            return pairs
        sources = {item.id: item.source for item in self.win.queue.visible}
        return [(sources.get(uid, uid), path) for uid, path in pairs]

    def play_pairs(self, pairs, pos=0):
        pairs = self.source_pairs(pairs)
        if not pairs or not self.win.confirm_replace(pairs):
            return
        if self.view == "playlist" and pairs == self.tracks.rows:
            self.win.play_i(pos)
        else:
            entry = {"ids": [uid for uid, _ in pairs], "items": [p for _, p in pairs]}
            self.lib.queue = PlaybackQueue.from_playlist(entry, pos)
            self.win._play_current()

    def enqueue(self, pairs, after=False, pos=None):
        self.win.queue.enqueue(self.source_pairs(pairs), self.win.has_session, after, pos)
        self.win._failed_indices.clear()
        self.save_changes()

    def favorite(self, paths, enabled):
        self.lib.collections = self.lib.collections.favorite(paths, enabled)
        self.save_changes()

    def toggle_history(self):
        self.lib.collections = replace(self.lib.collections, enabled=not self.lib.collections.enabled)
        self.win.reset_listen()
        self.save_changes()

    def choose_art(self, scope, keys):
        path, _ = QFileDialog.getOpenFileName(self, tr("Scegli copertina"), "", tr("Immagini (*.jpg *.jpeg *.png *.webp)"))
        if not path:
            return
        image = decode(path)
        buffer = QBuffer()
        buffer.open(QIODevice.OpenModeFlag.WriteOnly)
        if image is None or not image.save(buffer, "JPEG", 92):
            QMessageBox.warning(self, tr("Copertina"), tr("Immagine non valida o troppo grande."))
            return
        self.set_art(scope, keys, bytes(buffer.data()))

    def set_art(self, scope, keys, data):
        self.lib.collections = self.lib.collections.with_art(scope, keys, data)
        self.save_changes()
        if scope == "track" and self.win.covers.current in keys:
            self.win._cover_changed(self.win.covers.current)

    def clear_view(self):
        if QMessageBox.question(self, self.title.text(), tr("Rimuovere tutte le voci, anche quelle nascoste dal filtro?"),
                                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes:
            self._remove(all_rows=True)

    def _remove(self, *, all_rows=False):
        ids = {uid for uid, _ in (self.tracks.rows if all_rows else self.selected())}
        if not ids:
            return
        before = self.tracks.rows
        remaining = [row for row in before if row[0] not in ids]
        old = self.lib.collections
        queue = self.win.queue
        if self.view == "playlist":
            previous = (before, self.win.idx)
            self.lib.set_rows(self.lib.active, remaining)
        elif self.view == "queue":
            previous = (queue.items, queue.index, queue.state(), self.win.rep, self.lib.resume)
            self.edit_queue([x for x in queue.visible if x.id not in ids])
        elif self.view == "favorites":
            previous = old.favorites
            self.lib.collections = old.favorite(ids, False)
        else:
            previous = old.history
            self.lib.collections = old.remove_events(ids)
        self.undo = (self.destination(), remaining, previous, queue.current)
        self.save_changes()

    def undo_remove(self):
        if not self.undo:
            return
        dest, expected, old, current = self.undo
        if dest != self.destination() or expected != self.rows():
            return
        if self.view == "playlist":
            self.lib.set_rows(self.lib.active, old[0])
            self.lib.current["idx"] = old[1]
        elif self.view == "queue":
            if self.win.queue.current != current:
                return
            items, index, state, repeat, resume = old
            self.lib.queue = PlaybackQueue(items, index)
            self.lib.queue.restore_state(dict(state, priority=list(state["priority"])))
            if self.win.rep != repeat:
                self.win.toggle_rep()
            if not self.win.has_session:
                self.lib.resume = resume
        elif self.view == "favorites":
            self.lib.collections = replace(self.lib.collections, favorites=old)
        else:
            self.lib.collections = replace(self.lib.collections, history=old)
        self.undo = None
        self.save_changes()

    def edit_queue(self, rows):
        self.win.queue.edit(rows, self.win.has_session)
        self.win._failed_indices.clear()
        if self.win.queue.detached and self.win.rep:
            self.win.toggle_rep()

    def reorder(self, pairs, before):
        if self.proxy.extensions or self.search.text() or self.view not in ("queue", "playlist"):
            return
        rows = moved(self.tracks.rows, [uid for uid, _ in pairs], before)
        if rows == self.tracks.rows:
            return
        if self.view == "queue":
            items = {x.id: x for x in self.win.queue.visible}
            self.edit_queue([items[uid] for uid, _ in rows])
        else:
            self.lib.set_rows(self.lib.active, rows)
        self.save_changes()

    def nudge(self, direction):
        pairs = self.selected()
        if not pairs:
            return
        selected = {uid for uid, _ in pairs}
        indices = [i for i, row in enumerate(self.tracks.rows) if row[0] in selected]
        self.reorder(pairs, max(0, indices[0]-1) if direction < 0 else indices[-1]+2)

    def track_info(self, path):
        track = self.win.covers.get(path)
        fields = [track.title, track.artist, track.album] if track else []
        dialog = QMessageBox(self)
        dialog.setWindowTitle(tr("Informazioni sul brano"))
        dialog.setTextFormat(Qt.TextFormat.PlainText)
        dialog.setText("\n".join(filter(None, [*fields, path])))
        dialog.exec()

    def move_to(self, key, pairs):
        if self.view != "playlist" or key == self.lib.active or key not in self.lib.entries:
            return
        selected = {uid for uid, _ in pairs}
        rows = list(zip(self.lib.current["ids"], self.lib.current["items"]))
        paths = [path for uid, path in rows if uid in selected]
        if len(paths) != len(selected) or not paths:
            return
        # Both memberships are included in the same SQLite snapshot.
        self.lib.insert(key, paths)
        self.lib.set_rows(self.lib.active, [row for row in rows if row[0] not in selected])
        self.undo = None
        self.save_changes()

    def copy_to(self, dest, pairs, before=None):
        view, key = dest
        if view == "queue":
            self.enqueue(pairs, pos=before)
        elif view == "favorites":
            self.favorite([path for _, path in pairs], True)
        elif view == "playlist" and key in self.lib.entries:
            self.lib.insert(key, [path for _, path in pairs], before)
            self.save_changes()

    def accept_drag(self, event):
        mime = event.mimeData()
        if (event.possibleActions() & Qt.DropAction.CopyAction
                and (mime.hasUrls() or (self.drag and bytes(mime.data(MIME)) == self.drag[0]))):
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()
        else:
            event.ignore()

    def dragEnterEvent(self, event):
        self.accept_drag(event)

    def dropEvent(self, event):
        self.drop(event, self.destination())

    def eventFilter(self, target, event):
        kind = event.type()
        if target is self.list.viewport():
            if kind == QEvent.Type.Resize:
                self.empty.setGeometry(self.list.viewport().rect())
            return False
        if kind in (QEvent.Type.DragEnter, QEvent.Type.DragMove):
            self.accept_drag(event)
            return True
        if kind == QEvent.Type.Drop:
            if target == self.selector:
                menu = QMenu(self)
                for key, entry in self.lib.entries.items():
                    menu.addAction(entry["name"]).setData(key)
                action = menu.exec(self.selector.mapToGlobal(event.position().toPoint()))
                menu.deleteLater()
                if not action:
                    event.ignore()
                    return True
                dest = ("playlist", action.data())
            else:
                view = next(k for k, v in self.tabs.items() if v is target)
                dest = (view, self.lib.active if view == "playlist" else None)
            self.drop(event, dest)
            return True
        return False

    def drop(self, event, dest, before=None):
        self.accept_drag(event)
        if not event.isAccepted() or dest[0] == "history":
            event.ignore()
            return
        if event.mimeData().hasUrls():
            self.import_files([url.toLocalFile() for url in event.mimeData().urls() if url.isLocalFile()],
                              dest, before)
            return
        _, source, rows, pairs = self.drag
        if rows is not self.tracks.rows or self.destination() != source:
            event.ignore()
        elif dest == source:
            if self.proxy.extensions or self.search.text() or before is None or self.view not in ("playlist", "queue"):
                event.ignore()
            else:
                self.reorder(pairs, before)
        else:
            self.copy_to(dest, pairs, before)

    def import_files(self, paths, dest, before, *, audio_only=False):
        if self.scan:
            self.scan.set()
        self.scan = token = Event()
        self.update_count()
        extensions = self.extensions

        def run():
            files = []
            skipped = 0

            from media_kind import video_stream
            def visit(path):
                nonlocal skipped
                if (path.suffix.lower() in extensions and path.is_file()
                        and (not audio_only or video_stream(str(path)) is False)):
                    files.append(("", str(path)))
                else:
                    skipped += 1

            for name in paths:
                if token.is_set():
                    return
                path = Path(name)
                if path.is_dir():
                    for root, dirs, names in os.walk(path, followlinks=False):
                        if token.is_set():
                            return
                        dirs.sort(key=str.casefold)
                        for filename in sorted(names, key=str.casefold):
                            if token.is_set():
                                return
                            visit(Path(root) / filename)
                else:
                    visit(path)
            try:
                self.imported.emit(token, (dest, before), files, skipped)
            except RuntimeError:
                pass

        QThreadPool.globalInstance().start(run)

    def _finish_import(self, token, target, pairs, skipped):
        if token is not self.scan or self.win._closing:
            return
        self.scan = None
        if pairs:
            self.copy_to(target[0], pairs, target[1])
        self.update_count()
        if skipped:
            self.show_import_result(len(pairs), skipped)
