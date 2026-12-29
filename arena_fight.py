"""打死他: the 星际竞技场 (the arena) on an Android device over adb, `arena_fight.py --adb SERIAL`,
the script behind the 打死他 entries of the cloud phone's panel (战斗; cloudphone/).

On the zone scripts' helpers and world_boss.py's way to the main page and back, with pictures at
the Mac reference scale (pics/mac/zone/ar_*.png, cut on the phone):

    main page        "星际玩法" (bottom left)                 -> the 星际冒险 list
    星际冒险 list    the 星际竞技场 row's "立即前往"          -> the arena page
    arena page       the podium: the second (left), the first (middle) and the third (right),
                     each with its score; our own row, pinned above 每日挑战: our rank on its
                     left, our score on its right; "挑战" (bottom right) -> the challenge list
    challenge list   five opponents: name, score (as it is now), "挑战". 免费刷新 brings five
                     others, once in ten minutes; meanwhile the button reads 刷新, 50 diamonds:
                     "是否花费50钻石刷新一次?" (取消 / 确定), then the five others
    a row's 挑战     the fight; without a ticket first "是否花费200钻石购买挑战券×3?" (取消 /
                     确定), then 恭喜获得 (a tap closes it) and the list again
    fight            x2 and the skip button (bottom right); the result (战斗胜利, the new rank,
                     the points) lies on the dimmed fight page and closes by a tap; the list is
                     back, the row reads 挑战成功 and has no 挑战 until the list is refreshed

The arena page does not change while it is open: it shows the ranks of now when it is entered
from the 星际冒险 list, and when the challenge list on it is closed. Watching: one look every
WATCH_POLL seconds (30), from the main page and back to it. A fight is due when we are not the
first, or when we are the first and the second is less than --lead (200) points behind; from
then on the script stays in the arena, and every round closes the challenge list, reads the
ranks and opens it again for the next fight, until we are the first with that lead again. One
player is fought, again and again: the best ranked one other than us.
The second best other is fought as well only while the two are no more than --both (100) points
apart. They are known by their score, not by name or picture: a row of the challenge list is the
one to fight when its score is his (nobody else has that many points; a name is cut short on the
list and partly made of signs, and a picture changes; see targets_floor for the slack). When he
is not on the list it is refreshed until he is: for free when that is offered, else for 50
diamonds, at most ROUND_REFRESHES times in a round and --max-refreshes times in a run. Tickets
are bought when none is left, 3 for 200 diamonds, at most --max-buys times in a run. A prompt
that does not read exactly its price is cancelled, and nothing of its kind is bought from then on.

Numbers are read by digit pictures (ar_digits_*.png), and the reading is checked: the podium's
scores do not rise from the first to the third, and our own score is the podium's at our rank.
A round whose numbers do not pass is skipped.
"""
import argparse
import os
import signal
import sys
import time

import cv2
import numpy as np

from adb_device import AdbLost
from common import single_find_map
import fixed_places
from fixed_places import find_all_with_path, get_center_with_path
from log_helper import log
from world_boss import WorldBoss, PAGE_WAIT
from zone_explore import ZoneExplore, pause, MATCH_TH, CONTINUE_TAP_DY, _code_version, PlayedElsewhere

# Layout in reference logical px, measured on the phone's pages (pages/arena/).
AR = {
    "go_dx": 65.0, "go_dy": 54.0,               # "立即前往" of the 星际竞技场 row, from the row's title
    # number boxes of the arena page, from the middle of its "挑战" button: x1, y1, x2, y2
    "first": (-145.0, -502.5, -60.0, -472.5),   # the podium's scores: the box right of each crown
    "second": (-280.0, -502.5, -205.0, -472.5),
    "third": (0.0, -502.5, 75.0, -472.5),
    "my_rank": (-325.0, -172.5, -270.0, -135.0),    # our own row, pinned above 每日挑战
    "my_score": (20.0, -170.0, 80.0, -137.5),
    "row_score": (-227.5, 0.0, -150.0, 27.0),   # a challenge row's score, from the middle of its "挑战"
    "result_dx": -210.0, "result_dy": -98.0,    # an empty spot of the result, from the skip button
}
WATCH_POLL = 30             # seconds from one look at the arena to the next while no fight is due (or none
                            # can be made: no ticket and no purchase left)
FIGHT_PAUSE = 2             # ... and while fights are due: the next look at once
LEAD = 200                  # points the second may come near before the first place is defended
BOTH_WITHIN = 100           # the two best ranked others are both fought while they are this close; else the best one only
STALE_SLACK = 50            # with two to fight: points a row's score may be under the lower one's at most
                            # (the podium may be older than the list; see targets_floor)
UNREAD_LOOKS = 3            # looks at a list with a score that is not read before the round gives up on it
BANNER_WAIT = 8             # seconds a gift banner is given to pass (two lanes cross the top of every page)
MAX_BUYS = 300              # ticket purchases (3 for 200 diamonds) in one run, unless --max-buys: a ticket a
                            # fight, as many fights as the run's refreshes may bring
MAX_REFRESHES = 1000        # refreshes for 50 diamonds in one run, unless --max-refreshes (the user's number)
ROUND_REFRESHES = 10        # ... and in one round; the next round follows at once (FIGHT_PAUSE), so this
                            # only sets how often the ranks are read anew while he is looked for
ROW_TH = 0.9                # a row's 挑战 (the list's rows are alike: only a close match is one)
PROMPT_TH = 0.97            # a prompt reads exactly "是否花费200钻石购买挑战券×3?" / "是否花费50钻石刷新一次?"
                            # (1.00 on its own page; the other one 0.6): another price would read alike
                            # and is not confirmed
PROMPT_LOOKS = 3            # looks a prompt gets to read its exact price before it counts as another one
REFRESH_TH = 0.9            # 免费刷新, and the "50" of the paid 刷新 (each 0.4 on the other)
DIM_BELOW = 90              # mean grey of a button's place: the skip button 147 on the plain fight page,
                            # 32 under the result; a row's 挑战 193 plain, 42 under the ticket prompt
