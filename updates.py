"""GitHub release discovery and signed per-user installations."""
import os
import sys
import hashlib
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from uuid import uuid4
from zipfile import ZipFile

from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtNetwork import QNetworkAccessManager, QNetworkRequest
from PyQt6.QtWidgets import QDialog, QLabel, QPushButton, QProgressBar, QTextBrowser, QMessageBox, QVBoxLayout

VERSION = "v0.2.0-beta-rc1"
REPO = "itsryu10/DrakoWave"
API = f"https://api.github.com/repos/{REPO}/releases?per_page=100"
ROOT = Path.home() / ".local/share/drakowave"
HERE = Path(__file__).resolve().parent
LIMIT = 16 * 1024 * 1024


def version(tag):
    match = re.fullmatch(r"v(\d+)\.(\d+)\.(\d+)(?:-beta(?:[.-]?(?:rc)?(\d+))?)?", tag)
    if not match:
        return ()
    a, b, c, revision = match.groups()
    return int(a), int(b), int(c), "-" not in tag, int(revision or 0)


def latest(releases, beta):
    eligible = [r for r in releases if not r["draft"] and version(r["tag_name"])
                and (beta or (not r["prerelease"] and "-" not in r["tag_name"]))]
    return max(eligible, key=lambda r: version(r["tag_name"]), default=None)


def authenticate(tag, manifest, signature, key):
    with TemporaryDirectory() as temp:
        message = Path(temp) / "manifest"
        sig = Path(temp) / "signature"
        message.write_bytes(manifest)
        sig.write_bytes(signature)
        result = subprocess.run(["/usr/bin/openssl", "pkeyutl", "-verify", "-rawin",
                                 "-pubin", "-inkey", str(key), "-in", str(message),
                                 "-sigfile", str(sig)], capture_output=True, timeout=5)
        if result.returncode:
            raise ValueError("Firma non valida")
    data = json.loads(manifest)
    if (data["tag"] != tag or version(tag) <= version(VERSION)
            or data["repo"] != REPO or not re.fullmatch("[0-9a-f]{64}", data["sha256"])):
        raise ValueError("Manifesto non valido")
    return data["sha256"]


def switch(root, target):
    link = root / (".link-" + uuid4().hex)
    link.symlink_to(target)
    link.replace(root / "current")


def activate(root, archive, digest, installed):
    current = root / "current"
    if not current.is_symlink() or current.resolve(strict=True) != installed:
        raise ValueError("Richiesta installazione utente gestita")
    if hashlib.sha256(archive).hexdigest() != digest:
        raise ValueError("Integrità non verificata")
    with TemporaryDirectory(dir=root) as temp:
        package = Path(temp) / "package.zip"
        package.write_bytes(archive)
        stage = Path(temp) / "app"
        stage.mkdir()
        with ZipFile(package) as bundle:
            if sum(i.file_size for i in bundle.infolist()) > LIMIT * 4:
                raise ValueError("Archivio troppo grande")
            for item in bundle.infolist():
                if not re.fullmatch(r"[a-z_]+\.py|icon\.png|LICENSE|THIRD_PARTY\.md|release\.pem", item.filename):
                    raise ValueError("File inatteso")
                with (stage / item.filename).open("xb") as out:
                    out.write(bundle.read(item))
        for filename in ("player.py", "updates.py", "release.pem", "icon.png", "LICENSE"):
            if not (stage / filename).is_file():
                raise ValueError("Pacchetto incompleto")
        if (stage / "release.pem").read_bytes() != (installed / "release.pem").read_bytes():
            raise ValueError("Chiave inattesa")
        for path in stage.glob("*.py"):
            compile(path.read_bytes(), str(path), "exec")
        destination = root / uuid4().hex
        stage.rename(destination)
        previous = root / (".previous-" + uuid4().hex)
        previous.symlink_to(installed)
        previous.replace(root / "previous")
        switch(root, destination)


class UpdateDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("Aggiornamenti DrakoWave")
        self.resize(460, 340)
        self.network = QNetworkAccessManager(self)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(f"Installata {VERSION}"))
        self.status = QLabel()
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        self.notes = QTextBrowser()
        self.progress = QProgressBar()
        self.install = QPushButton("Scarica e installa al prossimo avvio")
        self.install.hide()
        self.install.clicked.connect(self.download)
        for widget in (self.status, self.notes, self.progress, self.install):
            layout.addWidget(widget)
        self.busy = False

    def check(self, beta, silent=False):
        if not silent:
            self.show()
        if self.busy:
            return
        self.install.hide()
        self.notes.clear()
        self.status.setText("Controllo in corso…")
        self.fetch(API, lambda data: self.result(latest(json.loads(data), beta), silent))

    def fetch(self, url, callback, limit=LIMIT):
        self.busy = True
        self.progress.show()
        self.progress.setRange(0, 0)
        request = QNetworkRequest(QUrl(url))
        request.setTransferTimeout(15000)
        request.setRawHeader(b"User-Agent", b"DrakoWave")
        reply = self.network.get(request)

        def progress(done, total):
            if max(done, total) > limit:
                reply.abort()
            elif total > 0:
                self.progress.setRange(0, total)
                self.progress.setValue(done)

        def finish():
            self.busy = False
            self.progress.hide()
            reply.deleteLater()
            try:
                if reply.error().value or reply.bytesAvailable() > limit:
                    raise ValueError(reply.errorString())
                callback(bytes(reply.readAll()))
            except Exception as error:
                self.status.setText(f"Aggiornamento interrotto. {error}")

        reply.downloadProgress.connect(progress)
        reply.finished.connect(finish)

    def result(self, release, silent):
        self.install.hide()
        if not release:
            self.status.setText("Nessuna versione nel canale selezionato")
            return
        self.tag = release["tag_name"]
        self.notes.setPlainText(release["body"] or "")
        if version(self.tag) <= version(VERSION):
            self.status.setText(f"Ultima versione nel canale {self.tag}. Nessun aggiornamento.")
            return
        if silent:
            self.show()
        self.status.setText(f"Disponibile {self.tag}")
        if os.getenv("APPIMAGE") or getattr(sys, "frozen", False):
            asset = f"DrakoWave-{self.tag}-x86_64.AppImage"
            available = any(a.get("name") == asset for a in release.get("assets", []))
            message = asset if available else "AppImage non ancora disponibile"
            self.status.setText(f"{message}. Firma ufficiale non configurata. Aggiornamento automatico disabilitato. Conserva la versione precedente.")
            return
        if not (HERE / "release.pem").is_file() or (ROOT / "current").resolve() != HERE:
            self.status.setText(f"Disponibile {self.tag}. Installazione gestita o chiave ufficiale assente. Usa il metodo di installazione originale.")
            return
        self.base = f"https://github.com/{REPO}/releases/download/{self.tag}/"
        self.install.show()

    def download(self):
        if self.install.isHidden() or self.busy:
            return
        if QMessageBox.question(self, "Conferma", f"Installare {self.tag} al prossimo avvio?") != QMessageBox.StandardButton.Yes:
            return
        self.install.hide()
        self.status.setText("Verifica della firma…")
        self.fetch(self.base + "manifest.json", self.signature, 4096)

    def signature(self, manifest):
        def verified(sig):
            digest = authenticate(self.tag, manifest, sig, HERE / "release.pem")
            self.status.setText("Download…")
            self.fetch(self.base + "drakowave.zip", lambda data: self.apply(data, digest))
        self.fetch(self.base + "manifest.sig", verified, 1024)

    def apply(self, data, digest):
        activate(ROOT, data, digest, HERE)
        self.status.setText("Installazione completata. Riavvia DrakoWave.")


def rollback(root):
    previous = root / "previous"
    if not previous.is_symlink() or not (previous / "player.py").is_file():
        raise ValueError("Backup assente")
    switch(root, previous.resolve(strict=True))


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["--rollback"]:
        rollback(ROOT)
