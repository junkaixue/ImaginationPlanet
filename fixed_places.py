"""Pictures that never move are checked at their place, not searched for.

The user's rule for the panel's fights and daily tasks (2026-12-29: "很多按钮是固定坐标 ... 截图为验证，
而不是去判断位置", "把这些浮窗里面的功能能改成坐标base都改了"; not for 星际探险, whose map is about to be
replaced): where a button, a title or a label has a fixed place, the place is what the script
knows, and the capture only tells whether the picture is there.

pics/mac/zone/places.json (made by cloudphone/make_places.py from the saved pages) gives each
such picture its place on the reference capture. world_boss.py, arena_fight.py and
daily_tasks.py take get_center_with_path, find_all_with_path and single_find_with_path from here
instead of from common.py:

- a picture with a place is matched in a small box around it (SLACK px to every side). There:
  that is the answer, and the tap goes to the place. On the phone this takes under a
  millisecond; a search of the whole capture takes 50.
- not there: the picture is not on the page, and no search is made. But a table is only as good
  as the pages it was measured on, and the game moves things (an event adds an icon to a
  column): so the capture is searched once for a picture that is missing from its place on the
  first look after the script touched the screen (a tap, a press, a drag, a key: acted), and
  again whenever it is still missing TRUST seconds after the last search. A picture found
  elsewhere is searched for as before from then on, and the log says so once ("not at its fixed
  place"), for the table to be made anew. It is also kept in fixed_places_away.json beside this
  file (the device's own, not in git) until the table gives the picture another place: so what
  the old way found is found at the latest TRUST seconds later, once, and a button that moved
  costs the runs nothing but that.
- all the places of a picture (find_all_with_path): only where the table is `sure` that it comes
  once (the same spot on four saved pages or more) is the one at its place all of them, and none
  at its place none at all; else the capture is searched as before.
- a picture without a place (rows of a list, gifts, what bobs on a map), and any capture that is
  not of the reference shape (a desktop, another aspect ratio): searched as before.

The counts of a run (checks at places, searches made and spared, the time of each) go to the log
when it ends.
"""
import atexit
import functools
import json
import os
import time

import cv2

import common
from common import Point, single_find_map
from log_helper import log

PLACES_FILE = os.path.join(os.path.dirname(single_find_map["ZBase"]), "places.json")
SLACK = 6.0                 # logical px a picture may lie from its place and still be the one there
TRUST = 3.0                 # seconds "not at its place" stands for "not on the page" after a search said so too
AWAY_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixed_places_away.json")
STATS = {"checks": 0, "check_s": 0.0, "at_place": 0, "spared": 0, "searches": 0, "search_s": 0.0}
_away = set()               # pictures found away from their place in this run: searched for as before
_searched_at = {}           # picture -> when the last search for it found nothing (time.monotonic)
_searches = {}              # picture path -> searches of the capture made for it in this run
_reported = False


@functools.lru_cache(maxsize=1)
def table():
    """({picture path: (x, y, sure, key)} with x, y in px of the reference capture, its shape)."""
    try:
        with open(PLACES_FILE, encoding="utf-8") as f:
            data = json.load(f)
        places = {}
        for key, p in data["places"].items():
            path = single_find_map.get(key)
            if path:
                places[path] = (float(p["at"][0]) * 2, float(p["at"][1]) * 2, bool(p.get("sure")), key)
        for key, at in _kept_away().items():        # (found away from this very place by an earlier run)
            path = single_find_map.get(key)
            if path in places and [places[path][0] / 2, places[path][1] / 2] == at:
                _away.add(path)
        return places, tuple(data["shape"])
    except (OSError, ValueError, KeyError, TypeError, IndexError) as e:
        log(f"No table of fixed places ({e}): every picture is searched for")
        return {}, None


def _kept_away():
    try:
        with open(AWAY_FILE, encoding="utf-8") as f:
            kept = json.load(f)
        return kept if isinstance(kept, dict) else {}
    except (OSError, ValueError):
        return {}


def _keep_away(entry):
    """The picture of `entry` was found away from its place: kept for the runs to come."""
    kept = _kept_away()
    kept[entry[3]] = [entry[0] / 2, entry[1] / 2]
    try:
        with open(AWAY_FILE + ".tmp", "w", encoding="utf-8") as f:
            json.dump(kept, f, ensure_ascii=False, indent=1, sort_keys=True)
        os.replace(AWAY_FILE + ".tmp", AWAY_FILE)
    except OSError as e:
        log(f"fixed_places_away.json not written ({e})")


@functools.lru_cache(maxsize=None)
def picture(path):
    return cv2.imread(path, 0)


def place(key):
    """The fixed place (x, y in logical px of the reference) of the picture `key`, or None."""
    entry = table()[0].get(single_find_map.get(key))
    return None if entry is None else (entry[0] / 2, entry[1] / 2)


def picture_at(key, gs, where, th, slack=SLACK):
    """Where the picture `key` is on the capture when it lies at `where` (x, y in logical px, its
    middle; within `slack` px), else None: a check at a place the caller knows, whatever the
    table says of the picture."""
    pic = picture(single_find_map[key])
    if pic is None or gs is None:
        return None
    sft = common.get_scaling_factor()
    h, w = pic.shape
    pad = int(round(slack * sft))
    x0, y0 = max(int(round(where[0] * sft - w / 2)) - pad, 0), max(int(round(where[1] * sft - h / 2)) - pad, 0)
    box = gs[y0:y0 + h + 2 * pad, x0:x0 + w + 2 * pad]
    if box.shape[0] < h or box.shape[1] < w:
        return None
    _, score, _, loc = cv2.minMaxLoc(cv2.matchTemplate(box, pic, cv2.TM_CCOEFF_NORMED))
    return Point((x0 + loc[0] + w / 2) / sft, (y0 + loc[1] + h / 2) / sft) if score >= th else None