FIGHT_OPEN_WAIT = 8         # seconds a row's 挑战 is given to bring the fight or the ticket prompt
FIGHT_MAX = 90              # seconds one fight may take from its first page to the list
SKIP_TAPS = 4               # taps on the skip button in one fight
RESULT_LOOKS = 3            # looks at the dimmed fight page for 战斗胜利 before the fight counts as not won
ROUND_FIGHTS = 2            # fights in one round: those to fight that one list holds (the ranks are read
                            # anew after them)
ELSEWHERE_MAX = 3           # times in a row a round logs in again after 账号在其他设备登录
DEBUG_DIR = None            # --debug-shots: pages to pics/<platform>/zone/debug/

# Digit pictures: a sheet per face, a column per digit, a row per variant, CELL px a cell; a glyph is
# scaled to the cell's height. "rank": the white digits of the arena page (podium 22-26 px, our row
# 27, our rank 33); "list": the dark blue ones of a challenge row (22 px).
CELL = 28
DIGIT_SHEETS = {"rank": "ZArDigitsRank", "list": "ZArDigitsList"}
DIGIT_SCORE = 0.55          # a glyph is a digit from this overlap on (leave-one-out on the phone's pages:
DIGIT_MARGIN = 0.04         # own digit >= 0.58, and always above every other digit)
UNREAD_KEPT = 60            # pictures of numbers that were not read, kept for new digit pictures
DIGIT_MIN_H = 12
DIGIT_WIDTH = 0.66          # a digit's width, of the number's height (a 1: 0.35-0.4; the others 0.6-0.7)
DIGIT_WIDE = 0.95           # a part wider than this, of the height, is more than one digit
# how light ("rank": every channel above) or dark ("list": grey below) a digit's pixel is. The first level
# cuts the digits thin enough to stand apart (at 228 the two 4s of our row's 1344 touched and were one
# part); the next ones are tried when the first gives no number
DIGIT_LEVELS = {"rank": (250, 244), "list": (150, 135, 165)}
_glyphs = {}


def digit_glyphs(face):
    """{digit: [glyph, ...]} of the sheet of `face` (boolean CELL x CELL arrays)."""
    if face not in _glyphs:
        sheet = cv2.imread(single_find_map[DIGIT_SHEETS[face]], 0)
        out = {}
        if sheet is not None:
            for r in range(sheet.shape[0] // CELL):
                for d in range(10):
                    cell = sheet[r * CELL:(r + 1) * CELL, d * CELL:(d + 1) * CELL] > 127
                    if cell.any():
                        out.setdefault(d, []).append(cell)
        _glyphs[face] = out
    return _glyphs[face]


def digit_mask(rgb, face, level):
    """The pixels of the digits on the RGB patch: white ("rank"), or dark and more blue than red
    ("list": the crown left of a row's score is brown and orange)."""
    if face == "rank":
        return rgb.min(axis=2) > level
    r, b = rgb[:, :, 0].astype(int), rgb[:, :, 2].astype(int)
    return (cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY) < level) & (b > r + 15)


def fit_cell(glyph):
    h, w = glyph.shape
    nw = max(1, min(CELL, round(w * CELL / h)))
    g = cv2.resize(glyph.astype(np.uint8) * 255, (nw, CELL), interpolation=cv2.INTER_AREA) > 127
    out = np.zeros((CELL, CELL), bool)
    x0 = (CELL - nw) // 2
    out[:, x0:x0 + nw] = g
    return out


def overlap(a, b):
    best = 0.0
    for dx in (-1, 0, 1):
        s = np.roll(b, dx, axis=1)
        union = (a | s).sum()
        if union:
            best = max(best, (a & s).sum() / union)
    return best


def read_digits(rgb, face):
    """The digits of the number on the RGB patch `rgb` (one row of digits of `face`), as a string
    with "?" for a digit that is not plainly read; None when the patch shows no row of one to
    six digits. Of the face's DIGIT_LEVELS the first that reads every digit, else the one that
    leaves the fewest open."""
    if rgb is None or rgb.size == 0:
        return None
    best = None
    for level in DIGIT_LEVELS[face]:
        digits = digits_at(rgb, face, level)
        if digits is not None and "?" not in digits:
            return digits
        if digits is not None and (best is None or digits.count("?") < best.count("?")):
            best = digits
    return best


def read_number(rgb, face):
    """The number on the patch, or None when a digit of it is not plainly read."""
    digits = read_digits(rgb, face)
    return int(digits) if digits and "?" not in digits else None


def number_bounds(digits):
    """(the least, the most) the number of read_digits can be: a "?" may be any digit. (None,
    None) for no digits at all."""
    if not digits:
        return None, None
    return int(digits.replace("?", "0")), int(digits.replace("?", "9"))


