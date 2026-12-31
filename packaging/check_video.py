"""Run with PYTHONPATH=. under a live Wayland or XWayland desktop."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest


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
        print(app.platformName(), w.p.current_vo, w.p.hwdec_current, w._mpris_ok, bool(w.tray))
        assert w.video.isVisible() and w.p.current_vo == "libmpv"
        assert w.video.audio.count() == 3 and w.video.subs.count() == 2
        assert w.video.chapters.count() == 2
        for box, index in [(w.video.audio, 2), (w.video.subs, 1)]:
            box.setCurrentIndex(index)
            box.activated.emit(index)
        w.vs.setValue(37)
        for step in range(3):
            QTest.qWait(750)
            image = w.vw.grabFramebuffer()
            color = image.pixelColor(image.rect().center())
            print(step, image.size(), color.name(), w.p.time_pos, w.p.avsync)
            assert (color.blue() if step else color.red()) > 210
            assert w.video.isFullScreen() == (step == 1)
            assert w.p.volume == 37 and w.p.aid == 2 and w.p.sid == 1
            if step == 0:
                w._seek_to_val(650)
            else:
                assert w.p.chapter == 1
            if step < 2:
                QTest.mouseDClick(w.vw, Qt.MouseButton.LeftButton)
        if len(sys.argv) > 1:
            w.grab().save(sys.argv[1])
            w.video.reveal()
            QTest.qWait(120)
            w.video.grab().save(str(Path(sys.argv[1]).with_name("video.png")))
    finally:
        w.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        check(Path(directory))