def at_place(path, gs, th):
    """(hit, final, sure): hit is (cx, cy, score) in px of the capture when the picture is at its
    place, else None; final says that this is the answer (at its place, or missing from it
    within TRUST seconds of a search that found it nowhere); sure, that it comes once a page."""
    places, shape = table()
    entry = places.get(path)
    if entry is None or gs is None or gs.shape != shape or path in _away:
        return None, False, False
    pic = picture(path)
    if pic is None:
        return None, False, False
    began = time.perf_counter()
    x, y, sure, _ = entry
    h, w = pic.shape
    pad = int(SLACK * 2)
    x0, y0 = max(int(round(x - w / 2)) - pad, 0), max(int(round(y - h / 2)) - pad, 0)
    box = gs[y0:y0 + h + 2 * pad, x0:x0 + w + 2 * pad]
    hit = None
    if box.shape[0] >= h and box.shape[1] >= w:
        _, score, _, loc = cv2.minMaxLoc(cv2.matchTemplate(box, pic, cv2.TM_CCOEFF_NORMED))
        if score >= th:
            hit = (x0 + loc[0] + w // 2, y0 + loc[1] + h // 2, float(score))
    STATS["checks"] += 1
    STATS["check_s"] += time.perf_counter() - began
    _report_at_exit()
    if hit is not None:
        STATS["at_place"] += 1
        return hit, True, sure
    if time.monotonic() - _searched_at.get((path, th), -TRUST) < TRUST:
        STATS["spared"] += 1
        return None, True, sure
    return None, False, sure


def _searched(path, gs, th, began, found):
    """A search of the capture was made for the picture: `found` is where (logical px), None for
    nowhere, True for somewhere (single_find gives no place)."""
    STATS["searches"] += 1
    STATS["search_s"] += time.perf_counter() - began
    _searches[path] = _searches.get(path, 0) + 1
    _report_at_exit()
    places, shape = table()
    entry = places.get(path)
    if entry is None or gs is None or gs.shape != shape or path in _away:
        return
    if found is None:
        _searched_at[(path, th)] = time.monotonic()
        return
    if found is not True and max(abs(found[0] - entry[0] / 2), abs(found[1] - entry[1] / 2)) <= SLACK:
        return                              # (at its place after all: the two looks differ by a hair)
    _away.add(path)
    _keep_away(entry)
    where = "" if found is True else f" but at ({found[0]:.0f},{found[1]:.0f})"
    log(f"{entry[3]} is not at its fixed place ({entry[0] / 2:.0f},{entry[1] / 2:.0f}){where}: found by a search of "
        f"the capture, and searched for from here on (places.json wants a look)")


def get_center_with_path(path, gs, th):
    """common.get_center_with_path, at the picture's fixed place when it has one."""
    hit, final, _ = at_place(path, gs, th)
    if hit is not None:
        sft = common.get_scaling_factor()
        return Point(hit[0] / sft, hit[1] / sft)
    if final:
        return None
    began = time.perf_counter()
    c = common.get_center_with_path(path, gs, th)
    _searched(path, gs, th, began, None if c is None else (c.x, c.y))
    return c


def single_find_with_path(path, gs, th):
    """common.single_find_with_path, at the picture's fixed place when it has one."""
    hit, final, _ = at_place(path, gs, th)
    if final:
        return hit is not None
    began = time.perf_counter()
    found = common.single_find_with_path(path, gs, th)
    _searched(path, gs, th, began, True if found else None)
    return found


def find_all_with_path(path, gs, th):
    """common.find_all_with_path: the one at its fixed place is all of them where the table is
    sure that the picture comes once a page; missing from its place, as for the other two."""
    hit, final, sure = at_place(path, gs, th)
    if final and sure:
        return [] if hit is None else [hit]
    began = time.perf_counter()
    found = common.find_all_with_path(path, gs, th)
    sft = common.get_scaling_factor()
    if hit is None:
        _searched(path, gs, th, began, (found[0][0] / sft, found[0][1] / sft) if found else None)
    else:
        STATS["searches"] += 1
        STATS["search_s"] += time.perf_counter() - began
        _searches[path] = _searches.get(path, 0) + 1
    return found


def acted():
    """The script touched the screen: what was nowhere on the page before may be on it now, so
    the next look searches again for a picture that is missing from its place."""
    _searched_at.clear()


def report():
    """One line of what the run's looking cost."""
    s = STATS
    if s["checks"] or s["searches"]:
        names = {path: key for key, path in single_find_map.items()}
        most = sorted(_searches.items(), key=lambda kv: -kv[1])[:10]
        log(f"Looking: {s['checks']} checks at fixed places ({s['check_s']:.1f} s; {s['at_place']} there, "
            f"{s['spared']} not there and no search needed), {s['searches']} searches of the capture ({s['search_s']:.1f} s)"
            + ("; most searched for: " + ", ".join(f"{names.get(p, os.path.basename(p))} {n}" for p, n in most) if most else ""))


def _report_at_exit():
    global _reported
    if not _reported:
        _reported = True
        atexit.register(report)