def number_glyphs(rgb, face, level):
    """The digits of the number on the patch, left to right, as boolean pictures cut at `level`;
    None when the patch shows no row of one to six. The parts of the mask as tall as the
    tallest, side by side. A part too wide for one digit (DIGIT_WIDE of the height; a digit is
    about DIGIT_WIDTH of it) is two or more that touch, as the 9 and the 2 of our row's 1692
    do at every level: it is cut where its columns are thinnest, near the even shares."""
    mask = digit_mask(rgb, face, level).astype(np.uint8)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    parts = [tuple(int(v) for v in stats[i][:4]) + (i,) for i in range(1, n)
             if stats[i][3] >= DIGIT_MIN_H and stats[i][4] >= 20]
    if not parts:
        return None
    tall = max(p[3] for p in parts)
    parts = sorted(p for p in parts if p[3] >= 0.75 * tall)
    if not 1 <= len(parts) <= 6:
        return None
    if any(b[0] - (a[0] + a[2]) > tall for a, b in zip(parts, parts[1:])):
        return None                         # (a hole: not one number)
    out = []
    for x, y, w, h, i in parts:
        glyph = lab[y:y + h, x:x + w] == i
        share = max(1, int(round(w / (DIGIT_WIDTH * tall)))) if w > DIGIT_WIDE * tall else 1
        cuts, reach = [0], max(3, int(round(0.2 * tall)))
        for k in range(1, share):
            near = int(round(w * k / share))
            a, b = max(cuts[-1] + 3, near - reach), min(w - 3, near + reach)
            if a < b:
                cuts.append(a + int(np.argmin(glyph[:, a:b].sum(axis=0))))
        for a, b in zip(cuts, cuts[1:] + [w]):
            piece = glyph[:, a:b]
            rows, cols = np.where(piece.any(axis=1))[0], np.where(piece.any(axis=0))[0]
            if not len(rows) or not len(cols):
                continue
            if cols[-1] - cols[0] + 1 > DIGIT_WIDE * tall:
                return None                 # (digits that touch and were not cut apart: how many is not known,
                                            # so the number has no bounds either)
            out.append(piece[rows[0]:rows[-1] + 1, cols[0]:cols[-1] + 1])
    return out if 1 <= len(out) <= 6 else None


def digits_at(rgb, face, level):
    """read_digits at one level: each of number_glyphs a digit (DIGIT_SCORE, DIGIT_MARGIN) or "?"."""
    pieces = number_glyphs(rgb, face, level)
    if pieces is None:
        return None
    glyphs = digit_glyphs(face)
    digits = ""
    for piece in pieces:
        cell = fit_cell(piece)
        scores = sorted(((max(overlap(cell, g) for g in gs), d) for d, gs in glyphs.items()), reverse=True)
        if not scores or scores[0][0] < DIGIT_SCORE or (len(scores) > 1 and scores[0][0] - scores[1][0] < DIGIT_MARGIN):
            digits += "?"
        else:
            digits += str(scores[0][1])
    return digits


def learn_digits(face, number, path):
    """Add the digits of a picture of a number (one the script kept as ar_unread_<face>_*.png:
    `arena_fight.py --learn FACE NUMBER FILE`) to the face's sheet, each as a new variant unless
    the sheet has one like it. The count of new variants, or None when the picture does not
    split into the digits of `number`."""
    im = cv2.imread(path)
    if im is None:
        return None
    pieces = number_glyphs(cv2.cvtColor(im, cv2.COLOR_BGR2RGB), face, DIGIT_LEVELS[face][0])
    if pieces is None or len(pieces) != len(number) or not number.isdigit():
        return None
    sheet_path = single_find_map[DIGIT_SHEETS[face]]
    sheet = cv2.imread(sheet_path, 0)
    glyphs, added = digit_glyphs(face), 0
    for piece, ch in zip(pieces, number):
        cell, d = fit_cell(piece), int(ch)
        if any(overlap(cell, g) >= 0.95 for g in glyphs.get(d, [])):
            continue
        row = len(glyphs.get(d, []))
        if (row + 1) * CELL > sheet.shape[0]:
            sheet = np.vstack([sheet, np.zeros((CELL, sheet.shape[1]), np.uint8)])
        sheet[row * CELL:(row + 1) * CELL, d * CELL:(d + 1) * CELL] = cell * 255
        glyphs.setdefault(d, []).append(cell)
        added += 1
    if added:
        cv2.imwrite(sheet_path, sheet)
    return added


