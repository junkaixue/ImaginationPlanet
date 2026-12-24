"""每日任务: the day's routine on an Android device over adb, `daily_tasks.py --adb SERIAL`, the
script behind the 日常 entries of the cloud phone's panel (cloudphone/).

On the zone scripts' helpers, world_boss.py's way to the main page and back and arena_fight.py's
fights, with pictures at the Mac reference scale (pics/mac/zone/dt_*.png, cut on the phone; the
pages themselves are in pics/mac/zone/pages/daily/). The steps, in this order (--only picks some):

    tv      星球活动 (main page, left) -> the activity page, tab 星球TV: twelve gifts, three in a
            row, the list scrolls. A gift's 免费领取 -> 跳过广告 (使用: one 广告券 instead of the
            video) -> 恭喜获得. Then 观赏大奖's 领取 (from five gifts on; 已领取 afterwards).
    sign    tab 每日签到: every green 签到 -> 恭喜获得 (days that were missed have one too).
    gift    tab 星际礼遇: rows that are taken in their order; the one in turn is bright and at the
            top of the list. 免费 -> 恭喜获得; 购买 for 20 and for 100 diamonds -> 提示 "是否花费N
            钻石购买礼包?" 确定 -> 恭喜获得. The day's rows end at the first one that is neither:
            the third 免费 is followed by a 购买 for 30 of another currency (the user's rule: five
            rows, up to the third 免费).
    rank    排行榜 (main page, left) -> the four boards' cards -> 财富周榜, then its tab 人气周榜:
            the thumbs (three likes a board a day; they are gone with the third). The pink button
            beside a thumb sends a gift: never tapped.
    box     抽奖 (main page, left) -> 盲盒机: 普通盲盒, 抽十次 once -> the ten gifts (炫耀 shares
            them: closed by a tap beside it).
    gacha   its tab 扭蛋机: 扭50次 once -> the gifts on the dimmed page (a tap closes them).
    challenge  星际玩法 -> the 星际冒险 list -> 星际挑战: four tabs (糖果, 电玩, 微观, 异兽挑战; their
            strip scrolls). On each (the user's rule): 扫荡 -> 快速扫荡: 最大, 扫荡 (the day's free
            tickets) -> 恭喜获得; 扫荡 again, with no ticket left -> 购买确认 (每日限购 3/3): 最大,
            购买 (9 tickets for 600 diamonds) -> 恭喜获得; 扫荡 once more: 最大, 扫荡. With no
            ticket and no purchase left a tap on 扫荡 opens nothing: the tab is done.
    mine    the list's 梦幻矿星: one tap on a 每日福利 that does not read 已领取 hands out all the
            layers' bricks (快速挖掘 costs dice: never tapped).
    zone    the list's 禁区寻宝: the middle button, 跃迁, once; it reads 选择祝福 afterwards, which
            is left to the user; 返回.
    arena   星际玩法 -> 星际竞技场: the day's ten free tickets against the podium's second (the
            user's rule), in 打死他's way: the list is refreshed until he is on it, for free when
            that is offered, else for 50 diamonds (--arena-refreshes at most in a run, and
            ARENA_FRUITLESS in a row without him: the list offers the players near our own
            place, so he comes up for the first, not for the 13th). As the first and ahead of
            the second by more than --arena-lead points (130, the user's number) he is not
            looked for: whoever is on the list is fought, each row once (a row that was lost
            may keep its 挑战), and the list is refreshed only when it holds nobody to fight
            any more. No ticket is bought; the counter of the challenge list ("N/10") says when
            none is left.
    medal   the arena page's 每日挑战: five medals, one for every two of the day's fights, at fixed
            places beside the label; each that does not read 已领取 is tapped (the user's rule).
    shop    the arena page's 商城, its tabs 竞技场 (the page it opens on), 幸运星 and 星际百货: the
            tiles of SHOP, the user's list. 免费 on a tile's bar is tapped (-> 恭喜获得); a price
            opens 购买确认 (每日限购 N/M; 最小 - n + 最大; 购买 with the price), bought when the
            dialog shows the tile's price for one piece, with 最大 first where the list says so.
            On 竞技场: the first 免费 and 1级星核 (30 medals a piece, 最大). On 幸运星: the first
            免费. On 星际百货, 每日折扣: 300 and 1600 diamonds (top left, top right; one a day
            each) and 400 a piece (bottom left, 最大: ten); one row down, 资源补给: the two 免费
            and 随机骰子 for 200 diamonds. A tile that was taken is dimmed (已领取, 已兑换).
    star    超级幸运星 (main page, right): 跳过动画 ticked, then 免费次数 on the tabs 普通幸运星
            and 荣耀幸运星, ten free spins a day each; the gift of a spin closes by a tap beside
            its 炫耀. The two buttons beside 免费次数 spin for 点券: never tapped.
    welfare 超值福利 (main page, right): on 推荐商品 the first pack's 免费; on 至尊卡 the card's
            领取; the strip of tabs scrolls: on 星际特权 每日福利's 领取, then 权益+ -> 特权+: its
            领取, closed by a tap beside it; on 充值, down the list at 购买钻石, the first tile's
            免费 (钻石×10, 每日一次). The rest of that tab sells for money.

What a page shows decides what is done: a gift that reads 已领取, a day without 签到, a row that
is not in turn, a board without thumbs are left alone, so a second run on the same day does
nothing twice. The two draws leave no trace on their pages: that they were made is kept for the
day in daily_tasks.json, beside this script (so is the count of the arena's fights, for when the
ticket counter is not read). The day is the game's: it turns at 0:00 Beijing time.

Nothing is bought but the two rows of 星际礼遇 (20 and 100 diamonds; a prompt that does not read
exactly its price is cancelled), the challenges' tickets (最大 of a day's limit, once a tab), the
arena's refreshes and the shop's tiles of SHOP (6100 diamonds and 600 medals a day). 购买确认 has
the title and the 购买 of the dialog that sells dice in a fight (the same pictures match both):
its 购买 is tapped only with 每日限购 on it and, under it, the challenge page's own tabs or the
shop's, there with the tile's own price on the button. Dice are not bought anywhere else: the
shop's 随机骰子 (200 diamonds, once a day) is the one purchase of dice the user asked for.
"""
import argparse
import json
import os
import re
import signal
import sys
import time

import cv2

from adb_device import AdbLost
import arena_fight
from arena_fight import ArenaFight, targets_floor
from click import drag
from common import find_all_with_path, get_center_with_path, single_find_map
from log_helper import log
from world_boss import PAGE_WAIT
from zone_explore import Point, pause, MATCH_TH, CONTINUE_TAP_DY, _code_version, PlayedElsewhere

# Layout in reference logical px, measured on the phone's pages (pages/daily/).
DT = {
    "icon_dy": -25.0,                   # a main page icon, from the middle of its label
    "label_max_x": 150.0,               # the left column's labels (累充抽奖 on the right reads 抽奖 too)
    "tv_window": (135.0, 442.0),        # the TV list's rows are in sight between these heights (观赏大奖 lies on the rest)
    "tv_drag": (248.0, 410.0, 248.0, 262.0),    # one drag of the TV list: a row and a bit
    "drag_columns": (0.0, -150.0, 150.0),   # ... made in another column each time (a gesture the game does not
                                            # take is made again elsewhere: see fortress_fight's scroll_tries)
    "use_min_dx": 30.0,                 # 使用 lies this far right of the middle of 跳过广告 at the least (不使用: left)
    "sign_drag": (248.0, 600.0, 248.0, 380.0),  # ... of the sign-in calendar
    "price_dx": 2.0, "price_dy": 21.0, "price_slack": 12.0,     # a 星际礼遇 row's price, from the middle of its 购买
    "tile_dx": -20.0, "tile_dy": -33.0,     # the 普通盲盒 tile, from the middle of its label
    "tile_frame": (-84.0, -75.0, 44.0, -69.0),      # the top side of the tile's frame, from the same
    "draw_min_x": 250.0,                # 抽十次 is the right one of the two buttons (抽一次 reads alike)
    "gacha_min_x": 330.0,               # 扭50次 the rightmost of three
    "box_blank": (248.0, 790.0),        # an empty spot of the ten gifts' page,
    "gacha_blank": (440.0, 730.0),      # of the gacha's gifts
    "tickets": (-66.0, 50.0, 3.0, 74.0),    # the ticket counter ("10/10"), from the middle of the challenge list's X
    "go_dx": 68.0, "go_dy": 59.0,       # "立即前往" of a row of the 星际冒险 list, from the row's title
    "go_max_y": 775.0,                  # ... is in sight above this height
    "list_drag": (248.0, 700.0, 248.0, 400.0),      # one drag of that list (two rows)
    "strip_drag": (420.0, 712.0, 150.0, 712.0),     # ... of the challenge tabs' strip: the later tabs come in
    "ch_card_dy": -25.0,                # a challenge tab's card, from the middle of its label
    "ch_blank": (248.0, 640.0),         # beside a dialog of the challenge page: closes it (nothing there without one)
    "ch_outside": (248.0, 830.0),       # the dark area under the challenge page: closes the page
    "mine_tile_dy": -35.0,              # a layer's brick, from the middle of its 每日福利
    "mine_tag": (30.0, 20.0, 70.0),     # its 已领取: within this of the label's x, this far above it (from, to)
    "zone_mid_dx": 177.0, "zone_mid_dy": -4.0,      # 禁区寻宝's middle button, from the middle of its 返回
    "zone_mid_box": (-98.0, -20.0, 98.0, 20.0),     # ... its face, around that
    "label_min_x": 350.0,               # the right column's labels of the main page
    "medal_dx": (71.0, 140.0, 209.0, 278.0, 347.0),     # the five medals of the arena's 每日挑战, from the
    "medal_dy": 4.0, "medal_slack": 10.0,               # middle of that label; a 已领取 within this of one is its own
    "shop_icon_dy": -25.0,              # the arena's shop button, from the middle of its 商城
    "shop_cols": (111.0, 247.0, 383.0),     # the bars (免费, a price) of a shop row's three tiles
    "shop_row_dy": 163.0, "shop_row_pitch": 172.5,      # a section's first row of bars under the middle of its
    "shop_slack": 4.0,                                  # header, and the next rows; a bar within this is the tile's
                                                        # (found within 1; a 300's bar passes for a 30's 6 beside it)
    "shop_window": (215.0, 772.0),      # a bar is in sight between these heights (the tabs lie below)
    "shop_drag": (315.0, 650.0, 315.0, 400.0),          # one drag of the shop's list, between two columns of tiles
    "shop_blank": (248.0, 700.0),       # beside the shop's 购买确认: closes it (a tile's picture without one)
    "pay_dx": 8.5, "pay_dy": 21.5, "pay_slack": 3.0,    # the price on 购买确认's button, from the middle of its 购买
    "star_blank": (60.0, 640.0),        # beside a spin's gift (超级幸运星): closes it
    "skip_box_dx": 51.0,                # the box of 跳过动画, from the middle of those words
    "wf_strip_drag": (430.0, 829.0, 180.0, 829.0),      # one drag of 超值福利's tabs: the later ones come in
    "wf_free_max": (250.0, 420.0),      # the first pack's 免费 (推荐商品) lies left of and above this
    "wf_plus_blank": (248.0, 60.0),     # beside 特权+ (above it): closes it
    "wf_list_drag": (166.0, 740.0, 166.0, 300.0),       # one drag of the 充值 tab, between two columns of its tiles
                                                        # (they sell for money: a gesture is never begun on one)
    "gem_dx": 17.0, "gem_dy": 186.0, "gem_slack": 8.0,  # the bar of 购买钻石's first tile, from the middle of that header
    "wf_window": 770.0, "wf_middle": 480.0,     # ... in sight above this height; where a drag brings it to
}
LABEL_TH = 0.9              # a main page label, a tab, a title, a button's words
PRICE_TH = 0.93             # a row's price (20, 100): the 30 of the other currency scores 0.81 on the 20
PRIZE_TH = 0.93             # 观赏大奖's 领取 (0.87 on its 已领取) and 已领取 (0.79 on 领取)
THUMB_TH = 0.9              # a thumb (other pages score up to 0.81)
BRIGHT = 0.8                # a button is in turn from this share of its picture's brightness on (a row that
                            # is not: 0.5; a picture is found whatever the dimming)
TV_GIFTS = 12               # gifts of the TV list
TV_TAPS = 20                # taps on 免费领取 at most in one run
TV_DRAGS = 10               # drags of the TV list at most
TV_UNMOVED = 3              # drags in a row that moved nothing: the list's end (one that moves nothing may be a
                            # gesture the game did not take)
