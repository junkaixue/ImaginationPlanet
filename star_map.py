"""开图: the fog of 彼岸争夺战场 is opened block by block, `star_map.py --adb SERIAL`, the script
behind the panel's 星际探险 entry on the cloud phone (the game's 8.0.0, 2026-12-30).

The user's rules: only the battlefield, the zone with our base (an exploration there opens the
5x5 cells around the cell a fleet is sent to; 3x3 in the other zones, which have other rules);
from the top-left corner on, block beside block with no gap and no overlap ("无缝开图": only
the middle cell of each 5x5 block is visited); all five fleets; when the actions run out they
are bought for 幻想币. A timed slot's task goes first: the supervisor stops this script for it
and starts it again afterwards (it restarts: its entry in the list has no "restart": false),
and the script goes on where the map stands.

The map (50% zoom, the reference capture's logical px): 60 x 60 cells of CELL px; its top-left
corner stands at ORIGIN_TL once the view is dragged as far as it goes, its bottom-right corner
at EDGE_BR at the other end. A cell's place in the game's own coordinates is (X0 + column,
Y0 + row), which the cell's popup shows ("坐标: x7048,y8537,z6966"): read back before every
dispatch, so that a view that slipped by a cell is found out and no fleet goes to a cell
beside the one that was meant.

A cell is tapped at its place (the grid: fixed coordinates from the view's origin), and so are
探索 (83.5 px right of the cell), the fleet's card in 派遣舰队 (five cards at fixed places, all
five always listed; one that is under way has no 能量 line) and the page's own buttons. The
captures tell the page, which fleets are idle (空闲中 under them in the bar on top), whether a
cell is still under fog (its colour), and the coordinates.

The dice go first (the user, 2026-12-30: "骰子跑完就开"): while the game's dice run is on, or
visiting another planet, the script only looks, without a tap, every DICE_POLL seconds; the
map is opened once the run is over (the dice at rest on the main page, or 更多骰子: none left).
It never ends a dice run, and it starts one itself when it finds dice left and the run off
(the game ends a run with a visit; dice that came back meanwhile): the map's turn is when the
dice are used up. Between two rounds it is back on the main page and looks at the fleets
every POLL seconds, and waits again when a dice run was started meanwhile (a timed task's,
the user's, its own). What was sent where and when is kept in star_map.json beside this
script; a block that is no fog any more is open, whoever opened it.
"""
import argparse
import json
import os
import re
import signal
import sys
import time

import cv2
import numpy as np

import fixed_places
from adb_device import AdbLost
from common import single_find_map
from daily_tasks import BANNER_WAIT, BRIGHT, DT, LABEL_TH, PAGE_WAIT, DailyTasks, drag
from log_helper import log
from zone_explore import PlayedElsewhere, pause

CELL = 20.725               # logical px a cell is wide and high at 50% (41.45 px of the capture)
SIDE = 60                   # cells along each side of the battlefield
BLOCK = 5                   # an exploration opens BLOCK x BLOCK cells around its cell
ORIGIN_TL = (103.0, 141.5)  # where the map's top-left corner stands with the view dragged to it
EDGE_BR = (393.5, 711.0)    # ... and its bottom-right corner with the view dragged to that
X0, Y0 = 7046, 8535         # the game's coordinates of the top-left cell (one more a cell, right and down)
PREFER = (190.0, 430.0)     # where a block's middle cell is brought to before it is tapped: clear of the page's buttons
SAFE = (124.0, 176.0, 300.0, 663.0)     # the part of the page that cell may lie in for that (its 探索 comes at its right)
CLEAR = (74.0, 165.0, 420.0, 715.0)     # the part of the page that shows only map: a cell's colour is read there only
DRAG_MAX = 8 * CELL         # a drag moves the map this far at most (measured afterwards by the grid's lines)
FOG_RGB = (20.0, 23.0, 60.0)            # a cell under fog; one that is open: (7, 33, 78) and brighter
FOG_SLACK = (9.0, 6.0, 8.0)
POLL = 300                  # seconds on the main page between two visits of the map (the fleets are under way)
DICE_POLL = 60              # seconds between two looks at a dice run that is on: the map waits for it to be over
DICE_UNKNOWN = 300          # seconds a page that is neither the dice run nor the main page is looked at before the
                            # map is gone to all the same (the way to the main page sorts it out, or says why not)