def targets_floor(rank, top, both_within=BOTH_WITHIN):
    """(the score a challenge row must reach to be fought, how many players that are). `top`:
    the podium's scores, first to third. The best ranked player other than us is the one to
    fight: a row is his when its score is above the middle between his and the next player's.
    Not his score itself: the list's scores are those of now and the podium's may be older, he
    wins and loses fights meanwhile, and a row that asked for his very score was passed over and
    refreshed away. While the two best others are no more than `both_within` points apart both
    are fought: every row from the lower one's score on, less a slack of STALE_SLACK at most
    that stays above the middle to the player after them; that player is known only when we
    are not on the podium ourselves (its third), and without him there is no slack."""
    others = [s for place, s in enumerate(top, 1) if place != rank]
    best, next_best = others[:2]
    if best - next_best <= both_within:
        slack = min(STALE_SLACK, (next_best - others[2] - 1) // 2) if len(others) > 2 else 0
        return next_best - max(0, slack), 2
    return (best + next_best) // 2 + 1, 1


def fight_due(rank, score, top, lead):
    """(due, why): not the first, or the first with the second less than `lead` points behind."""
    if rank != 1:
        return True, f"not the first (rank {rank})"
    behind = score - top[1]
    if behind < lead:
        return True, f"the first, the second only {behind} points behind (under {lead})"
    return False, f"the first, {behind} points ahead of the second"


class ArenaFight(WorldBoss):
    resumes = False                 # (a run of 打死他 goes on for hours: it does not start the dice run again)

    def __init__(self, dry_run=False, max_buys=MAX_BUYS, lead=LEAD, both_within=BOTH_WITHIN,
                 max_refreshes=MAX_REFRESHES, watch=WATCH_POLL):
        ZoneExplore.__init__(self, dry_run=dry_run)
        self.watch = watch              # seconds on the main page between two looks while watching
        self.max_buys = max_buys        # ticket purchases at most in this run
        self.max_refreshes = max_refreshes  # refreshes for diamonds at most in this run
        self.paid_refreshes = 0
        self.no_paid_refresh = False    # the refresh prompt read otherwise, or 确定 did not take
        self.refresh_fail = None        # what went wrong in the last refresh() that did not refresh
        self.inside = False             # past the main page: pages of ours may be open (see run)
        self.lead = lead
        self.both_within = both_within
        self.attack = None              # (WorldBoss.main_page: the main page's dice button, once it was reached)
        self.adb_losses = 0             # taps that may not have reached the device (WorldBoss.click)
        self.buys = self.fights = self.wins = self.rounds = self.unread = 0
        self.no_buying = False          # the ticket prompt read otherwise, or a purchase did not take
        self.announce()

    def announce(self):
        log(f"ArenaFight ready (打死他): the best ranked other is fought while we are not the first, or the "
            f"second is less than {self.lead} points behind (the two best others while they are within "
            f"{self.both_within} points); at most {self.max_buys} ticket purchases and {self.max_refreshes} "
            f"refreshes for diamonds{', dry run' if self.dry_run else ''} (code={_code_version()})")

    # ------------------------------------------------------------------ whom to fight
    def due(self, rank, score, top):
        """(a fight is due, why) for the ranks just read (fight_due)."""
        return fight_due(rank, score, top, self.lead)

    def targets(self, rank, top):
        """(floor, ceiling, who): the challenge rows to fight are those with a score from `floor`
        up to `ceiling` (None: no upper end); `who` says it for the log (targets_floor)."""
        floor, players = targets_floor(rank, top, self.both_within)
        return floor, None, "the best ranked other" if players == 1 else "the two best ranked others"

    # ------------------------------------------------------------------ stop / debug
    def on_term(self, signum, frame):
        first = not self.stop_requested
        self.stop_requested = True
        if first:
            log("Stop requested: leaving the arena after the step in hand")

    def save_debug(self, name):
        if not DEBUG_DIR:
            return
        self.invalidate_shot()
        path = os.path.join(DEBUG_DIR, f"{time.strftime('%H%M%S')}_ar_{name}.png")
        cv2.imwrite(path, cv2.cvtColor(self.shot()[0], cv2.COLOR_RGB2BGR))
        log(f"Debug shot saved: {path}")

    def keep_unread(self, rgb, face):
        """A number that was not read is saved (small; UNREAD_KEPT at most), --debug-shots or
        not: the digit sheets grow by such pictures."""
        try:
            folder = os.path.join(os.path.dirname(single_find_map["ZBase"]), "debug")
            os.makedirs(folder, exist_ok=True)
            if rgb is None or rgb.size == 0 or len([n for n in os.listdir(folder) if n.startswith("ar_unread_")]) >= UNREAD_KEPT:
                return
            cv2.imwrite(os.path.join(folder, f"ar_unread_{face}_{time.strftime('%m%d_%H%M%S')}_{self.unread}.png"),
                        cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR))
            self.unread += 1
        except OSError:
            pass

    def keep_page(self, name):
        """The whole page, saved whether --debug-shots or not (a few: the same count as the numbers)."""
        try:
            folder = os.path.join(os.path.dirname(single_find_map["ZBase"]), "debug")
            os.makedirs(folder, exist_ok=True)
            if len([n for n in os.listdir(folder) if n.startswith("ar_page_")]) >= UNREAD_KEPT:
                return
            self.invalidate_shot()
            cv2.imwrite(os.path.join(folder, f"ar_page_{name}_{time.strftime('%m%d_%H%M%S')}.png"),
                        cv2.cvtColor(self.shot()[0], cv2.COLOR_RGB2BGR))
        except OSError:
            pass

    def number(self, rgb, face):
        n = read_number(rgb, face)
        if n is None:
            self.keep_unread(rgb, face)
        return n

    def digits(self, rgb, face):
        d = read_digits(rgb, face)
        if d is None or "?" in d:
            self.keep_unread(rgb, face)
        return d

    def button_dimmed(self, gs, c):
        """Something lies on the button found at `c` (logical px) of the capture `gs`."""
        x, y = int(c.x * self.sft), int(c.y * self.sft)
        patch = gs[max(0, y - 30):y + 30, max(0, x - 30):x + 30]
        return patch.size > 0 and float(patch.mean()) < DIM_BELOW

    # ------------------------------------------------------------------ the way in and out
    def open_arena(self):
        """星际玩法 -> the 星际冒险 list -> the 星际竞技场 row's 立即前往. True on the arena page."""
        if not self.press("ZWbPlay", "星际玩法", appears="ZWbTitle"):
            log("The 星际冒险 list did not open")
            return False
        for attempt in range(3):
            end = time.monotonic() + BANNER_WAIT
            while True:                     # (a gift banner crosses the row's title now and then)
                self.invalidate_shot()
                gs = self.shot()[1]
                if self.visible("ZArFight", gs):
                    return True
                row = get_center_with_path(single_find_map["ZArBanner"], gs, MATCH_TH)
                if row is not None and self.visible("ZWbTitle", gs):    # (the arena's own title reads alike)
                    break
                if time.monotonic() >= end:
                    log("No 星际竞技场 row on the 星际冒险 list")
                    return False
                pause(1.0)
            self.click(row.x + AR["go_dx"], row.y + AR["go_dy"], 1.5, "星际竞技场 立即前往", force=True)
            if self.wait_for("ZArFight", PAGE_WAIT):
                return True
            log(f"星际竞技场 立即前往: the arena page is not seen (attempt {attempt + 1})")
        return False

    def to_arena(self):
        """The arena page with the ranks of now: from the challenge list by its X (the page under
        it is drawn anew then: no way round by the main page while fights are being made), else
        from the main page (a page that was only waited on shows old ranks)."""
        self.invalidate_shot()
        gs = self.shot()[1]
        if self.list_open(gs):
            self.inside = True
            if self.press("ZWbClose", "X (the challenge list)", appears="ZArFight"):
                return True
            log("The challenge list's X did not bring the arena page: by the main page")
        if not self.main_page():
            log("Not on the game's main page (星际玩法 and the dice button are not both seen)")
            self.save_debug("not_main")
            return False
        self.inside = True                  # (from here on pages of ours may be open)
        if not self.open_arena():
            self.save_debug("no_arena")
            return False
        return True

    def step_home(self, gs):
        """WorldBoss.step_home, with the arena's own pages first: the ticket prompt is cancelled, a
        fight left open is skipped to its end and its result closed. The challenge list, the arena
        page and the 星际冒险 list close by their X, 恭喜获得 by a tap (WorldBoss)."""
        if self.visible("ZArBuyPrompt", gs) or self.visible("ZArRefreshPrompt", gs):
            c = get_center_with_path(single_find_map["ZArBuyCancel"], gs, MATCH_TH)
            if c is not None:
                self.click(c.x, c.y, 1.5, "取消 (a prompt left open)", force=True)
                return True
        skip = get_center_with_path(single_find_map["ZArSkip"], gs, MATCH_TH)
        if skip is not None:
            if self.button_dimmed(gs, skip):
                self.click(skip.x + AR["result_dx"], skip.y + AR["result_dy"], 1.5, "close the fight's result", force=True)
            else:
                self.click(skip.x, skip.y, 1.5, "skip (a fight left open)", force=True)
            return True
        return super().step_home(gs)

    # ------------------------------------------------------------------ reading
    def standings(self):
        """(our rank, our score, [the first's, the second's, the third's score]) read on the arena
        page, or None when a number is not plainly read or the numbers do not agree."""
        self.invalidate_shot()
        color, gray = self.shot()
        c = get_center_with_path(single_find_map["ZArFight"], gray, MATCH_TH)
        if c is None:
            return None

        def number(box):
            x1, y1, x2, y2 = (int(round(v * self.sft)) for v in
                              (c.x + box[0], c.y + box[1], c.x + box[2], c.y + box[3]))
            return self.number(color[max(0, y1):max(0, y2), max(0, x1):max(0, x2)], "rank")
        def digits(box):
            x1, y1, x2, y2 = (int(round(v * self.sft)) for v in
                              (c.x + box[0], c.y + box[1], c.x + box[2], c.y + box[3]))
            return self.digits(color[max(0, y1):max(0, y2), max(0, x1):max(0, x2)], "rank")
        top = [number(AR[k]) for k in ("first", "second", "third")]
        rank, mine = number(AR["my_rank"]), digits(AR["my_score"])
        score = int(mine) if mine and "?" not in mine else None
        if score is None and mine and rank in (1, 2, 3) and top[rank - 1] is not None:
            want = str(top[rank - 1])       # (on the podium ourselves: its score at our rank is ours)
            if len(want) == len(mine) and all(d in ("?", w) for d, w in zip(mine, want)):
                score = top[rank - 1]
        if None in top or rank is None or score is None or rank < 1:
            log(f"The arena page's numbers are not all read: rank {rank}, score {score}, podium {top}")
            return None
        if not top[0] >= top[1] >= top[2] or (top[rank - 1] != score if rank <= 3 else score > top[2]):
            log(f"The arena page's numbers do not agree: rank {rank}, score {score}, podium {top}")
            return None
        return rank, score, top

    def challenge_rows(self):
        """[(x, y, digits)] of the challenge list's rows that still have their 挑战 (logical px of
        the button; the score as read_digits gives it: "?" for a digit not read, None for no
        number), top to bottom; None when something lies on the list (the buttons are dark)."""
        self.invalidate_shot()
        color, gray = self.shot()
        rows = []
        x1, y1, x2, y2 = (int(round(v * self.sft)) for v in AR["row_score"])
        for cx, cy, _ in find_all_with_path(single_find_map["ZArRowFight"], gray, ROW_TH):
            if any(abs(cy / self.sft - y) < 20 for _, y, _ in rows):
                continue
            cx, cy = int(cx), int(cy)
            patch = gray[max(0, cy - 30):cy + 30, max(0, cx - 30):cx + 30]
            if patch.size and float(patch.mean()) < DIM_BELOW:
                return None
            rows.append((cx / self.sft, cy / self.sft,
                         self.digits(color[max(0, cy + y1):max(0, cy + y2), max(0, cx + x1):max(0, cx + x2)], "list")))
        return sorted(rows, key=lambda r: r[1])

    def list_open(self, gs):
        """The challenge list is on the capture: a row's 挑战, or one of its refresh buttons."""
        return (bool(find_all_with_path(single_find_map["ZArRowFight"], gs, ROW_TH))
                or self.visible("ZArFreeRefresh", gs, REFRESH_TH) or self.visible("ZArPaidRefresh", gs, REFRESH_TH)) \
            and not self.visible("ZArBuyPrompt", gs) and not self.visible("ZArRefreshPrompt", gs)

    def wait_list(self, timeout):
        end = time.monotonic() + timeout
        while True:
            self.invalidate_shot()
            if self.list_open(self.shot()[1]):
                return True
            if time.monotonic() >= end:
                return False
            pause(0.5)

    # ------------------------------------------------------------------ a fight
    def prompt_exact(self, key):
        """The prompt `key` reads exactly its price (PROMPT_TH), on one of PROMPT_LOOKS looks: it
        slides in, and a gift banner or the panel's bubble may cross it for a moment."""
        for look in range(PROMPT_LOOKS):
            if look:
                pause(0.6)
            self.invalidate_shot()
            if self.visible(key, self.shot()[1], PROMPT_TH):
                return True
        return False

    def buy_tickets(self):
        """The ticket prompt is open: 确定 when it reads exactly "是否花费200钻石购买挑战券×3?" and
        the run may still buy, then 恭喜获得 is closed; else 取消. True when tickets were bought."""
        exact = self.prompt_exact("ZArBuyPrompt")
        if not exact:
            log("The ticket prompt does not read 是否花费200钻石购买挑战券×3 (another price?): cancelled, "
                "and no ticket is bought in this run")
            self.keep_page("prompt_differs")
            self.no_buying = True
        elif self.buys >= self.max_buys:
            log(f"No ticket left and the run's {self.max_buys} purchases are made: no fight until the "
                f"tickets are back (every day at 0:00)")
            self.no_buying = True
        if self.no_buying:
            self.press("ZArBuyCancel", "取消 (ticket prompt)", gone="ZArBuyPrompt")
            return False
        log(f"No ticket left: buying 3 for 200 diamonds (purchase {self.buys + 1} of at most {self.max_buys})")
        if not self.press("ZArBuyOk", "确定 (3 tickets for 200 diamonds)", gone="ZArBuyPrompt"):
            log("确定 did not close the ticket prompt (no diamonds left?): no ticket is bought in this run")
            self.no_buying = True
            self.press("ZArBuyCancel", "取消 (ticket prompt)", gone="ZArBuyPrompt")
            return False
        self.buys += 1
        if self.wait_seen(("ZWbReward",), 6) is not None:
            self.press("ZContinueHint", "点击任意处继续", gone="ZWbReward", dy=CONTINUE_TAP_DY)
        return self.wait_list(6)

    def fight(self, x, y, score):
        """Fight the row whose 挑战 is at (x, y): "win", "over" (it ended otherwise), "no ticket",
        or None when the fight did not start."""
        bought = False
        for _ in range(2):
            if not self.click(x, y, 1.0, f"挑战 (the row with {score} points)", force=True):
                return None
            k = self.wait_seen(("ZArBuyPrompt", "ZArSkip"), FIGHT_OPEN_WAIT)
            if k == "ZArSkip":
                return self.finish_fight()
            if k != "ZArBuyPrompt":
                break
            if bought:                      # (one purchase for one fight, whatever became of it)
                log("The ticket prompt came again right after a purchase: cancelled, and no ticket is bought "
                    "in this run any more (look at the tickets and the diamonds)")
                self.keep_page("prompt_again")
                self.no_buying = True
                self.press("ZArBuyCancel", "取消 (ticket prompt)", gone="ZArBuyPrompt")
                return "no ticket"
            if not self.buy_tickets():
                return "no ticket"
            bought = True
        log("挑战 brought neither the fight nor the ticket prompt")
        self.save_debug("no_fight")
        return None

    def finish_fight(self):
        """The fight page is open: the skip button until the result lies on it, then the result is
        closed by a tap beside it. "win" for 战斗胜利, "over" for any other end."""
        self.fights += 1
        end = time.monotonic() + FIGHT_MAX
        skips, result, dark = 0, None, 0
        while time.monotonic() < end:
            self.invalidate_shot()
            gs = self.shot()[1]
            skip = get_center_with_path(single_find_map["ZArSkip"], gs, MATCH_TH)
            if skip is None:
                if self.list_open(gs):
                    break
                pause(0.5)
                continue
            if not self.button_dimmed(gs, skip):
                dark = 0                    # (a dark frame while the page came up was not the result)
                if skips < SKIP_TAPS:
                    skips += 1
                    self.click(skip.x, skip.y, 1.0, "skip (to the fight's end)", force=True)
                else:
                    pause(1.0)
                continue
            if result is None:
                # the result's words come a moment after the dimming: 战斗胜利 on any of the first
                # RESULT_LOOKS dark looks is a win, none of them is another end
                dark += 1
                if self.visible("ZArWin", gs):
                    result = "win"
                    self.wins += 1
                elif dark < RESULT_LOOKS:
                    pause(0.8)
                    continue
                else:
                    result = "over"
                    self.save_debug("not_a_win")
            self.click(skip.x + AR["result_dx"], skip.y + AR["result_dy"], 1.5, "close the fight's result", force=True)
        log(f"Fight {self.fights}: {'won' if result == 'win' else 'ended without 战斗胜利' if result else 'its result was not seen'}")
        return result or "over"

    def refresh(self, paid_left=0):
        """Five other opponents: 免费刷新 when it is offered, else, with `paid_left`, the 刷新 for
        50 diamonds. "free" or "paid" when the list was refreshed; None when it was not, with
        self.refresh_fail saying what went wrong (None: there was just no refresh to be had)."""
        self.refresh_fail = None
        self.invalidate_shot()
        gs = self.shot()[1]
        c = get_center_with_path(single_find_map["ZArFreeRefresh"], gs, REFRESH_TH)
        if c is not None:
            if not self.click(c.x, c.y, 1.5, "免费刷新", force=True):
                self.refresh_fail = "the tap on 免费刷新 may not have reached the device"
                return None
            end = time.monotonic() + 6
            while time.monotonic() < end:       # (the button reads 刷新 from then on)
                self.invalidate_shot()
                if not self.visible("ZArFreeRefresh", self.shot()[1], REFRESH_TH):
                    return "free"
                pause(0.5)
            self.refresh_fail = "免费刷新 is still offered after the tap"
            return None
        if paid_left <= 0 or self.no_paid_refresh:
            return None
        c = get_center_with_path(single_find_map["ZArPaidRefresh"], gs, REFRESH_TH)
        if c is None:
            self.refresh_fail = "neither 免费刷新 nor the 刷新 for 50 diamonds is seen under the list"
            self.save_debug("no_refresh")
            return None
        if not self.click(c.x, c.y, 1.0, "刷新 (50 diamonds)", force=True):
            self.refresh_fail = "the tap on 刷新 may not have reached the device"
            return None
        if self.wait_seen(("ZArRefreshPrompt",), 5) is None:
            self.refresh_fail = "刷新 did not bring its prompt"
            return None
        if not self.prompt_exact("ZArRefreshPrompt"):
            log("The refresh prompt does not read 是否花费50钻石刷新一次 (another price?): cancelled, and no "
                "refresh is bought in this run")
            self.keep_page("prompt_differs")
            self.no_paid_refresh = True
            self.press("ZArBuyCancel", "取消 (refresh prompt)", gone="ZArRefreshPrompt")
            return None
        if not self.press("ZArBuyOk", "确定 (a refresh for 50 diamonds)", gone="ZArRefreshPrompt"):
            log("确定 did not close the refresh prompt (no diamonds left?): no refresh is bought in this run")
            self.no_paid_refresh = True
            self.press("ZArBuyCancel", "取消 (refresh prompt)", gone="ZArRefreshPrompt")
            return None
        self.paid_refreshes += 1
        if self.wait_list(6):
            return "paid"
        self.refresh_fail = "the list is not seen after the refresh that was paid for"
        return None

    # ------------------------------------------------------------------ a round
    @staticmethod
    def span(floor, ceiling):
        return f"from {floor} points on" if ceiling is None else f"{floor} to {ceiling} points"

    def fight_targets(self, floor, ceiling=None):
        """The challenge list is open: fight its rows whose score is `floor` or more, and `ceiling`
        or less when one is given (the ones to fight: targets), the best first. While nobody was fought the list is refreshed
        until one of them is on it (refresh), in one round ROUND_REFRESHES times for diamonds at
        most; after a fight no more: the ranks are read anew first (a row that was fought has no
        挑战 until a refresh). A score with a digit that is not read counts by what it can be at
        the least and at the most (number_bounds): at least `floor`, the row is fought; under
        it at the most, the row is nobody's; else the row may be the one to fight, and the list
        is not refreshed away. What the round came to: "fought", "searching" (refreshed for
        diamonds, nobody yet: the next round goes on) or "blocked" (no ticket and no purchase
        left, no refresh left, a score not read, or a page did not answer)."""
        fights = paid = unread = 0
        while fights < ROUND_FIGHTS and not self.stop_requested:
            rows = self.challenge_rows()
            if rows is None:
                log("Something lies on the challenge list: no fight from here")
                self.save_debug("list_covered")
                break
            log("Challenge list: " + (", ".join(d or "?" for _, _, d in rows) or "no row with 挑战"))
            bounds = [(x, y, d) + number_bounds(d) for x, y, d in rows]
            # (lo, hi: what the score is at the least and at the most; both None: not read at all)
            inside = lambda lo, hi: lo is not None and lo >= floor and (ceiling is None or hi <= ceiling)
            outside = lambda lo, hi: hi is not None and (hi < floor or (ceiling is not None and lo > ceiling))
            targets = sorted((r for r in bounds if inside(r[3], r[4])), key=lambda r: -r[3])
            if not targets and any(not outside(r[3], r[4]) for r in bounds):
                unread += 1
                if unread < UNREAD_LOOKS:
                    pause(1.5)
                    continue
                log("A score of the list is not read far enough to tell (its picture is kept): the list is not "
                    "refreshed away, the row may be the one to fight")
                self.keep_page("list_unread")
                return "fought" if fights else "blocked"
            if targets:
                x, y, score = targets[0][:3]
                result = self.fight(x, y, score)
                if result in (None, "no ticket"):
                    return "fought" if fights else "blocked"
                fights += 1
                if not self.wait_list(8):
                    break
                continue
            if fights:
                break
            how = self.refresh(min(ROUND_REFRESHES - paid, self.max_refreshes - self.paid_refreshes))
            if how is None:
                none_left = self.no_paid_refresh or self.paid_refreshes >= self.max_refreshes
                spent = paid >= ROUND_REFRESHES and not none_left
                log(f"Nobody to fight ({self.span(floor, ceiling)}) is on the list; "
                    + (f"the list was not refreshed: {self.refresh_fail}" if self.refresh_fail
                       else f"the round's {ROUND_REFRESHES} refreshes for diamonds are made" if spent
                       else "no refresh for diamonds is left in this run: the free ones only, every ten minutes"))
                return "searching" if spent and not self.refresh_fail else "blocked"
            paid += how == "paid"
        return "fought" if fights else "blocked"

    def round(self):
        """One look at the arena, with the fights that are due. What it came to: "idle" (no fight
        is due), "fought" / "searching" / "blocked" (fight_targets), or None when a page did not
        open or the arena page was not read."""
        self.rounds += 1
        self.adb_losses = 0
        if not self.to_arena():
            return None
        read = self.standings()
        if read is None:
            pause(1.5)                      # (a gift banner passing over the page: once more)
            read = self.standings()
        if read is None:
            self.save_debug("standings")
            return None
        rank, score, top = read
        due, why = self.due(rank, score, top)
        log(f"Arena: rank {rank} with {score} points; first {top[0]}, second {top[1]}, third {top[2]}: "
            f"{'a fight is due' if due else 'no fight'} ({why})")
        if not due:
            return "idle"
        floor, ceiling, who = self.targets(rank, top)
        log(f"To fight: {who}, rows {self.span(floor, ceiling)}")
        if self.no_buying:
            log("No ticket is bought in this run any more: the list is opened for the tickets that came back")
        if not self.press("ZArFight", "挑战 (the challenge list)", gone="ZArFight"):
            log("The challenge list did not open")
            return None
        if not self.wait_list(6):
            log("The challenge list is not seen")
            self.save_debug("no_list")
            return None
        if self.dry_run:
            rows = self.challenge_rows() or []
            would = [d for _, _, d in rows if d and number_bounds(d)[0] is not None
                     and number_bounds(d)[0] >= floor and (ceiling is None or number_bounds(d)[1] <= ceiling)]
            log("[DRY] challenge list: " + ", ".join(d or "?" for _, _, d in rows)
                + f"; rows {self.span(floor, ceiling)} would be fought: " + (", ".join(would) or "none"))
            self.save_debug("list")
            return "idle"
        return self.fight_targets(floor, ceiling)

    def leave(self):
        """Back to the main page from whatever of the arena is open (step_home). Only called
        while self.inside: on a page the script did not go to itself (a visit of the dice run,
        an unknown page main_page would not leave) nothing is tapped."""
        end = time.monotonic() + 60
        while time.monotonic() < end:
            self.invalidate_shot()
            gs = self.shot()[1]
            if self.visible("ZWbPlay", gs) and not self.visible("ZWbTitle", gs) and not self.visible("ZArSkip", gs):
                self.inside = False
                return True
            if not self.step_home(gs):
                pause(1.0)
        self.save_debug("not_left")
        log("Could not get back to the main page")
        return False

    def run(self):
        """Rounds until a stop (a dry run: one round): the next one at once, without leaving the
        arena, while fights are being made or the one to fight is being looked for; after
        WATCH_POLL seconds on the main page otherwise. The exit status."""
        signal.signal(signal.SIGTERM, self.on_term)
        elsewhere = 0
        fighting = False
        while not self.stop_requested:
            came = None
            try:
                came = self.round()
                if self.inside and (came not in ("fought", "searching") or self.dry_run or self.stop_requested):
                    self.leave()                # (the watch's wait, and a stop, are on the main page)
                elsewhere = 0
            except PlayedElsewhere:
                # the account was logged in on another device: 确定 and the login pages, then the
                # next round, which goes to the main page first
                elsewhere += 1
                if elsewhere > ELSEWHERE_MAX or not self.answer_elsewhere():
                    log("账号在其他设备登录: the run ends here")
                    return 1
                try:
                    self.pass_login()
                except (PlayedElsewhere, AdbLost):
                    pass                        # (the next round meets what is on screen)
                self.inside = False             # (the game started anew: its main page)
            except AdbLost as e:
                log(f"adb: too many taps may not have reached the device (the last one {e}): the round is given up")
            if self.dry_run:
                break
            now = came in ("fought", "searching")
            if now != fighting:
                fighting = now
                log("Fighting: staying in the arena, round after round" if now else
                    f"Watching: a look at the arena every {self.watch} s, the main page in between")
            log(f"Fights so far: {self.fights} ({self.wins} won); diamonds spent: {self.buys * 200 + self.paid_refreshes * 50} "
                f"({self.buys} ticket purchases, {self.paid_refreshes} refreshes)")
            if not self.nap(FIGHT_PAUSE if now else self.watch):
                break
        if self.inside:
            try:
                self.leave()                    # (a stop while fighting: pages are open)
            except (PlayedElsewhere, AdbLost):
                pass
        return 0