STUCK_MAX = 3               # looks in a row at a 恭喜获得 that does not close: the step is given up
SIGN_TAPS = 10              # taps on 签到 at most
SIGN_DRAGS = 3              # drags of the calendar while no 签到 is in sight
GIFT_ROWS = 8               # rows of 星际礼遇 taken at most in one run
GIFT_PRICES = (20, 100)     # diamonds a row may cost (the user's rule: the first two 购买)
LIKE_TAPS = 6               # taps on thumbs of one board at most (three likes; a tap may be lost)
REWARD_WAIT = 8             # seconds 恭喜获得 is given to come
BOX_WAIT = 40               # seconds the ten gifts are given to come out (about 12)
GACHA_WAIT = 30             # ... and the gacha's
BLANK_TAPS = 5              # taps on an empty spot to close a page of gifts
BANNER_WAIT = 8             # seconds a gift banner is given to pass (two lanes cross the top of the lottery page)
ARENA_REFRESHES = 60        # refreshes of the challenge list for 50 diamonds at most in one run
ARENA_LEAD = 130            # (the user's number) as the first and ahead of the second by more than this, the
                            # second is not looked for: anybody on the list is fought, no refresh to find him
ARENA_ROW_SAME = 20         # logical px between two looks' rows of the challenge list that are the same row
                            # (ArenaFight.challenge_rows tells a list's rows apart by as much)
ARENA_TICKETS = 10          # free tickets a day (每日0点重置至10张)
ARENA_BAD_ROUNDS = 3        # rounds in a row that came to nothing before the arena is left for this run
ARENA_FRUITLESS = 20        # refreshes for diamonds in a row that did not bring the one to fight: the arena is
                            # left for this run (from the 13th place the list held nobody above 1428 points in
                            # six refreshes, the second had 1739: he is offered to those near him only)
ADV_DRAGS = 8               # drags of the 星际冒险 list for a row
ADV_DOWN = 3                # ... those for a row that is not in sight go down the list first, this many, then back up
CH_TABS = (("Candy", "糖果挑战"), ("Game", "电玩挑战"), ("Micro", "微观挑战"), ("Beast", "异兽挑战"))
CH_ROUNDS = 5               # taps on a tab's 扫荡: the free tickets, the purchase, the bought ones, the look
                            # that opens nothing, one to spare
CH_DIALOG_WAIT = 4          # seconds 扫荡 is given to open 快速扫荡 or 购买确认
CH_QUIET_TAPS = 2           # taps on 扫荡 in a row that opened neither: the tab is done (one may have been lost)
CH_SETTLE = 0.8             # seconds a dialog gets to come to rest before its buttons are looked for (it slides in)
MOST_SPREAD = 40            # 最大 is still to be tapped while its face is purple (its colours 78 and more apart);
                            # grey (0 apart) once the number is the most there is
MINE_LOOKS = 6              # looks at 梦幻矿星 for one plain reading of its bricks
ZONE_WAIT = 90              # seconds 禁区寻宝 is given to read 选择祝福 after 跃迁 (one tap: the user's rule)
MEDAL_ROUNDS = 2            # times a medal's place is tapped at most in one run (a tap may be lost)
MEDAL_WAIT = 40             # seconds the step has for its looks at the arena page (a banner on it passes)
SHOP_TH = 0.9               # a shop tile's bar (免费, a price): 0.95 on a dimmed one once the list was dragged
                            # (the tile reads 已领取), another price 0.90 at the most; what is paid is read on
                            # the dialog (PAY_TH), which does not scroll
PAY_TH = 0.95               # the price for one piece on 购买确认's button (another: 0.86 at the most)
SHOP_DRAGS = 6              # drags of the shop's list for a section
BLIND_DOWN = 2              # drags down a list for a header that is not in sight before the list is gone back
                            # up for it (a list keeps its place while its page is open, and the 充值 tab's
                            # from one visit to the next: the header may lie above)
BLIND_STEP = 300.0          # ... each this long: less than the list's window, so no header is passed over
STAR_TAPS = 14              # taps on a tab's 免费次数 at most in one run (ten free spins a day, two that bring
STAR_QUIET = 2              # nothing say they are used up: the button looks the same with none left, and a
                            # tap on it then does nothing; one may have been lost)
STAR_WAIT = 8               # seconds a spin's gift is given to come (at once with 跳过动画)
GET_TH = 0.94               # a yellow 领取 (the grey 已领取 scores 0.88)
WF_DRAGS = 10               # drags of the 充值 tab for its 购买钻石
GEMS_TH = 0.8               # that header and its tile's 免费: the page's pattern shows through them and stays
                            # where it is while the list moves (0.87 at another height; 购买点券, the tab's
                            # other header, is under 0.75), so the 免费 is told by its place under the header
HOME_WAIT = 60              # seconds spent on getting back to the main page
ELSEWHERE_MAX = 3           # times a run logs in again after 账号在其他设备登录 before it gives up
STEPS = ("tv", "sign", "gift", "rank", "box", "gacha", "challenge", "mine", "zone", "arena", "medal", "shop",
         "star", "welfare")
# the arena's shop (商城): its tabs in the order they are gone through, each with its tiles: (the section's
# header, row, column, the picture on the tile's bar, what it is, the price for one piece on 购买确认's
# button (None: 免费, no dialog), whether 最大 is bought). The user's list; the places are theirs too.
SHOP = (
    ("Arena", "竞技场", (
        ("ZDtShopLimit", 0, 0, "ZDtShopFree", "免费 (荣誉奖牌)", None, False),
        ("ZDtShopLimit", 0, 1, "ZDtShopP30m", "1级星核 (30 medals a piece, 最大)", "ZDtShopPay30m", True))),
    ("Star", "幸运星", (
        ("ZDtShopLimit", 0, 0, "ZDtShopFree", "免费 (幸运星币)", None, False),)),
    ("Store", "星际百货", (
        ("ZDtShopDaily", 0, 0, "ZDtShopP300", "铁块 (300 diamonds)", "ZDtShopPay300", False),
        ("ZDtShopDaily", 0, 2, "ZDtShopP1600", "高级抽奖券 (1600 diamonds)", "ZDtShopPay1600", False),
        ("ZDtShopDaily", 2, 0, "ZDtShopP400", "臻品扭蛋 (400 diamonds a piece, 最大)", "ZDtShopPay400", True),
        ("ZDtShopSupply", 0, 0, "ZDtShopFree", "免费 (免费骰子)", None, False),
        ("ZDtShopSupply", 0, 1, "ZDtShopFree", "免费 (随机钻石)", None, False),
        ("ZDtShopSupply", 0, 2, "ZDtShopP200", "随机骰子 (200 diamonds)", "ZDtShopPay200", False))),
)
STATE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "daily_tasks.json")
KEPT_SHOTS = 4              # pictures of each kind in KEPT that are kept without --debug-shots (the newest)
# save_debug's names that are kept in any case: what stopped a step cannot be looked at afterwards
KEPT = ("no_reward", "gift_prompt", "gift_odd", "box_odd", "gacha_odd", "not_home", "tab", "adventure", "ch_odd",
        "mine_odd", "zone_jump", "zone_odd", "medal_odd", "shop_odd", "star_odd", "wf_odd")
DEBUG_DIR = None            # --debug-shots: the page at every step, to pics/<platform>/zone/debug/


def game_day():
    """The game's day (it turns at 0:00 Beijing time), whatever the clock's zone."""
    return time.strftime("%Y-%m-%d", time.gmtime(time.time() + 8 * 3600))


def load_state(path=STATE_FILE):
    """{"day", "done": {step: True}, "arena_fights": n} of today; an empty one for a new day or
    a file that cannot be read."""
    fresh = {"day": game_day(), "done": {}, "arena_fights": 0}
    try:
        with open(path, encoding="utf-8") as f:
            state = json.load(f)
        if isinstance(state, dict) and state.get("day") == fresh["day"] and isinstance(state.get("done"), dict):
            return {"day": state["day"], "done": state["done"], "arena_fights": int(state.get("arena_fights", 0))}
    except (OSError, ValueError, TypeError):
        pass
    return fresh


def save_state(state, path=STATE_FILE):
    try:
        with open(path + ".tmp", "w", encoding="utf-8") as f:
            json.dump(state, f)
        os.replace(path + ".tmp", path)
        return True
    except OSError as e:
        log(f"The day's state was not saved ({e})")
        return False


def tickets_read(digits):
    """The tickets left, from what the arena page's digit pictures make of the counter "N/10":
    its slash reads as a 7 (or not at all). None for anything else."""
    m = re.fullmatch(r"(\d{1,2})[7?]10", digits or "")
    if m is None or int(m.group(1)) > ARENA_TICKETS:
        return None
    return int(m.group(1))


