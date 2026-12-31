"""World boss (世界BOSS) on an Android device over adb: `boss_fight.py --adb SERIAL [-d]`, the
script behind the 战斗 entries of the cloud phone's panel (cloudphone/).

boss_fight.py's fight (the Windows desktop), on the zone scripts' helpers and on pictures at the
Mac reference scale (pics/mac/zone/wb_*.png, cut on the phone; the pages themselves are in
pics/mac/zone/pages/worldboss/):

    main page      "星际玩法" (bottom left)                 -> the 星际冒险 list
    星际冒险 list  the 世界BOSS row's "立即前往"            -> the boss page
    boss page      "没有任何威胁": the boss is not here (it comes 11:00-13:00 and 19:00-21:00);
                   "挑战" -> the fight
    fight          a board with the boss in the middle. The dice button ("长按自动"; the count of
                   dice under it, 50 a boss): a tap is a throw and a hit. Now and then a throw
                   brings a popup:
                     a notice (冒险星系的帮助 ...)   no button; a tap anywhere closes it
                     a strong hit (美食星系的帮助)   免费 x2, 购买 20 x3, 购买 100 x4 (diamonds)
                   With no dice left the button opens 购买确认 (dice for coupons; one button, the
                   purchase; closed by a tap beside it): the fight is over.
    the gifts      the box at the end of 造成伤害: a tap hands out one gift (恭喜获得, closed by a
                   tap) while the damage is past the next mark; the box is gone with the last
    the way back   回家 (bottom left of the fight) -> the main page; from the boss page and the
                   list, their X

Two modes, as on the desktop:
    default   every strong hit for free, then the gifts, then home
    -d        every strong hit for diamonds, the highest offer (the rightmost 购买); for free
              once a 购买 does not take (no diamonds left), or past --max-buys (counted from
              the start of the script: a run the supervisor starts again counts anew)

Dice are never bought. Every step is checked before the next one, and a throw or a 购买 is
tapped only on the fight page (回家 with the "?" of 基础伤害 beside it, seen under a popup as
well): the main page's dice button is at the same place, the "购买" of its dice popup looks
like a strong hit's, and a visit's page has a 回家 too.

The game's own dice run (自动投掷中) is the user's. On the main page a tap ends it, and the
fight needs the main page: once the fight is over and the main page is back, the dice run is
started again by a long press on the dice button (resume_dice). While it visits another
planet nothing is tapped (回家 there would end the visit early): the visit is waited for, 30
minutes a run at most (reach_main, wait_visit), then the fight is entered; with the visit
still on after that the run ends, the boss not fought, and is not tried again. In a timed slot
with a further task that starts the dice run again itself (the supervisor says so,
IP_SLOT_NEXT), the dice run is left off for that task, and what is owed is written down for it
(DICE_MARK), as for this script when it is started again after an error. The daily routine
(daily_tasks.py) does the same with these; 打死他 and 重启游戏 do not start a dice run again.

`--circle`: the boss of the 星友圈 (星友圈守卫战, "圈Boss"; CircleBoss). Its boss page and its
fight are the world boss's, button for button (the same pictures match, the gift box is at the
same place); only the way in and the way back differ (pictures cb_*.png, pages in
pages/circleboss/):

    main page      "星友圈" (top left)                      -> the 星友圈 page
    星友圈 page    the badge over the lion's head (crossed swords on red) -> the boss page
    the way back   回家 -> the boss page, its X -> the 星友圈 page, its "←" -> the main page
                   (in step_home: a world boss run that finds the game there leaves it too)
"""
import json
import os
import signal
import subprocess
import sys
import tempfile
import time

import cv2

from adb_device import AdbLost
from common import single_find_map
import fixed_places
from fixed_places import find_all_with_path, get_center_with_path
from log_helper import log
from click import current_device
from zone_explore import ZoneExplore, Point, pause, MATCH_TH, MORE_DICE_LAYOUT, _code_version, PlayedElsewhere

# Layout in reference logical px, measured on the phone's pages.
WB = {
    "run_dy": -23.0,                    # the dice button's centre from the middle of its "长按自动"
    "run_place": (246.0, 766.5),        # ... and where that 长按自动 is on the main page (its fixed place)
    "dice": (246.0, 741.0),             # the main page's dice button (running.py's run button), for the taps
                                        # that go by it while something covers its words:
    "guess_tags": ((-94.5, 315.0), (93.5, 315.0), (-94.5, 460.0), (91.5, 446.0)),   # 骇客任务's four tags, from its
                                        # words 猜引力签 破解对方账户 (jx, 2026-12-31: the words at (248.5, 230), the tags'
                                        # labels at (154, 545), (342, 545), (154, 690), (340, 676); a tap on a tag's
                                        # label takes it, one that is wrong gets an X and the next is tried)
    "package_dy": 100.0,                # a spot beside 特惠礼包, this far under it (running.py's way out of PKG)
    "maintenance": (248.0, 409.5),      # 服务器维护中, the words of the server's notice (their fixed place)
    "chess_x": (205.5, -87.0),          # the X of the 棋子招募 offer, from the middle of its title
    "zs_bar_shop": (231.5, 820.0),      # the new 星际探险 map page: 商店 of its bottom bar (where its picture is) ...
    "zs_back": (33.0, 821.0),           # ... its < ...
    "zs_buy_ask": (244.0, 410.0), "zs_buy_cancel": (143.0, 551.0),     # ... the prompt to buy 星际指令 there, and its 取消
    "continue_dy": 60.0,                # ... a gift page there: under its 点击任意处继续
    "zs_map_blank": (245.0, 420.0),     # ... and the map's middle (a popup is closed 40 px right of it, above or below its cell)
    "offer_line": (242.0, 189.5),       # the 特惠礼包 offer page: where its "只能进行一次购买！" is ...
    "offer_blank": (246.0, 842.0),      # ... and a blank spot under its prices (the lowest, 我全都要, ends at 735)
    "zone_back_dx": -28.0, "zone_back_dy": 789.3,   # "<" of the 星际探险 map, from its ZBase icon
    "go_dx": 69.0, "go_dy": 63.0,       # "立即前往" of the 世界BOSS row, from the row's "世界BOSS"
    "gift_dx": -82.0, "gift_dy": -125.0,    # the gift box (the right end of 造成伤害), from the dice button
    "damage_dx": 79.0, "damage_dy": -107.0, "damage_slack": 8.0,    # the "?" of 基础伤害, from 回家
}
# The 星友圈's boss (CircleBoss): its way in, measured on the phone's pages (pages/circleboss/).
CB = {
    "icon_dy": -23.0,                   # 星友圈's icon on the main page, from the middle of its label
    "back_dx": -378.5, "back_dy": -1.0,     # the "←" of the 星友圈 page, from the middle of its 发送
    "badge_dx": -171.5, "badge_dy": -594.0,     # the badge over the lion's head, from the same
    "badge_slack": 30.0,                # the badge's picture counts within this of that place
}
CIRCLE_TH = 0.9             # 星友圈 on the main page counts from this score on: the boss page's 星友圈排名
                            # has the same three characters (0.86)
SEND_BRIGHT = 0.8           # 发送 counts as on top from this share of its picture's brightness on (1.0 on
                            # the plain 星友圈 page, 0.1 under the boss page)
BADGE_LOOKS = 3             # looks for the badge's picture before its place is tapped without it
CIRCLE_STEPS = 6            # looks (and taps) spent on getting from the main page to the 星友圈 page
PAGE_WAIT = 12              # seconds a page is given to open
ABSENT_LOOKS = 10           # a boss that is not there as its hours begin is looked for again this many times ...
ABSENT_WAIT = 60            # ... this many seconds apart, from the main page (jx: 没有任何威胁 at 19:00:39, 19:00:47 and
                            # 19:01:23 on three evenings, the run ended, and the evening's fight was not made; ten
                            # minutes later the boss was there) ...
ABSENT_LATE = 15 * 60       # ... and only while its hours are no older than this: later the page means a boss that is
                            # gone for this time, and the run ends at once as it did (the dice run is off meanwhile,
                            # and a slot's next tasks wait)
MAINT_TH = 0.9              # the server's maintenance notice, its words at their place (0.53 at most on other pages)
RELAUNCH_TIMEOUT = 600      # seconds restart_game.py is given when a run starts the game anew for that notice: more
                            # than its own limits together (the start 300, a login begun at their end 120, the dice 60)
OFFER_TH = 0.9              # the offer page's line of words, at its place (1.0 there; 0.33 at most on other pages)
COUPON_SIZES = (1.0, 0.9)   # the 点券 mark is drawn smaller on some pages (派对礼盒, jx 12-31: 0.86 at 0.9 of its picture,
                            # 0.54 at 1.0; at 0.9 no other saved page scores over 0.74). Not 0.8: at that size the
                            # small 点券 on 超级幸运星's own button passes (0.89)
SALE_X_TH = 0.95            # the X of a thing for sale: only the two looks it was cut from (1.00; the X of many
                            # other pages scores 0.75 to 0.86 on them, 一键合成's 0.96 on one, which is why the mark
                            # is asked first and the X has to stand over it)
SALE_X_OVER = 40.0          # ... px the X stands higher than the mark, at the least, and right of it
COUPON_TH = 0.8             # the 点券 mark on a price (1.0 on 启明探索礼, 0.96 on 特惠礼包, 0.85 on 棋子招募; 0.46 at most elsewhere)
OFFER_WHAT = "beside the 特惠礼包 offer (the blank under its prices: nothing is bought)"
SALE_WHAT = "the blank part of a page with a thing for sale (点券 on its price; nothing is bought)"
DICE_GUARD = 600            # seconds a dice run that was just started is looked at, on a day whose 特惠礼包 offer was
                            # not dealt with yet: it comes once a day, at no fixed time but within ten minutes
                            # (the user's words, 2026-12-30; that night 38 s after the press), and stops the run
