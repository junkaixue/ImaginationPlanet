"""The fixed places of the pictures the panel's fights and daily tasks look for, measured on the
saved pages: `python cloudphone/make_places.py` writes pics/mac/zone/places.json, which
fixed_places.py reads (see there for what the scripts make of it).

Every picture that world_boss.py, arena_fight.py, daily_tasks.py and restart_game.py name is
looked for on every saved page of pics/mac/zone/pages/{daily,worldboss,circleboss,arena} and on
the pages beside those folders (reference size only). A picture has a fixed place when it is
found (FOUND or better) on at least MIN_PAGES pages, never twice on a page, at the same spot on
all of them (within SAME px), is not one of MOVES, and no page shows anything like it (LIKE or better, which is below
what the scripts take for found) anywhere else: a picture that the scripts could see elsewhere
keeps being searched for. It is `sure` when it was found on SURE_PAGES pages or more: only
then is the one at its place taken for all there are. The 星际探险 scripts are left out on
purpose (the user, 2026-12-29: its map is about to be replaced).

Run it again after new pages or pictures were saved; the file is committed with them.
"""
import glob
import json
import os
import re
import sys
from multiprocessing import Pool

import cv2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

from common import single_find_map  # noqa: E402

SCRIPTS = ("world_boss.py", "arena_fight.py", "daily_tasks.py", "restart_game.py")
PAGE_DIRS = ("daily", "worldboss", "circleboss", "arena", "")
SHAPE = (1767, 994)         # the reference capture (rows, columns): 2 px to the logical px
FOUND = 0.9                 # a picture counts as on a page from this score on
LIKE = 0.75                 # ... and as "something like it" from this one on
SAME = 2.5                  # logical px a picture's middle may differ from page to page
SURE_PAGES = 4
# pictures that move although the saved pages show them at one spot (seen on the phone: a run's log
# says "KEY is not at its fixed place", and the device keeps it in fixed_places_away.json)
MOVES = ("ZDtWfGems",       # 充值's 钻石 header: the tab scrolls (jx 2026-12-29: at 465, not 207)
         # rows and headers of lists that are dragged, labels of tab strips that are dragged
         "ZDtAdvChallenge", "ZDtAdvMine", "ZWbBanner", "ZDtShopDaily", "ZDtWfTabVip", "ZDtTabGacha",
         # buttons of rows (the order row, a floor of the room, one of two cards), bubbles that bob on the map
         "ZDtTreeSubmit", "ZDtTreeRefresh", "ZDtRoomTake", "ZDtFuelLocked", "ZDtRealmCoin", "ZDtRealmBang",
         # a candidate of the keyboard; the hint under gifts, whose height goes with their number
         "ZDtImeXiexie", "ZContinueHint",
         # 培育室's 确定 (jx 2026-12-30: not at (248, 566); the dialog's height goes with what it shows)
         "ZDtRoomOk")
MIN_PAGES = 2               # one page proves no place: its spot is "the same on all pages" for anything
OUT = os.path.join("pics", "mac", "zone", "places.json")


def keys():
    names = set()
    for script in SCRIPTS:
        names |= set(re.findall(r'"(Z[A-Za-z0-9]+)"', open(script, encoding="utf-8").read()))
    return sorted(k for k in names if k in single_find_map and k not in MOVES and os.path.exists(single_find_map[k]))


def pages():
    found = []
    for d in PAGE_DIRS:
        found += sorted(glob.glob(os.path.join("pics", "mac", "zone", "pages", d, "*.png")))
    return found


def scan(page):
    """{key: [(x, y, score), ...]} of what is like a picture on `page` (best first, two at most)."""
    gs = cv2.imread(page, 0)
    if gs is None or gs.shape != SHAPE:
        return page, None
    seen = {}
    for key in keys():
        picture = cv2.imread(single_find_map[key], 0)
        h, w = picture.shape
        if h > gs.shape[0] or w > gs.shape[1]:
            continue
        result = cv2.matchTemplate(gs, picture, cv2.TM_CCOEFF_NORMED)
        hits = []
        for _ in range(2):
            _, score, _, (x, y) = cv2.minMaxLoc(result)
            if score < LIKE:
                break
            hits.append(((x + w / 2) / 2, (y + h / 2) / 2, float(score)))
            result[max(0, y - h):y + h, max(0, x - w):x + w] = -1
        if hits:
            seen[key] = hits
    return page, seen


def main():
    with Pool() as pool:
        scans = [(p, s) for p, s in pool.map(scan, pages()) if s is not None]
    places, moving, alike, few = {}, {}, {}, {}
    for key in keys():
        spots, twice, elsewhere = [], False, False
        for _, seen in scans:
            hits = seen.get(key, [])
            good = [h for h in hits if h[2] >= FOUND]
            twice |= len(good) > 1
            spots += good[:1]
        if not spots:
            continue
        xs, ys = sorted(s[0] for s in spots), sorted(s[1] for s in spots)
        x, y = xs[len(xs) // 2], ys[len(ys) // 2]
        near = lambda h: abs(h[0] - x) <= SAME and abs(h[1] - y) <= SAME
        if twice or not all(near(s) for s in spots):
            moving[key] = len(spots)
            continue
        for _, seen in scans:
            elsewhere |= any(not near(h) for h in seen.get(key, []))
        if elsewhere:
            alike[key] = len(spots)
            continue
        if len(spots) < MIN_PAGES:
            few[key] = len(spots)
            continue
        places[key] = {"at": [round(x, 1), round(y, 1)], "pages": len(spots), "sure": len(spots) >= SURE_PAGES}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump({"shape": list(SHAPE), "places": places}, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")
    sure = sum(1 for p in places.values() if p["sure"])
    print(f"{len(scans)} pages, {len(keys())} pictures: {len(places)} with a fixed place ({sure} sure), "
          f"{len(moving)} that move or come more than once, {len(alike)} with something like them elsewhere, "
          f"{len(few)} on fewer than {MIN_PAGES} pages, {len(keys()) - len(places) - len(moving) - len(alike) - len(few)} on no page")
    print("moving:", ", ".join(f"{k} ({n})" for k, n in sorted(moving.items())))
    print("alike:", ", ".join(f"{k} ({n})" for k, n in sorted(alike.items())))


if __name__ == "__main__":
    main()