def second_span(rank, top):
    """(floor, ceiling, who) for the podium's second: a challenge row is his when its score lies
    between the middle to the third's and the middle to the first's (the list's scores are those
    of now, the podium's may be older: see arena_fight.targets_floor). `top`: the podium's
    scores, first to third. When the second is us, the first is fought (打死他's rule)."""
    if rank == 2:
        floor, _ = targets_floor(rank, top, -1)
        return floor, None, "the first (the second is us)"
    floor = min(top[1], (top[1] + top[2]) // 2 + 1)
    ceiling = None if rank == 1 else max(top[1], (top[0] + top[1]) // 2)
    return floor, ceiling, "the podium's second"


class DailyTasks(ArenaFight):
    def __init__(self, dry_run=False, steps=STEPS, arena_refreshes=ARENA_REFRESHES, arena_lead=ARENA_LEAD):
        self.steps = tuple(steps)
        self.arena_lead = arena_lead
        self.ahead = None               # as the first: our points over the second's at the last look (None: not the first)
        self.fought_rows = []           # where on the list (y) the rows fought since its last refresh are
        self.state = load_state()
        self.tickets = None             # the arena's tickets as the counter read last (None: not read)
        self.tickets_out = False        # the counter read 0, or the ticket prompt came
        self.dry_blocked = False        # (a dry run) a page was met that only a tap that spends would leave
        self.elsewhere = 0
        super().__init__(dry_run=dry_run, max_buys=0, lead=0, both_within=-1, max_refreshes=arena_refreshes,
                         watch=0)

    def announce(self):
        done = ", ".join(k + ("" if v is True else " (tapped only)") for k, v in self.state["done"].items() if v) or "nothing"
        log(f"DailyTasks ready: {', '.join(self.steps)}; the day {self.state['day']} (kept as done: {done}; "
            f"arena fights {self.state['arena_fights']}); at most {self.max_refreshes} arena refreshes for diamonds, "
            f"anybody is fought from a lead of more than {self.arena_lead} points on"
            f"{', dry run' if self.dry_run else ''} (code={_code_version()})")

    # ------------------------------------------------------------------ stop / debug / state
    def on_term(self, signum, frame):
        first = not self.stop_requested
        self.stop_requested = True
        if first:
            log("Stop requested: ending after the tap in hand")

    def save_debug(self, name):
        """The page as it is, to the debug folder: with --debug-shots every one; without it those
        of KEPT (of each kind the newest KEPT_SHOTS stay)."""
        if not DEBUG_DIR and name not in KEPT:
            return
        folder = DEBUG_DIR or os.path.join(os.path.dirname(single_find_map["ZBase"]), "debug")
        try:
            os.makedirs(folder, exist_ok=True)
            self.invalidate_shot()
            stamp = time.strftime("%H%M%S" if DEBUG_DIR else "%Y%m%d_%H%M%S")
            path = os.path.join(folder, f"{stamp}_dt_{name}.png" if DEBUG_DIR else f"kept_{stamp}_dt_{name}.png")
            if not cv2.imwrite(path, cv2.cvtColor(self.shot()[0], cv2.COLOR_RGB2BGR)):
                log(f"Debug shot not saved: {path} could not be written")
                return
            log(f"Debug shot saved: {path}")
            if not DEBUG_DIR:
                same = sorted(f for f in os.listdir(folder) if f.startswith("kept_") and f.endswith(f"_dt_{name}.png"))
                for old in same[:-KEPT_SHOTS]:
                    os.remove(os.path.join(folder, old))
        except (OSError, cv2.error) as e:
            log(f"Debug shot not saved ({e})")

    def today(self):
        """The day's state; begun anew when the day turned while the script ran."""
        if self.state["day"] != game_day():
            self.state = load_state()
        return self.state

    def is_done(self, step):
        return self.today()["done"].get(step) is True

    def mark(self, step, value, day):
        """`value` for `step` in the state of `day`, the game's day when the step's tap was sent:
        "tapped" for a draw whose tap went out, True once its gifts were seen (or the step is
        over for the day). A day that has turned since keeps nothing of it: the tap was the old
        day's."""
        if self.today()["day"] != day:
            return
        self.state["done"][step] = value
        save_state(self.state)

    def draw_made(self, step, what):
        """None when the draw `step` is still to be made today; else the step's result: True
        (made, its gifts were seen), False (its tap went out and nothing showed that the draw
        was made: not tapped a second time, that would be a second draw)."""
        seen = self.today()["done"].get(step)
        if seen is True:
            log(f"{what} was made today already")
            return True
        if seen:
            log(f"{what} was tapped today and its gifts were not seen: it is not tapped again (a second tap "
                f"would be a second draw); look at the page by hand")
            return False
        return None

    # ------------------------------------------------------------------ looking
    def look(self):
        """(color, gray) of the screen as it is now."""
        self.invalidate_shot()
        return self.shot()

    def at(self, key, gs, th=LABEL_TH):
        return get_center_with_path(single_find_map[key], gs, th)

    def all_at(self, key, gs, th=LABEL_TH):
        """Every place of the picture `key` on the capture, top to bottom, left to right."""
        pts = [Point(cx / self.sft, cy / self.sft) for cx, cy, _ in find_all_with_path(single_find_map[key], gs, th)]
        return sorted(pts, key=lambda p: (round(p.y / 10), p.x))

    def brightness(self, key, gs, c):
        """How bright the picture `key` found at `c` is on the capture, as a share of the
        picture's own brightness (1.0: as it was cut; 0.5: a row that is not in turn, a page
        under a popup)."""
        picture = cv2.imread(single_find_map[key], 0)
        h, w = picture.shape
        x, y = max(0, int(c.x * self.sft - w / 2)), max(0, int(c.y * self.sft - h / 2))
        patch = gs[y:y + h, x:x + w]
        return float(patch.mean()) / max(1.0, float(picture.mean())) if patch.size else 0.0

    def lit(self, key, gs, th=LABEL_TH):
        """The places of `key` that are as bright as its picture."""
        return [c for c in self.all_at(key, gs, th) if self.brightness(key, gs, c) >= BRIGHT]

    # ------------------------------------------------------------------ the way home and to a page
    def on_main(self, gs):
        """The game's main page with nothing on it: 星际玩法 and 星球活动, as bright as their
        pictures (a popup dims the page, and a picture is found whatever the dimming)."""
        play = self.at("ZWbPlay", gs, MATCH_TH)
        label = self.main_label("ZDtActivity", gs)
        return (play is not None and label is not None and self.brightness("ZWbPlay", gs, play) >= BRIGHT
                and not self.visible("ZWbTitle", gs) and not self.visible("ZAutoThrowing", gs))

    def main_label(self, key, gs, right=False):
        """A label of the main page's left column (`right`: of its right one), or None."""
        if right:
            return next((c for c in self.all_at(key, gs) if c.x >= DT["label_min_x"]), None)
        return next((c for c in self.all_at(key, gs) if c.x <= DT["label_max_x"]), None)

    def step_home(self, gs):
        """One tap on the way to the main page from a page of this script (a gift that is being
        handed out is taken, a purchase prompt cancelled), else from those the arena and the
        boss scripts know (ArenaFight.step_home)."""
        if self.visible("ZContinueHint", gs):
            c = self.at("ZContinueHint", gs, MATCH_TH)
            self.click(c.x, c.y + CONTINUE_TAP_DY, 1.5, "点击任意处继续", force=True)
            return True
        if self.visible("ZDtSkipAd", gs, LABEL_TH):
            if self.dry_run:                # (使用 spends a 广告券 and takes the gift; 不使用 plays the video)
                if not self.dry_blocked:
                    log("[DRY] 跳过广告 is open (an earlier run left it): neither button is tapped in a dry run; "
                        "the page stays as it is")
                    self.dry_blocked = True
                return False
            c = self.use_button(gs)
            if c is not None:
                self.click(c.x, c.y, 2.0, "使用 (a 跳过广告 left open)", force=True)
                return True
        if any(self.visible(k, gs) for k in ("ZDtGiftPrompt20", "ZDtGiftPrompt100")):
            c = self.at("ZArBuyCancel", gs, MATCH_TH)
            if c is not None:
                self.click(c.x, c.y, 1.5, "取消 (a purchase prompt left open)", force=True)
                return True
        if self.visible("ZDtBoxShare", gs, LABEL_TH):
            if self.visible("ZDtStarTitle", gs, LABEL_TH):
                self.click(*DT["star_blank"], 1.5, "close the spin's gift", force=True)
            else:
                self.click(*DT["box_blank"], 1.5, "close the ten gifts", force=True)
            return True
        if self.shop_open(gs):
            if self.visible("ZDtChLimit", gs, LABEL_TH):
                self.click(*DT["shop_blank"], 1.5, "close the dialog (商城)", force=True)
                return True
            c = self.at("ZDtShopClose", gs)
            if c is not None and self.shop_plain(gs):       # (not through a popup that is not known)
                self.click(c.x, c.y, 2.0, "X (商城)", force=True)
                return True
            # something else lies on the shop (medals or diamonds ran short?): a prompt's 取消, never its
            # other button; else what the ways home further down know (a 恭喜获得 without its hint, an X)
            c = self.at("ZArBuyCancel", gs, MATCH_TH)
            if c is not None:
                self.click(c.x, c.y, 1.5, "取消 (a prompt on 商城)", force=True)
                return True
        if self.visible("ZDtWfPlusTitle", gs, LABEL_TH):
            self.click(*DT["wf_plus_blank"], 1.5, "close 特权+ (a tap beside it)", force=True)
            return True
        if self.star_plain(gs):
            c = self.at("ZDtStarClose", gs)
            if c is not None:
                self.click(c.x, c.y, 2.0, "X (超级幸运星)", force=True)
                return True
        if self.gacha_dimmed(gs):
            self.click(*DT["gacha_blank"], 1.5, "close the gacha's gifts", force=True)
            return True
        on_challenge = self.challenge_open(gs)
        if on_challenge and self.seen("ZDtChQuick", "ZDtChLimit", gs=gs, th=LABEL_TH):
            self.click(*DT["ch_blank"], 1.5, "close the dialog (星际挑战)", force=True)
            return True
        if on_challenge and self.challenge_plain(gs):
            # (only with nothing on the page: under a popup that is not known the fixed spot
            # could be one of its buttons; 取消 and X of such a one are looked for further down)
            self.click(*DT["ch_outside"], 2.0, "leave 星际挑战 (a tap under the page)", force=True)
            return True
        back = self.at("ZDtZoneBack", gs)
        if back is not None and self.visible("ZDtZoneTitle", gs, LABEL_TH):
            self.click(back.x, back.y, 2.0, "返回 (禁区寻宝)", force=True)
            return True
        for key, what in (("ZDtMineClose", "X (梦幻矿星)"), ("ZDtRankBack", "← (leave the board)"),
                          ("ZDtBack", "← (leave the page)")):
            c = self.at(key, gs)
            if c is not None:
                self.click(c.x, c.y, 2.0, what, force=True)
                return True
        if on_challenge:
            c = self.at("ZArBuyCancel", gs, MATCH_TH)   # (a prompt on the challenge page: 取消, never its other button)
            if c is not None:
                self.click(c.x, c.y, 1.5, "取消 (a prompt on 星际挑战)", force=True)
                return True
            return False
        return super().step_home(gs)

    def use_button(self, gs):
        """使用 of 跳过广告: the one of its two buttons that lies right of the dialog's middle. The
        left one reads 不使用, which holds the same two characters (0.91 on this picture) and
        would play the video: with the right one out of sight (a banner on it) nothing is given."""
        title = self.at("ZDtSkipAd", gs)
        if title is None:
            return None
        right = [c for c in self.all_at("ZDtUse", gs, MATCH_TH) if c.x >= title.x + DT["use_min_dx"]]
        return max(right, key=lambda c: c.x) if right else None

    def skip_ad(self):
        """跳过广告 is open: 使用 (one 广告券 instead of the video). True when it closed."""
        for attempt in range(3):
            gs = self.look()[1]
            if not self.visible("ZDtSkipAd", gs, LABEL_TH):
                return True
            c = self.use_button(gs)
            if c is None:
                pause(0.7)
                continue
            self.click(c.x, c.y, 1.5, "使用 (a 广告券 skips the video)", force=True)
        return not self.visible("ZDtSkipAd", self.look()[1], LABEL_TH)

    def gacha_dimmed(self, gs):
        """Something lies on the gacha page (its gifts: they cover the buttons): the title is
        there and darker than its picture. None when the page is not the gacha's."""
        title = self.at("ZDtGachaTitle", gs)
        return None if title is None else self.brightness("ZDtGachaTitle", gs, title) < BRIGHT

    def go_home(self):
        """Back to the main page from whatever of this script's pages is open."""
        end = time.monotonic() + HOME_WAIT
        while time.monotonic() < end:
            gs = self.look()[1]
            if self.on_main(gs):
                self.inside = False
                return True
            if not self.step_home(gs):
                pause(1.0)
        self.save_debug("not_home")
        log("Could not get back to the main page")
        return False

    def home(self):
        """The main page with nothing on it and the dice at rest (WorldBoss.main_page ends a
        dice run and leaves the pages the other scripts know), or False."""
        for _ in range(3):
            if not self.main_page():
                return False
            self.inside = True              # (from here on pages of ours may be open)
            if self.on_main(self.look()[1]):
                return True
            if not self.go_home():          # (a popup lies on the main page)
                return False
        return False

    def open_from_main(self, label, what, *shown, right=False):
        """Main page -> the page behind the left column's icon `label` (`right`: the right
        column's); True when one of the pictures `shown` is seen."""
        for attempt in range(3):
            gs = self.look()[1]
            if any(self.visible(k, gs, LABEL_TH) for k in shown):
                return True
            c = self.main_label(label, gs, right)
            if c is None or not self.on_main(gs):
                pause(1.0)
                continue
            self.click(c.x, c.y + DT["icon_dy"], 1.5, what, force=True)
            end = time.monotonic() + PAGE_WAIT
            while time.monotonic() < end:
                gs = self.look()[1]
                if any(self.visible(k, gs, LABEL_TH) for k in shown):
                    return True
                pause(0.5)
            log(f"{what}: its page is not seen (attempt {attempt + 1})")
        return False

    def open_tab(self, tab, title, what):
        """The tab `tab` (its label while it is not the open one) of the page that is open; True
        when its `title` is seen."""
        end = time.monotonic() + PAGE_WAIT  # (for the page itself to come)
        taps = 0
        while taps < 3 and not self.stop_requested:
            gs = self.look()[1]
            if self.visible(title, gs, LABEL_TH):
                return True
            c = self.at(tab, gs)
            if c is None:
                if time.monotonic() >= end:
                    break
                pause(0.7)
                continue
            self.click(c.x, c.y, 1.5, what, force=True)
            taps += 1
            shown = time.monotonic() + 6
            while time.monotonic() < shown:
                if self.visible(title, self.look()[1], LABEL_TH):
                    return True
                pause(0.5)
            log(f"{what}: the tab's page is not seen (tap {taps})")
            end = time.monotonic() + PAGE_WAIT
        log(f"{what}: neither its page nor its tab is seen")
        self.save_debug("tab")
        return False

    def activity_tab(self, tab, title, what):
        """Main page -> the activity page -> its tab `tab`."""
        if not self.home():
            log("Not on the game's main page (星际玩法 and 星球活动 are not both seen)")
            return False
        # (known by the ← at its bottom left, whatever tab opens; the lottery page has it too)
        if not self.open_from_main("ZDtActivity", "星球活动", "ZDtBack"):
            log("The activity page did not open")
            return False
        return self.open_tab(tab, title, what)

    def title_shown(self, title):
        """The page with the title `title` is still the one on screen: looked for as long as a
        gift banner takes to pass over it."""
        end = time.monotonic() + BANNER_WAIT
        while True:
            if self.visible(title, self.look()[1], LABEL_TH):
                return True
            if time.monotonic() >= end or self.stop_requested:
                return False
            pause(0.7)

    def take_reward(self, what):
        """恭喜获得 comes after the tap on `what`: closed by a tap under its 点击任意处继续. False
        when it did not come."""
        if self.wait_seen(("ZWbReward",), REWARD_WAIT) is None:
            log(f"{what}: 恭喜获得 did not come")
            return False
        return self.press("ZContinueHint", "点击任意处继续", gone="ZWbReward", dy=CONTINUE_TAP_DY)

    # ------------------------------------------------------------------ 星球TV
    def close_reward(self):
        """A 恭喜获得 that is open: closed by a tap under its 点击任意处继续."""
        return self.press("ZContinueHint", "点击任意处继续", gone="ZWbReward", dy=CONTINUE_TAP_DY)

    def step_tv(self):
        if not self.activity_tab("ZDtTabTv", "ZDtTvTitle", "星球TV"):
            return False
        top, bottom = DT["tv_window"]
        taken = taps = drags = unmoved = misses = stuck = 0
        ended = False                       # the list was gone through to its end
        while not self.stop_requested and taps < TV_TAPS:
            color, gs = self.look()
            if self.visible("ZWbReward", gs):       # (one left open)
                stuck = 0 if self.close_reward() else stuck + 1
                if stuck >= STUCK_MAX:
                    log("星球TV: a 恭喜获得 does not close: left as it is")
                    self.save_debug("no_reward")
                    return False
                continue
            stuck = 0
            if self.visible("ZDtSkipAd", gs, LABEL_TH):
                if self.dry_run:
                    log("[DRY] 跳过广告 is open (an earlier run left it): 使用 is not tapped in a dry run")
                    return False
                c = None
            else:
                c = next((p for p in self.all_at("ZDtFreeGet", gs) if top <= p.y <= bottom), None)
                if c is None:
                    # none in sight: the next rows, until the list does not move any more
                    if unmoved >= TV_UNMOVED:
                        ended = True
                        break
                    if drags >= TV_DRAGS:
                        break
                    if not self.visible("ZDtTvTitle", gs, LABEL_TH):    # (a drag only on the page it is meant for)
                        if self.title_shown("ZDtTvTitle"):
                            continue
                        log("星球TV: its page is not on the screen any more")
                        self.save_debug("tab")
                        return False
                    before = gs[int(top * self.sft):int(bottom * self.sft)].copy()
                    x1, y1, x2, y2 = DT["tv_drag"]
                    dx = DT["drag_columns"][drags % len(DT["drag_columns"])]
                    drag(*self.to_real(x1 + dx, y1), *self.to_real(x2 + dx, y2))
                    drags += 1
                    self.wait_still()
                    after = self.look()[1][int(top * self.sft):int(bottom * self.sft)]
                    unmoved = unmoved + 1 if self.frame_diff(before, after) < 2.0 else 0
                    continue
                if self.dry_run:
                    log(f"[DRY] 免费领取 at ({c.x:.0f},{c.y:.0f}) would be taken; nothing is tapped")
                    return True
                taps += 1
                if not self.click(c.x, c.y, 1.0, "免费领取", force=True):
                    continue
            k = self.wait_seen(("ZDtSkipAd", "ZWbReward"), 6)
            if k == "ZDtSkipAd" and not self.skip_ad():
                k = None
            if k is None or not self.take_reward("免费领取"):
                misses += 1
                self.save_debug("no_reward")
                if misses >= 3:
                    log("星球TV: a gift's 免费领取 did not hand it out three times: left as it is")
                    return False
                continue
            taken += 1
        # 观赏大奖: 领取 once five gifts were taken (已领取 afterwards)
        gs = self.look()[1]
        prize = self.at("ZDtTvPrize", gs, PRIZE_TH)
        if prize is not None and not self.visible("ZDtTvPrizeDone", gs, PRIZE_TH) and not self.stop_requested:
            if self.dry_run:
                log("[DRY] 观赏大奖's 领取 would be taken")
            elif self.click(prize.x, prize.y, 1.0, "领取 (观赏大奖)", force=True) and self.take_reward("观赏大奖"):
                log("星球TV: 观赏大奖 taken")
        elif not self.visible("ZDtTvPrizeDone", gs, PRIZE_TH):
            log("星球TV: 观赏大奖 shows neither 领取 nor 已领取")
        left = [p for p in self.all_at("ZDtFreeGet", self.look()[1]) if top <= p.y <= bottom]
        log(f"星球TV: {taken} gifts taken in this run"
            + (f"; {len(left)} still read 免费领取" if left else "")
            + ("" if ended or self.dry_run else f"; the list was not gone through to its end ({taps} taps, {drags} drags)"))
        return self.dry_run or (ended and not left)

    # ------------------------------------------------------------------ 每日签到
    def step_sign(self):
        if not self.activity_tab("ZDtTabSign", "ZDtSignTitle", "每日签到"):
            return False
        signed = drags = stuck = 0
        while not self.stop_requested and signed < SIGN_TAPS:
            gs = self.look()[1]
            if self.visible("ZWbReward", gs):
                stuck = 0 if self.close_reward() else stuck + 1
                if stuck >= STUCK_MAX:
                    log("每日签到: a 恭喜获得 does not close: left as it is")
                    self.save_debug("no_reward")
                    return False
                continue
            stuck = 0
            c = next(iter(self.all_at("ZDtSign", gs)), None)
            if c is None:
                if drags >= SIGN_DRAGS:
                    break
                if not self.visible("ZDtSignTitle", gs, LABEL_TH):      # (a drag only on the page it is meant for)
                    if self.title_shown("ZDtSignTitle"):
                        continue
                    log("每日签到: its page is not on the screen any more")
                    self.save_debug("tab")
                    return False
                x1, y1, x2, y2 = DT["sign_drag"]    # (the month's later days are further down)
                dx = DT["drag_columns"][drags % len(DT["drag_columns"])]
                drag(*self.to_real(x1 + dx, y1), *self.to_real(x2 + dx, y2))
                drags += 1
                self.wait_still()
                continue
            if self.dry_run:
                log(f"[DRY] 签到 at ({c.x:.0f},{c.y:.0f}) would be tapped")
                return True
            if not self.click(c.x, c.y, 1.0, "签到", force=True):
                continue
            if not self.take_reward("签到"):
                self.save_debug("no_reward")
                return False
            signed += 1
        log(f"每日签到: {signed} days signed in this run")
        return True

    # ------------------------------------------------------------------ 星际礼遇
    def row_price(self, gs, buy):
        """The diamonds the row whose 购买 is at `buy` costs, when that is one of GIFT_PRICES."""
        for price in GIFT_PRICES:
            for c in self.all_at(f"ZDtGiftPrice{price}", gs, PRICE_TH):
                if (abs(c.x - buy.x - DT["price_dx"]) <= DT["price_slack"]
                        and abs(c.y - buy.y - DT["price_dy"]) <= DT["price_slack"]):
                    return price
        return None

    def buy_row(self, buy, price):
        """购买 of the row in turn, for `price` diamonds: 确定 when the prompt reads exactly that
        price, else 取消. True when the row was bought and its gifts were taken."""
        if not self.click(buy.x, buy.y, 1.0, f"购买 ({price} diamonds)", force=True):
            return False
        key = f"ZDtGiftPrompt{price}"
        others = tuple(f"ZDtGiftPrompt{p}" for p in GIFT_PRICES if p != price)
        if self.wait_seen((key,) + others + ("ZArBuyCancel",), 6) is None:
            log(f"购买 ({price}): no prompt came")
            self.save_debug("gift_prompt")
            return False
        if not self.prompt_exact(key):
            log(f"The prompt does not read 是否花费{price}钻石购买礼包: cancelled, nothing is bought")
            self.save_debug("gift_prompt")
            self.press("ZArBuyCancel", "取消 (purchase prompt)", gone="ZArBuyCancel")
            return False
        if not self.press("ZArBuyOk", f"确定 (the row for {price} diamonds)", gone=key):
            log("确定 did not close the prompt (no diamonds left?): cancelled")
            self.press("ZArBuyCancel", "取消 (purchase prompt)", gone="ZArBuyCancel")
            return False
        return self.take_reward(f"the row for {price} diamonds")

    def step_gift(self):
        if not self.activity_tab("ZDtTabGift", "ZDtGiftTitle", "星际礼遇"):
            return False
        frees = spent = 0
        bought = []
        for _ in range(GIFT_ROWS):
            if self.stop_requested:
                break
            gs = self.look()[1]
            if self.visible("ZWbReward", gs):
                self.close_reward()
                continue
            free, buy = self.lit("ZDtGiftFree", gs), self.lit("ZDtGiftBuy", gs)
            if len(free) + len(buy) != 1:
                if free or buy:
                    log(f"星际礼遇: {len(free)} 免费 and {len(buy)} 购买 look in turn at once: nothing is tapped")
                    self.save_debug("gift_odd")
                    return False
                log("星际礼遇: no row is in turn (all taken, or the list is not where a day's list opens)")
                break
            if free:
                if self.dry_run:
                    log("[DRY] the row in turn is 免费: it would be taken")
                    return True
                if not self.click(free[0].x, free[0].y, 1.0, "免费 (星际礼遇)", force=True):
                    continue
                if not self.take_reward("免费"):
                    self.save_debug("no_reward")
                    return False
                frees += 1
                continue
            price = self.row_price(gs, buy[0])
            if price is None or price in bought:
                log("星际礼遇: the row in turn is a 购买 that is not one for "
                    f"{' or '.join(str(p) for p in GIFT_PRICES)} diamonds: the day's rows end here")
                break
            if self.dry_run:
                log(f"[DRY] the row in turn is 购买 for {price} diamonds: it would be bought")
                return True
            if not self.buy_row(buy[0], price):
                return False
            bought.append(price)
            spent += price
        log(f"星际礼遇: {frees} 免费 and {len(bought)} 购买 ({spent} diamonds) in this run")
        return True

    # ------------------------------------------------------------------ 排行榜
    def like(self, board):
        """The thumbs of the board that is open: tapped while one is in sight (three likes a day;
        they are gone with the third). True when no thumb is left (a dry run: True)."""
        taps = 0
        gone = 0
        while taps < LIKE_TAPS and not self.stop_requested:
            thumbs = self.all_at("ZDtThumb", self.look()[1], THUMB_TH)
            if not thumbs:
                gone += 1
                if gone >= 2:               # (looked at twice: none is left)
                    break
                pause(1.0)
                continue
            gone = 0
            if self.dry_run:
                log(f"[DRY] {board}: {len(thumbs)} thumbs in sight; none is tapped")
                return True
            if self.click(thumbs[0].x, thumbs[0].y, 1.2, f"thumb ({board})", force=True):
                taps += 1
        left = len(self.all_at("ZDtThumb", self.look()[1], THUMB_TH))
        log(f"{board}: {taps} taps on thumbs" + (f"; {left} thumbs are still there" if left else "; no thumb is left"))
        return not left

    def step_rank(self):
        if not self.home():
            log("Not on the game's main page (星际玩法 and 星球活动 are not both seen)")
            return False
        if not self.open_from_main("ZDtRank", "排行榜", "ZDtRankTitle"):
            log("排行榜 did not open")
            return False
        c = self.at("ZDtRankWealth", self.look()[1])
        if c is None:
            log("排行榜: the 财富周榜 card is not seen")
            return False
        self.click(c.x, c.y, 1.5, "财富周榜", force=True)
        if not self.open_tab("ZDtBoardWealth", "ZDtBoardWealthOn", "财富周榜 (tab)"):
            return False
        wealth = self.like("财富周榜")
        if self.stop_requested:
            return wealth
        if not self.open_tab("ZDtBoardPop", "ZDtBoardPopOn", "人气周榜 (tab)"):
            return False
        return self.like("人气周榜") and wealth

    # ------------------------------------------------------------------ 抽奖
    def open_lottery(self):
        if not self.home():
            log("Not on the game's main page (星际玩法 and 星球活动 are not both seen)")
            return False
        if not self.open_from_main("ZDtDraw", "抽奖", "ZDtBoxTitle", "ZDtGachaTitle"):
            log("抽奖 did not open")
            return False
        return True

    def normal_box(self):
        """普通盲盒 is the box that is picked: the frame of its tile is yellow (the page's title
        says so too, but gift banners cross it). Its tile is tapped until it is. The tile's
        label, or None."""
        for attempt in range(4):
            color, gs = self.look()
            label = self.at("ZDtBoxNormal", gs)
            if label is None:
                pause(1.0)
                continue
            x1, y1, x2, y2 = (int((v + (label.x, label.y)[i % 2]) * self.sft) for i, v in enumerate(DT["tile_frame"]))
            r, g, b = color[y1:y2, x1:x2, :3].reshape(-1, 3).mean(0)
            if r > 190 and g > 140 and b < 130:     # (236, 185, 51 picked; 119, 56, 171 not)
                return label
            self.click(label.x + DT["tile_dx"], label.y + DT["tile_dy"], 1.5, "普通盲盒", force=True)
        log("抽奖: 普通盲盒 does not become the box that is picked")
        return None

    def step_box(self):
        made = self.draw_made("box", "盲盒: 抽十次")
        if made is not None:
            return made
        if not self.open_lottery() or not self.open_tab("ZDtTabBox", "ZDtBoxTitle", "盲盒机"):
            return False
        if self.normal_box() is None:
            self.save_debug("box_odd")
            return False
        gs = self.look()[1]
        c = next((p for p in self.all_at("ZDtDraw10", gs) if p.x >= DT["draw_min_x"]), None)
        if c is None:
            log("盲盒: 抽十次 is not seen")
            self.save_debug("box_odd")
            return False
        if self.dry_run:
            log("[DRY] 普通盲盒 is picked; 抽十次 would be tapped once")
            return True
        day = self.today()["day"]
        sent = self.click(c.x, c.y, 1.0, "抽十次 (普通盲盒)", force=True)
        self.mark("box", "tapped", day)     # (at once, also for a tap adb may have lost: a second one would be a second ten)
        if not sent:
            return False
        if self.wait_seen(("ZDtBoxShare",), BOX_WAIT) is None:
            log("盲盒: the ten gifts' page (炫耀) did not come after 抽十次")
            self.save_debug("box_odd")
            return False
        self.mark("box", True, day)
        for _ in range(BLANK_TAPS):
            self.click(*DT["box_blank"], 1.5, "close the ten gifts", force=True)
            if not self.visible("ZDtBoxShare", self.look()[1], LABEL_TH):
                break
        log("盲盒: 抽十次 made (普通盲盒)")
        return True

    def step_gacha(self):
        made = self.draw_made("gacha", "扭蛋: 扭50次")
        if made is not None:
            return made
        if not self.open_lottery() or not self.open_tab("ZDtTabGacha", "ZDtGachaTitle", "扭蛋机"):
            return False
        find = lambda gs: next((p for p in self.all_at("ZDtGacha50", gs) if p.x >= DT["gacha_min_x"]), None)
        gs = self.look()[1]
        c = find(gs)
        if c is None or self.brightness("ZDtGacha50", gs, c) < BRIGHT:
            log("扭蛋: 扭50次 is not seen (or something lies on the page)")
            self.save_debug("gacha_odd")
            return False
        if self.dry_run:
            log("[DRY] 扭50次 would be tapped once")
            return True
        day = self.today()["day"]
        sent = self.click(c.x, c.y, 1.0, "扭50次", force=True)
        self.mark("gacha", "tapped", day)   # (at once, also for a tap adb may have lost: a second one would be a second fifty)
        if not sent:
            return False
        # the gifts come out one by one on the dimmed page; a tap beside them closes it
        end = time.monotonic() + GACHA_WAIT
        dimmed = False
        while time.monotonic() < end and not dimmed:
            dimmed = bool(self.gacha_dimmed(self.look()[1]))
            if not dimmed:
                pause(0.5)
        if not dimmed:
            log("扭蛋: the gifts' page did not come after 扭50次")
            self.save_debug("gacha_odd")
            return False
        self.mark("gacha", True, day)
        time.sleep(4)                       # (the game's own time: the gifts are still coming out)
        for _ in range(BLANK_TAPS):
            self.click(*DT["gacha_blank"], 1.5, "close the gacha's gifts", force=True)
            if self.gacha_dimmed(self.look()[1]) is False:
                break
        log("扭蛋: 扭50次 made")
        return True

    # ------------------------------------------------------------------ 星际冒险's rows
    def open_adventure(self, row, what, *shown):
        """Main page -> 星际玩法 -> the 星际冒险 list -> the 立即前往 of the row whose title is the
        picture `row`; True when one of the pictures `shown` is seen. The list is dragged for a
        row that is not in sight: on down while the row is in sight and its button is not yet,
        else ADV_DOWN times down and then back up (the list was at its top each time it was
        opened on the phone; should it keep its place, the row may be above)."""
        if not self.home():
            log("Not on the game's main page (星际玩法 and 星球活动 are not both seen)")
            return False
        if not self.press("ZWbPlay", "星际玩法", appears="ZWbTitle"):
            log("The 星际冒险 list did not open")
            return False
        taps = drags = blind = away = 0
        while taps < 3 and not self.stop_requested:
            gs = self.look()[1]
            if any(self.visible(k, gs, LABEL_TH) for k in shown):
                return True
            if not self.list_plain(gs):
                # not the list (any more), or something lies on it: nothing is tapped or dragged
                # on a page that is not known (a drag meant for the list moved the main page's
                # board once, 2026-12-24); a gift banner on the title passes
                away += 1
                if away > BANNER_WAIT:
                    break
                pause(1.0)
                continue
            away = 0
            c = self.at(row, gs)
            if c is not None and c.y + DT["go_dy"] <= DT["go_max_y"]:
                self.click(c.x + DT["go_dx"], c.y + DT["go_dy"], 1.5, f"{what} 立即前往", force=True)
                taps += 1
                end = time.monotonic() + PAGE_WAIT
                while time.monotonic() < end:
                    if any(self.visible(k, self.look()[1], LABEL_TH) for k in shown):
                        return True
                    pause(0.5)
                log(f"{what} 立即前往: its page is not seen (tap {taps})")
                self.save_debug("adventure")
                continue
            if drags >= ADV_DRAGS:
                break
            x1, y1, x2, y2 = DT["list_drag"]
            if c is None:
                blind += 1
                if blind > ADV_DOWN:        # (not further down: back up the list)
                    y1, y2 = y2, y1
            drag(*self.to_real(x1, y1), *self.to_real(x2, y2))
            drags += 1
            self.wait_still()
        log(f"{what}: its row of the 星际冒险 list did not lead to its page")
        self.save_debug("adventure")
        return False

    def open_arena(self):
        """ArenaFight.open_arena. The arena's row is the list's first: when it is not in sight
        on the open list (a step before left the list further down and the game kept the
        place), the list is dragged back up first."""
        if self.press("ZWbPlay", "星际玩法", appears="ZWbTitle"):
            for _ in range(ADV_DOWN + 1):
                gs = self.look()[1]
                if not self.list_plain(gs) or self.at("ZArBanner", gs, MATCH_TH) is not None:
                    break
                x1, y1, x2, y2 = DT["list_drag"]
                drag(*self.to_real(x1, y2), *self.to_real(x2, y1))
                self.wait_still()
        return super().open_arena()

    def list_plain(self, gs):
        """The 星际冒险 list is on the capture with nothing on it: its title, as bright as its
        picture."""
        title = self.at("ZWbTitle", gs, MATCH_TH)
        return title is not None and self.brightness("ZWbTitle", gs, title) >= BRIGHT

    # ------------------------------------------------------------------ 星际挑战
    def challenge_open(self, gs):
        """The 星际挑战 page is on the capture, with or without a dialog on it: a tab's label (a
        picture is found whatever the dimming)."""
        return any(self.visible(f"ZDtChTab{key}", gs, LABEL_TH) for key, _ in CH_TABS)

    def challenge_plain(self, gs):
        """The 星际挑战 page with nothing on it: a tab's label as bright as its picture."""
        for key, _ in CH_TABS:
            c = self.at(f"ZDtChTab{key}", gs)
            if c is not None:
                return self.brightness(f"ZDtChTab{key}", gs, c) >= BRIGHT
        return False

    def close_dialog(self):
        """Whatever lies on the 星际挑战 page is closed without taking it: 快速扫荡 and 购买确认 by
        a tap beside them, a prompt by its 取消. True when the page is plain again."""
        for _ in range(3):
            gs = self.look()[1]
            if self.visible("ZWbReward", gs):
                self.close_reward()
            elif self.challenge_plain(gs) or not self.challenge_open(gs):
                return self.challenge_open(gs)
            elif self.seen("ZDtChQuick", "ZDtChLimit", gs=gs, th=LABEL_TH):
                self.click(*DT["ch_blank"], 1.5, "close the dialog (星际挑战)", force=True)
            else:
                c = self.at("ZArBuyCancel", gs, MATCH_TH)
                if c is None:
                    return False
                self.click(c.x, c.y, 1.5, "取消 (a prompt on 星际挑战)", force=True)
        return self.challenge_plain(self.look()[1])

    def most(self, title):
        """最大 of the dialog whose title is the picture `title`: tapped until its face is grey
        (the number is the most there is). The capture then, or None when that did not come or
        the dialog is gone."""
        for attempt in range(4):
            color, gs = self.look()
            c = self.at("ZDtChMax", gs)
            if c is None or not self.visible(title, gs, LABEL_TH):
                pause(0.6)                  # (still sliding in, or a banner on it)
                continue
            x, y = int(c.x * self.sft), int(c.y * self.sft)
            r, g, b = color[y - 18:y + 18, x - 28:x + 28, :3].reshape(-1, 3).mean(0)
            if max(r, g, b) - min(r, g, b) < MOST_SPREAD:
                return gs
            self.click(c.x, c.y, 0.8, "最大", force=True)
        return None

    def challenge_tab(self, key, name, later):
        """The tab `name` of the 星际挑战 page: its label is brought in by a drag of the strip
        (`later`: it is one of the last two) and its card tapped; True when its title is seen."""
        title, label = f"ZDtChTitle{key}", f"ZDtChTab{key}"
        taps = drags = 0
        while taps < 3 and not self.stop_requested:
            gs = self.look()[1]
            if self.visible(title, gs, LABEL_TH):
                return True
            c = self.at(label, gs)
            if c is None:
                if drags >= 4 or not self.challenge_open(gs):   # (a drag only on the page it is meant for)
                    break
                x1, y1, x2, y2 = DT["strip_drag"]
                if not later:               # (the first tabs: the strip the other way)
                    x1, x2 = x2, x1
                drag(*self.to_real(x1, y1), *self.to_real(x2, y2))
                drags += 1
                self.wait_still()
                continue
            self.click(c.x, c.y + DT["ch_card_dy"], 1.2, f"{name} (tab)", force=True)
            taps += 1
            end = time.monotonic() + BANNER_WAIT        # (a gift banner may lie on the title)
            while time.monotonic() < end:
                if self.visible(title, self.look()[1], LABEL_TH):
                    return True
                pause(0.5)
        log(f"星际挑战: the tab {name} did not open")
        self.save_debug("ch_odd")
        return False

    def sweep_tab(self, name):
        """The open tab's sweeps for the day: 扫荡 with 最大 for the tickets there are; with none,
        最大 of the day's purchases (once), then 扫荡 with 最大 again. True when the tab is done
        (CH_QUIET_TAPS taps on 扫荡 in a row opened nothing: no ticket and no purchase is left)
        or a dry run saw what it would do. Nothing is left open on the page."""
        swept = bought = quiet = 0
        done = False
        for _ in range(CH_ROUNDS + CH_QUIET_TAPS):
            if self.stop_requested:
                break
            gs = self.look()[1]
            if self.visible("ZWbReward", gs):
                self.close_reward()
                continue
            k = self.seen("ZDtChQuick", "ZDtChLimit", gs=gs, th=LABEL_TH)   # (a dialog left open)
            if k is None:
                c = self.at("ZDtChSweep", gs)
                if c is None or not self.challenge_plain(gs):
                    log(f"{name}: 扫荡 is not seen (or something lies on the page)")
                    self.save_debug("ch_odd")
                    self.close_dialog()
                    return False
                if self.dry_run:
                    log(f"[DRY] {name}: 扫荡 would be tapped (最大, the day's purchase, 最大 again); nothing is tapped")
                    return True
                if not self.click(c.x, c.y, 1.0, f"扫荡 ({name})", force=True):
                    continue
                k = self.wait_seen(("ZDtChQuick", "ZDtChLimit"), CH_DIALOG_WAIT)
                if k is None:
                    # nothing opens with no ticket and no purchase left; a tap may also have
                    # been lost: only a second one that opens nothing either says so
                    quiet += 1
                    if quiet >= CH_QUIET_TAPS:
                        done = True
                        break
                    continue
            elif self.dry_run:
                log(f"[DRY] {name}: a dialog is open (an earlier run left it): closed, nothing is swept or bought")
                self.close_dialog()
                return True
            quiet = 0
            pause(CH_SETTLE)                # (the dialog slides in: its buttons are looked for at rest)
            gs = self.most(k)
            if gs is None:
                log(f"{name}: 最大 did not become the number of {'快速扫荡' if k == 'ZDtChQuick' else '购买确认'}: "
                    f"closed, nothing is {'swept' if k == 'ZDtChQuick' else 'bought'}")
                self.save_debug("ch_odd")
                self.close_dialog()
                return False
            if k == "ZDtChQuick":
                go = self.at("ZDtChGo", gs)
                if go is None:
                    log(f"{name}: 快速扫荡 shows no 扫荡")
                    self.save_debug("ch_odd")
                    self.close_dialog()
                    return False
                self.click(go.x, go.y, 1.0, f"扫荡 (最大, {name})", force=True)
                if not self.take_reward(f"{name}: 扫荡"):
                    self.save_debug("ch_odd")
                    self.close_dialog()
                    return False
                swept += 1
                continue
            # 购买确认. Its title and its 购买 are the dice dialog's as well: bought only with 每日限购
            # on it and the challenge page's tabs under it, and once a tab in a run
            buy = self.at("ZDtChBuy", gs)
            if bought or buy is None or not self.visible("ZDtChLimit", gs, LABEL_TH) or not self.challenge_open(gs):
                log(f"{name}: 购买确认 came " + ("again after the day's purchase" if bought else
                                               "without 每日限购, its 购买 or the challenge page under it")
                    + ": closed, nothing is bought")
                self.save_debug("ch_odd")
                self.close_dialog()
                return False
            log(f"{name}: no ticket left: buying the day's purchases (最大)")
            self.click(buy.x, buy.y, 1.0, f"购买 (最大, {name})", force=True)
            if not self.take_reward(f"{name}: 购买"):
                # (no diamonds left, or a prompt that is not known: closed by its 取消, not taken)
                self.save_debug("ch_odd")
                self.close_dialog()
                return False
            bought += 1
        self.close_dialog()
        log(f"{name}: {swept} sweeps and {bought} purchases in this run"
            + ("" if done or self.stop_requested else "; 扫荡 still opens a dialog"))
        return done

    def step_challenge(self):
        titles = tuple(f"ZDtChTitle{key}" for key, _ in CH_TABS)
        if not self.open_adventure("ZDtAdvChallenge", "星际挑战", *titles):
            return False
        ok = True
        for i, (key, name) in enumerate(CH_TABS):
            if self.stop_requested:
                break
            if not (self.challenge_tab(key, name, i >= 2) and self.sweep_tab(name)):
                ok = False
        return ok

    # ------------------------------------------------------------------ 梦幻矿星
    def mine_bricks(self, gs):
        """(每日福利 labels in sight, how many of them have 已领取 on their brick); (0, 0) while
        the page shows no label."""
        labels = self.all_at("ZDtMineDaily", gs)
        tags = self.all_at("ZDtMineGot", gs)
        near, above, below = DT["mine_tag"]
        taken = sum(any(abs(t.x - l.x) <= near and above <= l.y - t.y <= below for t in tags) for l in labels)
        return labels, taken

    def step_mine(self):
        """One tap hands out all the layers' bricks (the user's words), so the page reads one of
        two ways: no brick taken, or every one. A brick is tapped only on the first reading,
        seen twice; a mixed one (a gift banner on a 已领取) is looked at again, never tapped."""
        if not self.open_adventure("ZDtAdvMine", "梦幻矿星", "ZDtMineTitle"):
            return False
        tapped = False
        untaken = 0                         # looks in a row with no 已领取 at all
        labels, taken = [], 0
        for _ in range(MINE_LOOKS):
            if self.stop_requested:
                break
            gs = self.look()[1]
            if self.visible("ZWbReward", gs):
                self.close_reward()
                continue
            labels, taken = self.mine_bricks(gs)
            if labels and taken == len(labels):
                log("梦幻矿星: every 每日福利 in sight reads 已领取" + (" (taken in this run)" if tapped else ""))
                return True
            untaken = untaken + 1 if labels and taken == 0 else 0
            if untaken < 2 or tapped:       # (the page is coming in, a banner passes, or the tap's gifts do)
                pause(1.0)
                continue
            if self.dry_run:
                log(f"[DRY] 梦幻矿星: none of the {len(labels)} 每日福利 in sight reads 已领取; one would be tapped")
                return True
            self.click(labels[0].x, labels[0].y + DT["mine_tile_dy"], 1.5, "每日福利 (梦幻矿星)", force=True)
            tapped = True
            if self.wait_seen(("ZWbReward",), 4) is not None:
                self.close_reward()
        log("梦幻矿星: " + ("no 每日福利 is seen on the page" if not labels
                          else f"{taken} of the {len(labels)} 每日福利 in sight read 已领取"
                               + (" after the tap" if tapped else "; nothing is tapped on such a reading")))
        self.save_debug("mine_odd")
        return False

    # ------------------------------------------------------------------ 禁区寻宝
    def step_zone(self):
        if not self.open_adventure("ZDtAdvZone", "禁区寻宝", "ZDtZoneTitle"):
            return False
        tapped = False
        end = time.monotonic() + ZONE_WAIT
        while not self.stop_requested and time.monotonic() < end:
            color, gs = self.look()
            if self.visible("ZWbReward", gs):
                self.close_reward()
                continue
            back = self.at("ZDtZoneBack", gs)
            if back is None:                # (the board is moving, or something lies on it)
                pause(0.7)
                continue
            if self.visible("ZDtZoneBless", gs, LABEL_TH):
                log("禁区寻宝: the middle button reads 选择祝福: the day's 跃迁 is made"
                    + (" (in this run)" if tapped else ""))
                return True
            if tapped:                      # (one tap, whatever the button reads meanwhile: a second one
                pause(1.0)                  # would open the choice of blessings, which is the user's)
                continue
            # another word on the middle button: 跃迁 on a new day. Tapped as the yellow button it
            # is (its own picture is not cut yet: the page before the tap is kept for that)
            x, y = back.x + DT["zone_mid_dx"], back.y + DT["zone_mid_dy"]
            x1, y1, x2, y2 = (int((v + (x, y)[i % 2]) * self.sft) for i, v in enumerate(DT["zone_mid_box"]))
            r, g, b = color[y1:y2, x1:x2, :3].reshape(-1, 3).mean(0)
            if not (r > 180 and g > 150 and b < 150):       # (226, 197, 92 with 选择祝福 on it)
                log(f"禁区寻宝: no yellow button in the middle (its colour: {r:.0f}, {g:.0f}, {b:.0f}); nothing is tapped")
                self.save_debug("zone_odd")
                return False
            if self.dry_run:
                log("[DRY] 禁区寻宝: the middle button does not read 选择祝福; it would be tapped once (跃迁)")
                return True
            self.save_debug("zone_jump")
            self.click(x, y, 2.5, "跃迁 (the middle button of 禁区寻宝)", force=True)
            tapped = True
        log("禁区寻宝: 选择祝福 did not come" + (" after the tap on the middle button" if tapped else ""))
        self.save_debug("zone_odd")
        return False

    # ------------------------------------------------------------------ 星际竞技场
    def due(self, rank, score, top):
        # (round() asks for the targets right after this, of the same look at the page)
        self.ahead = score - top[1] if rank == 1 else None
        return True, "the day's free tickets"

    def anybody(self):
        """The user's rule: as the first with more than arena_lead points over the second, he is
        not looked for; whoever is on the list is fought."""
        return self.ahead is not None and self.ahead > self.arena_lead

    def targets(self, rank, top):
        """The podium's second; while anybody is fought, every row: fight_targets then refreshes
        only a list without a row left to fight, not to find him."""
        if self.anybody():
            return 0, None, (f"anybody (the first, {self.ahead} points ahead of the second: more than "
                             f"{self.arena_lead}, he is not looked for)")
        return second_span(rank, top)

    def challenge_rows(self):
        """ArenaFight.challenge_rows. While anybody is fought: without the rows fought since the
        list was refreshed last (each row once: what a lost row looks like is not known, no
        fight was lost on either phone yet; with its 挑战 left it would be the list's best row
        again, ticket after ticket), and a score that shows no digit reads "?" (any row will
        do; for the second such a row holds the round up, as it may be his)."""
        rows = super().challenge_rows()
        if rows is None or not self.anybody():
            return rows
        return [(x, y, d or "?") for x, y, d in rows
                if all(abs(y - done) >= ARENA_ROW_SAME for done in self.fought_rows)]

    def fight(self, x, y, score):
        result = super().fight(x, y, score)
        if result in ("win", "over"):
            self.fought_rows.append(y)
        return result

    def refresh(self, paid_left=0):
        paid = self.paid_refreshes
        how = super().refresh(paid_left)
        if how or self.paid_refreshes != paid:      # (paid for, even when the new list was not seen in time)
            self.fought_rows = []
        return how

    def read_tickets(self):
        """The tickets left, read from the challenge list's counter; None when it is not read."""
        color, gs = self.look()
        x = self.at("ZWbClose", gs, MATCH_TH)
        if x is None:
            return None
        x1, y1, x2, y2 = (int(round((v + (x.x, x.y)[i % 2]) * self.sft)) for i, v in enumerate(DT["tickets"]))
        digits = arena_fight.read_digits(color[max(0, y1):max(0, y2), max(0, x1):max(0, x2)], "rank")
        left = tickets_read(digits)
        if left is None:
            log(f"The ticket counter is not read (its digits: {digits})")
        return left

    def fight_targets(self, floor, ceiling=None):
        """ArenaFight.fight_targets, with a look at the ticket counter first: with none left the
        list is not refreshed for diamonds to find somebody who cannot be fought."""
        self.tickets = self.read_tickets()
        if self.tickets == 0 or (self.tickets is None and self.today()["arena_fights"] >= ARENA_TICKETS):
            self.tickets_out = True
            return "blocked"
        if self.tickets is not None:
            log(f"Tickets left: {self.tickets}")
        return super().fight_targets(floor, ceiling)

    def step_arena(self):
        if self.is_done("arena"):
            log("星际竞技场: the day's free tickets were used already")
            return True
        bad = 0
        counted = self.fights
        paid_at_fight = self.paid_refreshes
        while not self.stop_requested:
            day = self.today()["day"]
            came = self.round()
            if self.fights > counted:
                if self.today()["day"] == day:      # (a day that turned meanwhile begins with its own ten)
                    self.state["arena_fights"] += self.fights - counted
                    save_state(self.state)
                counted = self.fights
                paid_at_fight = self.paid_refreshes
            if self.tickets_out or self.no_buying:
                log(f"星际竞技场: no free ticket is left ({self.state['arena_fights']} fights today by this script)")
                self.mark("arena", True, day)
                return True
            if self.dry_run:
                return True
            if self.paid_refreshes - paid_at_fight >= ARENA_FRUITLESS:
                log(f"星际竞技场: {self.paid_refreshes - paid_at_fight} refreshes for diamonds in a row did not bring "
                    f"the one to fight (he is offered to those ranked near him); the rest of the tickets is left")
                return False
            if came in ("fought", "searching"):
                bad = 0
                continue
            # None (a page did not open, the ranks were not read), "blocked" (no refresh left, a
            # score not read), "idle" (never: a fight is always due)
            bad += 1
            none_left = self.no_paid_refresh or self.paid_refreshes >= self.max_refreshes
            if came == "blocked" and none_left:
                log(f"星际竞技场: nobody to fight is on the list and the run's {self.max_refreshes} refreshes for "
                    f"diamonds are made ({self.paid_refreshes}); the rest of the tickets is left")
                return False
            if bad >= ARENA_BAD_ROUNDS:
                log(f"星际竞技场: {bad} rounds in a row came to nothing; left for this run")
                return False
            pause(2.0)
        return True

    # ------------------------------------------------------------------ the arena page: its medals, its shop
    def arena_plain(self, gs):
        """The arena page with nothing on it: its 挑战, as bright as its picture."""
        c = self.at("ZArFight", gs, MATCH_TH)
        return c is not None and self.brightness("ZArFight", gs, c) >= BRIGHT

    def arena_page(self, what):
        """Main page -> the arena page, for `what`."""
        if not self.home():
            log("Not on the game's main page (星际玩法 and 星球活动 are not both seen)")
            return False
        if not self.open_arena():
            log(f"{what}: the arena page did not open")
            self.save_debug("adventure")
            return False
        return True

    def medals(self, gs):
        """(the five medals' places, those of them that do not read 已领取) on the arena page;
        (None, None) when its 每日挑战 is not seen."""
        title = self.at("ZDtMedalTitle", gs)
        if title is None:
            return None, None
        got = self.all_at("ZDtMedalGot", gs)
        spots = [Point(title.x + dx, title.y + DT["medal_dy"]) for dx in DT["medal_dx"]]
        mine = lambda s: any(abs(g.x - s.x) <= DT["medal_slack"] and abs(g.y - s.y) <= DT["medal_slack"] for g in got)
        return spots, [s for s in spots if not mine(s)]

    def step_medal(self):
        """每日挑战 on the arena page: a medal for every two of the day's fights, five in all, at
        fixed places beside the label (the user's rule: tap the places, done when all five read
        已领取). A place that does not read 已领取 is tapped, MEDAL_ROUNDS times at the most; what
        a medal looks like before it is taken, and what a tap on one that is not earned yet
        opens, was not seen."""
        if not self.arena_page("每日挑战"):
            return False
        taps = rounds = 0
        spots = left = None
        end = time.monotonic() + MEDAL_WAIT
        while not self.stop_requested and time.monotonic() < end:
            gs = self.look()[1]
            if self.visible("ZWbReward", gs):
                self.close_reward()
                continue
            if not self.arena_plain(gs):
                pause(1.0)
                continue
            read = self.medals(gs)
            if read[0] is None:
                pause(1.0)
                continue
            spots, left = read              # (only a look that read the medals counts)
            if not left:
                log("每日挑战: the five medals read 已领取" + (f" ({taps} taps in this run)" if taps else ""))
                return True
            if self.dry_run:
                log(f"[DRY] 每日挑战: {len(left)} of the five medals do not read 已领取; their places would be tapped")
                return True
            if rounds >= MEDAL_ROUNDS:
                break
            rounds += 1
            for s in left:
                if not self.arena_plain(self.look()[1]):
                    break                   # (something opened that is not a gift: not tapped through)
                if not self.click(s.x, s.y, 1.0, "a medal of 每日挑战", force=True):
                    continue
                taps += 1
                if self.wait_seen(("ZWbReward",), 3) is not None:
                    self.close_reward()
        log("每日挑战: " + ("its medals are not seen on the arena page" if spots is None
                          else f"{len(left)} of the five medals do not read 已领取 after {taps} taps "
                               f"(fewer than ten fights today, or a page lies on the arena's)"))
        self.save_debug("medal_odd")
        return False

    def shop_open(self, gs):
        """The picture of the shop's open tab on the capture (found whatever the dimming), or None."""
        return self.seen("ZDtShopOnArena", "ZDtShopOnStar", "ZDtShopOnStore", gs=gs, th=LABEL_TH)

    def shop_plain(self, gs):
        """The shop with nothing on it: its open tab, as bright as its picture."""
        k = self.shop_open(gs)
        c = self.at(k, gs) if k else None
        return c is not None and self.brightness(k, gs, c) >= BRIGHT

    def shop_clear(self):
        """Whatever lies on the shop is closed without taking it: 购买确认 by a tap beside it, a
        恭喜获得 by its own tap, a prompt by its 取消. True when the shop is plain again."""
        for _ in range(4):
            gs = self.look()[1]
            if self.shop_plain(gs):
                return True
            if self.visible("ZWbReward", gs):
                self.close_reward()
            elif self.shop_open(gs) and self.visible("ZDtChLimit", gs, LABEL_TH):
                self.click(*DT["shop_blank"], 1.5, "close the dialog (商城)", force=True)
            else:
                c = self.at("ZArBuyCancel", gs, MATCH_TH) if self.shop_open(gs) else None
                if c is not None:           # (a prompt: 取消, never its other button)
                    self.click(c.x, c.y, 1.5, "取消 (a prompt on 商城)", force=True)
                else:
                    pause(1.0)              # (a gift banner passing)
        return self.shop_plain(self.look()[1])

    def open_shop(self):
        """Main page -> the arena page -> 商城 (it opens on its tab 竞技场)."""
        if not self.arena_page("商城"):
            return False
        for attempt in range(3):
            gs = self.look()[1]
            if self.shop_open(gs):
                return True
            c = self.at("ZDtArenaShop", gs)
            if c is None or not self.arena_plain(gs):
                pause(1.0)
                continue
            self.click(c.x, c.y + DT["shop_icon_dy"], 1.5, "商城 (the arena's shop)", force=True)
            end = time.monotonic() + PAGE_WAIT
            while time.monotonic() < end:
                if self.shop_open(self.look()[1]):
                    return True
                pause(0.5)
            log(f"商城: its page is not seen (attempt {attempt + 1})")
        self.save_debug("shop_odd")
        return False

    def shop_tile(self, gs, header, row, col, bar):
        """The tile in `row` and `col` of the section under the picture `header`, by what is on
        its bar: ("open", where) for the picture `bar` as bright as it was cut; ("taken", where)
        for the same, dimmed (the tile reads 已领取 or 已兑换); ("away", None) while the header
        or the row is not in sight; ("other", None) for a bar that shows something else."""
        h = self.at(header, gs)
        if h is None:
            return "away", None
        x, y = DT["shop_cols"][col], h.y + DT["shop_row_dy"] + row * DT["shop_row_pitch"]
        top, bottom = DT["shop_window"]
        if not top <= y <= bottom:
            return "away", None
        for c in self.all_at(bar, gs, SHOP_TH):
            if abs(c.x - x) <= DT["shop_slack"] and abs(c.y - y) <= DT["shop_slack"]:
                return ("open" if self.brightness(bar, gs, c) >= BRIGHT else "taken"), c
        return "other", None

    def shop_find(self, header, row, col, bar):
        """shop_tile on the plain shop, the list dragged until the tile's row is in sight: down
        the list for a row below the window (and for 资源补给, the second section), back up for
        a first section that is out of sight; for 资源补给 out of sight, BLIND_DOWN drags down
        and then back up."""
        state = "away"
        blind = 0
        for drags in range(SHOP_DRAGS + 1):
            if self.stop_requested or not self.shop_clear():
                return "away", None
            gs = self.look()[1]
            state, c = self.shop_tile(gs, header, row, col, bar)
            if state == "other":            # (a gift banner on the bar passes: looked at once more)
                pause(1.5)
                gs = self.look()[1]
                state, c = self.shop_tile(gs, header, row, col, bar)
            if state != "away" or drags == SHOP_DRAGS or not self.shop_plain(gs):
                return state, c
            x1, y1, x2, y2 = DT["shop_drag"]
            h = self.at(header, gs)
            if h is None:
                blind += 1
                if header != "ZDtShopSupply" or blind > BLIND_DOWN:
                    y1, y2 = y2, y1
            else:                           # (the row is below the window: by as much as brings it to the middle)
                y = h.y + DT["shop_row_dy"] + row * DT["shop_row_pitch"]
                y2 = y1 - min(y1 - y2, max(60.0, y - sum(DT["shop_window"]) / 2))
            drag(*self.to_real(x1, y1), *self.to_real(x2, y2))
            self.wait_still()
        return state, None

    def pay_shown(self, gs, pay):
        """购买 of the shop's 购买确认 on the capture, when the dialog is one that may be bought
        from: 每日限购 on it, the shop under it, and the picture `pay` (the price for one piece)
        at its place on the button. None for any other."""
        buy = self.at("ZDtChBuy", gs)
        if buy is None or not self.shop_open(gs) or not self.visible("ZDtChLimit", gs, LABEL_TH):
            return None
        if any(abs(p.x - buy.x - DT["pay_dx"]) <= DT["pay_slack"] and abs(p.y - buy.y - DT["pay_dy"]) <= DT["pay_slack"]
               for p in self.all_at(pay, gs, PAY_TH)):
            return buy
        return None

    def shop_buy(self, c, what, pay, most):
        """The tile whose bar is at `c`: its 购买确认, bought when the dialog shows `pay`, the
        price for one piece, on its 购买, with the shop under it; `most`: 最大 first. True when
        the gift came. The dialog is left open on a False (shop_clear closes it)."""
        if not self.click(c.x, c.y, 1.0, f"{what}: its tile", force=True):
            return False
        if self.wait_seen(("ZDtChLimit",), CH_DIALOG_WAIT) is None:
            log(f"商城: {what}: 购买确认 did not open")
            return False
        pause(CH_SETTLE)                    # (it slides in)
        buy = None
        for look in range(3):               # (a gift banner may cross it)
            buy = self.pay_shown(self.look()[1], pay)
            if buy is not None:
                break
            pause(0.6)
        if buy is None:
            log(f"商城: {what}: 购买确认 does not show that price for one piece, 每日限购 and the shop under it: "
                f"closed, nothing is bought")
            return False
        if most:
            gs = self.most("ZDtChLimit")
            buy = self.at("ZDtChBuy", gs) if gs is not None else None
            if buy is None:
                log(f"商城: {what}: 最大 did not become the number: closed, nothing is bought")
                return False
        self.click(buy.x, buy.y, 1.0, f"购买 ({what})", force=True)
        return self.take_reward(f"商城: {what}")

    def step_shop(self):
        """商城, from the arena page: the tiles of SHOP on its three tabs. A tile is known by its
        place in its section and by what its bar shows (免费, the price); one that is taken is
        dimmed and left alone, one that shows something else is not tapped."""
        if not self.open_shop():
            return False
        ok = True
        taken, bought = [], []
        for key, name, tiles in SHOP:
            if self.stop_requested:
                break
            if not self.open_tab(f"ZDtShopTab{key}", f"ZDtShopOn{key}", f"{name} (the shop's tab)"):
                ok = False
                continue
            for header, row, col, bar, what, pay, most in tiles:
                if self.stop_requested:
                    break
                state, c = self.shop_find(header, row, col, bar)
                if state == "taken":
                    log(f"商城 {name}: {what}: taken today already")
                    continue
                if state != "open":
                    log(f"商城 {name}: {what}: " + ("its section is not brought into sight" if state == "away"
                                                  else "its place shows another tile") + "; nothing is tapped")
                    self.save_debug("shop_odd")
                    ok = False
                    continue
                if self.dry_run:
                    log(f"[DRY] 商城 {name}: {what} would be {'bought' if pay else 'taken'}")
                    continue
                if pay is None:
                    done = self.click(c.x, c.y, 1.0, what, force=True) and self.take_reward(f"商城: {what}")
                else:
                    done = self.shop_buy(c, what, pay, most)
                if not done:
                    self.save_debug("shop_odd")
                    self.shop_clear()
                    ok = False
                    continue
                (bought if pay else taken).append(what)
        if not self.dry_run:
            log(f"商城: {len(taken)} 免费 taken and {len(bought)} tiles bought in this run"
                + (f" ({'; '.join(bought)})" if bought else ""))
        return ok and not self.stop_requested

    # ------------------------------------------------------------------ 超级幸运星
    def star_plain(self, gs):
        """超级幸运星 with nothing on it: its title, as bright as its picture."""
        c = self.at("ZDtStarTitle", gs)
        return c is not None and self.brightness("ZDtStarTitle", gs, c) >= BRIGHT

    def skip_box(self, gs):
        """(the box of 跳过动画, whether it is ticked); (None, None) when the words are not seen."""
        word = self.at("ZDtStarSkip", gs)
        if word is None:
            return None, None
        box = Point(word.x + DT["skip_box_dx"], word.y)
        tick = self.at("ZDtStarSkipOn", gs)
        return box, tick is not None and abs(tick.x - box.x) <= 8 and abs(tick.y - box.y) <= 8

    def tick_skip(self):
        """跳过动画 ticked (the user's rule: before the spins). A box that is not seen ticked is
        tapped; True once it is."""
        for _ in range(3):
            gs = self.look()[1]
            box, ticked = self.skip_box(gs)
            if box is None or not self.star_plain(gs):
                pause(0.7)
                continue
            if ticked:
                return True
            self.click(box.x, box.y, 1.0, "跳过动画 (its box)", force=True)
        return bool(self.skip_box(self.look()[1])[1])

    def spin_free(self, name):
        """The open tab's free spins: its 免费次数 is tapped while a tap brings a gift (the number
        on the button is not read; with none left the button is as before and a tap on it does
        nothing). The gift's page has 炫耀, which shares it: closed by a tap beside it. True when
        STAR_QUIET taps in a row brought nothing (a dry run: when the button was seen). The two
        buttons beside it spin for 点券: never tapped."""
        spins = taps = quiet = 0
        for _ in range(STAR_TAPS * 4):
            if self.stop_requested or quiet >= STAR_QUIET or taps >= STAR_TAPS:
                break
            gs = self.look()[1]
            if self.visible("ZDtBoxShare", gs, LABEL_TH):
                if quiet:                   # (the gift of a tap that was counted as bringing none)
                    quiet, spins = 0, spins + 1
                self.click(*DT["star_blank"], 1.0, "close the spin's gift", force=True)
                continue
            c = self.at("ZDtStarFree", gs)
            if c is None or not self.star_plain(gs):
                pause(0.7)
                continue
            if self.dry_run:
                log(f"[DRY] {name}: 免费次数 would be tapped until a tap brings no gift")
                return True
            if not self.click(c.x, c.y, 0.5, f"免费次数 ({name})", force=True):
                continue
            taps += 1
            if self.wait_seen(("ZDtBoxShare",), STAR_WAIT) is None:
                quiet += 1
                continue
            quiet, spins = 0, spins + 1
        done = quiet >= STAR_QUIET
        log(f"{name}: {spins} free spins in this run"
            + ("; none is left" if done else f"; not seen used up after {taps} taps"))
        if not done:
            self.save_debug("star_odd")
        return done

    def step_star(self):
        if not self.home():
            log("Not on the game's main page (星际玩法 and 星球活动 are not both seen)")
            return False
        if not self.open_from_main("ZDtMainStar", "超级幸运星", "ZDtStarTitle", right=True):
            log("超级幸运星 did not open")
            self.save_debug("star_odd")
            return False
        if self.dry_run:
            ticked = self.skip_box(self.look()[1])[1]
            log("[DRY] 超级幸运星: 跳过动画 is " + ("ticked" if ticked else "not seen ticked; it would be"))
        elif not self.tick_skip():
            log("超级幸运星: 跳过动画 is not seen ticked: the spins may play their animation")
        ok = True
        for key, name in (("Normal", "普通幸运星"), ("Glory", "荣耀幸运星")):
            if self.stop_requested:
                break
            if not (self.open_tab(f"ZDtStarTab{key}", f"ZDtStarOn{key}", f"{name} (tab)") and self.spin_free(name)):
                ok = False
        return ok and not self.stop_requested

    # ------------------------------------------------------------------ 超值福利
    def wf_plain(self, gs):
        """超值福利 with nothing on it: its ←, as bright as its picture."""
        c = self.at("ZDtBack", gs)
        return c is not None and self.brightness("ZDtBack", gs, c) >= BRIGHT

    def gets(self, color, gs):
        """The yellow 领取 buttons on the capture. The grey 已领取 holds the same two characters
        (0.88 on the picture): a button counts by its colour as well, and at full brightness."""
        found = []
        for c in self.all_at("ZDtWfGet", gs, GET_TH):
            x, y = int(c.x * self.sft), int(c.y * self.sft)
            r, g, b = color[max(0, y - 28):y + 28, max(0, x - 70):x + 70, :3].reshape(-1, 3).mean(0)
            if r - b > 80 and g - b > 50 and self.brightness("ZDtWfGet", gs, c) >= BRIGHT:
                found.append(c)
        return found

    def free_pack(self, color, gs):
        """免费 of the first pack of 推荐商品 (the user's rule: the top left one), while it is offered."""
        x, y = DT["wf_free_max"]
        return [c for c in self.lit("ZDtWfFree", gs) if c.x <= x and c.y <= y]

    def gem_free(self, color, gs):
        """免费 on the first tile of 购买钻石 (钻石×10, 每日一次), while it is offered: a tile that was
        taken is dimmed. Every other tile of the tab sells for money or 点券."""
        h = self.at("ZDtWfGems", gs, GEMS_TH)
        if h is None:
            return []
        return [c for c in self.lit("ZDtWfGemFree", gs, GEMS_TH)
                if abs(c.x - h.x - DT["gem_dx"]) <= DT["gem_slack"] and abs(c.y - h.y - DT["gem_dy"]) <= DT["gem_slack"]]

    def claim(self, what, pick, page, most=3, th=LABEL_TH):
        """The buttons `pick(color, gs)` finds on the page whose picture `page` is in sight (from
        the score `th` on) at full brightness: tapped one a look, each followed by its 恭喜获得. True when two looks in
        a row found none (taken in this run, or before it), or a dry run read the page; False
        when a gift did not come, a button is still offered after `most` taps or the page is not
        seen."""
        taken = quiet = away = 0
        for _ in range(most * 3 + BANNER_WAIT + 8):
            if self.stop_requested:
                return False
            color, gs = self.look()
            if self.visible("ZWbReward", gs):
                self.close_reward()
                continue
            c = self.at(page, gs, th)
            if c is None or self.brightness(page, gs, c) < BRIGHT:
                away += 1
                if away > BANNER_WAIT:
                    break
                pause(1.0)
                continue
            found = pick(color, gs)
            if not found:
                quiet += 1
                if quiet >= 2:
                    log(f"{what}: " + (f"taken ({taken} in this run)" if taken else "nothing is offered (taken today already)"))
                    return True
                pause(1.0)
                continue
            quiet = 0
            if self.dry_run:
                log(f"[DRY] {what}: {len(found)} would be taken")
                return True
            if taken >= most:
                break
            if not self.click(found[0].x, found[0].y, 1.0, what, force=True):
                continue
            if not self.take_reward(what):
                self.save_debug("wf_odd")
                return False
            taken += 1
        log(f"{what}: " + ("its page is not seen" if away > BANNER_WAIT else f"still offered after {taken} taps"))
        self.save_debug("wf_odd")
        return False

    def wf_tab(self, key, name):
        """The tab `name` of 超值福利. Its strip of tabs is dragged for one that is not in sight:
        星际特权 and 充值 lie right of the first screen's, 推荐商品 and 至尊卡 left of the last's."""
        on, tab = f"ZDtWfOn{key}", f"ZDtWfTab{key}"
        taps = drags = away = 0
        for _ in range(30):
            if taps >= 3 or self.stop_requested:
                break
            gs = self.look()[1]
            if self.visible("ZWbReward", gs):
                self.close_reward()
                continue
            if not self.wf_plain(gs):       # (a drag or a tap only on the page it is meant for)
                away += 1
                if away > BANNER_WAIT:
                    break
                pause(1.0)
                continue
            if self.visible(on, gs, LABEL_TH):
                return True
            c = self.at(tab, gs)
            if c is None:
                if drags >= 4:
                    break
                x1, y1, x2, y2 = DT["wf_strip_drag"]
                if key in ("Rec", "Card"):
                    x1, x2 = x2, x1
                drag(*self.to_real(x1, y1), *self.to_real(x2, y2))
                drags += 1
                self.wait_still()
                continue
            self.click(c.x, c.y, 1.5, f"{name} (tab)", force=True)
            taps += 1
            end = time.monotonic() + 6
            while time.monotonic() < end:
                if self.visible(on, self.look()[1], LABEL_TH):
                    return True
                pause(0.5)
        log(f"超值福利: the tab {name} did not open")
        self.save_debug("wf_odd")
        return False

    def wf_plus(self):
        """权益+ on 星际特权 -> the dialog 特权+: its 每日领取, then closed by a tap beside it (the
        user's rule). Only a yellow 领取 is tapped there: the dialog also sells the 权益+ itself."""
        opened = False
        for attempt in range(3):
            gs = self.look()[1]
            if self.visible("ZDtWfPlusTitle", gs, LABEL_TH):
                opened = True
                break
            c = self.at("ZDtWfPlus", gs)
            if c is None or not self.wf_plain(gs):
                pause(1.0)
                continue
            self.click(c.x, c.y, 1.5, "权益+", force=True)
            if self.wait_seen(("ZDtWfPlusTitle",), 6) is not None:
                opened = True
                break
        if not opened:
            log("星际特权: 权益+ did not open 特权+")
            self.save_debug("wf_odd")
            return False
        ok = self.claim("特权+ 每日领取", self.gets, "ZDtWfPlusTitle", most=1)
        for _ in range(4):
            gs = self.look()[1]
            if self.visible("ZWbReward", gs):
                self.close_reward()
            elif not self.visible("ZDtWfPlusTitle", gs, LABEL_TH):
                return ok
            else:
                self.click(*DT["wf_plus_blank"], 1.5, "close 特权+ (a tap beside it)", force=True)
        return ok and not self.visible("ZDtWfPlusTitle", self.look()[1], LABEL_TH)

    def wf_vip(self):
        """The tab 星际特权: 每日福利's 领取, and 权益+'s; the one is tried whatever became of the other."""
        daily = self.claim("星际特权 每日福利", self.gets, "ZDtWfOnVip")
        return self.wf_plus() and daily

    def wf_gems(self):
        """The tab 充值: down its list to 购买钻石, whose first tile is the day's free diamonds. The
        tiles above sell 点券 for money and the other diamonds for 点券: the list is dragged
        between two of their columns, and nothing on the tab is tapped but that 免费. The tab
        opens where it was left: the header is looked for BLIND_DOWN drags down, then back up."""
        blind = 0
        for drags in range(WF_DRAGS + 1):
            if self.stop_requested:
                return False
            gs = self.look()[1]
            if self.visible("ZWbReward", gs):
                self.close_reward()
                gs = self.look()[1]
            if not (self.wf_plain(gs) and self.visible("ZDtWfOnPay", gs, LABEL_TH)):
                pause(1.0)
                continue
            h = self.at("ZDtWfGems", gs, GEMS_TH)
            if h is not None and h.y + DT["gem_dy"] <= DT["wf_window"]:
                return self.claim("充值 免费钻石", self.gem_free, "ZDtWfGems", most=1, th=GEMS_TH)
            if drags < WF_DRAGS:
                x1, y1, x2, y2 = DT["wf_list_drag"]
                if h is not None:           # (in sight, its first row not yet: by as much as brings that row
                    # to the middle; a whole drag took the header out at the top once)
                    y2 = y1 - min(y1 - y2, max(60.0, h.y + DT["gem_dy"] - DT["wf_middle"]))
                else:
                    blind += 1
                    if blind <= BLIND_DOWN:
                        y2 = y1 - BLIND_STEP
                    else:                   # (not below: back up the list)
                        y1, y2 = y2, y2 + BLIND_STEP
                drag(*self.to_real(x1, y1), *self.to_real(x2, y2))
                self.wait_still()
        log("充值: 购买钻石 was not brought into sight")
        self.save_debug("wf_odd")
        return False

    def step_welfare(self):
        """超值福利 (main page, right; the user: 超级福利): the first pack's 免费 on 推荐商品, the
        card's 领取 on 至尊卡, 每日福利's 领取 and 权益+'s on 星际特权, the free diamonds on 充值."""
        if not self.home():
            log("Not on the game's main page (星际玩法 and 星球活动 are not both seen)")
            return False
        if not self.open_from_main("ZDtMainWelfare", "超值福利", "ZDtWfOnRec", "ZDtWfTabRec", "ZDtWfTabVip", right=True):
            log("超值福利 did not open")
            self.save_debug("wf_odd")
            return False
        parts = (
            ("Rec", "推荐商品", lambda: self.claim("推荐商品 免费礼包", self.free_pack, "ZDtWfOnRec", most=1)),
            ("Card", "至尊卡", lambda: self.claim("至尊卡 领取", self.gets, "ZDtWfOnCard")),
            ("Vip", "星际特权", self.wf_vip),
            ("Pay", "充值", self.wf_gems),
        )
        ok = True
        for key, name, work in parts:
            if self.stop_requested:
                break
            if not (self.wf_tab(key, name) and work()):
                ok = False
        return ok and not self.stop_requested

    # ------------------------------------------------------------------ the run
    def one_step(self, name):
        """The step `name`; True when it did what the day asks of it (or had nothing to do)."""
        for _ in range(ELSEWHERE_MAX + 1):
            try:
                self.adb_losses = 0
                return bool(getattr(self, f"step_{name}")())
            except PlayedElsewhere:
                # the account was logged in on another device: 确定 and the login pages (the run
                # is not to stop for it), then the step from its start, which goes home first
                self.elsewhere += 1
                if self.elsewhere > ELSEWHERE_MAX or not self.answer_elsewhere():
                    log("账号在其他设备登录: the step ends here")
                    return False
                try:
                    self.pass_login()
                except (PlayedElsewhere, AdbLost):
                    pass                    # (the next try meets what is on screen)
            except AdbLost as e:
                log(f"adb: too many taps may not have reached the device (the last one {e}): the step is given up")
                return False
        return False

    def run(self):
        """The steps, one after the other, each from the main page and back to it. The exit
        status: 0 when every step did its part, 1 otherwise."""
        signal.signal(signal.SIGTERM, self.on_term)
        results = {}
        for name in self.steps:
            if self.stop_requested:
                break
            log(f"--- {name}")
            results[name] = self.one_step(name)
            self.save_debug(f"after_{name}")
            if self.inside:
                try:
                    if not self.go_home():
                        break               # (a page nothing here knows: the next step could not start)
                except (PlayedElsewhere, AdbLost) as e:
                    log(f"The way back to the main page was cut off ({e})")
                    break
        skipped = [n for n in self.steps if n not in results]
        log("Daily tasks: " + ", ".join(f"{n} {'ok' if ok else 'NOT DONE'}" for n, ok in results.items())
            + (f"; not started: {', '.join(skipped)}" if skipped else "")
            + f"; arena: {self.fights} fights ({self.wins} won), {self.paid_refreshes} refreshes for diamonds "
              f"({self.paid_refreshes * 50} diamonds)")
        return 0 if results and all(results.values()) and not skipped else 1


def main(args):
    global DEBUG_DIR
    from adb_device import AdbDevice
    from click import use_device
    if args.debug_shots:
        DEBUG_DIR = os.path.join(os.path.dirname(single_find_map["ZBase"]), "debug")
        os.makedirs(DEBUG_DIR, exist_ok=True)
    device = AdbDevice(args.adb)
    use_device(device)                      # before DailyTasks: it keeps pyautogui.screenshot
    time.sleep(args.delay)
    tasks = DailyTasks(dry_run=args.dry, steps=args.only or STEPS, arena_refreshes=args.arena_refreshes,
                       arena_lead=args.arena_lead)
    try:
        status = tasks.run()
    finally:
        device.show_overlay()               # (the panel app's bubble: back at once, not when its hide runs out)
    return 143 if tasks.stop_requested else status      # (ended by a SIGTERM, as a kill would)


def steps_arg(text):
    steps = tuple(s for s in text.split(",") if s)
    bad = [s for s in steps if s not in STEPS]
    if bad or not steps:
        raise argparse.ArgumentTypeError(f"steps are {', '.join(STEPS)} (comma separated), not {text!r}")
    return tuple(s for s in STEPS if s in steps)    # (in the routine's order)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="每日任务: the day's routine (星球TV, 每日签到, 星际礼遇, the boards' "
                                                 "thumbs, 抽十次, 扭50次, the challenges' sweeps, 梦幻矿星, 禁区寻宝, "
                                                 "the arena's free tickets, its medals and its shop, 超级幸运星's "
                                                 "free spins, 超值福利's daily gifts)")
    parser.add_argument("--adb", metavar="SERIAL",
                        help="the Android device, e.g. 127.0.0.1:5555 inside the cloud phone")
    parser.add_argument("--delay", type=int, default=0, help="seconds to wait before starting")
    parser.add_argument("--dry", action="store_true",
                        help="open every page and say what would be done; nothing is taken, drawn, bought or fought")
    parser.add_argument("--only", type=steps_arg, metavar="STEPS",
                        help=f"only these steps, comma separated: {', '.join(STEPS)}")
    parser.add_argument("--arena-refreshes", type=int, default=ARENA_REFRESHES, metavar="N",
                        help=f"refreshes of the arena's challenge list for 50 diamonds at most in this run "
                             f"(default {ARENA_REFRESHES}; 0: only the free ones)")
    parser.add_argument("--arena-lead", type=int, default=ARENA_LEAD, metavar="N",
                        help=f"as the arena's first with more than N points over the second, anybody on the "
                             f"challenge list is fought and the second is not looked for (default {ARENA_LEAD})")
    parser.add_argument("--debug-shots", action="store_true", help="save pages to pics/<platform>/zone/debug/")
    args = parser.parse_args()
    if not args.adb:
        parser.error("--adb SERIAL is needed (the script runs on a device)")
    sys.exit(main(args))