DICE_GUARD_AFTER = 20       # ... and once the day's offer is done with: only that the press held
DICE_GUARD_POLL = 8         # seconds from one of those looks to the next
DICE_GUARD_PRESSES = 8      # presses on the dice button within one such watch (a visit ends the run as well)
OFFER_MARK = os.path.join(tempfile.gettempdir(), "ip_offer_day.json")   # {"day": the game's day whose offer is done with}
RUN_FAINT_TH = 0.6          # 长按自动 on a faint dice button, at its place (0.70 there; 0.36 at most for anything else)
FAINT_HOLD = 2.5            # seconds of looks in a row the button has to stay faint to count as that: 长按自动 also
                            # passes through these scores for a moment as it fades in after a dice run was stopped
FAINT_RESUME = 6.0          # ... and before a dice run that is owed is given up for it (dice just collected show late)
MAIN_PAGE_STEPS = 14        # looks (and taps) spent on getting to the main page (four of them for the dice
                            # board's little game, when a dice run was ended as it came)
ENTER_STEPS = 6             # looks (and taps) spent on the boss page before the fight is on
FIGHT_MAX = 20 * 60         # seconds one fight may take
THROW_GAP = 1.5             # seconds after a tap on the dice button (a throw and its hit) before the next look
LOST_LOOKS = 20             # looks in a row without the fight page: not in the fight any more
OFFER_ROW = 20              # a strong hit's "购买" stands within this many px of its 免费's height
ODD_LOOKS = 5               # looks in a row with a "购买" that is no strong hit's: the fight stops
UNPAID_LOOKS = 2            # (-d) further looks for the 购买 beside a 免费 (the popup may still be coming in)
POPUP_GONE_WAIT = 3.0       # seconds a strong hit's popup is given to close after the tap on its button
BUY_TRIES = 2               # taps on a 购买 that leave its popup open: the strong hits are free from then on
POPUP_TRIES = 8             # taps on a 免费 that leave its popup open: the fight stops
FREE_BELOW_DY = 33.0        # a blank spot of the strong hit's popup under its 免费 (the desktop script taps it
                            # before the button)
FREE_HOLD_MS = 500          # the longer press on a 免费 that took no tap
KEPT_SHOTS = 4              # pictures of each kind in KEPT that are kept without --debug-shots (the newest)
# save_debug's names that are kept in any case: what they show cannot be looked at afterwards
KEPT = ("not_main", "not_left", "popup_stuck", "free_no_effect", "unknown_popup", "odd_buy", "fight_lost",
        "not_the_fight")
DIM_BELOW = 110             # mean grey of the dice button's "长按自动": 181 on the plain fight page, 39
                            # under a popup's dimming
DIM_LOOKS = 6               # looks in a row with a popup that a tap does not close: the fight stops
ADB_LOSSES_MAX = 10         # taps adb may lose in one run (AdbLost) before the run gives up
VISIT_WAIT = 30 * 60        # seconds a visit of the dice run to another planet is waited for, without a tap
VISIT_POLL = 15             # (a visit is never ended early), with a look every VISIT_POLL s
DICE_HOLD_MS = 1500         # a press this long on the main page's dice button starts the game's own dice run
DICE_RESUME_TRIES = 3       # such presses at most for the dice run that this run ended (resume_dice),
DICE_RESUME_WAIT = 5        # seconds a press is given to show 自动投掷中,
DICE_RESUME_TIME = 60       # and seconds in all, the waits for the plain main page with 长按自动 among them
MAIN_BRIGHT = 0.8           # 星际玩法 is the plain main page's from this share of its picture's brightness on
GAME_TH = 0.9               # the little game's hint and its 停 (1.00 on its page; 停 0.98 under its 恭喜获得,
GAME_BRIGHT = 0.8           # at 0.22 of its picture's brightness: it is tapped only from this share on)
GAME_WAIT = 10              # seconds the little game is looked at before its first tap: a dice run that is on
                            # plays its game by itself in that time, and is not to be ended by a tap of ours
GAME_TIME = 90              # seconds main_page gives the little game in all (its looks are not the page's steps)
RUN_TH = 0.8                # running.py's own score for its pictures (find_button)
REPLACE_TH = 0.9            # ... but 替换 is a yellow button with two characters: other pages' buttons reach 0.73
                            # (生命树's), so it counts from here on and only with 星际玩法 seen under it
GAME_GAP = 5                # seconds without a look that shows it, after which a game or an event is a new one
# The dice run that a script ended and has not started again yet is written down here, for the process
# that comes next: the slot's next task (the supervisor names its script in IP_SLOT_NEXT; one of RESUMERS
# starts the dice run again itself, so this one leaves that to it), or this script started again after an
# error. A mark older than DICE_MARK_AGE is nobody's: the dice run is the user's again by then.
DICE_MARK = os.path.join(tempfile.gettempdir(), "ip_dice_run.json")
DICE_MARK_AGE = 300         # seconds from the end of the process that wrote the mark to the start of the next
RESUMERS = ("boss_fight.py", "daily_tasks.py", "restart_game.py")   # the scripts whose runs end with resume_dice
ELSEWHERE_MAX = 3           # times a run logs in again after 账号在其他设备登录 before it gives up
GIFTS_MAX = 60              # gifts taken at most after one fight
LEAVE_WAIT = 60             # seconds spent on getting back to the main page
BOSS_PAGE_KEYS = ("ZWbIdle", "ZWbChallenge")    # what the boss page shows (see boss_page)
OK_TH = 0.9                 # 好的 (see boss_page) counts from this score on: 挑战 scores 0.77 on its picture
# pages a tap on the dice button's place, or on a "购买", must never go to: the main page (its
# dice button is where the fight's is; the "购买" of its dice popup looks like an offer's)
NOT_THE_FIGHT = ("ZMoreDice", "ZWbPlay", "ZWbTitle", "ZWbIdle", "ZExplore")
DEBUG_DIR = None            # --debug-shots: the page at every step, to pics/<platform>/zone/debug/


def dice_mark(now=None):
    """A dice run is owed to the user by the process before this one (see DICE_MARK)."""
    try:
        with open(DICE_MARK, encoding="utf-8") as f:
            at = float(json.load(f)["at"])
    except (OSError, ValueError, KeyError, TypeError):
        return False
    return 0 <= (time.time() if now is None else now) - at <= DICE_MARK_AGE


def offer_done():
    """The day's 特惠礼包 offer is done with (OFFER_MARK): a script closed it, or looked at a dice
    run for DICE_GUARD without it coming (the user closed it, or it does not come today)."""
    try:
        with open(OFFER_MARK, encoding="utf-8") as f:
            return json.load(f)["day"] == time.strftime("%Y-%m-%d", time.gmtime(time.time() + 8 * 3600))
    except (OSError, ValueError, KeyError, TypeError):
        return False


def set_offer_done():
    try:
        with open(OFFER_MARK, "w", encoding="utf-8") as f:
            json.dump({"day": time.strftime("%Y-%m-%d", time.gmtime(time.time() + 8 * 3600))}, f)
    except OSError as e:
        log(f"The day's offer could not be written down as done with ({e}): the next dice run is looked at as long again")


def set_dice_mark(owed):
    """Write the mark down as of now, or take it away. A mark that cannot be written is one
    dice run not started again: said, not an error."""
    try:
        if owed:
            with open(DICE_MARK, "w", encoding="utf-8") as f:
                json.dump({"at": time.time()}, f)
        elif os.path.exists(DICE_MARK):
            os.remove(DICE_MARK)
    except OSError as e:
        log(f"The dice run's mark could not be {'written' if owed else 'removed'} ({e})")


