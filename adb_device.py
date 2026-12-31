"""Play on an Android device over adb instead of the emulator window on the Mac: from the Mac
(MuMu's adb port, a cloud phone through Tailscale) or from the Linux inside the cloud phone,
which reaches its own adbd at 127.0.0.1:5555 (cloudphone/). Templates come from pics/mac.

Every template and layout was captured on the Mac emulator window (physical px, REF_SFT physical
px per logical px). A device screenshot is scaled down to that reference size before anyone looks
at it, and taps are scaled back up, so the rest of the code does not see the difference. The
window-scale calibration (zone_explore.calibrate_scale) corrects what REF_WIDTH leaves over.

    device = AdbDevice("127.0.0.1:16384")    # MuMu's adb port; a cloud phone: "100.x.y.z:5555"
    click.use_device(device)                 # before ZoneExplore is created
"""
import atexit
import hashlib
import io
import os
import re
import struct
import subprocess
import time

import cv2
import numpy as np
from PIL import Image

from log_helper import log

# Game width in physical px on the Mac window the templates come from: the ZBase->ZTeam distance
# on a 1440 px wide device is 1.449 x REFERENCE_ANCHOR_DIST, 1440 / 1.449 = 993.8.
REF_WIDTH = 993.8
REF_SFT = 2                 # physical px per logical px on that Mac; layouts are in logical px
ADB_TIMEOUT = 20            # seconds for one adb call ...
SHOT_TIMEOUT = 90           # ... and for one screenshot (a whole PNG over a slow link)
RETRY_WAITS = (2, 5, 10, 30, 60)    # seconds between attempts while the device is unreachable; the
                                    # last one repeats: a cloud phone that drops out is waited for
SLOW_SWIPE_SPEED = 300      # device px/s of a drag without motionevent: `input swipe` lets go at
                            # full speed, slowly enough that the page should not fling on
PNG_MAGIC = b"\x89PNG"
# (folder on the device, the same folder here): when this runs on the phone itself (in the cloud
# phone's Linux) a screenshot is written there raw and read as a file, 0.23 s where the PNG
# through adb takes 0.4-0.6 s (the device spends most of that on packing the PNG)
SHARED_DIRS = (("/data/local/tmp/ip/tmp", "/ip/tmp"),)
RAW_SHOT = f"shot.{os.getpid()}.raw"       # (this process's own: two scripts do not share one)
# The floating panel app (cloudphone/app) draws a bubble (and at times a panel) over the game. A tap
# on it would land on it, and it is in every screenshot. The bubble stays on screen while a script
# works: it is drawn from pictures this side has too (OVERLAY_ART), see-through but for a small
# opaque mark, and each screenshot is cleared of it (clear_shot): the mark tells where the bubble
# is, and what lies under it is computed back. A panel the user has open (its own mark) is waited
# for, then closed. A touch on the bubble is sent in the same shell right after a HIDE broadcast
# (the app steps aside and lets touches through); a burst of taps keeps it aside for its length.
# An app that does not say in its windows' titles that it draws these very pictures (an older
# one: no ":see"; one built from other pictures: another tag) cannot be taken out of a
# screenshot: its windows are aside from a look at the screen on (hide_for_look), for as long as
# the script works, and a touch while they are not known to be aside reads them afresh.
OVERLAY_PKG = "com.ip.panel"
SEE_TITLE = OVERLAY_PKG + ":see:"   # + the pictures' tag: the title of the windows of an app that draws them
OVERLAY_ART = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pics", "mac", "zone")
# a device's own pictures: a folder beside the checkout (/ip/own on the cloud phone), where no update writes.
# A phone whose panel app is built from other pictures than the repo's keeps them there (the app itself as
# own/panel.apk, see the supervisor), so that an update, which puts the checkout's files back, leaves the
# scripts with the pictures the phone's app draws. All three or none: the app packed all three as they were
# when it was built, and a tag made of two of its pictures and one of a later checkout's would be no app's
OVERLAY_OWN = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "own")
OVERLAY_MAX_ALPHA = 204     # a picture's pixels outside its mark are at most this opaque (0.8, overlay_art.MAX_ALPHA):
                            # what lies under them is computed back by a division by 1 - alpha
OVERLAY_LOOKS = ("idle", "run", "panel")    # overlay_NAME.png: the bubble's two looks, the panel's mark
MARK_TOL = 3                # a mark's pixels are opaque, so they come out as drawn: within this
MARK_CANDIDATES = 400       # pixels in a mark's colours looked at in one screenshot (the game has few)
LOOK_FRESH = 1.0            # seconds a screenshot's word on the app's windows holds for a touch. Less than
                            # the time the app's panel takes no touch after it opens (PANEL_GRACE_MS, 1.5 s),
                            # with the touch's own way to the phone: a tap sent on the word of a screenshot
                            # from before the panel opened is swallowed by it, not taken for a button's
UNSEEN_CHECK = 5.0          # seconds between two reads of the app's windows for a bubble no screenshot shows
HIDE_TAIL = 1.0             # seconds past the end of a hide of ours in which the bubble may still be away
                            # (the app counts the hide from when it hears of it)
