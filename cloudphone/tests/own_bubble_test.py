"""A device's own bubble pictures (adb_device.OVERLAY_OWN, /ip/own on the cloud phone) take the place of the
checkout's, all three or none: the scripts take out of their screenshots what that phone's panel app draws,
and an update, which only writes the checkout, changes nothing of it. A picture that is not as agreed, or a
set that is not whole, means the bubble is hidden for every look, never a screenshot cleared of the wrong thing.

    myenv/bin/python cloudphone/tests/own_bubble_test.py
"""
import os, shutil, sys, tempfile

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
import adb_device

fails = []
def check(what, ok):
    print(("ok   " if ok else "FAIL ") + what, flush=True)
    if not ok:
        fails.append(what)

own = tempfile.mkdtemp(prefix="owntest.")
adb_device.OVERLAY_OWN = own
repo = adb_device._overlay_art()
check("with no picture of its own a device has the checkout's", repo is not None and len(repo["looks"]) == 3)
was = {l["name"]: l for l in repo["looks"]}
read = lambda name: np.array(Image.open(os.path.join(adb_device.OVERLAY_ART, f"overlay_{name}.png")).convert("RGBA"))
save = lambda name, img: Image.fromarray(img, "RGBA").save(os.path.join(own, f"overlay_{name}.png"))
mine = read("idle")
seen = (mine[..., 3] > 0) & (mine[..., 3] < 255)
mine[..., :3][seen] = (10, 200, 90)         # another look: the same shape and mark, other colours
save("idle", mine)
check("one picture of its own without the other two: the bubble is hidden for every look", adb_device._overlay_art() is None)
save("run", read("run"))
save("panel", read("panel"))
art = adb_device._overlay_art()
by = {l["name"]: l for l in art["looks"]} if art else {}
check("all three of its own take the checkout's place: another tag, the changed look's own colours",
      art is not None and art["tag"] != repo["tag"] and not np.array_equal(by["idle"]["pre"], was["idle"]["pre"]))
check("... its mark is where it was, and the two that are the checkout's copies read as those",
      by["idle"]["at"] == was["idle"]["at"] and np.array_equal(by["idle"]["mark"], was["idle"]["mark"])
      and all(np.array_equal(by[n]["pre"], was[n]["pre"]) for n in ("run", "panel")))
# (a later commit redraws a picture of the checkout: nothing of it reaches a device with its own three)
checkout = adb_device.OVERLAY_ART
other = tempfile.mkdtemp(prefix="owntest.repo.")
for name in adb_device.OVERLAY_LOOKS:
    img = read(name)
    img[..., :3][img[..., 3] == 255] = 255 - img[..., :3][img[..., 3] == 255]
    Image.fromarray(img, "RGBA").save(os.path.join(other, f"overlay_{name}.png"))
adb_device.OVERLAY_ART = other
later = adb_device._overlay_art()
check("pictures of the checkout that a later commit changed leave such a device's tag as it was",
      later is not None and later["tag"] == art["tag"])
adb_device.OVERLAY_ART = checkout
shutil.rmtree(other, ignore_errors=True)
bad = mine.copy()
bad[40:44, 10:14, 3] = 255                  # a second block of opaque pixels: not one square mark
save("idle", bad)
check("a picture of its own with a second opaque block: hidden for every look", adb_device._overlay_art() is None)
bad = mine.copy()
bad[..., 3][seen] = 250                     # nearly opaque outside the mark: what lies under it could not be computed back
save("idle", bad)
check("... more opaque than agreed outside its mark: hidden for every look", adb_device._overlay_art() is None)
big = np.zeros((96, 96, 4), np.uint8)
big[4:92, 4:92] = mine                      # another size than the other look's: the window is one size for both
save("idle", big)
check("... of another size than the other look: hidden for every look", adb_device._overlay_art() is None)
for name in adb_device.OVERLAY_LOOKS:
    os.remove(os.path.join(own, f"overlay_{name}.png"))
again = adb_device._overlay_art()
check("without them the checkout's are back", again is not None and again["tag"] == repo["tag"])
shutil.rmtree(own, ignore_errors=True)
print("FAILED: " + "; ".join(fails) if fails else "all passed", flush=True)
sys.exit(1 if fails else 0)