class WorldBoss(ZoneExplore):
    faint_since = None              # (settled_faint: since when the looks show the dice button faint)
    sale_of = sale = None           # (sale_blank: the capture it was asked of last, and its answer)
    sale_mark = False
    down = relaunched = False       # (服务器维护中 is on the screen; the game was started anew for it: once a run)
    # what 没有任何威胁 on the boss page means for this boss
    ABSENT = "The boss is not here now (没有任何威胁): it comes 11:00-13:00 and 19:00-21:00"
    HOURS = ((11, 13), (19, 21))    # when it is there, by Beijing's clock: one that is absent as they begin is looked for again
    absent = False                  # the boss page said 没有任何威胁 on this run's last look
    # (also for a subclass with an __init__ of its own, arena_fight.ArenaFight: step_home and
    # main_page use them)
    frees = 0                       # strong hits taken for free
    home_frees = 0                  # taps of step_home on a 免费 that left its popup open
    visit_seen = False              # main_page stopped at a visit of the dice run: no picture is kept of that
    dice_was_on = False             # the game's dice run was on and this run ended it, or it was on during a
                                    # visit this run waited for (the game ends it with the visit): resume_dice
    visit_end = None                # until when this run waits for visits of the dice run (wait_visit)
    resumes = True                  # this script's runs end with resume_dice (not 打死他, not 重启游戏)
    ground = None                   # the board seen last: "visit" or "main" (the little game covers the whole
                                    # page: under it the two cannot be told apart; see play_game)
    game_seen = None                # since when (monotonic) the little game has been on the looks in a row,
    game_kind = None                # whether that is the game ("game") or another thing a throw left ("event"),
    game_last = 0.0                 # when it was on a look last, and how many taps it has had (one a look)
    game_taps = 0
    event_of = None                 # the capture board_event answered last, and its answer (main_page and
    event = None                    # step_home both ask about a page that is not known)
    run_ended_here = False          # this run ended a dice run and has not started one since: a little game
                                    # that is open is nobody's (no GAME_WAIT for it)
    mark_read = False               # the mark of the process before this one was looked at (reach_main)

    def __init__(self, diamond=False, dry_run=False, max_buys=None):
        super().__init__(dry_run=dry_run)
        self.diamond = diamond
        self.max_buys = max_buys        # --max-buys: diamond hits bought at most (None: no limit of ours)
        self.attack = None              # the dice button: the main page's once that page was reached (pages
                                        # may be open from then on), the fight's once the fight is on
        self.status = 1                 # the exit status of a run that did not get to the fight (see enter)
        self.throws = self.frees = self.buys = self.gifts = 0
        self.no_buying = False          # (-d) a 购买 did not take: the strong hits are free from then on
        self.adb_losses = 0             # taps that may not have reached the device (see click)
        log(f"{type(self).__name__} ready: {'diamonds, the highest offer' if diamond else 'free hits only'}"
            f"{', dry run' if dry_run else ''} (code={_code_version()})")

    # ------------------------------------------------------------------ stop / idle
    def on_term(self, signum, frame):
        first = not self.stop_requested
        self.stop_requested = True
        if first:
            log("Stop requested: leaving the boss after the tap in hand")

    def click(self, x, y, delay=1.0, what="", force=False):
        """ZoneExplore.click; False for a tap that may not have reached the device (AdbLost: adb
        answers again by then). It is not repeated here: every loop of this script looks at the
        screen again before its next tap. Past ADB_LOSSES_MAX of them the error goes on up."""
        return self.touch(lambda: super(WorldBoss, self).click(x, y, delay, what, force), delay, what)

    def touch(self, send, delay, what):
        """Run `send` (a tap or a press); a lost one is counted and said as click's."""
        fixed_places.acted()                # (the page may be another one from here on)
        try:
            send()
            return True
        except AdbLost as e:
            self.adb_losses += 1
            log(f"adb: the tap on {what or 'the screen'} {e}")
            if self.adb_losses > ADB_LOSSES_MAX:
                raise
            pause(delay)
            return False

    def press_hold(self, x, y, ms, delay, what):
        """A press of `ms` at the reference point (x, y): one touch that does not move."""
        def send():
            current_device().tap(*self.to_real(x, y), hold_ms=ms)
            self.invalidate_shot()
            pause(delay)
        return self.touch(send, delay, what)

    def visible(self, key, gs, th=MATCH_TH):
        """(ZoneExplore.visible) The picture `key` is on the capture: checked at its fixed place
        when it has one (fixed_places: the user's rule for the fights and the daily tasks)."""
        return fixed_places.single_find_with_path(single_find_map[key], gs, th)

    def save_debug(self, name):
        """The page as it is, to the debug folder: with --debug-shots every one; without it
        those of KEPT (of each kind the newest KEPT_SHOTS stay): a fight that stops on a page
        the script cannot deal with leaves nothing else to tell what the page was."""
        if not DEBUG_DIR and name not in KEPT:
            return
        folder = DEBUG_DIR or os.path.join(os.path.dirname(single_find_map["ZBase"]), "debug")
        try:
            os.makedirs(folder, exist_ok=True)
            self.invalidate_shot()
            # (kept ones: the year first, so that the names sort by time over a new year too)
            stamp = time.strftime("%H%M%S" if DEBUG_DIR else "%Y%m%d_%H%M%S")
            path = os.path.join(folder, f"{stamp}_wb_{name}.png" if DEBUG_DIR else f"kept_{stamp}_wb_{name}.png")
            if not cv2.imwrite(path, cv2.cvtColor(self.shot()[0], cv2.COLOR_RGB2BGR)):
                log(f"Debug shot not saved: {path} could not be written")
                return
            log(f"Debug shot saved: {path}")
            if not DEBUG_DIR:
                same = sorted(f for f in os.listdir(folder) if f.startswith("kept_") and f.endswith(f"_wb_{name}.png"))
                for old in same[:-KEPT_SHOTS]:
                    os.remove(os.path.join(folder, old))
        except (OSError, cv2.error) as e:
            log(f"Debug shot not saved ({e})")

    # ------------------------------------------------------------------ the way in
    def find_attack_button(self, gs):
        """The dice button on the main page (capture `gs`); the fight's attack button is at the
        same place."""
        c = get_center_with_path(single_find_map["ZWbRun"], gs, MATCH_TH)
        return None if c is None else Point(c.x, c.y + WB["run_dy"])

    def faint_dice_button(self, gs):
        """The main page's dice button while it is faint: with fewer dice left than one throw
        takes (4 dice at ×5: jx 2026-12-29) the button and its 长按自动 are pale, and the words
        score 0.70 where they score 0.99 otherwise. The dice are at rest all the same, and that
        is just the state a run finds that comes to collect dice: without this the main page
        was not known ("Not on the game's main page", every step failed). Checked at the
        words' fixed place only, from RUN_FAINT_TH on: 自动中 of a dice run and every other page
        seen score 0.36 at most there. A long press on it starts nothing."""
        c = fixed_places.picture_at("ZWbRun", gs, WB["run_place"], RUN_FAINT_TH)
        return None if c is None else Point(c.x, c.y + WB["run_dy"])

    def settled_faint(self, gs, hold=None):
        """faint_dice_button once the looks have shown it faint for `hold` seconds without a
        break (FAINT_HOLD): one look is no proof, the words fade in through the same scores
        after a dice run was stopped or a little game was played, and are bright a second
        later. None until then, and whenever a look shows no faint button."""
        c = self.faint_dice_button(gs)
        if c is None:
            self.faint_since = None
            return None
        now = time.monotonic()
        if self.faint_since is None:
            self.faint_since = now
        return c if now - self.faint_since >= (FAINT_HOLD if hold is None else hold) else None

    def in_fight(self, gs):
        """The boss fight's page is on the capture `gs`, with or without a popup on it: 回家, and
        the "?" of 基础伤害 at its place beside it (回家 alone is on a visit's page too)."""
        home = get_center_with_path(single_find_map["ZWbHome"], gs, MATCH_TH)
        if home is None:
            return False
        x, y, slack = home.x + WB["damage_dx"], home.y + WB["damage_dy"], WB["damage_slack"]
        return any(abs(cx / self.sft - x) <= slack and abs(cy / self.sft - y) <= slack
                   for cx, cy, _ in find_all_with_path(single_find_map["ZWbDamage"], gs, MATCH_TH))

    def visiting(self, gs):
        """A visit to another planet is on the capture `gs` (the dice run goes on such visits by
        itself): 回家, which the fight has too, without the fight's "?" and without the main
        page's 星际玩法. Nothing is tapped there: 回家 asks whether to end the visit early, which
        costs the rest of it, and its dice run is the user's."""
        return self.visible("ZWbHome", gs) and not self.in_fight(gs) and not self.visible("ZWbPlay", gs)

    def maintenance(self, gs):
        """提示: 服务器维护中 is on the capture `gs`: the server's notice, over whatever page was open
        when the maintenance began (jx 2026-12-30 11:01: over a visit of the dice run, whose 回家
        shows through it: three tasks in a row waited their 30 minutes for "the visit" to end).
        The game as it stands is dead: nothing under the notice is the user's to wait for."""
        return fixed_places.picture_at("ZMaintenance", gs, WB["maintenance"], MAINT_TH) is not None

    def dice_under(self, gs):
        """The page under the maintenance notice shows that a dice run was on when it came: a
        visit's 回家 (only a dice run goes on visits) or 自动投掷中; both show through the notice.
        Only then is a dice run started again on the new game: one that the user had off stays
        off."""
        return self.visible("ZWbHome", gs) or self.visible("ZAutoThrowing", gs)

    def relaunch(self):
        """The maintenance notice is on the screen: only a game that is started anew tells whether
        the maintenance is over. restart_game.py is run for that, once a run and as a process
        of its own (it knows the game's start and its login pages); True when the new game's
        main page came, and the run goes on from there with nothing kept of the old game's
        board. A stop is passed on to it. Not in a dry run."""
        if self.relaunched or self.dry_run or self.stop_requested:
            return False
        self.relaunched = True
        log("服务器维护中: the game is started anew once (restart_game.py), to see whether the maintenance is over")
        script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "restart_game.py")
        code = None
        try:
            child = subprocess.Popen([sys.executable, script, "--adb", current_device().serial],
                                     env=dict(os.environ, IP_SLOT_NEXT="daily_tasks.py"))    # (the dice run: this run's)
            end, told = time.monotonic() + RELAUNCH_TIMEOUT, False
            while code is None:
                try:
                    code = child.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    if (self.stop_requested or time.monotonic() >= end) and not told:
                        child.terminate()   # (its own stop: it ends after the step in hand, as this run does)
                        told, end = True, time.monotonic() + 60
                    elif told and time.monotonic() >= end:
                        child.kill()
        except (OSError, AttributeError) as e:
            log(f"The game could not be started anew ({type(e).__name__}: {e})")
            return False
        self.invalidate_shot()
        self.ground = self.game_seen = self.game_kind = self.faint_since = None     # (the old game's board is gone)
        self.run_ended_here = False
        if self.stop_requested:
            return False
        if code != 0 and not self.plain_main(self.shot()[1]):
            log("服务器维护中: the new game did not come to its main page (the maintenance is not over, or the game "
                "wants an update): nothing is done in this run")
            return False
        self.down = False
        return True

    def main_page(self):
        """Get to the game's main page with the dice at rest: from the main page itself (a dice
        popup closed, a dice run stopped: a tap ends it), from the 星际探险 map or a fortress
        page (their "<"), from a fight left open (回家), from the 星际冒险 list or the boss page
        (their X). False when the page on screen is none of these, or a visit (see visiting)."""
        steps, game_end = 0, None
        while steps < MAIN_PAGE_STEPS:
            self.invalidate_shot()
            gs = self.shot()[1]
            if self.maintenance(gs):
                if not self.down:
                    log("服务器维护中: the server's maintenance notice is on the screen; the game as it stands is dead")
                if self.dice_under(gs) and not self.dry_run:
                    self.owe_dice()         # (a dice run was on when it came: started again on the new game)
                self.down = True
                return False
            if self.visiting(gs):
                log("The dice run is visiting another planet: nothing is tapped there (a visit is not ended early)")
                self.visit_seen = True
                self.ground = "visit"
                if self.visible("ZAutoThrowing", gs):
                    self.owe_dice()         # (the game ends the dice run with the visit: see wait_visit)
                return False
            played = self.play_game(gs)     # (before the main page's own signs: nothing shows through it)
            if played == "visit":
                log("The dice board's little game is open on a visit: it is the dice run's, nothing is tapped")
                self.visit_seen = True
                return False
            if played is not None:
                game_end = game_end or time.monotonic() + GAME_TIME
                if time.monotonic() < game_end:
                    continue
            steps += 1
            # (what lies on top first: the 星际玩法 label shows through a popup's dimming)
            k = self.seen("ZAutoThrowing", "ZMoreDice", "ZExplore", "ZFortressBack", "ZWbPlay", gs=gs)
            if k == "ZAutoThrowing":
                self.ground = "main"        # (no visit: that was asked first)
                self.stop_dice_run("ZWbPlay")   # (by taps on 星际玩法, never on the board: see there)
            elif k == "ZMoreDice":
                c = get_center_with_path(single_find_map[k], gs, MATCH_TH)
                self.click(c.x + MORE_DICE_LAYOUT["close_dx"], c.y + MORE_DICE_LAYOUT["close_dy"], 1.5,
                           "close dice popup", force=True)
            elif k == "ZExplore" and fixed_places.picture_at("ZZsBarShop", gs, WB["zs_bar_shop"], OFFER_TH) is not None:
                # (the map of the game's 8.0.0: the old map's picture is found on it, its ways are not its own.
                # Its < leads back; under a cell's popup, known by 探索, a tap on the map first; under anything
                # else nothing is tapped)
                c = fixed_places.picture_at("ZZsBarShop", gs, WB["zs_bar_shop"], OFFER_TH)
                if self.shine("ZZsBarShop", gs, c) >= MAIN_BRIGHT:
                    log("On the 星际探险 map: back to the main page")
                    self.click(*WB["zs_back"], 2.0, "< (leave 星际探险)", force=True)
                    self.wait_for("ZWbPlay", PAGE_WAIT)
                elif get_center_with_path(single_find_map["ZContinueHint"], gs, MATCH_TH) is not None:
                    # (a gift page over the map, 恭喜获得 with 点击任意处继续: the 星际指令 that were bought, jx 2026-12-30,
                    # left open by a run that was stopped there; no way to the main page knew it)
                    at = get_center_with_path(single_find_map["ZContinueHint"], gs, MATCH_TH)
                    self.click(at.x, at.y + WB["continue_dy"], 1.5, "点击任意处继续 (a gift page over the 星际探险 map)", force=True)
                elif fixed_places.picture_at("ZZsBuyAsk", gs, WB["zs_buy_ask"], OFFER_TH) is not None:
                    # (是否花费150幻想币购买星际指令×5? left open by the map script: 取消; nothing is bought on the way home)
                    self.click(*WB["zs_buy_cancel"], 1.5, "取消 (the prompt to buy 星际指令)", force=True)
                elif self.sale_blank(gs, None) is not None:
                    # (a thing for sale that the game put over the map by itself: closed by its 点击空白处关闭)
                    at = self.sale_blank(gs, None)
                    self.click(at.x, at.y, 1.5, SALE_WHAT, force=True)
                elif (get_center_with_path(single_find_map["ZZsExplore"], gs, OFFER_TH) is not None
                      and self.shine("ZZsExplore", gs, get_center_with_path(single_find_map["ZZsExplore"], gs, OFFER_TH)) >= MAIN_BRIGHT):
                    # (a cell's popup as the top thing: under a prompt of the game's its 探索 is dimmed, and gets no
                    # tap. A tap on the popup's own cell, left of its 探索, keeps it open: a spot well above or below)
                    at = get_center_with_path(single_find_map["ZZsExplore"], gs, OFFER_TH)
                    self.click(WB["zs_map_blank"][0] + 40, at.y + 190 if at.y < 430 else at.y - 190, 1.5, "the map (closes a cell's popup)", force=True)
                else:
                    pause(1.0)
            elif k == "ZExplore":
                base = self.anchor("ZBase", gs)
                if not self.on_map():
                    self.close_popup()
                elif base is not None:
                    log("On the 星际探险 map: back to the main page")
                    self.click(base.x + WB["zone_back_dx"], base.y + WB["zone_back_dy"], 2.0, "< (leave 星际探险)",
                               force=True)
                    self.wait_for("ZWbPlay", PAGE_WAIT)
                else:
                    pause(1.0)
            elif k == "ZFortressBack":
                self.press("ZFortressBack", "< (leave the fortress)", appears="ZExplore")
            elif k == "ZWbPlay":
                self.ground = "main"
                # (something lies on the main page: one of the things a throw leaves open, if it is that)
                if not self.plain_main(gs) and self.play_game(gs, events=True) is not None:
                    game_end = game_end or time.monotonic() + GAME_TIME
                    if time.monotonic() < game_end:
                        steps -= 1          # (its looks and taps are not the page's steps)
                    continue
                self.attack = self.find_attack_button(gs)
                if self.attack is not None:
                    self.faint_since = None
                    return True
                self.attack = self.settled_faint(gs)
                if self.attack is not None:
                    return True
                pause(1.0)                  # (the dice button is not at rest yet)
            else:
                # (a page that is not known: one of the things a throw leaves open, if it is that)
                played = self.play_game(gs, events=True)
                if played == "visit":
                    log("Something a throw left open lies on a visit's board: it is the dice run's, nothing is tapped")
                    self.visit_seen = True
                    return False
                if played is not None:
                    game_end = game_end or time.monotonic() + GAME_TIME
                    if time.monotonic() < game_end:
                        steps -= 1
                    continue
                if not self.step_home(gs):  # (a fight an earlier run was cut off in, the list, the boss page)
                    pause(1.0)
        return False

    def reach_main(self):
        """main_page, with a visit of the dice run waited for (wait_visit) instead of given up
        on: the boss's hours are long, a visit is minutes."""
        if self.resumes and not self.mark_read:
            self.mark_read = True
            if dice_mark():
                log("The dice run was ended by the run before this one and is still off: started again after this one")
                self.dice_was_on = True
        while True:
            self.visit_seen = self.down = False
            if self.main_page():
                return True
            if not self.down and self.visit_seen and self.wait_visit():
                continue                    # (the main page is back, a dice run on it is ended next)
            if self.down and self.relaunch():
                continue                    # (the maintenance is over: the new game's main page)
            return False

    def owe_dice(self):
        """The user's dice run was on and is off through this run (or will be, with its visit):
        kept, and written down for the process after this one (DICE_MARK) by the scripts that
        start it again."""
        self.dice_was_on = True
        if self.resumes:
            set_dice_mark(True)

    def dice_settled(self):
        """Nothing is owed any more: the dice run is on again, or is not to be started."""
        self.dice_was_on = False
        if self.resumes:
            set_dice_mark(False)

    def hand_on_dice(self):
        """(as a run ends) A dice run that is still owed is the next process's: the mark as of
        now, for the slot's next task or for this script started again after an error."""
        if self.dice_was_on and self.resumes:
            set_dice_mark(True)

    def wait_visit(self):
        """The dice run is visiting another planet (visiting). The visit is the user's and is
        never ended early (回家 there asks for that), so it is waited for without a tap, a look
        every VISIT_POLL s, until the main page is back: 星际玩法 on two looks in a row (a page
        without 回家 is no sign of that: a gift may lie on the visit). It comes back by itself
        once the visit's throws are made. VISIT_WAIT for all the visits of a run together; True
        when the main page is back. The game ends the dice run with the visit (jx, 2026-12-27:
        the main page came back with the dice at rest, twice), so a dice run that is on during
        the visit is kept as one to start again, like one this run ended (resume_dice)."""
        if self.visit_end is None:
            self.visit_end = time.monotonic() + VISIT_WAIT
        end = self.visit_end
        if time.monotonic() >= end:
            return False
        log(f"The visit is waited for, without a tap ({max(1, round((end - time.monotonic()) / 60))} min at most)")
        while time.monotonic() < end:
            self.invalidate_shot()
            gs = self.shot()[1]
            if self.maintenance(gs):
                log("服务器维护中 came up over the visit: the game as it stands is dead, the visit is not waited for")
                if not self.dry_run:
                    self.owe_dice()         # (a visit: the dice run was on)
                self.down = True
                return False
            if self.visiting(gs):
                self.ground = "visit"
                if self.visible("ZAutoThrowing", gs):
                    self.owe_dice()
            elif self.visible("ZWbPlay", gs):
                pause(2.0)
                self.invalidate_shot()
                if self.visible("ZWbPlay", self.shot()[1]):
                    log("The visit is over: the main page is back")
                    self.ground = "main"
                    return True
                continue
            elif self.play_game(gs, events=True) == "tap":
                continue                    # (the 特惠礼包 offer over the visit: only that is tapped there, see play_game)
            if not self.nap(VISIT_POLL):
                break
        if not self.stop_requested:
            log("The visit did not end in that time: nothing was tapped")
        return False

    def stop_dice_run(self, key="ZStarExplore"):
        """ZoneExplore's. A dice run that is on is the user's: that this run ended it is kept,
        for the scripts that start it again once their work is done (resume_dice: the boss
        fights, the daily routine). Kept only once the run is off with no 更多骰子 on the page:
        one that ends by itself for want of dice, its words still fading when this is called,
        is not this run's to start again."""
        self.invalidate_shot()
        gs = self.shot()[1]
        on = self.visible("ZAutoThrowing", gs) and not self.visible("ZMoreDice", gs)
        stopped = super().stop_dice_run(key)
        if on and stopped:
            pause(1.0)                      # (the popup of a run that ran out comes a moment after its words go)
            self.invalidate_shot()
            if not self.visible("ZMoreDice", self.shot()[1]):
                self.owe_dice()
                self.run_ended_here = True
        return stopped

    def shine(self, key, gs, c):
        """How bright the picture `key` found at `c` is on the capture, as a share of the
        picture's own brightness (1.0: as it was cut; a popup dims what lies under it, and a
        picture is found whatever the dimming)."""
        picture = fixed_places.picture(single_find_map[key])
        h, wd = picture.shape
        x, y = max(0, int(c.x * self.sft - wd / 2)), max(0, int(c.y * self.sft - h / 2))
        patch = gs[y:y + h, x:x + wd]
        return float(patch.mean()) / max(1.0, float(picture.mean())) if patch.size else 0.0

    def plain_main(self, gs):
        """The game's main page with nothing on it (capture `gs`): 星际玩法 as bright as its
        picture, without the 星际冒险 list and without a dice run's words."""
        play = get_center_with_path(single_find_map["ZWbPlay"], gs, MATCH_TH)
        if play is None or self.visible("ZWbTitle", gs) or self.visible("ZAutoThrowing", gs):
            return False
        return self.shine("ZWbPlay", gs, play) >= MAIN_BRIGHT

    def dice_game(self, gs):
        """The dice board's little game on the capture `gs` (帮我整理下仓库吧: three reels, a
        tap on 停 stops one, then 恭喜获得 with the dice it paid): (where to tap, what it is),
        or None. A throw brings it; the dice run plays it by itself, but when a script ends the
        dice run as it comes, it stays open over the main page and nothing else can be reached
        (jx, 2026-12-27: two fights ended at it, "Not on the game's main page"). Its page is
        known by its hint line; under its 恭喜获得 the hint is covered and 停 is dark."""
        stop = get_center_with_path(single_find_map["ZDiceGameStop"], gs, GAME_TH)
        if stop is None:
            return None
        if self.shine("ZDiceGameStop", gs, stop) >= GAME_BRIGHT:
            return (stop, "停 (the dice board's little game)") if self.visible("ZDiceGameHint", gs, GAME_TH) else None
        got = get_center_with_path(single_find_map["ZWbReward"], gs, MATCH_TH)
        return None if got is None else (got, "恭喜获得 (the little game's, close)")

    def board_event(self, gs):
        """What else a throw of the dice can leave open over the main page (capture `gs`):
        ([where to tap, in turn], what it is), or None. These are the cases of running.py, the
        desktop's dice runner, which throws by taps and so meets them all, each with that
        script's own picture and its own way out (the user: "running 里面有很多跑的 case
        handling"; its other answer to anything on the board, a tap on the run button, is what
        the little game's 停 gets, which stands at that button's place):
            骇客任务 (猜引力签)   its tags, one a look (its guess() tapped beside the dice button)
            替换                 the button itself
            一键感谢             the popup's X (the gift is not thanked for by this)
            特惠礼包             a tap under the dice button, beside the popup: nothing is bought
            请求次数过多          确定
        Not among them: its 确定 on anything else (here a 确定 is tapped only on a prompt that is
        known), 真人检测 (it has no answer to that either), the 棋子 pages (no pictures at this
        scale) and the friend list of a visit (the game's own dice run visits by itself). None
        of these pages was seen on the phone when this was written (2026-12-27). Where there
        are two places, play_game taps one a look, in turn: the first may close the page, and
        the second would land on the board. 替换 has no words around it to go by: it counts
        only as a close match with 星际玩法 seen under it (a popup over the main page)."""
        if self.event_of is gs:
            return self.event
        self.event_of, self.event = gs, self.board_event_on(gs)
        return self.event

    def sale_blank(self, gs, default):
        """Where a tap closes a thing for sale that the game put over the page by itself, or None
        when there is none. The user's rule (2026-12-30, after 启明探索礼's 里程5千万礼包 came up
        over the 星际探险 map in the middle of a drag: "这是一次性的，但是以后会有不同的，让脚本
        看到有点卷标识的就点空白处"): such a thing is known by the 点券 mark on its price, whatever
        it is called (at any of the sizes the mark is drawn in), and left by a tap on the
        blank part of the page, or by its X where it has no blank part that says so; its price
        is never tapped. The blank part is where its 点击空白处关闭 stands when it shows that (those words
        are written on it: under 启明探索礼, under 探索手册, whose 补给礼包 has such prices), else
        at `default` (None: only a page that says so itself counts; the fights' own 购买确认
        carries the mark too, and is the fights' to close)."""
        if self.sale_of is gs:
            return self.sale if self.sale is not None or default is None or not self.sale_mark else Point(*default)
        mark = self.coupon_mark(gs)
        self.sale_of, self.sale, self.sale_mark = gs, None, mark is not None
        if mark is None:
            return None
        hint = get_center_with_path(single_find_map["ZCloseHint"], gs, MATCH_TH)
        if hint is not None:
            self.sale = Point(hint.x, hint.y)
            return self.sale
        # no such words on it (派对礼盒, jx 2026-12-31 02:15: it came over a dice run that had just been started,
        # no way home knew it, "Could not get back to the main page"): its X, when it has one of a look that is
        # known. The fights' 购买确认 has neither words nor an X, and stays the fights' to close
        # (its own X: over the price and right of it, as a popup's X is; an X of the page under the popup, which
        # a picture finds through the dimming, is not that)
        for key in ("ZSaleX", "ZSaleX2"):
            x = get_center_with_path(single_find_map[key], gs, SALE_X_TH)
            if x is not None and x.y <= mark.y - SALE_X_OVER and x.x > mark.x:
                self.sale = Point(x.x, x.y)
                return self.sale
        return None if default is None else Point(*default)

    def coupon_mark(self, gs):
        """Where the 点券 mark of a price is on the capture, at one of the sizes it is drawn in;
        None without one."""
        c = get_center_with_path(single_find_map["ZZsCoupon"], gs, COUPON_TH)
        if c is not None:
            return c
        picture = fixed_places.picture(single_find_map["ZZsCoupon"])
        for size in COUPON_SIZES[1:]:
            small = cv2.resize(picture, None, fx=size, fy=size, interpolation=cv2.INTER_AREA)
            _, score, _, (x, y) = cv2.minMaxLoc(cv2.matchTemplate(gs, small, cv2.TM_CCOEFF_NORMED))
            if score >= COUPON_TH:
                return Point((x + small.shape[1] / 2) / self.sft, (y + small.shape[0] / 2) / self.sft)
        return None

    def board_event_on(self, gs):
        dice = Point(*WB["dice"])
        # the 特惠礼包 offer as the phone shows it (jx 2026-12-30: a page of its own, three prices and 我全都要
        # in 点券, no X; running.py's picture of it scores 0.56 here). It comes by itself a moment after a
        # dice run began, stops the run and stays: every task then failed on a page it did not know. Known
        # by its line of words at its fixed place; left by a tap on the blank under the prices
        if fixed_places.picture_at("ZAdPackage", gs, WB["offer_line"], OFFER_TH) is not None:
            return [Point(*WB["offer_blank"])], OFFER_WHAT
        # the 棋子招募 offer of the game's 8.0.0 (购买 for 点券, a countdown): a popup over the main page after the
        # login, maybe later too; left by its X, which is this far from its title
        c = get_center_with_path(single_find_map["ZChessOffer"], gs, OFFER_TH)
        if c is not None:
            return [Point(c.x + WB["chess_x"][0], c.y + WB["chess_x"][1])], "the X of the 棋子招募 offer (nothing is bought)"
        # a card that the dice run's last throw brought (来自财富星系: "收到神秘土豪祝福", a gift of coins) stays
        # over the main page when the run was stopped under it (jx 2026-12-30: the tap on 星际探险 went
        # into it); it says how it is left: 点击任意处关闭, tapped on those very words
        c = get_center_with_path(single_find_map["ZCardClose"], gs, OFFER_TH)
        if c is not None:
            return [c], "点击任意处关闭 (a card that a throw left open)"
        c = get_center_with_path(single_find_map["ZRunGuess"], gs, RUN_TH)
        if c is not None:
            # (running.py tapped left and right of the dice button; on the phone that is the frame of the lower
            # two tags, not their labels: jx 12-31 18:35, a timed 燃料补给 ended a dice run on this page, one tag
            # was taken wrong, the page stayed, "Could not get back to the main page", and the task failed)
            return [Point(c.x + dx, c.y + dy) for dx, dy in WB["guess_tags"]], "骇客任务 (猜引力签): one of its tags"
        if self.visible("ZWbPlay", gs):
            c = get_center_with_path(single_find_map["ZRunReplace"], gs, REPLACE_TH)
            if c is not None:
                return [c], "替换"
        if self.visible("ZRunGift", gs, RUN_TH):
            c = get_center_with_path(single_find_map["ZRunExit"], gs, RUN_TH)
            if c is not None:
                return [c], "X (一键感谢's popup)"
        if self.visible("ZRunPackage", gs, RUN_TH):
            return [Point(dice.x, dice.y + WB["package_dy"])], "beside 特惠礼包 (nothing is bought)"
        if self.visible("ZRunTooMany", gs, RUN_TH):
            c = get_center_with_path(single_find_map["ZRunConfirm"], gs, RUN_TH)
            if c is not None:
                return [c], "确定 (请求次数过多)"
        # any other thing for sale over the page (none of the ones above): by the 点券 mark on its price, when
        # the page itself says 点击空白处关闭
        c = self.sale_blank(gs, None)
        if c is not None:
            return [c], SALE_WHAT
        return None

    def play_game(self, gs, events=False):
        """A step on the dice board's little game, when the capture `gs` shows it (`events`: or
        on another thing a throw left open, board_event: looked for only on a page that is not
        known otherwise, it is six pictures): "tap" (it was tapped), "wait" (it is only looked
        at yet), "visit" (it is a visit's: never tapped); None without one. Whose it is cannot
        be seen, the game covers the page: one on a visit's board (the board seen last,
        `ground`) is the dice run's own. One on the main page is the dice run's too while that
        is on: it plays the game by itself in seconds, and a tap of ours could end the run with
        nobody having written down that it was on. So it gets GAME_WAIT before its first tap,
        unless this run has just ended the dice run itself; one that is still there then was
        left open and is played out, a tap a look. An event is tapped only over the main page:
        with no board seen yet (a run that starts on one) it is left alone, as an unknown page."""
        game = self.dice_game(gs)
        if game is not None:
            kind, taps, what = "game", [game[0]], game[1]
        else:
            event = self.board_event(gs) if events else None
            if event is None:
                # (the time one has been looked at ends when it is gone: a look without `events`
                # cannot say that of an event, which ends by GAME_GAP)
                if events or self.game_kind == "game":
                    self.game_seen = self.game_kind = None
                return None
            kind, (taps, what) = "event", event
        # (the day's offer, and any other thing for sale that the game puts over a page: pages of their own,
        # not the board's; they are left also by a run that starts on one, and over a visit's board, where a
        # tap on their blank part or their X ends nothing of the visit)
        offer = kind == "event" and (what is OFFER_WHAT or what is SALE_WHAT)
        if self.ground == "visit" and not offer:
            return "visit"
        if kind == "event" and self.ground != "main" and not offer:
            return None
        # (the offer is a page of its own, not the board's: it is left also by a run that starts on it, and
        # over a visit's board, where the tap on its blank ends nothing of the visit)
        now = time.monotonic()
        if self.game_seen is None or self.game_kind != kind or now - self.game_last > GAME_GAP:
            self.game_seen, self.game_kind, self.game_taps = now, kind, 0
        self.game_last = now
        if not self.run_ended_here and now - self.game_seen < GAME_WAIT:
            pause(1.0)
            return "wait"
        c = taps[self.game_taps % len(taps)]
        self.game_taps += 1
        self.click(c.x, c.y, 2.0, what, force=True)
        if offer and what is SALE_WHAT:
            if self.ground in (None, "main"):
                self.owe_dice()             # (over the main page it came over a dice run, and stopped it: jx 12-31)
        elif offer:
            # (it comes over a dice run and stops it: the run is the user's to have again when this run's
            # work is done, also when it was stopped before this run began; and the day's one is done with)
            self.owe_dice()
            set_offer_done()
        return "tap"

    def way_home(self, gs):
        """(resume_dice) A step on the way to the main page from what the capture `gs` shows of
        this script's pages (leave did not get home, or the taps that ended the dice run opened
        the 星际冒险 list and the fight was not entered): True when one was taken, False when
        the way failed, None when the capture shows no page that is known (a banner, a notice:
        waited for). A thing that the dice run's throw left open over the board, or the offer that
        the game puts there, is one of them (play_game)."""
        if self.step_home(gs):
            return True
        return True if self.play_game(gs, events=True) in ("wait", "tap") else None

    def resume_dice(self, defer=True):
        """The dice run that this run ended on its way to the main page, or that was on during
        a visit this run waited for, is the user's (their rule, 2026-12-27: "测完长按继续骰子",
        "打完恢复骰子"): once the work is done it is started again, by a press of DICE_HOLD_MS
        on the dice button of the plain main page, in a dry run too (it ended the dice run as
        well). True when 自动投掷中 shows again; None when there is none to start. The button
        is pressed DICE_RESUME_TRIES times at most, and only on the plain main page with 长按自动
        on it, which is waited for (a banner, the board still moving) DICE_RESUME_TIME: the way
        home is gone only from a page of the script's own (way_home), and a visit (a throw of
        the new run may lead to one at once) gets no tap. With no dice left the press opens
        更多骰子 (its 购买 is on the board, far from the dice button), which main_page closes by
        its empty spot, never 购买, and the dice run stays off."""
        self.dice_short = False             # (this call's press was answered by 更多骰子)
        if not self.dice_was_on:
            return None
        if self.stop_requested:
            log("The dice run was on when this run began: it is not started again by a run that was stopped")
            self.dice_settled()
            return False
        after = os.environ.get("IP_SLOT_NEXT", "")
        if defer and after in RESUMERS:     # (`defer` False: this run starts it whatever follows; see GameRestart.run)
            # (started now it would be ended again by the slot's next task seconds later, or take the
            # game to a visit that this task would have to wait for)
            log(f"The dice run stays off for the slot's next task ({after}), which starts it again when it is done")
            return None                     # (hand_on_dice writes the mark as the run ends)
        presses, guard, whole = 0, None, False
        end = time.monotonic() + DICE_RESUME_TIME
        try:
            while time.monotonic() < end:
                self.invalidate_shot()
                gs = self.shot()[1]
                if self.visible("ZMoreDice", gs):
                    log("更多骰子: the dice that are left do not make a throw at the multiplier that is set (which stays as it is); "
                        "its popup is closed (nothing is bought) and the dice run stays off")
                    self.dice_short = True
                    self.main_page()
                    self.dice_settled()
                    return False
                on, visit = self.visible("ZAutoThrowing", gs), self.visiting(gs)
                if on and guard is None:
                    # (on: looked at for a while more. What comes up over it in that time and stops it is
                    # left by way_home below, and the button is pressed again: the user, 2026-12-30,
                    # "after 12am restart, in a couple of min, ads comes can block dice run")
                    whole = not offer_done()
                    log("The dice run is on again" + (f"; looked at for {DICE_GUARD // 60} min more (the day's 特惠礼包 "
                                                      f"offer comes over it and stops it)" if whole else ""))
                    guard, presses = time.monotonic() + (DICE_GUARD if whole else DICE_GUARD_AFTER), 0
                    end = max(end, guard + DICE_RESUME_TIME)
                if guard is not None and self.stop_requested:
                    self.dice_settled()     # (a stop: nothing more is closed or pressed)
                    return True
                if guard is not None and (on or visit):
                    # (a visit within the watch gets no tap, and the watch goes on: the game ends the dice
                    # run with the visit, and the button is pressed again on the main page that comes back)
                    self.ground = "visit" if visit else "main" if self.visible("ZWbPlay", gs) else self.ground
                    if whole and offer_done():
                        whole, guard = False, min(guard, time.monotonic() + DICE_GUARD_AFTER)   # (it came, and is closed)
                    if time.monotonic() >= guard and on:
                        if whole:
                            set_offer_done()        # (it did not come in all that time: not looked for again today)
                        self.dice_settled()
                        return True
                    pause(DICE_GUARD_POLL)
                    continue
                if visit:
                    log("The dice run is on a visit to another planet: nothing is pressed there"
                        + (" (it was started again)" if presses else ""))
                    self.ground = "visit"
                    self.dice_settled()
                    return presses > 0
                if self.visible("ZWbPlay", gs):
                    self.ground = "main"    # (also under a popup that dims it)
                if not self.plain_main(gs):
                    # (also the little game that the new run's first throw brought: way_home looks at
                    # it for GAME_WAIT, the run plays it and its words are back; one that stays was a
                    # single throw's, is played out, and the button is pressed again)
                    home = self.way_home(gs)
                    if home is False:
                        break
                    if home is None:
                        pause(1.0)          # (a banner, a page that is settling: waited for, nothing is tapped)
                    continue
                c = self.find_attack_button(gs)
                if c is not None:
                    self.faint_since = None
                elif presses == 0 and self.settled_faint(gs, FAINT_RESUME) is not None:
                    log("The dice button is faint: fewer dice are left than one throw takes; the dice run is not "
                        "started (a press would only open 更多骰子)")
                    self.dice_settled()
                    return False
                if c is None:
                    pause(1.0)              # (长按自动 is not on the button yet)
                    continue
                if presses >= (DICE_RESUME_TRIES if guard is None else DICE_GUARD_PRESSES):
                    break
                presses += 1
                self.ground, self.run_ended_here = "main", False    # (a game from here on may be the new run's,
                self.game_seen = self.game_kind = None              # and is looked at anew)
                self.press_hold(c.x, c.y, DICE_HOLD_MS, 1.0, "the dice button, held (the dice run again)")
                shown = time.monotonic() + DICE_RESUME_WAIT
                while time.monotonic() < shown:
                    self.invalidate_shot()
                    if self.seen("ZAutoThrowing", "ZMoreDice", gs=self.shot()[1]) is not None:
                        break
                    pause(0.5)
        except (PlayedElsewhere, AdbLost) as e:
            log(f"The dice run could not be started again ({e})")
            return False
        log((f"The dice run was started again and did not stay on (something came up over it; {presses} more "
             f"presses on the dice button)" if guard is not None else
             f"The dice run was on when this run began and was not started again ({presses} presses on the dice button)")
            + ": a long press on it starts the run")
        return False

    def boss_page(self, timeout):
        """What the boss page shows, waited for up to `timeout` s: "fight" (the fight is on),
        one of BOSS_PAGE_KEYS, "ZWbOk" (好的, the last fight's result, which the desktop script
        closes before 挑战: not met on the phone yet, so its picture is the desktop's at this
        scale and only a close match counts), or None."""
        end = time.monotonic() + timeout
        while True:
            self.invalidate_shot()
            gs = self.shot()[1]
            # (好的 first: 挑战 is seen through the dimming of a dialog that lies on it)
            k = ("fight" if self.in_fight(gs) else "ZWbOk" if self.visible("ZWbOk", gs, OK_TH)
                 else self.seen(*BOSS_PAGE_KEYS, gs=gs))
            if k is not None or time.monotonic() >= end:
                return k
            pause(0.5)

    def open_boss_page(self):
        """星际玩法 -> the 星际冒险 list -> the 世界BOSS row's 立即前往. What the boss page shows
        (boss_page), or None when a page did not open."""
        if not self.press("ZWbPlay", "星际玩法", appears="ZWbTitle"):
            log("The 星际冒险 list did not open")
            return None
        self.save_debug("list")
        for attempt in range(3):
            self.invalidate_shot()
            row = get_center_with_path(single_find_map["ZWbBanner"], self.shot()[1], MATCH_TH)
            if row is None:
                log("No 世界BOSS row on the 星际冒险 list" if attempt == 0 else
                    "The page 立即前往 opened shows nothing of the boss page")
                return None
            self.click(row.x + WB["go_dx"], row.y + WB["go_dy"], 1.5, "世界BOSS 立即前往", force=True)
            k = self.boss_page(PAGE_WAIT)
            if k is not None:
                return k
            log(f"世界BOSS 立即前往: the boss page is not seen (attempt {attempt + 1})")
        return None

    def enter(self):
        """Main page -> the boss page -> 挑战. True when the fight is on (self.attack is its dice
        button then); False with self.status set: 0 the boss is not here (or a dry run), 1 a page
        did not open."""
        self.status = 1
        if not self.reach_main():
            if self.down:
                # (as with a visit that stays: no failure for the supervisor to try again a minute later, each
                # try would end the game and start it once more)
                log("服务器维护中: the boss is not fought in this run")
                self.status = 0
            elif self.visit_seen:
                # (no failure, and not to be tried again a minute later by the supervisor: that would be
                # one wait after the other for as long as the visit stays, with the slot's next tasks held)
                log("The dice run's visit is still on: the boss is not fought in this run (the visit is not ended early)")
                self.status = 0
            else:
                log("Not on the game's main page (星际玩法 and the dice button are not both seen): "
                    "start the script there or on the 星际探险 map")
                self.save_debug("not_main")
            return False
        log("Main page")
        k = self.open_boss_page()
        self.save_debug("boss_page")
        if k is None:
            return False                    # (open_boss_page said why)
        for _ in range(ENTER_STEPS):
            if self.stop_requested:
                return False
            if k == "fight":
                self.invalidate_shot()
                button = self.find_attack_button(self.shot()[1])
                if button is None:          # (self.attack stays the main page's: run() goes home)
                    log("The fight page is open and its dice button is not seen")
                    return False
                self.attack = button
                if self.dry_run:
                    log("[DRY] the fight page is open; no dice are thrown")
                    self.status = 0
                    return False
                log(f"The fight is on; the dice button is at ({self.attack.x:.0f},{self.attack.y:.0f})")
                self.save_debug("fight_page")
                return True
            if k == "ZWbIdle":
                log(self.ABSENT)
                self.status, self.absent = 0, True
                return False
            if k == "ZWbOk":
                log("Closing the last fight's result (好的)")
                self.press("ZWbOk", "好的", gone="ZWbOk")
            elif self.dry_run:
                log("[DRY] the boss page is open; 挑战 is not pressed")
                self.status = 0
                return False
            else:
                self.press("ZWbChallenge", "挑战", appears="ZWbDamage")
            k = self.boss_page(PAGE_WAIT)
            if k is None:
                break
        log("The fight did not start: the boss page shows no 挑战, or 挑战 did nothing")
        return False

    # ------------------------------------------------------------------ the fight
    def dimmed(self, gs):
        """A popup lies on the fight page (capture `gs`): the dice button's label is dark."""
        cx, cy = self.attack.x * self.sft, (self.attack.y - WB["run_dy"]) * self.sft
        patch = gs[int(cy - 18):int(cy + 18), int(cx - 62):int(cx + 62)]
        return patch.size > 0 and float(patch.mean()) < DIM_BELOW

    def strong_hit(self, free, paid, tried=0):
        """The strong hit's popup (美食星系的帮助): one stronger hit, for free (x2, `free`: its
        免费) or for diamonds (x3, x4; `paid`: its "购买" buttons to take one of, from left to
        right, the dearer one further right; empty: the free one). True when the popup went with
        the tap: the hit was made. `tried`: taps on this popup's 免费 that left it open. On
        jx (2026-12-02, the 星友圈's boss) 免费 took none of some 40 taps in 12 minutes, at its
        very place by the picture, while the game went on asking for the boss's state; a tap by
        hand half an hour later took at once. Why is not known, so a tap that did nothing is
        not repeated as it was: the next one comes after a tap on a blank spot of the popup (the
        desktop script's way), the one after is held longer, and so on in turn."""
        if paid:
            p, what = paid[-1], "购买"
            log(f"Strong hit: {len(paid)} offers for diamonds, buying the highest (the rightmost) "
                f"at ({p.x:.0f},{p.y:.0f})")
        else:
            p, what = free, "免费"
        if paid or tried % 3 == 0:
            self.click(p.x, p.y, THROW_GAP, what, force=True)
        elif tried % 3 == 1:
            log(f"免费 at ({p.x:.0f},{p.y:.0f}) again, after a tap on the popup under it")
            self.click(p.x, p.y + FREE_BELOW_DY, 1.0, "the popup under 免费", force=True)
            self.click(p.x, p.y, THROW_GAP, what, force=True)
        else:
            log(f"免费 at ({p.x:.0f},{p.y:.0f}) again, held for {FREE_HOLD_MS / 1000:g} s")
            self.press_hold(p.x, p.y, FREE_HOLD_MS, THROW_GAP, what)
        end = time.monotonic() + POPUP_GONE_WAIT
        while self.seen("ZWbFree", fresh=True) is not None:
            if time.monotonic() >= end:
                log(f"{what}: the strong hit's popup is still open")
                return False
            pause(0.5)
        if paid:
            self.buys += 1
        else:
            self.frees += 1
        return True

    def fight(self):
        """Throw the dice until none is left: True when the fight is over (no dice; the boss
        gone). Dice are never bought: with none left the dice button opens 购买确认, which is
        closed. The only "购买" ever tapped is a strong hit's (-d), known by the 免费 in its row:
        the buttons that sell dice look the same."""
        end = time.monotonic() + FIGHT_MAX
        lost = odd = unpaid = stuck = dim = 0
        while time.monotonic() < end:
            if self.stop_requested:
                return False
            self.invalidate_shot()
            gs = self.shot()[1]
            other = self.seen(*NOT_THE_FIGHT, gs=gs)
            if other == "ZWbIdle":
                log("The boss has left (没有任何威胁): the fight is over")
                return True
            if other is not None:
                log(f"Not in the fight any more ({other} is on screen): stopping")
                self.save_debug("not_the_fight")
                return False
            if not self.in_fight(gs):
                lost += 1
                if lost >= LOST_LOOKS:
                    log(f"The fight page has not been seen for {lost} looks: stopping")
                    self.save_debug("fight_lost")
                    return False
                pause(1.0)
                continue
            lost = 0
            if self.visible("ZWbBuyConfirm", gs):
                log("The game offers dice for sale (购买确认): no dice left, the fight is over")
                self.throws = max(0, self.throws - 1)       # (the tap that opened it threw nothing)
                self.close_buy_confirm()
                return True
            if self.visible("ZWbOk", gs, OK_TH):
                # (not met on the phone yet: what a boss that is beaten, or whose time is up, would show)
                log("好的 on the fight page: the boss is gone, the fight is over")
                self.press("ZWbOk", "好的", gone="ZWbOk")
                return True
            free = get_center_with_path(single_find_map["ZWbFree"], gs, MATCH_TH)
            buys = [Point(cx / self.sft, cy / self.sft)
                    for cx, cy, _ in find_all_with_path(single_find_map["ZWbBuy"], gs, MATCH_TH)]
            if free is not None:
                odd = dim = 0
                paid = sorted((q for q in buys if q.x > free.x and abs(q.y - free.y) <= OFFER_ROW),
                              key=lambda q: q.x)
                buying = (self.diamond and not self.no_buying
                          and (self.max_buys is None or self.buys < self.max_buys))
                if buying and not paid:
                    if unpaid < UNPAID_LOOKS:
                        unpaid += 1
                        pause(0.5)
                        continue
                    log("Strong hit: no 购买 is seen beside 免费; taking the free one")
                unpaid = 0
                if self.strong_hit(free, paid if buying else [], tried=stuck):
                    stuck = 0
                    continue
                stuck += 1
                if stuck == 1 and not (buying and paid):     # (a 购买 that did not take is BUY_TRIES' matter)
                    self.save_debug("free_no_effect")
                if buying and paid and stuck >= BUY_TRIES:
                    log(f"购买 did not take in {stuck} taps (no diamonds left?): the strong hits are "
                        "taken for free from here on")
                    self.no_buying = True
                    stuck = 0
                elif stuck >= POPUP_TRIES:
                    log(f"The strong hit's popup is still open after {stuck} taps: stopping")
                    self.save_debug("popup_stuck")
                    return False
                continue
            unpaid = 0                      # (stuck: until the page is plain again, see below)
            if buys:
                odd += 1
                if odd >= ODD_LOOKS:
                    log("A 购买 without a 免费 beside it is on screen: not a strong hit's offer, "
                        "nothing is bought; stopping")
                    self.save_debug("odd_buy")
                    return False
                pause(1.0)
                continue
            odd = 0
            # the plain fight page: the tap is a throw. A notice on it (冒险星系的帮助, 恭喜获得: no
            # button, any tap closes it): the tap closes it; a popup it does not close is not known
            if self.dimmed(gs):
                dim += 1
                if dim == 1:
                    # the page has just darkened: which popup comes is not known yet (a strong
                    # hit's 免费 shows a moment later), and the tap that closes a notice would
                    # land beside a strong hit's popup while it comes in. One more look first
                    pause(0.8)
                    continue
                if dim > DIM_LOOKS:
                    log(f"A popup that a tap does not close has been on the fight page for {dim} looks: "
                        "stopping")
                    self.save_debug("unknown_popup")
                    return False
                self.click(self.attack.x, self.attack.y, THROW_GAP, "notice (close)", force=True)
            else:
                # the plain page: a popup that stayed open is gone (one look without its 免费,
                # a gift banner over it, is not that: the tries and their turn go on)
                dim = stuck = 0
                if self.click(self.attack.x, self.attack.y, THROW_GAP, "dice", force=True):
                    self.throws += 1
        log(f"The fight did not end within {FIGHT_MAX // 60} min")
        return False

    def gift_box(self):
        return Point(self.attack.x + WB["gift_dx"], self.attack.y + WB["gift_dy"])

    def close_buy_confirm(self):
        """购买确认 (dice for coupons) has one button, the purchase: a tap beside the dialog closes
        it (on the gift box: should the dialog be gone already, that tap takes a gift, which
        collect() finds open and counts)."""
        g = self.gift_box()
        for _ in range(3):
            self.click(g.x, g.y, 1.5, "beside 购买确认 (close)", force=True)
            if not self.seen("ZWbBuyConfirm", fresh=True):
                return True
        log("购买确认 did not close")
        return False

    def collect(self):
        """The gifts for the damage done: a tap on the gift box hands out one (恭喜获得, closed by
        a tap) while the damage is past the next mark. Only on the fight page: elsewhere the
        box's place is something else."""
        x, y = self.gift_box()
        misses, shown = 0, False
        while self.gifts < GIFTS_MAX and misses < 2 and not self.stop_requested:
            self.invalidate_shot()
            gs = self.shot()[1]
            if not self.in_fight(gs):
                log("The fight page is not on screen: no gifts are taken from here")
                break
            if self.visible("ZWbBuyConfirm", gs):
                log("购买确认 is still open: no gifts are taken under it")
                break
            if self.visible("ZWbReward", gs):
                if not shown:               # (counted once, however many taps it takes to close)
                    self.gifts += 1
                    shown, misses = True, 0
                self.click(x, y, 1.0, "恭喜获得 (close)", force=True)
                continue
            shown = False
            if self.click(x, y, 1.2, "gift box", force=True) and self.wait_seen(("ZWbReward",), 2.5) is None:
                misses += 1
        log(f"Gifts collected: {self.gifts}")

    def circle_page(self, gs):
        """The middle of 发送 when the 星友圈 page is open on the capture `gs` with nothing on
        it, else None. A page that lies on it dims it, and a picture is found by its shape
        whatever the dimming (under the boss page 发送 is too dark even for that; under a
        lighter one it need not be): 发送 counts only when it is about as bright as its picture."""
        path = single_find_map["ZCbSend"]
        c = get_center_with_path(path, gs, MATCH_TH)
        if c is None:
            return None
        picture = cv2.imread(path, 0)
        h, w = picture.shape
        x, y = max(0, int(c.x * self.sft - w / 2)), max(0, int(c.y * self.sft - h / 2))
        patch = gs[y:y + h, x:x + w]
        return c if patch.size and patch.mean() >= SEND_BRIGHT * picture.mean() else None

    def step_home(self, gs):
        """One tap on the way to the main page from what the capture `gs` shows of the fight,
        the boss page, the list or the 星友圈 page (a 圈Boss run that did not get home left the
        game there: every script that goes home by this knows the way); False when it shows
        none of them. A strong hit left open is taken for free first (its popup closes by its
        buttons only); 购买确认 and a notice close by the tap on 回家's place, which is beside
        them."""
        played = self.play_game(gs)
        if played is not None:
            return played != "visit"        # (a visit's own is its dice run's: not a step of ours)
        if self.in_fight(gs):
            free = get_center_with_path(single_find_map["ZWbFree"], gs, MATCH_TH)
            if free is not None:
                # (a strong hit left open: taken for free, in strong_hit's ways; one that takes
                # none of them is not tapped at for ever, and nothing under it can be reached)
                if self.home_frees >= POPUP_TRIES:
                    return False
                if self.strong_hit(free, [], tried=self.home_frees):
                    self.home_frees = 0
                else:
                    self.home_frees += 1
                    if self.home_frees == POPUP_TRIES:
                        log(f"免费 took none of {POPUP_TRIES} tries on the way home: left as it is")
                        self.save_debug("popup_stuck")
                return True
        ok = get_center_with_path(single_find_map["ZWbOk"], gs, OK_TH)
        if ok is not None:
            self.click(ok.x, ok.y, 2.0, "好的", force=True)
            return True
        for key, what in (("ZWbReward", "恭喜获得 (close)"), ("ZWbHome", "回家"), ("ZWbClose", "X (close)")):
            if key == "ZWbHome" and not self.in_fight(gs):
                continue                    # (a visit's 回家: see visiting)
            c = get_center_with_path(single_find_map[key], gs, MATCH_TH)
            if c is not None:
                self.click(c.x, c.y, 2.0, what, force=True)
                return True
        send = self.circle_page(gs)
        if send is not None:
            self.click(send.x + CB["back_dx"], send.y + CB["back_dy"], 2.0, "← (leave 星友圈)", force=True)
            return True
        # (none of this script's pages: one of the things a throw of the dice leaves open?)
        return self.play_game(gs, events=True) in ("tap", "wait")

    def leave(self):
        """Back to the main page: 回家 from the fight, the X of the boss page and of the list (gift
        banners float over them: looked for again and again), the "←" of the 星友圈 page."""
        end = time.monotonic() + LEAVE_WAIT
        while time.monotonic() < end:
            self.invalidate_shot()
            gs = self.shot()[1]
            if self.visible("ZWbPlay", gs) and not self.visible("ZWbTitle", gs):
                log("Back on the main page")
                self.ground = "main"
                return True
            if not self.step_home(gs):
                pause(1.0)
        self.save_debug("not_left")
        log("Could not get back to the main page")
        return False

    def play(self):
        signal.signal(signal.SIGTERM, self.on_term)
        looks = 0
        while not self.enter():
            if self.attack is not None:     # (past the main page: pages may be open)
                self.leave()
            # (a boss that is late: its page says 没有任何威胁 for the first minute or so of its hours. Looked at
            # again from the main page, not waited for on its page, which may not change by itself)
            late, self.absent, looks = self.absent and self.hours_begun(), False, looks + 1
            if not late or looks > ABSENT_LOOKS or self.stop_requested or self.dry_run:
                return 0 if self.stop_requested else self.status
            log(f"... and its hours have just begun: looked for again in {ABSENT_WAIT} s (look {looks} of {ABSENT_LOOKS})")
            if not self.nap(ABSENT_WAIT):
                return 0
        ended = self.fight()
        self.save_debug("fight_end")
        log(f"The fight {'is over' if ended else 'stopped'}: {self.throws} throws, "
            f"{self.frees} strong hits for free, {self.buys} bought with diamonds")
        if ended and not self.stop_requested:
            self.collect()
        self.leave()
        return 0 if ended or self.stop_requested else 1

    def hours_begun(self, now=None):
        """The boss's hours (HOURS; none for a boss without hours) began less than ABSENT_LATE ago,
        by Beijing's clock: UTC+8 whatever zone the phone, or the machine a run is started from,
        is set to. `now`: seconds since the epoch, for a time that is not this moment."""
        t = time.gmtime((time.time() if now is None else now) + 8 * 3600)
        return any(t.tm_hour == a and t.tm_min * 60 + t.tm_sec < ABSENT_LATE for a, _ in self.HOURS)

    def run(self):
        """One fight. The exit status: 0 done (or the boss is not here), 1 a page did not open or
        the fight did not end as it should."""
        try:
            return self.fight_through()
        finally:
            self.hand_on_dice()             # (also on the ways out that did not get to resume_dice)

    def fight_through(self):
        """run's work: the fight, begun anew after 账号在其他设备登录, then the user's dice run. (Not
        named fights: ArenaFight counts its fights in self.fights, which would hide a method of
        that name on every object of the classes built on it.)"""
        for _ in range(ELSEWHERE_MAX + 1):
            try:
                status = self.play()
                self.resume_dice()          # (the user's dice run, if this fight ended it: on again)
                return status
            except PlayedElsewhere:
                # the account was logged in on another device: 确定 and the login pages (the run
                # is not to stop for it), then the fight from its start, which goes home first
                if not self.answer_elsewhere():
                    return 1                # (a stop, a dry run)
                try:
                    self.pass_login()
                except PlayedElsewhere:
                    pass                    # (again already: the next round answers it)
            except AdbLost as e:
                # (the game stays on the page it is on: the next start goes home from there first)
                log(f"adb: too many taps may not have reached the device (the last one {e}): giving up")
                return 1
        log(f"账号在其他设备登录 came {ELSEWHERE_MAX + 1} times in this run: giving up")
        return 1