SEE_MARGIN = 6              # device px around the see-through bubble that count as on it
# the app's whole window blocks only (a block runs to the next "Window #"; ~27 lines on Android 13)
OVERLAY_WINDOWS = "dumpsys window windows | awk '/^ *Window #/ {p = /com[.]ip[.]panel/} p'; true"
BROADCAST = f"am broadcast --receiver-foreground -p {OVERLAY_PKG} -a"
HIDE_MS = 3000
LOOK_HIDE_MS = 10000        # the panel app's windows stay aside this long from a look at the screen on
                            # (the app's own limit; renewed while the script works, ended by
                            # show_overlay() when it goes idle): under the bubble, wherever the user
                            # left it, a button is not seen
LOOK_HIDE_RENEW = 3.0       # seconds of that left when it is sent again
BURST_PIECE = 6.0           # seconds of taps sent as one shell command: within one HIDE and far from
                            # ADB_TIMEOUT also where an `input` takes half a second to start
HELLO_EVERY = 60            # seconds between HELLOs: "this script steps around the bubble" (the app
                            # keeps it 3 min; a restarted app hears it within a minute)
HELLO_LEASE = 170           # seconds after which the app may have dropped our last HELLO
OVERLAY_MARGIN = 130        # device px around an overlay window that count as at it: what a tap opens
                            # shows around the tap (a guard's 袭击 button 55 px below its cell), and
                            # under the bubble the script would not see it
PANEL_MIN_W = 200           # device px: a window this wide is the panel (the bubble is ~100)
PANEL_WAIT = 12             # seconds a touch under an open panel waits for the user to close it
TAP_HOLD_MS = 80            # a tap is held this long: the game misses some `input tap`s, whose down
                            # and up come at the same instant