RESEND = 45 * 60            # a block that a fleet was sent to and that is still fog after this long gets another
OPEN_TRUST = 3 * 86400      # a block that was seen open is looked at again after this long (the fog may be back)
STATE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "star_map.json")
GLYPHS = "0123456789xyz,"
GLYPH_H, GLYPH_W = 24, 14
GLYPH_TH, GLYPH_MARGIN = 0.8, 0.05      # a character is read from this score on, this far over the next best one

SM = {
    "zone": (85.0, 106.0),              # 彼岸争夺战场 over the map (where its picture is)
    "zoom50": (170.0, 740.0),           # the zoom's 50% (its picture while it is the chosen one; where it is tapped)
    "overview": (460.0, 733.0),         # the round button at the bottom right: the galaxy's zones
    "battle": (248.0, 480.0),           # ... and the battlefield on that page
    "fleets_x": (143.0, 201.0, 259.0, 317.0, 375.0), "fleet_y": 69.5,   # 空闲中 under each fleet of the bar on top
    "explore": (83.5, -0.5),            # a cell's 探索, from the cell's middle
    "coords": (-152.0, -30.0, 8.0, 28.0),       # the line of a cell's coordinates, from the cell's middle: x1, x2, y1, y2
    "list_title": (245.0, 122.5),       # 派遣舰队 (where its picture is)
    "card_energy": (76.0, 235.5), "card_dy": 124.2,     # 能量 of the first fleet's card, and the cards' distance
    "card": (230.0, 235.5),             # the first card's middle (where it is tapped)
    "list_close": (440.0, 100.0),       # above the list: closes it, no fleet is sent
    "drag_from": (245.0, 420.0),        # a drag of the map begins here (fog or open cells: no button)
}


def load_state(path=None):
    try:
        with open(path or STATE_FILE, encoding="utf-8") as f:
            state = json.load(f)
        seen = state.get("open", {})
        if isinstance(seen, list):          # (the first form: no dates)
            seen = {key: time.time() for key in seen}
        return {"sent": dict(state.get("sent", {})), "open": dict(seen)}
    except (OSError, ValueError, AttributeError):
        return {"sent": {}, "open": {}}


def save_state(state, path=None):
    tmp = (path or STATE_FILE) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f)
    os.replace(tmp, path or STATE_FILE)


def glyph_sheet():
    sheet = cv2.imread(single_find_map["ZZsGlyphs"], 0)
    return [sheet[:, k * GLYPH_W:(k + 1) * GLYPH_W].astype(float) / 255 for k in range(len(GLYPHS))]


