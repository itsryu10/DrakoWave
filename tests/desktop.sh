#!/bin/bash
set -eu
export PYTHONPATH="$PWD/src"
sandbox=$(mktemp -d)
export HOME="$sandbox"
trap 'rm -rf -- "$sandbox"' EXIT
export XDG_CONFIG_HOME=$HOME/config XDG_DATA_HOME=$HOME/data XDG_CACHE_HOME=$HOME/cache XDG_STATE_HOME=$HOME/state
printf '1\n00:00:00,000 --> 00:00:08,000\nDracoWave\n' > "$HOME/sub.srt"
ffmpeg -v error -f lavfi -i testsrc2=size=320x240:rate=25 -f lavfi -i anullsrc -i "$HOME/sub.srt" -map 0:v -map 1:a -map 1:a -map 2:s -t 25 "$HOME/test.mkv"
ffmpeg -v error -f lavfi -i anullsrc -t 60 "$HOME/test.wav"
ffmpeg -v error -i "$HOME/test.wav" -i assets/icons/512.png -map 0:a -map 1:v -c:a aac -c:v png -disposition:v attached_pic "$HOME/art.mp4"
# Only the player and test client need this bus. Do not autostart KDE services.
cat > "$sandbox/bus.conf" <<'XML'
<busconfig>
  <type>session</type>
  <listen>unix:tmpdir=/tmp</listen>
  <auth>EXTERNAL</auth>
  <policy context="default">
    <allow own="*"/>
    <allow send_destination="*"/>
    <allow receive_sender="*"/>
  </policy>
</busconfig>
XML
for backend in wayland xcb; do
QT_QPA_PLATFORM=$backend timeout 45 dbus-run-session --config-file="$sandbox/bus.conf" -- python -u - <<'PY'
import player,os,subprocess
from pathlib import Path
from PyQt6.QtTest import QTest
qt=player.Qt
player.configure_graphics()
a=player.QApplication([])
from unittest.mock import patch
isolate = patch("phones.usb", return_value={})
isolate.start()
patch("phones.mounts", return_value={}).start()
patch("phones.Phones.desktop_roots", return_value=set()).start()
w=player.MediaPlayer()
w.navigation.catalogs["Dispositivi"].timer.stop()
w.show()
from preferences import Preferences,apply_engine
d=Preferences(w,player.SETTINGS_PATH)
d.show()
a.processEvents()
d.fade.setValue(30)
d.reset()
d.close()
for k,v in dict(bass=2,normalize=True,alang="ita,eng",slang="ita",video_aspect_override="16:9",replaygain="track").items(): apply_engine(w.p,{k:v},k)
if not w.expanded: w.toggle_playlist()
wait=QTest.qWait
print(a.platformName(),w._mpris_ok)
assert a.platformName()==os.environ['QT_QPA_PLATFORM']
if not w.playlist: w._append_tracks([str(Path.home()/name) for name in ('test.wav','test.mkv','art.mp4')])
w.play_i(0)
wait(1100)
assert w.playing and w.p.time_pos>0
for code in ("en","it"):
 before=w.p.time_pos
 d.set("language",code)
 wait(650)
 print("audio",code,before,w.p.time_pos,w.playing)
 assert w.playing and w.p.time_pos>before
for key in player.THEMES:
 w._on_theme_changed(key)
 d.change(key)
 d.edit("shell","#334455")
 d.edit("accent","#ffaa22")
 d.fade.setValue(60)
 wait(120)
 assert w.th[2]==(51,68,85,195) and w.th[5]=="#ffaa22"
 assert w.grab().toImage().pixelColor(8,50).alpha() in range(190,201)
 d.reset()
 assert w.th==player.THEMES[key]
 w.toggle_playlist()
 wait(120)
 print("compact",key,w.size())
 w.toggle_playlist()
 wait(130)
 image=w.grab().toImage()
 assert image.pixelColor(0,0).alpha()==0,key
 for frame in range(5):
  wait(35)
  snap=w.grab().toImage()
  assert all(snap.pixelColor(x,y).alpha()==0 for x in (0,snap.width()-1) for y in (0,snap.height()-1)),key
  assert snap.pixelColor(snap.width()//2,3)==image.pixelColor(image.width()//2,3),key
 assert not w.root_view.testAttribute(qt.WidgetAttribute.WA_NativeWindow)
 assert not w.centralWidget().windowHandle()
 assert w.windowHandle().format().alphaBufferSize() >= 8
 assert w.playing
 print(key,w.size(),round(w.p.time_pos,2))
w._on_theme_changed('vetro')
w.navigation.links['Video'][0].click()
wait(450)
assert w.navigation.catalogs["Video"].isVisible()
w.navigation.links["Musica"][0].click()
assert w.navigation.catalogs["Musica"].isVisible()
w.navigation.links['Playlist'][0].click()
w.toggle_shuf()
w.toggle_shuf()
w.toggle_rep()
w.toggle_rep()
w.play_i(1)
wait(2100)
print('video',w.p.current_vo,w.p.time_pos,w.p.width)
assert w.p.current_vo and w.p.time_pos>0 and w.video.isVisible()
before=w.p.time_pos
d.set("language","en")
wait(650)
assert w.video.isVisible() and w.p.time_pos>before
assert w.video.audio.count()==3 and w.video.subs.count()==2
w.video.audio.setCurrentIndex(2)
w.video.select(w.video.audio,"aid")
w.video.subs.setCurrentIndex(1)
w.video.select(w.video.subs,"sid")
wait(300)
print("tracks",w.p.aid,w.p.sid)
assert str(w.p.aid)=="2" and str(w.p.sid)=="1"
w.video.full()
wait(150)
assert w.video.isFullScreen()
w.video.full()
w.play_i(2)
wait(1400)

assert not w.video.isVisible() and w.playing
assert w._mpris_ok
query = subprocess.Popen(["gdbus", "call", "--session", "--dest", "org.mpris.MediaPlayer2.DrakoWave",
                          "--object-path", "/org/mpris/MediaPlayer2", "--method",
                          "org.freedesktop.DBus.Properties.Get", "org.mpris.MediaPlayer2.Player",
                          "Metadata"], stdout=subprocess.PIPE)
for _ in range(100):
 if query.poll() is not None: break
 wait(20)
metadata = query.communicate(timeout=1)[0]
assert b"mpris:artUrl" in metadata and w._art_url.encode() in metadata, metadata
print("MPRIS artwork OK")
w.play_i(0)
wait(1500)
assert w.p.time_pos>0 and not w.video.isVisible()
w.toggle()
wait(350)
assert w.p.pause
assert w.close()
PY
done
