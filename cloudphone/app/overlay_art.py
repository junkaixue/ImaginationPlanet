"""Draws the panel app's bubble: pics/mac/zone/overlay_idle.png (脚本), overlay_run.png (运行) and
overlay_panel.png (the panel's mark alone). Run it on the Mac after changing the look
(`myenv/bin/python cloudphone/app/overlay_art.py`), then build the app (build.sh packs the three
files) and commit them with panel.apk: the app draws these very pixels, one to one, and the
scripts (adb_device.py) take them out of their screenshots again by the same files. The app
names its pictures in its windows' titles (a tag made of the three files); a script whose files
give another tag does not take the bubble out, it hides the app for its looks.

What the scripts rely on, so a new look has to keep it:
  - one MARK x MARK block of opaque pixels in the two mark colours, the same pattern nowhere else:
    by it a screenshot tells that the bubble is in it, which one, and where;
  - every other pixel at most MAX_ALPHA opaque: what lies under it is computed back from the
    screenshot, (pixel - bubble) / (1 - alpha), and the error grows with 1 / (1 - alpha)
    (measured on the phone: 1 grey level at 0.5).
"""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "..", "pics", "mac", "zone")
FONT = "/System/Library/Fonts/STHeiti Medium.ttc"
MARK = 6                        # the mark's side in px
MARK_A, MARK_B = (255, 0, 144), (0, 255, 144)       # its two colours: none the game draws flat
MAX_ALPHA = 0.8
SS = 8                          # supersampling of the shapes
LAYER = 0.55                    # the opacity of the disc; its text and their outline: MAX_ALPHA
SIDE = 88                       # px of both pictures: the bubble's window never changes its size, so no
                                # frame shows one look in the other's window (44 dp on a 320 dpi phone)
# name: (the disc's diameter px, its colour, text, text px, the mark's seed)
LOOKS = {
    "idle": (86, (0x7B, 0x3F, 0xE4), "脚本", 30, 11),
    "run": (66, (0x2E, 0x9E, 0x5B), "运行", 23, 23),     # smaller: it covers less of the game
}
PANEL_SEED = 37


def mark(seed):
    """The MARK x MARK pattern of a look: half the pixels in each colour, by `seed`."""
    bits = np.zeros(MARK * MARK, bool)
    bits[:MARK * MARK // 2] = True
    np.random.RandomState(seed).shuffle(bits)
    return np.where(bits.reshape(MARK, MARK, 1), np.array(MARK_A, np.uint8), np.array(MARK_B, np.uint8))


def over(rgb, alpha, colour, a):
    """A layer of `colour` with the opacity map `a` over (rgb premultiplied, alpha)."""
    return a[..., None] * np.array(colour, float) + (1 - a)[..., None] * rgb, a + alpha * (1 - a)


def bubble(across, colour, text, text_px, seed):
    """The bubble as RGBA (not premultiplied), SIDE x SIDE: a disc `across` px wide in the middle,
    on it white text with a dark outline (read on a light page and on a dark one), and the mark."""
    big, edge = SIDE * SS, (SIDE - across) / 2 * SS
    small = lambda im: np.asarray(im.resize((SIDE, SIDE), Image.LANCZOS), float) / 255
    disc = Image.new("L", (big, big), 0)
    ImageDraw.Draw(disc).ellipse((edge, edge, big - edge - 1, big - edge - 1), fill=255)
    words = Image.new("L", (big, big), 0)
    font = ImageFont.truetype(FONT, text_px * SS)
    box = ImageDraw.Draw(words).textbbox((0, 0), text, font=font)
    ImageDraw.Draw(words).text(((big - box[2] - box[0]) / 2, (big - box[3] - box[1]) / 2 + SS * 2), text,
                               fill=255, font=font)
    outline = words.filter(ImageFilter.MaxFilter(2 * SS + 1))       # the text 1 px wider all round
    dark = tuple(c * 0.3 for c in colour)
    rgb, alpha = over(np.zeros((SIDE, SIDE, 3)), np.zeros((SIDE, SIDE)), colour, small(disc) * LAYER)
    # (the outline and the text take the disc's place where they are: one layer's opacity there)
    for layer, tint in ((small(outline), dark), (small(words), (255, 255, 255))):
        rgb, alpha = over(rgb * (1 - layer)[..., None], alpha * (1 - layer), tint, layer * MAX_ALPHA)
    assert alpha.max() <= MAX_ALPHA + 1e-6, alpha.max()
    plain = np.where(alpha[..., None] > 0, rgb / np.maximum(alpha[..., None], 1e-6), 0)
    out = np.dstack([np.clip(np.rint(plain), 0, 255), np.rint(alpha * 255)]).astype(np.uint8)
    x, y = (SIDE - MARK) // 2, round((SIDE - across) / 2 + across * 0.09)   # top middle, inside the disc
    out[y:y + MARK, x:x + MARK, :3] = mark(seed)
    out[y:y + MARK, x:x + MARK, 3] = 255
    return out


if __name__ == "__main__":
    for name, look in LOOKS.items():
        Image.fromarray(bubble(*look), "RGBA").save(os.path.join(OUT, f"overlay_{name}.png"))
    panel = np.dstack([mark(PANEL_SEED), np.full((MARK, MARK), 255, np.uint8)])
    Image.fromarray(panel, "RGBA").save(os.path.join(OUT, "overlay_panel.png"))
    print("written:", ", ".join(f"overlay_{n}.png" for n in list(LOOKS) + ["panel"]))