class CircleBoss(WorldBoss):
    """The boss of the 星友圈 (星友圈守卫战): WorldBoss with another way in. The boss page
    (挑战, X) and the fight (dice, strong hits, 购买确认, the gift box, 回家) are the world
    boss's at the same places; the way back from the 星友圈 page is WorldBoss.step_home's."""
    ABSENT = "The 星友圈's boss is not to be fought now (没有任何威胁)"
    HOURS = ()                      # (there all week: one that is not is not waited for)

    def open_circle(self):
        """Main page -> the 星友圈 page: the middle of its 发送, or None. The taps that ended a
        dice run went to 星际玩法 (main_page) and may have opened the 星际冒险 list: closed
        first."""
        for step in range(CIRCLE_STEPS + 1):
            self.invalidate_shot()
            gs = self.shot()[1]
            send = self.circle_page(gs)
            if send is not None:
                return send
            if step == CIRCLE_STEPS:        # (the look at what the last step's tap did)
                break
            if self.visible("ZWbTitle", gs):
                x = get_center_with_path(single_find_map["ZWbClose"], gs, MATCH_TH)
                if x is None:               # (a gift banner floats over it)
                    pause(1.0)
                else:
                    self.click(x.x, x.y, 1.5, "X (the 星际冒险 list)", force=True)
                continue
            c = get_center_with_path(single_find_map["ZCbCircle"], gs, CIRCLE_TH)
            if c is None or not self.visible("ZWbPlay", gs):
                pause(1.0)
                continue
            self.click(c.x, c.y + CB["icon_dy"], 1.5, "星友圈", force=True)
            self.wait_for("ZCbSend", PAGE_WAIT)
        log("The 星友圈 page did not open")
        return None

    def badge(self, send):
        """Where the boss page opens: the badge over the lion's head, at a fixed place of the
        星友圈 page (from `send`, the middle of 发送). Its picture, seen within badge_slack of
        that place, gives the tap; without it (a member walking in front of it) the place does."""
        place = Point(send.x + CB["badge_dx"], send.y + CB["badge_dy"])
        for _ in range(BADGE_LOOKS):
            self.invalidate_shot()
            for cx, cy, _ in find_all_with_path(single_find_map["ZCbBadge"], self.shot()[1], MATCH_TH):
                c = Point(cx / self.sft, cy / self.sft)
                if abs(c.x - place.x) <= CB["badge_slack"] and abs(c.y - place.y) <= CB["badge_slack"]:
                    return c
            pause(0.7)
        log(f"The badge over the lion is not seen at ({place.x:.0f},{place.y:.0f}): tapping its place")
        return place

    def open_boss_page(self):
        """星友圈 -> the badge over the lion's head. What the boss page shows (boss_page), or None
        when a page did not open."""
        send = self.open_circle()
        self.save_debug("circle")
        for attempt in range(3):
            if send is None:                # (open_circle said so; or the tap opened something else)
                return None
            p = self.badge(send)
            self.click(p.x, p.y, 1.5, "the badge over the lion (星友圈守卫战)", force=True)
            k = self.boss_page(PAGE_WAIT)
            if k is not None:
                return k
            log(f"The badge: the boss page is not seen (attempt {attempt + 1})")
            self.invalidate_shot()
            send = self.circle_page(self.shot()[1])
            if send is None:
                log("The tap on the badge's place opened a page that is not the boss's")
        return None


def main(args):
    """boss_fight.py --adb: `args` are its parsed options. Returns the exit status."""
    global DEBUG_DIR
    from adb_device import AdbDevice
    from click import use_device
    if args.debug_shots:
        DEBUG_DIR = os.path.join(os.path.dirname(single_find_map["ZBase"]), "debug")
        os.makedirs(DEBUG_DIR, exist_ok=True)
    device = AdbDevice(args.adb)
    use_device(device)                      # before WorldBoss: it keeps pyautogui.screenshot
    time.sleep(args.delay)
    boss = (CircleBoss if args.circle else WorldBoss)(diamond=args.diamond, dry_run=args.dry,
                                                      max_buys=args.max_buys)
    try:
        status = boss.run()
    finally:
        device.show_overlay()               # (the panel app's bubble: back at once, not when its hide runs out)
    return 143 if boss.stop_requested else status   # (ended by a SIGTERM, as a kill would)