def line_glyphs(color, cx, cy, sft=2):
    """The glyphs of the coordinate line of the popup of the cell at (cx, cy): each GLYPH_H x
    GLYPH_W, how white a pixel is (0 to 1), cut where the line has columns without white."""
    dx1, dx2, dy1, dy2 = SM["coords"]
    x1, x2 = max(int((cx + dx1) * sft), 0), int((cx + dx2) * sft)
    y1, y2 = max(int((cy + dy1) * sft), 0), int((cy + dy2) * sft)
    low = color[y1:y2, x1:x2].min(2).astype(float)
    if low.size == 0:
        return []
    soft, white = np.clip((low - 120) / 110, 0, 1), low >= 200
    rows = np.where(white.sum(1) > 0)[0]
    if not len(rows):
        return []
    top, out, start = max(rows.min() - 1, 0), [], None
    for i, v in enumerate(list(white.sum(0)) + [0]):
        if v and start is None:
            start = i
        elif not v and start is not None:
            a, b = max(start - 1, 0), min(i + 1, soft.shape[1])
            w, h = min(b - a, GLYPH_W), min(soft.shape[0] - top, GLYPH_H)
            g = np.zeros((GLYPH_H, GLYPH_W))
            g[:h, (GLYPH_W - w) // 2:(GLYPH_W - w) // 2 + w] = soft[top:top + h, a:a + w]
            out.append(g)
            start = None
    return out


def read_coords(color, cx, cy, sheet, sft=2):
    """(x, y) of the game's coordinates in the popup of the cell at (cx, cy), or None when the
    line is not read: every character has to be clearly one of the sheet's."""
    def ncc(a, b):
        a, b = a - a.mean(), b - b.mean()
        d = np.sqrt((a * a).sum() * (b * b).sum())
        return float((a * b).sum() / d) if d else 0.0
    text = ""
    for g in line_glyphs(color, cx, cy, sft):
        scores = sorted(((max(ncc(np.roll(g, (dy, dx), (0, 1)), t) for dy in (-1, 0, 1) for dx in (-1, 0, 1)), c)
                         for t, c in zip(sheet, GLYPHS)), reverse=True)
        if scores[0][0] < GLYPH_TH or scores[0][0] - scores[1][0] < GLYPH_MARGIN:
            return None
        text += scores[0][1]
    m = re.fullmatch(r"x(\d{4}),y(\d{4}),z\d{4}", text)
    return (int(m.group(1)), int(m.group(2))) if m else None


class StarMap(DailyTasks):
    def __init__(self, dry_run=False, rounds=0):
        super().__init__(dry_run=dry_run, steps=(), any_game=True)
        self.rounds = rounds                # --rounds: the visits of the map this run makes (0: until the map is open)
        self.origin = None                  # where the map's top-left corner is on the screen (None: not known)
        self.verified = False               # the origin is borne out by a cell's coordinates since the last drag
        self.sheet = glyph_sheet()
        self.plan = load_state()
        self.blocked = None                 # why no more fleets are sent in this run

    # ------------------------------------------------------------------ the dice go first
    def dice_over(self, gs):
        """What the capture says of the game's dice run: True when it is over (更多骰子: no dice
        left; the main page with the dice at rest, bright or faint; a 星际探险 page: this script
        is in there already), False while it is on (自动投掷中, or a visit to another planet),
        None for a page that tells neither."""
        if self.visible("ZMoreDice", gs):
            return True
        if self.visiting(gs) or self.visible("ZAutoThrowing", gs):
            return False
        if self.at_place("ZZsBarShop", gs, DT["zs_bar_shop"]) is not None:
            return True
        if self.visible("ZWbPlay", gs) and (self.find_attack_button(gs) is not None or self.faint_dice_button(gs) is not None):
            return True
        return None

    def wait_dice(self):
        """The dice run is waited for, without a tap: a look every DICE_POLL seconds until it is
        over. True then; False on a stop."""
        said, unknown = False, None
        while not self.stop_requested:
            over = self.dice_over(self.look()[1])
            if over:
                return True
            if over is None:
                unknown = unknown or time.monotonic()
                if time.monotonic() - unknown >= DICE_UNKNOWN:
                    return True
            else:
                unknown = None
                if not said:
                    log("The dice run is on: the map waits until it is over (nothing is tapped)")
                    said = True
            if not self.nap(DICE_POLL if over is False else 15):
                return False
        return False

    def dice_left(self):
        """The dice are at rest on the plain main page with dice still to throw (the button is
        bright, not faint): the dice run is started, and True when it is on; the map waits for
        it again. False when there is nothing to throw (no such page, a faint button, 更多骰子
        after the press: closed, nothing bought) or the run did not start."""
        if self.dice_over(self.look()[1]) is not True or not self.home():
            return False                    # (a run that began meanwhile is not ended by the way home; no main page)
        # (the plain main page: what lay on it, an offer, a card, is left by the way home, and a gift banner
        # over its labels has passed; one look at a page under such a thing would say "nothing to throw")
        if self.find_attack_button(self.look()[1]) is None:
            return False
        log("Dice are left and the dice run is off: it is started first, the map waits for it")
        self.owe_dice()
        return bool(self.resume_dice())

    # ------------------------------------------------------------------ the page
    def battle(self, gs):
        """The plain map page of 彼岸争夺战场."""
        return self.zs_map(gs) and self.at_place("ZZsZoneBattle", gs, SM["zone"]) is not None

    def step_home(self, gs):
        """(the way home) 派遣舰队 is closed by a tap above it, a cell's popup by a tap on the map;
        then the routine's own way (the map's <)."""
        if self.at_place("ZZsListTitle", gs, SM["list_title"]) is not None:
            self.click(*SM["list_close"], 1.5, "above 派遣舰队 (closes it; no fleet is sent)", force=True)
            return True
        if self.at_place("ZZsBarShop", gs, DT["zs_bar_shop"]) is not None and self.visible("ZZsExplore", gs, LABEL_TH):
            # (a cell's popup, known by its 探索; another thing over the map, a prompt of the game's, gets no tap)
            self.click(*SM["drag_from"], 1.5, "the map (closes a cell's popup)", force=True)
            return True
        return super().step_home(gs)

    def enter(self):
        """Main page -> 星际探险 -> 彼岸争夺战场 at 50%; True on its plain map page."""
        if not self.home():
            log("Not on the game's main page (星际玩法 and 星球活动 are not both seen)")
            return False
        if not self.tap_to(DT["zs_icon"], "星际探险", self.zs_map, frm=self.on_main, wait=PAGE_WAIT):
            log("星际探险 did not open from the main page")
            self.save_debug("zs_odd")
            return False
        self.origin = None
        if not self.battle(self.look()[1]):
            # (another zone's map: the galaxy's page, and the battlefield on it)
            self.click(*SM["overview"], 2.5, "the galaxy's zones (星际探险)", force=True)
            self.click(*SM["battle"], 2.0, "彼岸争夺战场", force=True)
            if not self.battle(self.wait_plain(self.battle, PAGE_WAIT)[1]):
                log("彼岸争夺战场 did not open")
                self.save_debug("zs_odd")
                return False
        zoomed = lambda gs: self.at_place("ZZsZoom50", gs, SM["zoom50"]) is not None
        if not self.tap_to(SM["zoom50"], "50% (the map's zoom)", zoomed, frm=self.battle):
            log("The map's zoom is not seen at 50%")
            self.save_debug("zs_odd")
            return False
        return True

    # ------------------------------------------------------------------ the view
    def map_part(self, gs):
        """The capture's part that shows only map, whatever the view (between the page's buttons)."""
        return gs[int(350 * self.sft / 2):int(1300 * self.sft / 2), int(180 * self.sft / 2):int(820 * self.sft / 2)]

    def anchor_view(self):
        """The view is dragged to the map's top-left corner, until two drags in a row move
        nothing (one may be a drag the game did not take): the origin is ORIGIN_TL then. True
        when that came about."""
        prev, still = None, 0
        for _ in range(16):
            if self.stop_requested:
                return False
            gs = self.look()[1]
            if not self.battle(gs):
                return False
            part = self.map_part(gs).astype(int)
            still = still + 1 if prev is not None and float(np.abs(part - prev).mean()) < 0.5 else 0
            if still >= 2:
                self.origin, self.verified = ORIGIN_TL, False
                return True
            prev = part
            drag(*self.to_real(150, 330), *self.to_real(400, 640))
            pause(1.0)
        log("The map did not come to rest at its top-left corner")
        return False

    def grid_phase(self, gs):
        """Where the grid's lines are on the capture, as (x, y) px of the capture modulo a cell:
        the lines are a little brighter than the cells, and CELL apart."""
        part = self.map_part(gs).astype(float)
        step = CELL * self.sft
        out = []
        for axis, base in ((0, 180 * self.sft / 2), (1, 350 * self.sft / 2)):
            prof = part.mean(axis)
            prof = prof - prof.mean()
            pos = np.arange(len(prof)) + base
            best = max(np.arange(0, step, 0.5), key=lambda p: prof[np.abs(((pos - p + step / 2) % step) - step / 2) < 1.0].sum())
            out.append(float(best))
        return out

    def measure(self, gs, guess):
        """The view's origin after a drag: the grid's lines say where it is modulo a cell, `guess`
        (the origin before the drag and what the drag was meant to do) which cell."""
        step = CELL * self.sft
        out = []
        for phase, g in zip(self.grid_phase(gs), guess):
            off = ((phase - g * self.sft + step / 2) % step) - step / 2
            out.append(g + off / self.sft)
        return tuple(out)

    def spot(self, col, row):
        """Where the middle of the cell (col, row) is on the screen, by the view's origin."""
        return self.origin[0] + (col + 0.5) * CELL, self.origin[1] + (row + 0.5) * CELL

    def bring(self, col, row):
        """The cell (col, row) is brought into the part of the page where it can be tapped; its
        place there, or None. The map is dragged along one axis at a time, a drag of DRAG_MAX at
        the most, and measured after each one."""
        low = (EDGE_BR[0] - SIDE * CELL, EDGE_BR[1] - SIDE * CELL)
        seen = self.plain_map()
        if seen is None:
            return None
        before, unmoved = self.map_part(seen[1]).astype(int), 0
        for _ in range(24):
            if self.stop_requested:
                return None
            x, y = self.spot(col, row)
            if SAFE[0] <= x <= SAFE[2] and SAFE[1] <= y <= SAFE[3]:
                return x, y
            want = [min(max(PREFER[i] - ((col, row)[i] + 0.5) * CELL, low[i]), ORIGIN_TL[i]) for i in (0, 1)]
            delta = [want[i] - self.origin[i] for i in (0, 1)]
            axis = 0 if abs(delta[0]) >= abs(delta[1]) else 1
            move = max(-DRAG_MAX, min(DRAG_MAX, delta[axis]))
            if abs(move) < 2.0:
                break                       # (as near as the map's edge lets it come)
            a = SM["drag_from"]
            b = (a[0] + move, a[1]) if axis == 0 else (a[0], a[1] + move)
            if axis == 1 and move > 0:      # (downwards the finger would run into the zoom: from higher up)
                a, b = (a[0], a[1] - 120), (b[0], b[1] - 120)
            drag(*self.to_real(*a), *self.to_real(*b))
            pause(0.8)
            gs = self.look()[1]
            if not self.battle(gs):
                return None
            part = self.map_part(gs).astype(int)
            self.verified = False
            if float(np.abs(part - before).mean()) < 0.5:
                unmoved += 1                # (the game did not take the drag: the view is where it was)
                if unmoved >= 3:
                    log("The map does not move under three drags in a row")
                    return None
                continue
            before, unmoved = part, 0
            guess = (self.origin[0] + move, self.origin[1]) if axis == 0 else (self.origin[0], self.origin[1] + move)
            self.origin = self.measure(gs, guess)
        x, y = self.spot(col, row)          # (a block at the map's edge cannot come further in: its cells are still in sight)
        return (x, y) if CLEAR[0] <= x <= SAFE[2] + 60 and CLEAR[1] - 15 <= y <= CLEAR[3] else None

    # ------------------------------------------------------------------ a cell
    def fog(self, color, x, y):
        """The cell whose middle is at (x, y) is under fog: its colour."""
        h = int(4 * self.sft)
        cx, cy = int(x * self.sft), int(y * self.sft)
        box = color[max(cy - h, 0):cy + h, max(cx - h, 0):cx + h, :3].reshape(-1, 3)
        if not len(box):
            return False
        return all(abs(float(box[:, i].mean()) - FOG_RGB[i]) <= FOG_SLACK[i] for i in range(3))

    def close_cell_popup(self, x, y):
        """A cell's popup is closed by a tap on the map away from it."""
        self.click(SM["drag_from"][0] + 40, y + 190 if y < 430 else y - 190, 1.0, "the map (closes the cell's popup)", force=True)

    def in_clear(self, x, y, button=False):
        """(x, y) lies where the page shows only map (`button`: and a cell there has room for its
        探索 at its right, clear of the page's buttons)."""
        return CLEAR[0] <= x <= (SAFE[2] + 60 if button else CLEAR[2]) and CLEAR[1] <= y <= CLEAR[3]

    def block_fog(self, color, col, row):
        """The cells of the block around (col, row) that are still under fog, the nearest to the
        middle first. Only cells in the clear part of the page are read; the middle cell is
        among them when it is fog. Another player's exploration opens 5x5 around any cell, so a
        block may be open in part: it is done only when none of its cells is fog."""
        cells = []
        for r in range(row - BLOCK // 2, row + BLOCK // 2 + 1):
            for c in range(col - BLOCK // 2, col + BLOCK // 2 + 1):
                x, y = self.spot(c, r)
                if self.in_clear(x, y) and self.fog(color, x, y):
                    cells.append((abs(c - col) + abs(r - row), c, r))
        return [(c, r) for _, c, r in sorted(cells)]

    def read_cell(self, c, r):
        """The cell (c, r), believed at its spot, is tapped and its popup read: (x, y) of its
        place with the popup open when 探索 is on it and its coordinates are the ones meant
        (the view is borne out then); "moved" when the coordinates were another cell's (the
        view is put right by them, the popup closed); None when no 探索 came or the line was not
        read (the popup closed)."""
        want = (X0 + c, Y0 + r)
        x, y = self.spot(c, r)
        self.click(x, y, 1.0, f"the cell {want}", force=True)
        button = (x + SM["explore"][0], y + SM["explore"][1])
        shown = lambda g: self.at_place("ZZsExplore", g, button, slack=8.0) is not None
        color, gs = self.wait_plain(shown, 3.0)
        if not shown(gs):
            log(f"The cell {want}: no 探索 came (not a cell under fog, or the tap fell beside it)")
            if not self.battle(gs):
                self.close_cell_popup(x, y)
            return None
        got = read_coords(color, x, y, self.sheet, self.sft)
        if got == want:
            self.verified = True
            return x, y
        self.close_cell_popup(x, y)
        if got is None:
            log(f"The cell {want}: its coordinates are not read")
            return None
        # (the view is a cell or more off: the cell under the tap says where the map really is)
        log(f"The cell at the tap is {got}, not {want}: the view is taken from that")
        self.origin = (x - (got[0] - X0 + 0.5) * CELL, y - (got[1] - Y0 + 0.5) * CELL)
        self.verified = True
        return "moved"

    def pick(self, col, row):
        """A cell of the block around (col, row) that is still fog (the middle one when it is),
        with its popup open, 探索 on it and its coordinates read back: (x, y, the cell). "open"
        when no cell of the block is fog and the view is borne out by coordinates read since the
        last drag (a view that slipped shows other cells there: a block is not called open on
        its colour alone); "unsure" when nothing in sight could bear the view out; None when no
        cell could be picked (said in the log)."""
        for attempt in range(5):
            if self.bring(col, row) is None:
                log(f"The block around {(X0 + col, Y0 + row)} could not be brought into view")
                return None
            seen = self.plain_map()
            if seen is None:
                return None
            cells = [(c, r) for c, r in self.block_fog(seen[0], col, row) if self.in_clear(*self.spot(c, r), button=True)]
            if not cells:
                if self.verified:
                    return "open"
                # (no fog where the block is believed: a cell under fog elsewhere in sight says whether the
                # view is where it is believed to be)
                other = self.fog_in_sight(seen[0])
                if other is None:
                    return "unsure"
                at = self.read_cell(*other)
                if at not in (None, "moved"):
                    self.close_cell_popup(*at)
                elif at is None:
                    return "unsure"
                continue
            c, r = cells[0]
            at = self.read_cell(c, r)
            if at == "moved" or at is None:
                continue
            return at[0], at[1], (c, r)
        log(f"The block around {(X0 + col, Y0 + row)}: no cell was picked; left for a later round")
        return None

    def fog_in_sight(self, color):
        """A cell under fog in the clear part of the page (with room for its 探索), the nearest to
        the page's middle; None when none is in sight."""
        best = None
        c0, r0 = int((CLEAR[0] - self.origin[0]) // CELL), int((CLEAR[1] - self.origin[1]) // CELL)
        for r in range(max(r0, 0), min(r0 + 28, SIDE)):
            for c in range(max(c0, 0), min(c0 + 18, SIDE)):
                x, y = self.spot(c, r)
                if self.in_clear(x, y, button=True) and x <= SAFE[2] and self.fog(color, x, y):
                    d = abs(x - PREFER[0]) + abs(y - PREFER[1])
                    if best is None or d < best[0]:
                        best = (d, c, r)
        return None if best is None else (best[1], best[2])

    def idle_fleets(self, gs):
        """The fleets (0 to 4) with 空闲中 under them in the bar on top."""
        return [k for k, x in enumerate(SM["fleets_x"]) if self.at_place("ZZsIdle", gs, (x, SM["fleet_y"])) is not None]

    def send(self, x, y, fleet, what):
        """探索 of the cell whose popup is open at (x, y), and the card of `fleet` in 派遣舰队.
        True when the fleet is under way. A dry run closes the list instead."""
        self.click(x + SM["explore"][0], y + SM["explore"][1], 1.0, f"探索 ({what})", force=True)
        listed = lambda g: self.at_place("ZZsListTitle", g, SM["list_title"]) is not None
        gs = self.wait_plain(listed, 5.0)[1]
        if not listed(gs):
            # (the game may answer 探索 itself when the actions are used up: what it shows is kept)
            log(f"{what}: 派遣舰队 did not open after 探索")
            self.save_debug("zs_odd")
            self.blocked = "派遣舰队 did not open after 探索 (no actions left? see the kept picture zs_odd)"
            return False
        card_y = SM["card_energy"][1] + fleet * SM["card_dy"]
        if self.at_place("ZZsCardEnergy", gs, (SM["card_energy"][0], card_y)) is None:
            log(f"{what}: fleet {fleet + 1} is not idle in 派遣舰队")
            self.leave_list(x, y)
            return False
        if self.dry_run:
            log(f"[DRY] {what}: fleet {fleet + 1} would be sent")
            self.leave_list(x, y)
            return False
        self.click(SM["card"][0], card_y, 1.5, f"fleet {fleet + 1} ({what})", force=True)
        gone = lambda g: self.battle(g) and fleet not in self.idle_fleets(g)
        gs = self.wait_plain(gone, 6.0)[1]
        if gone(gs):
            return True
        # (the actions may have run out: what the game asks then is not known yet; the page is kept)
        log(f"{what}: fleet {fleet + 1} is not seen under way after its card was tapped")
        self.save_debug("zs_odd")
        self.blocked = "a dispatch did not go through (no actions left? see the kept picture zs_odd)"
        return False

    def leave_list(self, x, y):
        """派遣舰队 is closed without a fleet sent (a tap above it), and the cell's popup, which
        stays open under it, by a tap on the map: the map is plain again for the next cell."""
        self.click(*SM["list_close"], 1.5, "above 派遣舰队 (closes it; no fleet is sent)", force=True)
        if not self.battle(self.look()[1]):
            self.close_cell_popup(x, y)

    def plain_map(self):
        """(color, gray) of the battlefield's plain map page; a cell's popup that was left open is
        closed first. None when the page is another one."""
        for _ in range(3):
            color, gs = self.look()
            if self.battle(gs):
                return color, gs
            c = self.at_place("ZZsBarShop", gs, DT["zs_bar_shop"])
            if c is None or self.at_place("ZZsListTitle", gs, SM["list_title"]) is not None:
                break
            self.click(*SM["drag_from"], 1.0, "the map (closes a cell's popup that was left open)", force=True)
        return None

    # ------------------------------------------------------------------ the plan
    def blocks(self):
        """The blocks that are still to be looked at, from the top-left on, row by row: (a, b) with
        the middle cell (2 + 5a, 2 + 5b). Not those seen open less than OPEN_TRUST ago, nor those
        a fleet was sent to less than RESEND ago."""
        now = time.time()
        for b in range(SIDE // BLOCK):
            for a in range(SIDE // BLOCK):
                key = f"{a},{b}"
                if now - self.plan["open"].get(key, 0) < OPEN_TRUST or now - self.plan["sent"].get(key, 0) < RESEND:
                    continue
                yield a, b

    def round(self):
        """One visit of the map: every idle fleet is sent to the next block. What came of it:
        "done" (no block is left), "sent" or "none" (fleets sent, or none idle or none could be
        sent this time), "blocked" (self.blocked says why)."""
        gs = self.look()[1]
        idle = self.idle_fleets(gs)
        left = list(self.blocks())
        if not left:
            return "done"
        log(f"Fleets idle: {', '.join(str(k + 1) for k in idle) or 'none'}; blocks not known open: "
            f"{len(left) + sum(1 for t in self.plan['sent'].values() if time.time() - t < RESEND)}")
        if not idle:
            return "none"
        if self.origin is None and not self.anchor_view():
            self.blocked = "the map could not be dragged to its top-left corner"
            return "blocked"
        sent = 0
        for a, b in left:
            if not idle or self.stop_requested or self.blocked:
                break
            key, col, row = f"{a},{b}", 2 + BLOCK * a, 2 + BLOCK * b
            at = self.pick(col, row)
            if at == "open":
                self.plan["open"][key] = time.time()
                self.plan["sent"].pop(key, None)
                save_state(self.plan)
                continue
            if at in (None, "unsure"):
                if not self.battle(self.look()[1]):
                    break
                continue
            x, y, (c, r) = at
            what = f"block {a + 1},{b + 1} (cell {X0 + c},{Y0 + r})"
            fleet = idle.pop(0)             # (a fleet whose dispatch failed is not tried on the blocks that follow)
            if self.send(x, y, fleet, what):
                log(f"Fleet {fleet + 1} is under way to {what}")
                sent += 1
                self.plan["sent"][key] = time.time()
                save_state(self.plan)
        if self.blocked:
            return "blocked"
        return "sent" if sent else "none"

    def run(self):
        signal.signal(signal.SIGTERM, self.on_term)
        status, made = 0, 0
        try:
            while not self.stop_requested:
                if not self.dry_run:
                    if not self.wait_dice():
                        break
                    if self.dice_left():
                        continue            # (the dice run is on again: waited for as any other)
                self.visit_end = None       # (the time a run has for visits: for each visit of the map anew)
                if not self.enter():
                    status = 1
                    if self.inside and not self.stop_requested and self.go_home():
                        self.resume_dice()  # (a dice run that was stopped for it is not left off)
                    break
                came = self.round()
                made += 1
                if came == "blocked" and not self.battle(self.look()[1]) and not self.visible("ZZsExplore", self.look()[1], LABEL_TH):
                    # (something of the game's that this script does not know lies on the map: it gets no
                    # tap, and stays for a look; see the kept picture)
                    log("开图 ends here, with the page left as it is: " + self.blocked)
                    break
                if not self.go_home():
                    status = 1
                    break
                if not self.stop_requested:
                    self.resume_dice()      # (a stop: the debt, if any, is the next run's, see hand_on_dice)
                if came == "done":
                    log("开图: every block of 彼岸争夺战场 is open or has a fleet under way: nothing is left to send")
                    break
                if came == "blocked" or self.dry_run or made == self.rounds:
                    log("开图 ends here: " + (self.blocked or ("a dry run makes one round" if self.dry_run else f"{made} of {self.rounds} rounds made")))
                    break
                if not self.nap(POLL):
                    break
        except (PlayedElsewhere, AdbLost) as e:
            log(f"开图 was cut off ({e})")
            status = 1
        finally:
            self.hand_on_dice()
        return status


def main(args):
    import daily_tasks
    from adb_device import AdbDevice
    from click import use_device
    if args.debug_shots:
        daily_tasks.DEBUG_DIR = os.path.join(os.path.dirname(single_find_map["ZBase"]), "debug")
        os.makedirs(daily_tasks.DEBUG_DIR, exist_ok=True)
    device = AdbDevice(args.adb)
    use_device(device)
    time.sleep(args.delay)
    task = StarMap(dry_run=args.dry, rounds=args.rounds)
    try:
        status = task.run()
    finally:
        device.show_overlay()
    return 143 if task.stop_requested else status


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="开图: 彼岸争夺战场's fog is opened block by block (5x5), from the top-left corner")
    parser.add_argument("--adb", metavar="SERIAL", help="the Android device, e.g. 127.0.0.1:5555 inside the cloud phone")
    parser.add_argument("--delay", type=int, default=0, help="seconds to wait before starting")
    parser.add_argument("--dry", action="store_true", help="one round: cells are picked and read, 派遣舰队 is opened, no fleet is sent")
    parser.add_argument("--rounds", type=int, default=0, metavar="N",
                        help="end after N visits of the map (each sends every idle fleet once); 0, the default: go on until the map is open")
    parser.add_argument("--debug-shots", action="store_true", help="save pages to pics/<platform>/zone/debug/")
    args = parser.parse_args()
    if not args.adb:
        parser.error("--adb SERIAL is needed (the script runs on a device)")
    sys.exit(main(args))