def main(args):
    global DEBUG_DIR
    from adb_device import AdbDevice
    from click import use_device
    if args.debug_shots:
        DEBUG_DIR = os.path.join(os.path.dirname(single_find_map["ZBase"]), "debug")
        os.makedirs(DEBUG_DIR, exist_ok=True)
    device = AdbDevice(args.adb)
    use_device(device)                      # before ArenaFight: it keeps pyautogui.screenshot
    time.sleep(args.delay)
    arena = ArenaFight(dry_run=args.dry, max_buys=args.max_buys, lead=args.lead, both_within=args.both,
                       max_refreshes=args.max_refreshes, watch=args.watch)
    try:
        status = arena.run()
    finally:
        device.show_overlay()               # (the panel app's bubble: back at once, not when its hide runs out)
    return 143 if arena.stop_requested else status      # (ended by a SIGTERM, as a kill would)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="打死他: fight the best ranked other of the 星际竞技场 "
                                                 "while we are not the first, or the second is close")
    parser.add_argument("--adb", metavar="SERIAL",
                        help="the Android device, e.g. 127.0.0.1:5555 inside the cloud phone")
    parser.add_argument("--learn", nargs=3, metavar=("FACE", "NUMBER", "FILE"),
                        help="no device: add the digits of a picture of NUMBER (a number the script could not read "
                             "and kept as debug/ar_unread_FACE_*.png; FACE: rank or list) to the digit sheet")
    parser.add_argument("--delay", type=int, default=0, help="seconds to wait before starting")
    parser.add_argument("--dry", action="store_true",
                        help="one round: read the arena page and the challenge list, fight nobody, buy nothing")
    parser.add_argument("--max-buys", type=int, default=MAX_BUYS, metavar="N",
                        help=f"ticket purchases (3 tickets for 200 diamonds) at most in this run (default {MAX_BUYS}; 0: never)")
    parser.add_argument("--max-refreshes", type=int, default=MAX_REFRESHES, metavar="N",
                        help=f"refreshes of the challenge list for 50 diamonds at most in this run "
                             f"(default {MAX_REFRESHES}; 0: only the free ones)")
    parser.add_argument("--lead", type=int, default=LEAD, metavar="POINTS",
                        help=f"as the first, fight while the second is less than this many points behind (default {LEAD})")
    parser.add_argument("--watch", type=int, default=WATCH_POLL, metavar="SECONDS",
                        help=f"while no fight is due: seconds on the main page between two looks at the arena "
                             f"(default {WATCH_POLL}; a few for a test)")
    parser.add_argument("--both", type=int, default=BOTH_WITHIN, metavar="POINTS",
                        help=f"fight the two best ranked others while they are no more than this many points apart, "
                             f"else the best one only (default {BOTH_WITHIN})")
    parser.add_argument("--debug-shots", action="store_true", help="save pages to pics/<platform>/zone/debug/")
    args = parser.parse_args()
    if args.learn:
        face, number, path = args.learn
        if face not in DIGIT_SHEETS:
            parser.error("FACE is rank (the arena page's white numbers) or list (a challenge row's score)")
        added = learn_digits(face, number, path)
        print(f"{path} does not split into the {len(number)} digits of {number}" if added is None else
              f"{added} new digit pictures in {single_find_map[DIGIT_SHEETS[face]]}; it reads {read_digits(cv2.cvtColor(cv2.imread(path), cv2.COLOR_BGR2RGB), face)} now")
        sys.exit(0 if added is not None else 1)
    if not args.adb:
        parser.error("--adb SERIAL is needed (the script runs on a device)")
    sys.exit(main(args))