def _overlay_art():
    """The pictures the panel app draws (overlay_art.py made them, the app packs the same files;
    a device with pictures of its own in OVERLAY_OWN has those, all three):
    {"tag": the first 8 hex digits of the three files' SHA-1, in OVERLAY_LOOKS' order (an app
    that draws other pictures has another one in its windows' titles),
    "side": a mark's side, "colours": the marks' colours, "looks": [{"name", "mark": its pattern
    (side, side, 3), "at": where it is in the picture (x, y), "pre": the picture's colours times
    its alpha (what the app adds to a pixel), "keep": 1 - alpha (what it leaves of the game's;
    1 on the mark, which is filled in otherwise)}]}; None when a file is missing or not as
    agreed (one square mark of opaque pixels, nothing else more opaque than OVERLAY_MAX_ALPHA, the
    bubble's two looks of one size: its window never changes): the app is hidden for every look
    then."""
    looks, tag = [], hashlib.sha1()
    try:
        own = [os.path.isfile(os.path.join(OVERLAY_OWN, f"overlay_{name}.png")) for name in OVERLAY_LOOKS]
        if any(own) and not all(own):
            missing = ", ".join(f"overlay_{name}.png" for name, there in zip(OVERLAY_LOOKS, own) if not there)
            raise ValueError(f"{OVERLAY_OWN} holds pictures of this device's own, but not {missing}")
        folder = OVERLAY_OWN if all(own) else OVERLAY_ART
        sizes = []
        for name in OVERLAY_LOOKS:
            with open(os.path.join(folder, f"overlay_{name}.png"), "rb") as f:
                data = f.read()
            tag.update(data)
            img = np.array(Image.open(io.BytesIO(data)).convert("RGBA"))
            ys, xs = np.nonzero(img[..., 3] == 255)
            if not len(ys):
                raise ValueError(f"overlay_{name}.png: no mark of opaque pixels")
            side = int(ys.max() - ys.min() + 1)
            y, x = int(ys.min()), int(xs.min())
            if len(ys) != side * side or xs.max() - x + 1 != side or (looks and side != looks[0]["mark"].shape[0]):
                raise ValueError(f"overlay_{name}.png: the opaque pixels are not one square mark")
            rest = img[..., 3][img[..., 3] < 255]
            if rest.size and int(rest.max()) > OVERLAY_MAX_ALPHA:
                raise ValueError(f"overlay_{name}.png: pixels outside its mark are more opaque than {OVERLAY_MAX_ALPHA} of 255")
            sizes.append(img.shape[:2])
            alpha = img[..., 3].astype(np.float32) / 255.0
            # (premultiplied the way Android's decoder does it: rounded to the nearest)
            pre = ((img[..., :3].astype(np.uint32) * img[..., 3:4] + 127) // 255).astype(np.float32)
            keep = 1.0 - alpha
            pre[keep == 0] = 0
            keep[keep == 0] = 1.0
            looks.append({"name": name, "mark": img[y:y + side, x:x + side, :3].astype(np.int16), "at": (x, y),
                          "pre": pre, "keep": keep})
        if sizes[0] != sizes[1]:            # (idle and run, OVERLAY_LOOKS' first two)
            raise ValueError(f"overlay_idle.png and overlay_run.png are not of one size ({sizes[0]}, {sizes[1]})")
    except (OSError, ValueError) as e:
        log(f"The panel app's pictures cannot be used ({e}): its bubble is hidden for every look")
        return None
    colours = np.unique(np.concatenate([l["mark"].reshape(-1, 3) for l in looks]), axis=0)
    # (the tag: the app makes the same of its own copies, OverlayService.artTag)
    return {"side": looks[0]["mark"].shape[0], "colours": colours, "looks": looks, "tag": tag.hexdigest()[:8]}


class AdbLost(RuntimeError):
    """A tap or drag may not have reached the device; it answers again now, so the pass starts
    again from a fresh look at the screen (FortressFight.run does not count it as an error)."""


class AdbDevice:
    def __init__(self, serial):
        self.serial = serial
        self.ref_sft = REF_SFT
        self._connect(must=True)
        self.shared = self._shared_dir()    # (on the device, here), or None: screenshots as PNG by adb
        self.raw_failures = 0
        shot = self._capture()
        self.size = (shot.shape[1], shot.shape[0])
        self.k = min(self.size) / REF_WIDTH      # device px per reference physical px
        t = time.time()
        self._call(["shell", "true"])
        t_shell = time.time() - t
        t = time.time()
        usage = subprocess.run(["adb", "-s", serial, "shell", "input"], capture_output=True,
                               timeout=ADB_TIMEOUT)
        # the start-up time of one `input` process; it paces the moves of a drag
        self.input_start = max(0.0, time.time() - t - t_shell)
        usage = usage.stdout + usage.stderr
        sdk = self._call(["shell", "getprop", "ro.build.version.sdk"]).strip()
        # `input motionevent` exists from Android 10 (whose usage text names it "event"); CANCEL
        # only from about 12, so a finger is lifted with UP before
        self.motion = sdk.isdigit() and int(sdk) >= 29
        self.lift = "CANCEL" if b"CANCEL" in usage else "UP"
        self.hello_at = None            # monotonic time of the last HELLO to the panel app
        self.hello_before = None        # ... and of the one before it (hello_lost)
        self.hidden_until = 0.0         # monotonic: our last HIDE keeps the app's windows aside until then
        self.windows_read_at = 0.0      # monotonic: the last look at the app's windows before a touch
        listed = self._call(["shell", "pm", "list", "packages", OVERLAY_PKG]) or b""   # (retried)
        self.panel_app = f"package:{OVERLAY_PKG}".encode() in listed   # no app: no window checks
        self.art = _overlay_art() if self.panel_app else None      # None: the app is hidden for looks
        self.see_through = False        # the app draws the bubble a screenshot is cleared of (see
                                        # overlay_windows, clear_shot); until that is known: hidden
        self.looked_at = 0.0            # monotonic: the last screenshot that was cleared
        self.bubble_at = None           # the bubble's window in it (left, top, right, bottom), or None
        self.bubble_last = None         # ... and in the last screenshot that showed it
        self.no_windows_at = None       # monotonic: the last read that found no window of the app at all
        self.unseen_at = 0.0            # monotonic: the last read for a bubble that a screenshot did not show
        self.other_art = None           # the tag of an app that draws other pictures (said once)
        if self.panel_app:
            self.overlay_windows()      # (the titles tell which app it is)
        log(f"adb device {serial}: screen {self.size[0]}x{self.size[1]}, scale {self.k:.3f}, "
            f"round trip {t_shell:.2f} s, input start {self.input_start:.2f} s, "
            f"screenshots {'raw by a shared folder' if self.shared else 'as PNG by adb'}, "
            f"drag by {'motionevent' if self.motion else 'slow swipe (may overshoot: check the scrolls)'}"
            + (", the panel's bubble is taken out of the screenshots" if self.see_through else ""))

    # ------------------------------------------------------------------ adb calls
    def _connect(self, must=False):
        """`adb connect` for a network serial (host:port); a USB serial needs none. A transport
        that went offline is dropped first: `adb connect` alone answers "already connected"."""
        if ":" not in self.serial:
            return
        if not must:
            subprocess.run(["adb", "disconnect", self.serial], capture_output=True, timeout=ADB_TIMEOUT)
        out = subprocess.run(["adb", "connect", self.serial], capture_output=True,
                             timeout=ADB_TIMEOUT).stdout.decode("utf-8", "replace").strip()
        if "connected" not in out:      # "connected to" / "already connected to"
            if must:
                raise RuntimeError(f"adb connect {self.serial}: {out}")
            log(f"adb reconnect: {out}")

    def _reconnect(self, attempt, what):
        wait = RETRY_WAITS[min(attempt - 1, len(RETRY_WAITS) - 1)]
        log(f"{what}; trying again in {wait} s")
        time.sleep(wait)
        try:
            self._connect()
        except Exception as e:          # (adb itself hung)
            log(f"adb reconnect failed: {e}")

    def _call(self, args, tries=None, timeout=ADB_TIMEOUT):
        """stdout of `adb -s serial <args>`; on a failure it reconnects and tries again, `tries`
        times in all (None: until the device answers). None when every try failed."""
        attempt = 0
        while True:
            try:
                r = subprocess.run(["adb", "-s", self.serial] + args, capture_output=True, timeout=timeout)
                if r.returncode == 0:
                    return r.stdout
                err = (r.stderr or r.stdout).decode("utf-8", "replace").strip()
            except subprocess.TimeoutExpired:
                err = f"no answer in {timeout} s"
            attempt += 1
            if tries is not None and attempt >= tries:
                log(f"adb {' '.join(args[:3])} failed ({err})")
                return None
            self._reconnect(attempt, f"adb {' '.join(args[:3])} failed ({err})")

    def _wait_online(self):
        """Return once the device state is "device" again (not offline / unauthorized)."""
        attempt = 0
        while True:
            try:
                r = subprocess.run(["adb", "-s", self.serial, "get-state"], capture_output=True,
                                   timeout=ADB_TIMEOUT)
                state = (r.stdout.strip() or r.stderr.strip()).decode("utf-8", "replace")
            except subprocess.TimeoutExpired:
                state = f"no answer in {ADB_TIMEOUT} s"
            if state == "device":
                return
            attempt += 1
            self._reconnect(attempt, f"adb device state: {state}")

    def _input(self, cmd, cancel=None):
        """Run an input command once. It is never sent again: a call that timed out may have
        run on the device all the same, and after an outage the screen may be another one.
        On a failure wait for the device, lift a finger the gesture may have left down
        (`cancel`), and raise AdbLost."""
        if self._call(["shell", cmd], tries=1) is not None:
            return
        if "com.ip.panel.HELLO" in cmd:
            self.hello_lost()
        self._wait_online()
        if cancel:
            self._call(["shell", cancel], tries=1)
        raise AdbLost(f"may not have been delivered: {cmd.split(';')[-1].strip()[:60]}")

    def _shared_dir(self):
        """The SHARED_DIRS pair that really is one folder: a file the device writes shows here."""
        token = f"{os.getpid()}.{time.time():.3f}"
        for dev, here in SHARED_DIRS:
            if not os.path.isdir(here):
                continue
            probe = f".probe.{os.getpid()}"
            if self._call(["shell", f"echo {token} > {dev}/{probe}"], tries=1) is None:
                continue
            try:
                with open(f"{here}/{probe}") as f:
                    same = f.read().strip() == token
                os.remove(f"{here}/{probe}")
            except OSError:
                same = False
            if same:
                self._drop_old_shots(here)
                atexit.register(lambda path=f"{here}/{RAW_SHOT}": os.path.exists(path) and os.remove(path))
                return dev, here
            self._call(["shell", f"rm -f {dev}/{probe}"], tries=1)      # (not our folder: nothing is left there)
        return None

    @staticmethod
    def _drop_old_shots(here):
        """Raw screenshots (3.7 MB each) of scripts that were killed: their process is gone."""
        for name in os.listdir(here):
            m = re.fullmatch(r"shot\.(\d+)\.raw", name)
            if m and int(m.group(1)) != os.getpid():
                try:
                    os.kill(int(m.group(1)), 0)
                except ProcessLookupError:
                    try:
                        os.remove(f"{here}/{name}")
                    except OSError:
                        pass
                except OSError:
                    pass                    # (alive, another user's)

    def _capture_raw(self):
        """The screen as screencap writes it raw into the shared folder (a header of 3 or 4
        32-bit numbers, then RGBA), or None when that did not give a picture taken now."""
        dev, here = self.shared
        path = f"{here}/{RAW_SHOT}"
        try:
            if os.path.exists(path):        # (so that what is read below was written by this call)
                os.remove(path)
            if self._call(["shell", f"screencap {dev}/{RAW_SHOT}"], tries=1, timeout=SHOT_TIMEOUT) is None:
                raise ValueError("screencap failed")
            with open(path, "rb") as f:
                data = f.read()
            w, h, fmt = struct.unpack_from("<III", data)
            head = len(data) - w * h * 4
            if fmt != 1 or head not in (12, 16) or not w or not h:      # (1: RGBA_8888)
                raise ValueError(f"{len(data)} bytes for {w}x{h}, format {fmt}")
            self.raw_failures = 0
            return np.frombuffer(data, np.uint8, offset=head).reshape(h, w, 4)[:, :, :3].copy()
        except (OSError, ValueError, struct.error) as e:
            self.raw_failures += 1
            if self.raw_failures >= 3:
                log(f"adb: raw screenshots do not work ({e}): as PNG from here on")
                self.shared = None
            return None

    def _capture(self):
        """Full-resolution RGB array of the device screen."""
        if self.shared:
            shot = self._capture_raw()
            if shot is not None:
                return shot
        attempt = 0
        while True:
            out = self._call(["exec-out", "screencap", "-p"], timeout=SHOT_TIMEOUT)
            # exec-out mixes screencap's stderr into the stream: with several displays a
            # warning comes ahead of the image
            start = out.find(PNG_MAGIC)
            try:
                if start < 0:
                    raise ValueError(out[:80])
                return np.array(Image.open(io.BytesIO(out[start:])).convert("RGB"))
            except Exception as e:
                # a broken PNG (the connection dropped mid-transfer): take it again
                attempt += 1
                self._reconnect(attempt, f"adb screenshot unreadable ({e})")

    # ------------------------------------------------------------------ screen
    def hide_for_look(self):
        """Before a look at the screen, with a panel app that cannot be taken out of a screenshot
        (an older one): its windows out of the picture, for LOOK_HIDE_MS (sent again when
        LOOK_HIDE_RENEW s of that are left: every 7 s while the script works, 0.2 s each). A
        panel the user has open gets PANEL_WAIT s first, as before a touch."""
        if not self.panel_app or self.see_through or time.monotonic() < self.hidden_until - LOOK_HIDE_RENEW:
            return
        windows = self.overlay_windows()
        if self.see_through:                # (the app was replaced by one that needs no hiding)
            return
        panel = lambda ws: ws is not None and any(r[2] - r[0] >= PANEL_MIN_W for r, _ in ws)
        if panel(windows):
            log("The panel is open and the script goes on: waiting for it to be closed")
            end = time.monotonic() + PANEL_WAIT
            while time.monotonic() < end and panel(windows):
                time.sleep(1)
                new = self.overlay_windows()
                if new is not None:
                    windows = new
        drawn = time.monotonic() >= self.hidden_until and (windows is None or bool(windows))
        sent = self._call(["shell", f"{BROADCAST} com.ip.panel.HIDE --ei ms {LOOK_HIDE_MS} >/dev/null 2>&1"],
                          tries=1)
        if sent is None:
            return                          # (not hidden as far as is known: asked again at the next look)
        if drawn:                           # (touchable or not, it was in the picture: gone from the
            time.sleep(0.25)                # next frame on)
        self.hidden_until = time.monotonic() + LOOK_HIDE_MS / 1000.0

    def show_overlay(self):
        """The script goes idle (it waits, it ends): the panel app's bubble shows again."""
        if self.panel_app and time.monotonic() < self.hidden_until:
            self._call(["shell", f"{BROADCAST} com.ip.panel.HIDE --ei ms 1 >/dev/null 2>&1"], tries=1)
            self.hidden_until = 0.0

    def screenshot(self, *args, region=None, **kwargs):
        """Stand-in for pyautogui.screenshot: the device screen at the reference size.
        `region` (left, top, width, height) crops it, in reference physical px."""
        self.hide_for_look()
        self.say_hello()                    # (before the picture: the bubble as the app draws it for us)
        shot = self._capture()
        if self.see_through:
            shot = self.clear_shot(shot)
        h, w = shot.shape[:2]
        img = cv2.resize(shot, (round(w / self.k), round(h / self.k)), interpolation=cv2.INTER_AREA)
        if region is not None:
            left, top, width, height = (int(round(v)) for v in region)
            img = img[top:top + height, left:left + width]
        return Image.fromarray(img)

    def find_marks(self, shot):
        """The panel app's windows in the frame `shot` (device px), by their marks: [(look, left,
        top)], `look` an entry of self.art, (left, top) where its picture's corner is. A mark is
        a small square of opaque pixels in two colours, `side` px wide: of every `side` rows and
        columns one pixel is looked at (one of them is in the mark, wherever it is), and around
        each one in a mark's colour the pattern is compared."""
        side, colours = self.art["side"], self.art["colours"]
        grid = shot[::side, ::side].astype(np.int16)
        near = np.zeros(grid.shape[:2], bool)
        for colour in colours:
            near |= (np.abs(grid - colour) <= MARK_TOL).all(axis=2)
        found = []
        for gy, gx in list(zip(*np.nonzero(near)))[:MARK_CANDIDATES]:
            y, x = int(gy) * side, int(gx) * side
            # the pixel may be any of the mark's: every place the mark's corner may have
            y0, x0 = max(0, y - side + 1), max(0, x - side + 1)
            patch = shot[y0:y + side, x0:x + side].astype(np.int16)
            if patch.shape[0] < side or patch.shape[1] < side:
                continue
            views = np.lib.stride_tricks.sliding_window_view(patch, (side, side), axis=(0, 1))
            for look in self.art["looks"]:
                # views: (rows, cols, 3, side, side); the mark: (side, side, 3)
                ok = (np.abs(views - look["mark"].transpose(2, 0, 1)) <= MARK_TOL).all(axis=(2, 3, 4))
                hit = np.argwhere(ok)
                if len(hit):
                    mx, my = look["at"]
                    found.append((look, x0 + int(hit[0][1]) - mx, y0 + int(hit[0][0]) - my))
                    break
        return found

    def clear_shot(self, shot):
        """The frame `shot` (device px) as the game drew it: without the panel app's bubble.
        The bubble's picture is known (self.art), so what lies under a pixel of it is
        (pixel - picture) / (1 - alpha); on the phone that comes out within 2 grey levels. The
        few pixels of the opaque mark are filled in from their sides. A panel that is open
        cannot be taken out: the user is at it, so they get PANEL_WAIT s, then it is closed by a
        HIDE. Where the bubble is goes to bubble_at, for the touches that follow. A picture
        without a bubble, with no hide of ours on: every UNSEEN_CHECK s the app's windows are
        read, and a bubble that is there but not drawn as its picture is put right (a HELLO)
        or moved aside (a HIDE) for another picture."""
        found = self.find_marks(shot)
        is_panel = lambda f: f[0]["name"] == "panel"
        hide = lambda: self._call(["shell", f"{BROADCAST} com.ip.panel.HIDE --ei ms {HIDE_MS} >/dev/null 2>&1"],
                                  tries=1) is not None
        if any(is_panel(f) for f in found):
            log("The panel is open and the script goes on: waiting for it to be closed")
            end = time.monotonic() + PANEL_WAIT
            while any(is_panel(f) for f in found):
                if time.monotonic() >= end:
                    for _ in range(2):      # (closed by a HIDE; one that did not go out: once more)
                        if hide():
                            self.hidden_until = time.monotonic() + HIDE_MS / 1000.0
                            time.sleep(0.3)
                        shot = self._capture()
                        found = self.find_marks(shot)
                        if not any(is_panel(f) for f in found):
                            break
                    break
                time.sleep(1)
                shot = self._capture()
                found = self.find_marks(shot)
        elif (not found and time.monotonic() >= self.hidden_until + HIDE_TAIL
              and time.monotonic() - self.unseen_at >= UNSEEN_CHECK):
            # no bubble in the picture and no hide of ours: there may be none (the app stopped),
            # or one that is not drawn as its picture. The windows tell, now and then
            self.unseen_at = time.monotonic()
            windows = self.overlay_windows()
            self.no_windows_at = time.monotonic() if windows == [] else None
            if windows and self.see_through:
                if not all(touchable for _, touchable in windows):
                    # half as strong and touch-through: the app does not know of us (it was
                    # started again: an update, a crash), so it is told now
                    self.say_hello(now=True)
                elif hide():                # (its mark is covered: aside for this look, as an older app is)
                    self.hidden_until = time.monotonic() + HIDE_MS / 1000.0
                    time.sleep(0.3)
                shot = self._capture()
                found = self.find_marks(shot)
        still_open = any(is_panel(f) for f in found)
        if still_open:
            log("The panel is still open (it did not close by a HIDE): it is in this look's picture")
        self.bubble_at = None
        for look, left, top in found:
            if is_panel((look,)):
                continue
            h, w = look["keep"].shape
            # (the part of the picture that is on the screen: the window is kept inside it)
            x1, y1, x2, y2 = max(0, left), max(0, top), min(shot.shape[1], left + w), min(shot.shape[0], top + h)
            part = np.s_[y1 - top:y2 - top, x1 - left:x2 - left]
            under = (shot[y1:y2, x1:x2].astype(np.float32) - look["pre"][part]) / look["keep"][part][..., None]
            shot[y1:y2, x1:x2] = np.clip(np.rint(under), 0, 255).astype(np.uint8)
            # the mark: each of its rows from the pixels left and right of it
            mx, my = left + look["at"][0], top + look["at"][1]
            side = self.art["side"]
            if 0 < mx and mx + side < shot.shape[1] and 0 <= my and my + side <= shot.shape[0]:
                a = shot[my:my + side, mx - 1].astype(np.float32)[:, None]
                b = shot[my:my + side, mx + side].astype(np.float32)[:, None]
                t = (np.arange(1, side + 1, dtype=np.float32) / (side + 1))[None, :, None]
                shot[my:my + side, mx:mx + side] = np.rint(a + (b - a) * t).astype(np.uint8)
            self.bubble_at = self.bubble_last = (left, top, left + w, top + h)
        # (with the panel in it the picture says nothing a touch may go by: the windows are read)
        self.looked_at = 0.0 if still_open else time.monotonic()
        return shot

    # ------------------------------------------------------------------ input
    def to_device(self, x, y):
        """Reference logical px -> device px."""
        f = REF_SFT * self.k
        return int(round(x * f)), int(round(y * f))

    def overlay_windows(self):
        """The panel app's visible windows: [((left, top, right, bottom), touchable)] in device
        px, read now; None when the read failed. Android 12+ prints `frame=[..][..]`, older ones
        `mFrame=[..][..]`. About 0.1 s on the phone with the adb round trip, before every touch:
        not cached, as a read from a moment ago would let taps land on a panel the user has just
        opened (to press 停止, say). The windows' titles (shown or not) tell whether the app
        draws the bubble a screenshot is cleared of (know_app)."""
        out = self._call(["shell", OVERLAY_WINDOWS], tries=1)
        if out is None:
            return None
        out = out.decode("utf-8", "replace")
        wins = []
        for block in out.split("Window #")[1:]:
            if OVERLAY_PKG not in block.split("\n", 1)[0]:
                continue
            self.know_app(block.split("\n", 1)[0])
            if "isVisible=true" not in block:
                continue
            m = re.search(r"\b(?:mFrame|frame)=\[(-?\d+),(-?\d+)\]\[(-?\d+),(-?\d+)\]", block)
            if m:
                wins.append((tuple(int(v) for v in m.groups()), "NOT_TOUCHABLE" not in block))
        return wins

    def know_app(self, title):
        """`title`: the line of one of the app's windows. An app whose title carries the tag of
        the pictures this side has draws them: its bubble is taken out of the screenshots
        (see_through). Any other app (an older one; one built from other pictures, or this
        side's are not the commit's: a screenshot would be "cleared" of the wrong picture) is
        hidden for looks."""
        if self.art is None:
            return
        same = SEE_TITLE + self.art["tag"] in title
        if not same and SEE_TITLE in title and self.other_art != title:
            self.other_art = title
            log(f"The panel app draws other pictures than this code has ({title.strip()[-40:]}, here "
                f"{self.art['tag']}): its bubble is hidden for every look")
        if same and not self.see_through:
            self.see_through = True
            self.show_overlay()             # (a hide for looks that is still on: not needed any more)
        elif not same:
            self.see_through = False

    def hello_due(self):
        """The HELLO broadcast when one is due (every HELLO_EVERY s, also from screenshots: a
        script waiting long between taps keeps the bubble usable), else ''."""
        if self.hello_at is not None and time.monotonic() - self.hello_at < HELLO_EVERY:
            return ""
        self.hello_before, self.hello_at = self.hello_at, time.monotonic()
        return f"{BROADCAST} com.ip.panel.HELLO >/dev/null 2>&1; "

    def hello_lost(self):
        """The command that carried the last hello_due() did not get to the phone: due again."""
        self.hello_at = self.hello_before

    def say_hello(self, now=False):
        """Send the HELLO that is due, if one is: from a screenshot, and from a script's wait
        (ZoneExplore.nap), so that the bubble stays the user's to tap however long that is; `now`:
        whether one is due or not (the app was started again and knows nothing of us). The first
        one, one after the app's lease (HELLO_LEASE s) ran out and one sent `now` are given a
        moment: until it is heard the bubble is drawn half as strong, and a screenshot is not
        cleared of that."""
        if not self.panel_app:
            return
        late = now or self.hello_at is None or time.monotonic() - self.hello_at > HELLO_LEASE
        if now:
            self.hello_at = None
        hello = self.hello_due()
        if not hello:
            return
        if self._call(["shell", hello + "true"], tries=1) is None:
            self.hello_lost()
        elif late and self.see_through:
            time.sleep(0.3)

    def before_touch(self, dx, dy, hide_ms=HIDE_MS):
        """Shell commands to run right before a touch at device (dx, dy): a HELLO now and then
        (the app keeps its bubble touchable during a run only for scripts that step around it),
        and a HIDE (for `hide_ms`) when the touch would land on one of the app's windows. A
        panel the user has opened over the spot is given PANEL_WAIT s to be closed before it
        is hidden."""
        if not self.panel_app:
            return ""
        pre = self.hello_due()
        now = time.monotonic()
        hide = f"{BROADCAST} com.ip.panel.HIDE --ei ms {hide_ms} >/dev/null 2>&1; sleep 0.3; "
        # the see-through bubble: a screenshot of a moment ago (LOOK_FRESH) told where it is, and
        # that no panel is open (one is waited for and closed there). One that showed no bubble
        # while a hide of ours was on says nothing of where it is now: where it was seen last.
        if self.see_through and now - self.looked_at < LOOK_FRESH:
            r = self.bubble_at
            if r is None and self.looked_at < self.hidden_until + HIDE_TAIL:
                r = self.bubble_last
            if r is not None:
                m = SEE_MARGIN
                # (hidden by us for a second more already: nothing to send)
                if r[0] - m <= dx <= r[2] + m and r[1] - m <= dy <= r[3] + m and now + 1.0 > self.hidden_until:
                    pre += hide
                    self.hidden_until = time.monotonic() + hide_ms / 1000.0
                return pre
            # no bubble in it and no hide of ours: the windows are read, as below; an app that
            # showed none a moment ago (stopped, or 退出浮窗) is not asked before every touch
            if self.no_windows_at is not None and now - self.no_windows_at < 10.0:
                return pre
        if now < self.hidden_until - 2.0 and now - self.windows_read_at < 10.0:
            return pre                      # (aside for the script's work, and seen so lately)
        self.windows_read_at = now
        m = SEE_MARGIN if self.see_through else OVERLAY_MARGIN
        on = lambda r: r[0] - m <= dx <= r[2] + m and r[1] - m <= dy <= r[3] + m
        panel = lambda ws: ws is not None and any(r[2] - r[0] >= PANEL_MIN_W for r, _ in ws)
        both = self.overlay_windows()
        if both is None:                    # (rare and passing: one more read)
            both = self.overlay_windows()
        self.no_windows_at = now if both == [] else None
        # a touch on the panel, or one on the bubble while the panel is open (the HIDE would close
        # it): the user is at it, so they get PANEL_WAIT s first
        if panel(both) and any(on(r) for r, _ in both):
            log("The panel is open and the next tap needs its place: waiting for it to be closed")
            end = time.monotonic() + PANEL_WAIT
            while time.monotonic() < end and panel(both):
                time.sleep(1)
                new = self.overlay_windows()
                if new is not None:         # (a failed read keeps the last one: the wait goes on)
                    both = new
        # (no read at all: the app's windows may be anywhere, so it counts as a touchable hit; the
        # HIDE then also closes a panel, which beats a tap landing on it)
        hits = [True] if both is None else [touchable for r, touchable in both if on(r)]
        # a touchable one (a panel app just restarted, too) always; a hidden one renewed when less
        # than a second of its hide is left
        if any(hits) or (hits and time.monotonic() > self.hidden_until - 1.0):
            pre += hide
            self.hidden_until = time.monotonic() + hide_ms / 1000.0
        return pre

    def tap(self, x, y, hold_ms=TAP_HOLD_MS):
        """Down, held `hold_ms`, up (like click_at on the Mac): a swipe that does not move,
        one `input` process on every Android version (a longer press as well: a drag from a
        point to itself is several processes and as many MOVE events)."""
        dx, dy = self.to_device(x, y)
        pre = self.before_touch(dx, dy)
        self._input(pre + f"input swipe {dx} {dy} {dx} {dy} {int(hold_ms)}",
                    cancel=f"input motionevent {self.lift} {dx} {dy}" if self.motion else None)

    def key(self, code):
        """One key event (`input keyevent`): 4 is the back key, 67 the delete key. Where the
        keys of the phone's keyboard lie depends on the keyboard; these do not."""
        self._input(f"input keyevent {int(code)}")

    def shell(self, cmd, timeout=ADB_TIMEOUT):
        """What a shell command on the device prints (one try), or None when adb failed: for
        what is no touch (am, monkey, dumpsys). A command that changes something is not sent a
        second time by a caller that got None: it may have run."""
        out = self._call(["shell", cmd], tries=1, timeout=timeout)
        return None if out is None else out.decode("utf-8", "replace")

    def clear_view(self):
        """Hide the windows of a panel app that is not see-through for HIDE_MS when one is
        showing: something the script waits for may lie under the bubble. True when a HIDE went
        out (worth one more look)."""
        if not self.panel_app or self.see_through or time.monotonic() < self.hidden_until - 1.0:
            return False                    # (see-through: what lies under the bubble was seen)
        if not self.overlay_windows():      # (none drawn, or the read failed: nothing to move aside)
            return False
        if self._call(["shell", f"{BROADCAST} com.ip.panel.HIDE --ei ms {HIDE_MS} >/dev/null 2>&1; sleep 0.3"],
                      tries=1) is None:
            return False
        self.hidden_until = time.monotonic() + HIDE_MS / 1000.0
        return True

    def taps(self, x, y, times, gap=0.1):
        """`times` taps at one spot, `gap` s apart: a burst on a target where a tap too many does
        no harm. Sent in pieces of BURST_PIECE s, one shell command each: no round trip and no
        look at the panel app's windows between the taps of one (0.12 s a tap where single ones
        take 0.35 s), and the app's windows are aside for all of it (the one time the
        see-through bubble is off the screen for more than a tap)."""
        dx, dy = self.to_device(x, y)
        one = f"input swipe {dx} {dy} {dx} {dy} {TAP_HOLD_MS}"
        each = self.input_start + TAP_HOLD_MS / 1000.0 + gap + 0.05     # (measured on this device)
        piece = max(1, int(BURST_PIECE / each))     # taps of one shell command
        for done in range(0, times, piece):
            n = min(piece, times - done)
            pre = self.before_touch(dx, dy, hide_ms=LOOK_HIDE_MS)
            # aside for all of the piece, whatever is left of an earlier hide: nothing looks at
            # the app's windows between its taps, and a panel the user opened meanwhile (the
            # see-through bubble can be tapped at any time) would get them on its buttons
            if self.panel_app and time.monotonic() + n * each + 1.0 > self.hidden_until:
                pre += f"{BROADCAST} com.ip.panel.HIDE --ei ms {LOOK_HIDE_MS} >/dev/null 2>&1; sleep 0.3; "
                self.hidden_until = time.monotonic() + LOOK_HIDE_MS / 1000.0
            self._input(pre + f"; sleep {gap:.2f}; ".join([one] * n),
                        cancel=f"input motionevent {self.lift} {dx} {dy}" if self.motion else None)
        if self.see_through:
            self.show_overlay()             # (the bubble back at once, not when the last hide runs out)

    def drag(self, x1, y1, x2, y2, duration=0.7, steps=14, hold=0.3, press=0.1):
        """Press at (x1, y1), move to (x2, y2) in about `duration` s and release; like
        click.drag, it rests before the release so that the map does not fling on."""
        ax, ay = self.to_device(x1, y1)
        bx, by = self.to_device(x2, y2)
        pre = self.before_touch(ax, ay)         # (the window under the first touch gets the gesture)
        if not self.motion:
            # Android 9 and older: `input swipe` cannot pause before the release; slow enough
            # that the release speed stays low
            dist = ((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5
            ms = int(max(press + duration + hold, dist / SLOW_SWIPE_SPEED) * 1000)
            self._input(pre + f"input swipe {ax} {ay} {bx} {by} {ms}")
            return
        # one shell for the whole gesture. Each `input` call starts a new process
        # (input_start s), so the moves are few and the pause between them is what is left of
        # duration / n.
        n = max(2, min(steps, 6))
        gap = max(0.0, duration / n - self.input_start)
        cmds = [f"input motionevent DOWN {ax} {ay}", f"sleep {press:.2f}"]
        for i in range(1, n + 1):
            t = i / n
            cmds.append(f"input motionevent MOVE {round(ax + (bx - ax) * t)} {round(ay + (by - ay) * t)}")
            if gap > 0.01 and i < n:
                cmds.append(f"sleep {gap:.2f}")
        cmds += [f"sleep {hold:.2f}", f"input motionevent UP {bx} {by}"]
        self._input(pre + "; ".join(cmds), cancel=f"input motionevent {self.lift} {bx} {by}")
