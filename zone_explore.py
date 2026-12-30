"""
Zone Explore - auto dispatch 5 fleets to resource points on the zone map.

Flow (confirmed with screenshots in pics/mac/zone/pages/):
    box:     map -> click box -> popup "前往" -> "派遣舰队" list -> click idle fleet (done)
    battle:  map -> click target -> target page "袭击" -> "派遣舰队" list -> click idle fleet
             -> "战斗预估" dialog: 大胜/小胜/不分伯仲 -> "袭击", 大败/小败 -> "取消"
    factory: map -> click factory -> factory page with 5 occupant slots (one fleet per lord);
             if our fleet is already there, skip; else click a free slot, or attack the
             occupant whose estimate is a win.
    repair:  ship hp < REPAIR_BELOW and idle -> bottom "队伍" -> "我的舰队" -> tab of that
             fleet -> "修理舰队" -> confirm.

The map is much larger than the screen: every round the view is dragged to the top-left
corner and then swept row by row (serpentine) until the map cannot be dragged any further.
Each drag is measured by re-finding a patch of the map in the next screenshot, so the
sweep stops exactly at the edges and the same resource is not counted twice.

Templates live in pics/<platform>/zone/ and are registered in common.single_find_map
with a "Z" prefix. Capture page screenshots with:
    python capture_template.py zone --full

Usage:
    python zone_explore.py --dry        # drag + detect only, no dispatch clicks
    python zone_explore.py --drag-test  # one drag left and back, prints the measured shift
    python zone_explore.py --click-test # click 50% then 75% to verify clicks reach the game
    python zone_explore.py --monitor    # wait in the dice run, enter 星际探险 when the dice run out
    python zone_explore.py --zone-test 03   # switch to zone 03 through the chooser and verify
    python zone_explore.py              # full loop
    python zone_explore.py --half right # the simple search: the central zone only, and of its map only
                                        # the right half (left: --half left); no outer zone is visited
    python zone_explore.py --adb SERIAL # on an Android device over adb (the cloud phone, see cloudphone/)
    python imaginationplanet.py -ze     # same through the main entry

The simple search (--half) is for an account whose side of the central zone is one half of its
map: the half its fortress stands in (星炽要塞: right, 铸械要塞: left). The rows of the sweep start
at that half's frame line and turn back at the middle of the map (CENTRAL_MAP_WIDTH / 2).
"""

import argparse
import math
import os
import platform
import re
import signal
import sys
import time
import traceback
from collections import namedtuple

import cv2
import numpy as np

from desktop import pyautogui

from adb_device import AdbLost
from click import click_at, current_device, drag
from common import (get_scaling_factor, single_find, get_center, get_all, find_all_with_path,
                    screen_shot, single_find_map, simple_single_find, single_find_with_path,
                    get_center_with_path)
from log_helper import log

Point = namedtuple('Point', ['x', 'y'])
Candidate = namedtuple('Candidate', ['kind', 'score', 'x', 'y'])
Spot = namedtuple('Spot', ['kind', 'score', 'mx', 'my', 'zone'])   # memorized resource, map coords + zone

# Resource priority: higher score is dispatched first. Kinds not listed are ignored
# (green small ships, small blue battles, alliance crystals, fortress).
RESOURCE_SCORES = {
    "ZFactory1": 100,       # factories always first
    "ZFactory2": 100,
    "ZFactory3": 100,
    "ZFactory4": 100,       # blue factory with an ore symbol
    "ZFactory5": 100,       # orange factory with a lightning symbol
    "ZYellowBox": 4,        # golden chest, 4 points
    "ZBigBattle": 3,        # blue big battle, 3 points
    "ZRedBigBattle": 3,     # red big battle with star badge, 3 points
    "ZYellowBoss": 4,       # yellow boss car, battle type, 4 points
    "ZBox": 3,              # purple box, 3 points
    # "ZRedVehicle": 3,     # red car icon: user reports it is a small target, not worth an action
}
FACTORY_KINDS = {k for k in RESOURCE_SCORES if k.startswith("ZFactory")}
# Valuable kinds that may be half hidden under undiscovered map: also match each half of
# the template (top/bottom/left/right) with a stricter threshold and click the visible half.
PARTIAL_KINDS = FACTORY_KINDS | {"ZBigBattle", "ZRedBigBattle", "ZYellowBox", "ZYellowBoss"}
PARTIAL_TH = 0.85
# Grayscale matching cannot tell icons apart by colour. The 3-point box is PURPLE (bright
# pixels ~R159 G135 B230); the common teal box (~R125 G227 B208) has the same shape and is
# not worth an action. Each rule gets the mean RGB of the icon's bright pixels.
KIND_COLOR_RULES = {
    "ZBox": lambda r, g, b: b > g + 30 and r > g,          # purple / pink, not teal
}
ICON_COLOR_HALF = 12   # logical px: box around the icon center used for the colour sample

# Battle estimates. Anything in LOSS_ESTIMATES (or unknown) is cancelled.
WIN_ESTIMATES = ["ZBigWin", "ZSmallWin", "ZDraw"]
LOSS_ESTIMATES = ["ZBigLoss", "ZSmallLoss"]

REPAIR_BELOW = 50          # repair an idle ship whose hp% is below this

# Actions: every dispatch spends one action (the "n/25" counter under the base icon).
# Free actions regenerate over time; when they are gone, 150 coins buy 5 (30 coins each),
# so bought actions are only worth spending on high-value targets.
ACTION_BUY_ENABLED = True      # buy "星级指令 x5" for 150 coins when free actions are gone
ACTION_PACK_COINS = 150
CONTINUE_TAP_DY = 80           # "点击任意处继续": tap this far below the text (the text is not a button)
ACTION_PACK_SIZE = 5
MIN_SCORE_FREE_ACTION = 1      # with free actions left, anything in RESOURCE_SCORES is fine
MIN_SCORE_BOUGHT_ACTION = 1    # user: always buy actions, coins are the only limit
MAX_PACKS_PER_RUN = 10         # coin limit: at most this many 150-coin packs per process run, unless the
                               # balance looked at when the run started allows more (settle_coin_limit)
ACTIONS_OUT_WAIT = 15 * 60     # seconds nothing is sent after the purchase prompt came and no pack was
                               # bought (the run's packs are used up, or the purchase did not go through:
                               # no coins); an action regrows in about 45 min
# The balance of 幻想币 is in 星际背包 (the page 仓库, tab 道具: the purple hexagon with its count
# "×26739"); the purchase prompt does not show it, and the number beside the green gem of the
# game's main page is the diamonds. It is looked at once a run, as the run starts: on the plain
# map 星际背包 is opened, the count read, the page closed. From COIN_FLOOR on, the run may buy
# packs until its own purchases have taken that balance down to the floor (never fewer than
# MAX_PACKS_PER_RUN); below the floor, or when the count was not read, MAX_PACKS_PER_RUN holds
# as before. The balance is not looked at again during the run.
COIN_FLOOR = 3000
COIN_LAYOUT = {
    # the count's strip (x0, y0, x1, y1), from the middle of the coin's icon: the cell's whole width
    # (five digits and the "×" fill 0.8 of it; a count the game writes otherwise, with smaller
    # glyphs or as 万, is not read, and the run keeps MAX_PACKS_PER_RUN)
    "count": (-38.0, 18.5, 36.5, 42.0),
    "close_dx": 234.0, "close_dy": 338.0,   # a point beside the 仓库 panel, from its title: a tap there closes it
}
BAG_WAIT = 6                   # seconds 仓库 gets to open after the tap on 星际背包
COIN_LOOKS = 2                 # looks that may end without the count (仓库 did not open, the coin not on
                               # its first screen, a glyph not known) before the run keeps MAX_PACKS_PER_RUN
BAG_MISSES = 10                # passes on the map without 星际背包 found on it before the same (a pass a few
                               # seconds after another: the panel app's bubble may lie on the button)
# A cell's count is white with a grey outline on the cell's light colour: tesseract misreads it
# (92 as 99, 627 as 62: 25 right of the 30 counts of one capture), so the glyphs are matched with
# their own pictures (ZBagDigits: all 84 digits of that capture right when left out in turn,
# the best score >= 0.71, the next digit's >= 0.17 below it). Sizes in px of the capture at the
# reference scale.
BAG_DIGITS = {
    "white": 243,              # a glyph's fill is pure white; the lightest cell colour has 231 in a channel
    "min_area": 30,            # smaller white specks are not glyphs
    "digit_h": 17,             # a digit's fill is 20-23 high, the "×" before the number 14-15
    "cross_h": (11, 16),
    "gap": 12,                 # most between two glyphs of one number (the outlines between them: 6-8)
    "right": 22,               # most between the last digit and the strip's right end (13-15: the number
                               # is set against the cell's right side); more: a digit is missing there
    "cell": (26, 18),          # a digit's picture on the sheet (h, w), the glyph in its middle
    "score": 0.6, "margin": 0.08,   # the best digit's share of common pixels, and its lead over the next
}
MATCH_TH = 0.8
POLL_SECONDS = 90
ADB_LOST_WAIT = 10             # seconds before the round that follows one cut off by a lost adb call
# 账号在其他设备登录: the dialog's line is matched with a high threshold, since its 确定 is tapped
# on the strength of it (other pages score up to 0.64, the dialog 1.0).
ELSEWHERE_TH = 0.9
ELSEWHERE_OK = (1, 141)        # the dialog's 确定, logical px from the middle of its line
ELSEWHERE_TAPS = 3             # taps on 确定 in a row before a pause
ELSEWHERE_POLL = 30            # seconds of that pause
# The way in when the game was started anew (after that 确定, a crash, a reboot): a notice (公告)
# over the title screen, the title screen (开始游戏), about 8 s of loading, then an event banner
# over the main screen. (key, threshold, the tap in logical px from the middle of the match, what
# it is). The notice and the banner have no close button: a tap beside them closes them. The
# banner's tap lies below it, where the main screen shows only scenery, in case the banner is
# gone when the tap arrives; its pictures change, its line 立即前往>> does not (0.98 on three).
LOGIN_PAGES = (("ZLoginNotice", 0.9, (0, 711), "below the notice (公告) to close it"),
               ("ZStartGame", 0.8, (0, 0), "开始游戏"),
               ("ZStartGame8", 0.8, (0, 0), "开始游戏"),     # (8.0.0, 2026-12-30: the old picture scores 0.16 on it)
               ("ZEventBanner", 0.9, (-48, 67), "below the event banner to close it"),
               # (8.0.0: an offer over the main screen after the banner, 购买 for 点券; its X is this far from its title)
               ("ZChessOffer", 0.9, (205.5, -87), "the X of the 棋子招募 offer (nothing is bought)"))
LOGIN_TIMEOUT = 120            # seconds for all of it
LOGIN_FIRST = 30               # seconds the first of these pages is waited for after that 确定
# Monitor mode: stay in the dice run ("自动投掷中") and switch to 星际探险 once the dice run out
# ("更多骰子" popup), or when the run button has shown "长按自动" for RUN_IDLE_SECONDS.
MONITOR_POLL = 30
RUN_IDLE_SECONDS = 180
MORE_DICE_LAYOUT = {"close_dx": -95, "close_dy": 510}   # empty spot relative to the "更多骰子" title
DICE_STOP_WAIT = 15        # seconds a running dice run gets to stop ...
DICE_STOP_RETAP = 1.5      # ... and seconds from one of the taps that end it to the next (see stop_dice_run)
DISPATCH_STEPS = 14        # max page transitions for one dispatch

# ---- Layouts, in LOGICAL pixels, measured on the Mac emulator window at 75% zoom from
# ---- pics/mac/zone/pages/*.png (physical px / 2). Re-measure if the window size changes.

# Ship status bar, relative to the center of ZBase ("16级基地" icon).
SHIP_LAYOUT = {
    "slots": 5,
    "status_dx0": 83.5,     # base center -> ship 1 status text center, x
    "status_dy": 39.5,      # base center -> status text center, y
    "spacing": 58.0,        # distance between consecutive ship slots
    "hp_bar_dy": -19,       # status text center -> hp bar center, y
    "hp_bar_half_w": 24,
    "hp_bar_half_h": 7,
    "hp_frame_half_w": 30,  # the box the bar's frame is looked for in (bar_fill): the bar and 6 px around
    "hp_frame_half_h": 12,
    "hp_full_fill": 0.93,   # a bar filled this far is a full one (a full bar measures 0.98-1.0, one at 95% 0.95)
    "hp_over_fill": 12,     # points a reading may be over the bar's measure: where the fill ends under the
                            # digits the measure is short, by 10 on one of the phone's pictures
    "hp_under_fill": 6,     # ... and under it
    "hp_plain_100": 0.85,   # a bar measured this full is 100 when the digits say a plain "100%" twice
    # the "n/25" action counter: its text starts right of the scroll icon (which ends 34 left of
    # the base center) and "25/25" ends 11 right of it; the "?" button begins 16 right. The box
    # leaves both out: with the icon in it the counter read "12/25" for 2/25 on the phone
    "actions_dx": -9.5,     # base center -> center of that box
    "actions_dy": 106,
    "actions_half_w": 23.5,
    "actions_half_h": 10,
}
# Ship status templates with thresholds; the best-confidence match wins per slot ("返航中" and
# "出航中" differ by one character). Unmatched slots are "unknown" and treated as busy.
# "building" is a fleet that sits in a factory for hours, under either label: 建设中 (ZBuilding)
# or 采集中 (ZCollecting, cut from the phone's bar without the dots that follow it). 采集中 used
# to pass as 建设中 by the shared "中..." alone, at 0.79-0.81 against a threshold of 0.8: read
# in one slot, "unknown" in the next; 空闲中 scores 0.79 there as well. ZBuilding is at 0.85
# now, out of reach of both (the fortress's smart mode takes a fleet out of its team for
# "building"); on ZCollecting 采集中 scores 1.00 on the phones and 空闲中 0.69.
SHIP_STATUS = [("ZIdle", "idle", 0.85), ("ZBuilding", "building", 0.85), ("ZCollecting", "building", 0.85),
               ("ZReturning", "returning", 0.8), ("ZSailing", "sailing", 0.8), ("ZRepairing", "repairing", 0.8),
               ("ZCrossSailing", "cross_sailing", 0.8)]

# Zoom bar: the selected level is drawn on a purple pill, the others on the dark bar.
# Positions relative to the center of the "50%" label; the look is decided by color.
ZOOM_LAYOUT = {"dx75": 79.5, "half_w": 30, "half_h": 12, "selected_min_r": 100, "selected_min_b": 120}

# Map area that can hold clickable resources: x relative to ZBase, y relative to ZBase / ZTeam.
MAP_LAYOUT = {"x_min_dx": 15, "x_max_dx": 430, "y_min_dy": 120, "y_max_team_dy": -105}
# Parts of the map area covered by fixed UI (right column: 冰封探索礼, 通缉榜, 任务榜, 我的基地,
# zone thumbnail). Resources under them cannot be clicked; the sweep sees them one stop later.
MAP_EXCLUDE = [(375, 440, 95, 315), (375, 440, 585, 820)]      # (x0, x1, y0, y1) relative to ZBase
# The chat line lies across the middle of the map's top edge, over the upper half of an icon in
# the map's first row (which cannot be dragged lower): the icon scores by what the line reads at
# the moment. A spot that high (y1 from ZBase) is looked at and tapped beside the line instead,
# at the nearer of the two clear places (aims: x from ZBase).
CHAT_LINE = {"y1": 145, "aims": (50, 325)}
MEASURE_X_MAX_DX = 365      # drag movement is measured left of the right UI column (it never moves) ...
MEASURE_BAND_DYS = (320, 580)   # ... or, when a move leaves too little of that area in both captures (a row
                            # step: 315 of its 350), on the rows between that column's two blocks, at their
                            # whole width (y relative to ZBase)

# Map dragging. A drag moves the map content by (dx, dy); the real movement is measured by
# finding a patch of the old screen in the new one. |measured| < edge_frac * |asked| = edge.
DRAG_LAYOUT = {
    "margin": 20,           # keep the finger this far inside the map area
    "overlap_x": 100,       # logical px kept in view between two stops: room for one icon (<= 90)
    "overlap_y": 80,        # and for the measurement strip (overlap - 2 * strip_inset >= 60)
    "edge_retries": 2,      # a zero move without the frame line in view is retried this often
    "hidden_sides": ("top",),   # the top frame line sits under the title bar and is never visible
    "band_x_min_dx": 20,    # horizontal gesture band: x relative to ZBase, left of the right column
    "band_x_max_dx": 365,
    "band_y_dys": (340, 400, 460, 520),   # candidate rows (relative to ZBase) between 任务榜 and 我的基地
    "vert_x_dxs": (0, -60, 60, -120),     # candidate columns for vertical drags, relative to the area centre
    "finger_half": 18,      # the finger must land on plain map: std of this window must be low
    "plain_std": 22,
    "strip_inset": 10,      # logical px trimmed from the overlap strip used to measure movement
    "patch_min_std": 8,     # a strip flatter than this is empty space, only the static test is used
    "area_min_std": 12,     # "did not move" is only believed when the map area has some structure
    "max_unknown_edge": 3,  # consecutive unmeasurable drags towards a hidden edge count as the edge
    "patch_th": 0.6,        # min match of the overlap strip to trust the measured movement
    "edge_frac": 0.25,
    "static_diff": 4.0,     # mean abs pixel diff below this = nothing moved
    "settle": 0.7,          # seconds to wait after a drag before measuring
    "max_drags": 40,        # per direction, safety cap
}
SWEEP_ENABLED = True
SHORT_ROW_MIN = 15          # logical px: a last move down of at least this (and below edge_frac of a step,
                            # so "edge") is followed by one more row: an icon may lie in what it revealed
# The zone map is framed by purple lines (RGB ~167,102,206). When the frame line of the side we
# are about to reveal is already inside the map area, that side is fully visible: it is an edge.
BOUNDARY_LAYOUT = {"min_r": 110, "min_b": 150, "max_g": 130, "min_bg_diff": 60, "min_ratio": 0.5}
# Dispatch policy:
#   "survey": sweep the whole map first and memorize every resource with its map coordinates,
#             then go back to them best-first (factories are taken immediately during the sweep
#             because other lords compete for them).
#   "greedy": dispatch to whatever is on each screen while sweeping (old behaviour).
DISPATCH_MODE = "survey"
# The simple search (--half left|right): the central zone only, and of its map only that half; no
# outer zone is visited. The rows of the sweep start at the half's own frame line (map x = 0
# there) and turn back once the view reaches the middle of the map, this far from the line.
CENTRAL_MAP_WIDTH = 1862              # logical px at 75% from the left frame line to the right one (measured
                                      # on the cloud phone: eight drags of 200, each one measured)
IMMEDIATE_KINDS = FACTORY_KINDS       # dispatched as soon as seen during the survey
NAV_TOLERANCE = 80                    # logical px: re-detected icon must be this close to the memorized spot
RESEEN_TOLERANCE = 120                # logical px: a same-kind spot this close in map coords is the same one
                                      # when a drag since the last stop could not be measured (it moved the
                                      # map by up to a step less than assumed) ...
RESEEN_MEASURED = 25                  # ... and this close when all were measured (two boxes may lie a cell,
                                      # 31 px, apart)

# Zones. The chooser (bottom-right thumbnail button) shows "远古深寒区" with the zones laid out
# around the centre. The layout is fixed, so the cards are clicked at offsets (logical px) from
# the one base coordinate used everywhere: the ZBase icon at the top left. "central" = 深寒战场.
# ZONES is the visiting order; the central zone's spots are dispatched before the others'.
ZONES = ["central", "02", "03", "04", "05", "06", "07"]      # 01 is skipped on purpose (user)
ZONE_LAYOUT = {
    "cards": {"01": (187.7, 212.6), "02": (41.1, 264.1), "03": (336.8, 264.1), "04": (41.1, 444.1), "05": (336.8, 444.1), "06": (41.1, 608.6), "07": (336.8, 608.6), "central": (187.7, 516.0)},   # from the ZBase icon center
    "title_dx": 28, "title_dy": 75, "title_half_w": 62, "title_half_h": 13,   # map title digits, from ZBase
    "title_match_th": 0.9,
    # "深寒外环0X区" is 7 glyphs from x=19 to 220 in the learned crops; glyphs 5-6 are the digits
    "digit_c0": 128, "digit_c1": 196,       # both digit glyphs (OCR window)
    "glyph_c0": 169, "glyph_c1": 190,       # the second digit only: the leading "0" is the same everywhere
    "digit_match_th": 0.9, "digit_margin": 0.05,
}
# Rival fleets heading to the same target: clicking the target shows a panel "舰队N同目标点舰队:"
# with one "预计到达: hh:mm:ss" per rival. Our own remaining time is the countdown under the
# ship's status in the top bar.
RIVAL_LAYOUT = {"etas_dx0": -80, "etas_dy0": 8, "etas_dx1": 360, "etas_dy1": 58,
                "countdown_dy": 1, "countdown_half_w": 36, "countdown_half_h": 8}

# The zone title ("深寒战场" / "深寒外环04区") is recognised by comparing the title box with crops
# learned on earlier visits (pics/<platform>/zone/zone_titles/<zone>.png); OCR of the digits is
# only a fallback because it misreads some numbers ("04" -> "0").
ZONE_TITLE_DIR = os.path.join(os.path.dirname(single_find_map["ZBase"]), "zone_titles")
SURVEY_TTL = 10 * 60                  # seconds a zone's memorized spots stay valid before re-surveying
HALF_RESURVEY = 3 * 60                # the simple search: seconds after a sweep before the next one, once
                                      # every spot of the last is used up (ships are idle, boxes keep coming)
# Outer zones are surveyed for these kinds only and without the route-line checks (fast scan);
# the central zone is surveyed for everything.
OUTER_KINDS = FACTORY_KINDS | {"ZYellowBox", "ZYellowBoss", "ZBox"}
SHOT_TTL = 0.3                        # seconds a screenshot is reused by the detectors of one stop
PRESS_WAIT = 5.5                      # seconds press() looks for the effect of its tap before it taps again:
                                      # the game's time to answer, so in seconds and not paced (as six
                                      # looks it was 6 s on the Mac and 4 s on the phone at pace 0.6)
PACE = 1.0                            # every fixed wait for the game (after a tap, between two looks) is
                                      # multiplied by this: 1 on the Mac's emulator, less on a device that
                                      # answers faster (--pace)
PHONE_PACE = 0.6                      # --pace when the script runs on the phone itself (the cloud phone): it
                                      # draws a page sooner than the Mac's emulator, so the fixed waits are
                                      # cut to this


def pause(seconds):
    """A fixed wait for the game, at the device's pace (PACE)."""
    time.sleep(seconds * PACE)
DEBUG_SHOT_DIR = None                 # set by --debug-shots: every survey stop saves what the scanner saw
MIN_IDLE_FOR_OTHER_ZONES = 2          # outer zones are only surveyed with at least this many idle ships

# Reference window: every layout and template was captured when the ZBase->ZTeam distance was
# this many physical px. The emulator window can be resized; the round start re-measures it and
# screenshots are rescaled to the reference size, clicks scaled back.
REFERENCE_ANCHOR_DIST = 1681.0
ANCHOR_VERIFY_RADIUS = 40     # logical px searched around a cached anchor before a full search
# Fixed UI, as offsets (logical px, reference window) from the one base coordinate: the center of
# the ZBase icon. Only resources move; everything else is clicked by offset, no image matching.
FIXED_UI = {
    "team": (276.25, 794.25),         # bottom "队伍" button
    "zoom50": (110.5, 710.5),         # "50%" label; 75% is +79.5 to the right
    "select_zone": (402.25, 706.75),  # bottom-right zone chooser thumbnail
    "my_base": (401.0, 628.75),       # "我的基地" button
}
ANCHOR_TH = 0.7

# Our own fleets en route draw a white dashed line from the base to the target. A resource at
# the end of such a line already has a ship (ours, maybe sent by hand) and must not get another.
ROUTE_LAYOUT = {
    "white_min": 215,        # min of R,G,B for a "white" pixel
    "white_spread": 30,      # max (max-min) of R,G,B
    "min_seg": 100,          # physical px, shortest segment Hough may return
    "max_gap": 24,           # physical px, bridges the gaps between dashes
    "min_len": 200,          # physical px, merged line; map labels are at most ~140 px wide
    "min_transitions": 30,   # on/off changes along the line: dashes, not a solid edge (text: <= 25)
    "max_on": 0.8,           # solid white things (ice edges) are not routes
    "end_radius": 45,        # logical px: resource within this of a line end is "targeted"
    "beyond_from": 35,       # logical px: a line that keeps going this far past the icon ...
    "beyond_to": 130,        # ... only passes through it; the icon is not the target
    "beyond_min_on": 0.08,
    "blue_min_on": 0.35,     # rival dashes fill >= 35% of their line (icon-frame rows: <= 30%)
}

# Factory page: occupant slot centers relative to the "当前贡献最高领主" marker center.
FACTORY_LAYOUT = {"slots": 5, "dx0": -47, "spacing": 80, "dy": 381, "free_plus_dy": -25,
                  "quota_dx": 115, "quota_dy": -190, "quota_half_w": 140, "quota_half_h": 10}

# "我的舰队" page: fleet tab centers relative to the title center.
# the selected tab is drawn on a bright background: a band tab_sel_dy below the title averages
# ~115 there, the other tabs ~35
FLEET_PAGE_LAYOUT = {"tab_dx0": -151, "tab_spacing": 76, "tab_dy": 66, "tab_sel_dy": 78, "tab_sel_half_w": 15,
                     "tab_sel_min": 75, "tab_retries": 3, "dim_retries": 2,     # dim_retries: looks before the dialog check
                     "close_dx": 0, "close_dy": -60}    # a tap on the dimmed top bar above the title closes the page
                                                        # (the dispatch list, 派遣舰队, as well)

# Boosting a sailing fleet: click its rocket icon in the top bar (icon_dy above the status text;
# cross-zone fleets sometimes need several clicks) -> panel with "加速" -> dialog with one row per
# booster -> "使用" sits use_dx/use_dy from the row label. Quantum = +73500 星里/s, ~250 coins.
BOOST_LAYOUT = {"icon_dy": -40, "max_clicks": 4, "use_dx": 170, "use_dy": 20.5}
# Which booster to use against the fastest rival, by its arrival time: (limit_s, booster, max count)
BOOST_PLAN = [(60, "ZQuantumBoost", 1), (180, "ZSuperBoost", 3), (float("inf"), "ZLargeBoost", 5)]
FACTORY_BOOST = "contested" # "never" | "always" (quantum-boost every fleet sent to a factory) |
                            # "contested": after sending, click the target again; if the rival panel
                            # shows an arrival time shorter than our countdown, use one quantum boost.
                            # Applies to every factory, and in the central zone to any target that
                            # had a rival's blue line (outer zones skip such ordinary targets).


def match_all(gray, template, th):
    """All matches of a template array in a grayscale image: list of (cx, cy, conf)."""
    if template is None or gray.shape[0] < template.shape[0] or gray.shape[1] < template.shape[1]:
        return []
    result = cv2.matchTemplate(gray, template, cv2.TM_CCOEFF_NORMED)
    h, w = template.shape[:2]
    out = []
    while True:
        _, mx, _, loc = cv2.minMaxLoc(result)
        if mx < th:
            break
        x, y = loc
        out.append((x + w // 2, y + h // 2, mx))
        m = int(max(w, h) * 1.2)
        result[max(0, y - m // 2):y + m // 2, max(0, x - m // 2):x + m // 2] = 0
    return out


# pyautogui.screenshot is wrapped once per process so that common.py's matchers see the game at
# the reference window size; the scale is shared, and close() restores the original.
_SCREENSHOT = {"orig": None, "scale": 1.0}


def _scaled_screenshot(*a, **k):
    img = _SCREENSHOT["orig"](*a, **k)
    if img.mode != "RGB":
        # macOS screenshots come back RGBA; every colour sampler here reshapes to (-1, 3)
        # and would scramble the channels on a 4-channel array
        img = img.convert("RGB")
    s = _SCREENSHOT["scale"]
    if abs(s - 1.0) > 0.005:
        img = img.resize((round(img.width / s), round(img.height / s)))
    return img


def _install_screenshot_scaler():
    if pyautogui.screenshot is not _scaled_screenshot:
        _SCREENSHOT["orig"] = pyautogui.screenshot
        _SCREENSHOT["scale"] = 1.0
        pyautogui.screenshot = _scaled_screenshot


def _uninstall_screenshot_scaler():
    if pyautogui.screenshot is _scaled_screenshot and _SCREENSHOT["orig"] is not None:
        pyautogui.screenshot = _SCREENSHOT["orig"]


OCR_LEVELS = (480, 420, 360)     # R+G+B above which a pixel is glyph (see ocr_digits)
ACTION_OCR_LEVELS = (420, 360)   # the same for the action counter: its glyphs are cyan (R+G+B ~460), and at
                                 # 480 only their brightest pixels are left on an upscaled screenshot
ACTIONS_RE = re.compile(r"(\d{1,3})/(\d{1,3})")     # "2/25"; more than the maximum right after a purchase


def hp_value(txt):
    """The hp (0-100) an OCR reading of the hp bar stands for, or None for noise ("1 2 3 21 22").
    1-2 digits are taken as read; three digits can only be 100 (a 0 misread: "130%", "800%8");
    a reading that starts with 100 ("100%3", "1005": the % misread) is 100 too.
    A 100 from here is a guess, not a reading: the OCR's first, brightest level often returns
    scattered digits ("3  5   2 2" on a bar that says 67%), and when three of them come out the
    bar passes for full. scan_ships takes a reading only when the bar itself agrees (hp_agrees)."""
    t = txt.replace(" ", "")
    m = re.fullmatch(r"(\d{1,3})%?", t) or re.match(r"(\d{3})%", t)
    if m:
        return 100 if len(m.group(1)) == 3 else int(m.group(1))
    return 100 if t.startswith("100") else None


def hp_agrees(hp, fill):
    """An hp read from the bar's digits fits the bar itself: `fill` is how far the bar is filled
    (bar_fill: 0..1). The digits lie between a little under the bar's measure and somewhat over
    it (where the fill ends under the digits it measures short); 100 fits a full bar only
    (hp_full_fill), which also takes the 93-99 its measure may stand for."""
    bar = round(fill * 100)
    if hp < bar - SHIP_LAYOUT["hp_under_fill"]:
        return False
    if fill >= SHIP_LAYOUT["hp_full_fill"]:
        return True
    return hp < 100 and hp <= bar + SHIP_LAYOUT["hp_over_fill"]


OCR_CONFUSIONS = {frozenset("38"), frozenset("40"), frozenset("59")}   # tesseract on the zone title font


def _digits_confusable(a, b):
    """True when the two digit strings are equal up to the known OCR confusions."""
    if len(a) != len(b):
        return False
    return all(x == y or frozenset((x, y)) in OCR_CONFUSIONS for x, y in zip(a, b))


_bag_digit_masks = None


def bag_digit_masks():
    """{digit: its picture as a 0/1 array}, cut from the sheet ZBagDigits (ten cells in a row)."""
    global _bag_digit_masks
    if _bag_digit_masks is None:
        sheet = cv2.imread(single_find_map["ZBagDigits"], cv2.IMREAD_GRAYSCALE)
        h, w = BAG_DIGITS["cell"]
        if sheet is None or sheet.shape != (h, 10 * w):
            raise RuntimeError(f"the digit sheet {single_find_map['ZBagDigits']} is missing or not {10 * w} x {h}")
        _bag_digit_masks = {d: (sheet[:, d * w:(d + 1) * w] > 127).astype(np.uint8) for d in range(10)}
    return _bag_digit_masks


def read_bag_count(patch):
    """The number of a 仓库 cell's count ("×26739") in `patch`: the strip under the cell's icon
    (RGB, reference scale). None unless the strip holds one "×" followed, without a hole, by
    digits that each match one digit's picture clearly: a number read wrong decides what the run
    may spend."""
    if patch is None or patch.size == 0:
        return None
    white = (patch.min(axis=2) > BAG_DIGITS["white"]).astype(np.uint8)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(white, connectivity=8)
    crosses, digits = [], []
    lo, hi = BAG_DIGITS["cross_h"]
    for i in range(1, n):
        x, y, w, h, area = (int(v) for v in stats[i])
        if area < BAG_DIGITS["min_area"]:
            continue
        if h >= BAG_DIGITS["digit_h"]:
            digits.append((x, w, (lab[y:y + h, x:x + w] == i).astype(np.uint8)))
        elif lo <= h <= hi:
            crosses.append((x, w))
    digits.sort(key=lambda g: g[0])
    if len(crosses) != 1 or not digits:
        return None
    ends = [crosses[0][0] + crosses[0][1]] + [x + w for x, w, _ in digits]
    if any(not 0 <= g[0] - end <= BAG_DIGITS["gap"] for g, end in zip(digits, ends)) \
            or patch.shape[1] - ends[-1] > BAG_DIGITS["right"]:
        return None                             # (the "×" is not just before the number, or a glyph is missing)
    masks, (ch, cw) = bag_digit_masks(), BAG_DIGITS["cell"]
    text = ""
    for _, _, m in digits:
        h, w = m.shape
        if h > ch or w > cw:
            return None
        cell = np.zeros((ch, cw), np.uint8)
        cell[(ch - h) // 2:(ch - h) // 2 + h, (cw - w) // 2:(cw - w) // 2 + w] = m
        scores = []
        for d, mask in masks.items():
            best = 0.0
            for dy in (-1, 0, 1):               # (a glyph cut a pixel higher or wider sits a pixel off)
                for dx in (-1, 0, 1):
                    s = np.roll(np.roll(cell, dy, 0), dx, 1)
                    best = max(best, np.logical_and(s, mask).sum() / max(1, np.logical_or(s, mask).sum()))
            scores.append((best, d))
        scores.sort(reverse=True)
        if scores[0][0] < BAG_DIGITS["score"] or scores[0][0] - scores[1][0] < BAG_DIGITS["margin"]:
            return None
        text += str(scores[0][1])
    return int(text)


def _zone_from_ocr(digits):
    """The zone name an OCR reading stands for: the unique zone card whose number equals the
    reading up to the known confusions, None when it fits no zone or several."""
    if not digits:
        return None
    cards = [n for n in ZONE_LAYOUT["cards"] if n != "central" and _digits_confusable(digits, n)]
    return cards[0] if len(cards) == 1 else None


def _code_version():
    """Short git hash of the working copy, so a log can be matched to the code that produced it."""
    try:
        import subprocess
        here = os.path.dirname(os.path.abspath(__file__))
        return subprocess.check_output(["git", "-C", here, "rev-parse", "--short", "HEAD"],
                                       stderr=subprocess.DEVNULL, timeout=3).decode().strip()
    except Exception:
        return "unknown"


class PlayedElsewhere(RuntimeError):
    """The game's dialog 账号在其他设备登录 is on the screen: the account was logged in on another
    device, and nothing here answers a touch but the dialog's 确定. Raised by the looks every
    pass makes (on_map, scan_ships, the known-page checks) and where a page that was waited
    for did not come (wait_seen); the run loops catch it and tap 确定 (take_back): the game logs
    in here again and the run goes on. The other device is thrown out by that; the run is
    not to stop for it (the user's rule)."""

    def __init__(self, message="账号在其他设备登录 is on the screen: the account is played on another device"):
        super().__init__(message)


class ZoneExplore:
    def __init__(self, dry_run=False, half=None):
        self.dry_run = dry_run
        self.half = half           # "left" / "right": the simple search (see CENTRAL_MAP_WIDTH); None: all
        self.zones = ["central"] if half else ZONES     # the zones a round surveys, in this order
        self.stop_requested = False    # SIGTERM (the cloud phone's 停止 / 更新): end at the next stop point
        self.login_due = 0.0           # monotonic time until which the game's first page is waited for (pass_login)
        self.is_mac = platform.system() == "Darwin"
        self.sft = get_scaling_factor()
        self.visited = {}          # spot key (map coords) -> timestamp, avoids re-sending to the same spot
        self.visited_ttl = 1800
        self.missed = []           # (zone, mx, my, time) of spots that were not found where they were
                                   # memorized: not memorized again for visited_ttl
        self.rounds = 0
        self.fails = 0
        self.attack_quota = None
        self.actions = None        # (left, max) from the counter, None when unreadable
        self.packs_bought = 0
        self.pack_limit = MAX_PACKS_PER_RUN    # packs this run may buy (settle_coin_limit)
        self.coin_limit_settled = False
        self.coin_looks = 0        # times 星际背包 was opened for the balance (COIN_LOOKS)
        self.bag_misses = 0        # passes that did not find 星际背包 on the map (BAG_MISSES)
        self.actions_out_at = 0.0  # time the purchase prompt came and no pack was bought (see actions_out)
        self.no_action = False     # the last dispatch ended that way
        self.ocr = None            # None = unknown, True/False once probed
        self.ocr_raw = []          # what the last ocr_digits read at each brightness cut
        self.offset = [0.0, 0.0]   # how far the map content has been dragged since the corner
        self.sweep_from_top = True
        self.partials = {}         # kind -> list of (name, template array)
        self.full_templates = {}   # kind -> grayscale template array
        self.anchors = {}          # fixed UI anchors found earlier: key -> Point (verified locally on reuse)
        self.contested = {}        # spot key -> time: a rival's blue line ends there (race + boost)
        self._route_masks = {}     # "white"/"blue" -> (mask, origin) of the last route detection
        self.spots = []            # memorized resources of the current round (map coordinates)
        self.last_dispatched = None   # ship index that left in the last successful dispatch
        self.last_ships = {}          # what the last scan_ships read
        self.sent_total = 0           # dispatches that went out since the start
        self.last_shift = (0.0, 0.0)  # how far the view moved during the last dispatch
        self.rescan_needed = False    # set when a memorized resource is gone (zone memory dropped)
        self._shot, self._shot_time = None, 0.0
        self._title_ocr = None        # OCR reading of the last read_zone (None = not run / failed)
        self.last_drag_unknown = False
        self.unmeasured = False       # a drag since the last survey stop could not be measured
        self.adrift = False           # the game moved the view by itself, by an amount that could not be
                                      # measured: the offsets are wrong until the next go_to_corner
        self._scan_frame = None
        self.last_landmarks = []      # every template hit of the last scan (any colour): used as landmarks
        self.prev_landmarks = None    # landmarks of the previous survey stop
        self.prev_offset = None       # offset at the previous survey stop
        self.zone = None           # current zone name ("central", "02", ...) or None when unknown
        self.zone_spots = {}       # zone -> {"time": t, "spots": [Spot]} memorized across rounds
        self.win_scale = 1.0       # current window size / reference window size
        _install_screenshot_scaler()
        self._orig_screenshot = _SCREENSHOT["orig"]
        log(f"ZoneExplore init. platform={platform.system()} sft={self.sft} dry_run={dry_run} code={_code_version()}"
            + (f"; the {half} half of the central zone only" if half else ""))

    # ------------------------------------------------------------------ screenshots
    def shot(self):
        """(color RGB, gray) of the screen, reused for SHOT_TTL seconds so that the detectors of
        one stop (page check, frame lines, resources, gesture) share one capture."""
        if self._shot is None or time.time() - self._shot_time > SHOT_TTL:
            color = np.array(pyautogui.screenshot())
            self._shot = (color, cv2.cvtColor(color, cv2.COLOR_RGB2GRAY))
            self._shot_time = time.time()       # stamped after the capture (it takes ~0.35 s)
        return self._shot

    def invalidate_shot(self):
        self._shot_time = 0.0

    # ------------------------------------------------------------------ waiting, stopping
    def nap(self, seconds):
        """Sleep, waking every second for a stop request; False when one came. (A monotonic
        clock: the phone's time sync may step the wall clock.)"""
        device = current_device()
        if device is not None and hasattr(device, "show_overlay"):
            device.show_overlay()           # (nothing is read or tapped meanwhile: the bubble is the user's)
        end = time.monotonic() + seconds
        while not self.stop_requested:
            if time.monotonic() >= end:
                return True
            if device is not None and hasattr(device, "say_hello"):
                device.say_hello()          # (once a minute: the bubble stays the user's to tap)
            time.sleep(1)
        return False

    def on_term(self, signum, frame):
        """SIGTERM (the cloud phone's 停止 / 更新, cp.sh restart): the run ends at its next stop
        point, with nothing half done, instead of wherever the kill finds it."""
        first = not self.stop_requested
        self.stop_requested = True
        if first:
            log("Stop requested: ending after the step in hand")

    def visible(self, key, gs, th=MATCH_TH):
        """Template `key` matches on the gray capture `gs`."""
        return single_find_with_path(single_find_map[key], gs, th)

    def seen(self, *keys, fresh=False, gs=None, th=MATCH_TH):
        """First of `keys` whose template is on one capture (`gs`, or the shared shot, taken anew
        when `fresh`). A capture costs ~0.35 s, a match ~0.15 s; single_find captures per key.
        Callers that check more keys afterwards pass the same `gs`, the shared shot expires
        after SHOT_TTL."""
        if gs is None:
            if fresh:
                self.invalidate_shot()
            gs = self.shot()[1]
        return next((k for k in keys if self.visible(k, gs, th)), None)

    @staticmethod
    def frame_diff(a, b):
        """Mean absolute difference of two gray frames of the same size."""
        return float(np.abs(a.astype(int) - b.astype(int)).mean())

    def wait_still(self, timeout=2.5):
        """Block until two captures 0.25 s apart look the same: the map keeps gliding for a
        moment after a drag, and a frame taken mid-glide shows icons at the wrong place."""
        self.invalidate_shot()
        prev = self.shot()[1]
        start = time.time()
        while time.time() - start < timeout:
            pause(0.25)
            self.invalidate_shot()
            cur = self.shot()[1]
            if self.frame_diff(prev, cur) < 1.5:
                return True
            prev = cur
        return False

    # ------------------------------------------------------------------ window scale
    def close(self):
        """Restore the unscaled pyautogui.screenshot for the rest of the process."""
        _uninstall_screenshot_scaler()

    def to_real(self, x, y):
        """Reference-frame logical coordinates -> real screen logical coordinates."""
        return x * self.win_scale, y * self.win_scale

    def raw_click(self, x, y):
        rx, ry = self.to_real(x, y)
        click_at(rx, ry)
        self.invalidate_shot()

    def calibrate_scale(self):
        """Measure the ZBase->ZTeam distance on an unscaled screenshot and set win_scale."""
        shot = np.array(self._orig_screenshot())
        gray = cv2.cvtColor(shot, cv2.COLOR_RGB2GRAY)
        best = None
        for s in [1.0, 0.98, 0.96, 1.02, 0.94, 1.04, 0.92, 1.06, 0.90, 1.08, 0.88, 1.10]:
            pts = []
            for key in ("ZBase", "ZTeam"):
                t = cv2.imread(single_find_map[key], 0)
                ts = cv2.resize(t, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
                r = cv2.matchTemplate(gray, ts, cv2.TM_CCOEFF_NORMED)
                _, conf, _, loc = cv2.minMaxLoc(r)
                pts.append((conf, loc[0] + ts.shape[1] / 2, loc[1] + ts.shape[0] / 2))
            conf = min(p[0] for p in pts)
            if best is None or conf > best[0]:
                best = (conf, pts)
            if conf > 0.97:
                break
        if best is None or best[0] < 0.8:
            log("Scale calibration: anchors not found, keeping previous scale")
            return False
        (_, bx, by), (_, tx, ty) = best[1]
        dist = ((tx - bx) ** 2 + (ty - by) ** 2) ** 0.5
        scale = dist / REFERENCE_ANCHOR_DIST
        if abs(scale - self.win_scale) > 0.005:
            log(f"Window scale {scale:.3f} (anchor distance {dist:.0f} px)")
        self.win_scale = scale
        _SCREENSHOT["scale"] = scale
        return True

    # ------------------------------------------------------------------ anchors (cached)
    def anchor(self, key, gray=None):
        """Center of a fixed UI element. Positions found earlier are reused after a cheap local
        check (the window may move a little); a full search runs only when that fails."""
        t = self.full_template(key)
        if t is None:
            return None
        if gray is None:
            gray = self.shot()[1]
        th, tw = t.shape
        cached = self.anchors.get(key)
        if cached is not None:
            r = int(ANCHOR_VERIFY_RADIUS * self.sft)
            cx, cy = int(cached.x * self.sft), int(cached.y * self.sft)
            x1, y1 = max(0, cx - tw // 2 - r), max(0, cy - th // 2 - r)
            x2, y2 = min(gray.shape[1], cx + tw // 2 + r), min(gray.shape[0], cy + th // 2 + r)
            if x2 - x1 >= tw and y2 - y1 >= th:
                res = cv2.matchTemplate(gray[y1:y2, x1:x2], t, cv2.TM_CCOEFF_NORMED)
                _, conf, _, loc = cv2.minMaxLoc(res)
                if conf >= ANCHOR_TH:
                    p = Point((x1 + loc[0] + tw / 2) / self.sft, (y1 + loc[1] + th / 2) / self.sft)
                    self.anchors[key] = p
                    return p
        res = cv2.matchTemplate(gray, t, cv2.TM_CCOEFF_NORMED)
        _, conf, _, loc = cv2.minMaxLoc(res)
        if conf < ANCHOR_TH:
            self.anchors.pop(key, None)
            return None
        p = Point((loc[0] + tw / 2) / self.sft, (loc[1] + th / 2) / self.sft)
        self.anchors[key] = p
        return p

    def ui(self, name):
        """Screen position (reference frame) of a fixed UI element, from the ZBase icon."""
        base = self.anchor("ZBase")
        if base is None:
            return None
        dx, dy = FIXED_UI[name]
        return Point(base.x + dx, base.y + dy)

    def press(self, but, what, gone=None, appears=None, tries=3, settle=0.8, dy=0):
        """Click a template button after the popup has settled (the popup slides in, so the
        position found during the animation is stale) and verify the click took: `gone` must
        disappear or `appears` must show up; otherwise re-locate and click again."""
        done = lambda: (gone and not single_find(gone)) or (appears and single_find(appears))
        for attempt in range(tries):
            if done():
                return True                     # already satisfied: nothing to click
            pause(settle)
            self.invalidate_shot()
            if but != "ZBuyOk" and but != "ZBuyCancel" and single_find("ZBuyPrompt"):
                log(f"{what}: the action purchase prompt is on top, not clicking")
                return False
            c = get_center(but, "Single")
            if c is None:
                if done():
                    return True
                log(f"{what}: button not found (attempt {attempt + 1})")
                continue
            self.click(c.x, c.y + dy, 1.5, what, force=True)
            end = time.time() + PRESS_WAIT
            while True:
                if (gone and not single_find(gone)) or (appears and single_find(appears)):
                    return True
                if time.time() >= end:
                    break
                pause(0.5)
            log(f"{what}: no effect yet (attempt {attempt + 1})")
        self.save_debug(f"press_{but}")
        return False

    def save_debug(self, name):
        """Hook for subclasses with a debug directory."""

    # ------------------------------------------------------------------ helpers
    def click(self, x, y, delay=1.0, what="", force=False):
        """Click in the reference frame. Dry runs only log, except for `force` clicks (closing
        popups, zoom): without them a dry run gets stuck behind the first dialog it opens."""
        if self.dry_run and not force:
            log(f"[DRY] would click {what} at ({x:.0f},{y:.0f})")
            return
        self.raw_click(x, y)
        pause(delay)

    def click_button(self, but, delay=1.5, retries=4, force=False):
        """Click a template button; returns True if it was found and clicked."""
        for _ in range(retries):
            c = get_center(but, "Single")
            if c is not None:
                self.click(c.x, c.y, delay, but, force=force)
                return True
            pause(0.5)
        return False

    def wait_for(self, but, timeout=10):
        return self.wait_seen((but,), timeout) is not None

    def find(self, but, th=MATCH_TH):
        return simple_single_find(but, "Single", th)

    def spot_key(self, x, y):
        """Key of a screen position in map coordinates (independent of dragging)."""
        mx, my = x - self.offset[0], y - self.offset[1]
        return round(mx / 40) * 1000 + round(my / 40)

    def prune_visited(self):
        now = time.time()
        self.visited = {k: t for k, t in self.visited.items() if now - t < self.visited_ttl}
        self.missed = [m for m in self.missed if now - m[3] < self.visited_ttl]

    def was_missed(self, x, y):
        """The screen position is that of a spot that was not found again lately (see missed)."""
        mx, my = x - self.offset[0], y - self.offset[1]
        return any(z == self.zone and abs(mx - px) < RESEEN_MEASURED and abs(my - py) < RESEEN_MEASURED
                   for z, px, py, _ in self.missed)

    def ocr_digits(self, color, cx, cy, half_w, half_h, accept=None, levels=OCR_LEVELS):
        """OCR digits inside a logical-pixel box; returns the raw text or ''. The glyphs are the
        pixels brighter than levels[0]; with `accept` (text -> bool) a reading it rejects is
        taken again at the next, lower level (a screenshot upscaled from a small device screen
        has softer, darker glyph edges), and '' is returned when none is accepted."""
        if self.ocr is False:
            return ""
        try:
            import pytesseract
            x1, x2 = int((cx - half_w) * self.sft), int((cx + half_w) * self.sft)
            y1, y2 = int((cy - half_h) * self.sft), int((cy + half_h) * self.sft)
            patch = color[y1:y2, x1:x2].astype(int)
            self.ocr_raw = []
            for level in levels if accept is not None else levels[:1]:
                bright = (patch[..., 0] + patch[..., 1] + patch[..., 2]) > level
                mask = np.where(bright, 0, 255).astype(np.uint8)
                mask = cv2.resize(mask, None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC)
                mask = cv2.copyMakeBorder(mask, 20, 20, 20, 20, cv2.BORDER_CONSTANT, value=255)
                txt = pytesseract.image_to_string(mask, config="--psm 7 -c tessedit_char_whitelist=0123456789/%").strip()
                self.ocr = True
                self.ocr_raw.append(txt)
                if accept is None or accept(txt):
                    return txt
            return ""
        except ImportError as e:
            log(f"OCR unavailable ({e}); hp and quota will be unknown")
            self.ocr = False
            return ""
        except Exception as e:
            log(f"OCR failed for this box ({e})")
            return ""

    def bar_fill(self, color, cx, cy):
        """How far the energy bar around logical (cx, cy) is filled, 0..1, or None when no bar
        is made out there (a fleet under repair shows a countdown instead). The bar is a green
        frame, a dark gap, and inside it a bright green fill from the left, as long as the
        energy (green at 21% as at 100%); the digits on it are yellow. The frame is found
        first (its place varies by a few px between screens: a fixed box took the frame's own
        line for the fill when it was 3 px off), then the fill's right end between its side
        lines. Where the fill ends under the digits few of its pixels show and the measure is
        short, by up to 10 points; a full bar measures 0.98-1.0 (the saved pages: 100, 95, 78,
        79, 96, 91 as 99-100, 95, 78, 80, 95, 92; the phone's 67% as 67)."""
        sft = self.sft                                      # (a float on the desktops)
        x1 = max(0, int((cx - SHIP_LAYOUT["hp_frame_half_w"]) * sft))
        y1 = max(0, int((cy - SHIP_LAYOUT["hp_frame_half_h"]) * sft))
        p = color[y1:int((cy + SHIP_LAYOUT["hp_frame_half_h"]) * sft),
                  x1:int((cx + SHIP_LAYOUT["hp_frame_half_w"]) * sft), :3].astype(int)
        h, w = p.shape[:2]
        if h < 10 * sft or w < 30 * sft:
            return None
        r, g, b = p[..., 0], p[..., 1], p[..., 2]
        green = (g > 130) & (r < 130) & (g - r > 50)       # the frame and the fill (the digits: r high)
        wide = 2 * SHIP_LAYOUT["hp_bar_half_w"] * sft       # the bar's width
        # the frame's top and bottom lines: rows green nearly all the way across the bar
        runs = [int(np.max(np.diff(np.concatenate(([-1], np.nonzero(~row)[0], [w]))) - 1)) for row in green]
        lines = [y for y, run in enumerate(runs) if run >= 0.75 * wide]
        if len(lines) < 2 or lines[-1] - lines[0] < 8 * sft:
            return None
        top, bottom = lines[0], lines[-1]
        # the rows of the gap under the top line: the frame's two side lines are green in them
        # and little else (a soft second row of the top line has green in patches; beside the
        # last fleet's bar the panel's own edge is green too). In each such row the side lines
        # are the two short runs of green that stand the bar's width apart, the nearest two
        lefts, rights = [], []
        for y in range(top + 1, min(bottom, top + int(6 * sft))):
            xs = np.nonzero(green[y])[0]
            if y in lines or len(xs) < 2 or len(xs) > 0.25 * w:
                continue
            cuts = np.nonzero(np.diff(xs) > 1)[0]
            runs_ = [(int(a[0]), int(a[-1])) for a in np.split(xs, cuts + 1)]
            pairs = [(b[0] - a[1], a[1], b[0]) for i, a in enumerate(runs_) for b in runs_[i + 1:]
                     if a[1] - a[0] < 5 * sft and b[1] - b[0] < 5 * sft and 0.8 * wide <= b[0] - a[1] <= 1.05 * wide]
            if pairs:
                _, left, right = min(pairs)
                lefts.append(left)
                rights.append(right)
        if not lefts:
            return None
        xl, xr = int(np.median(lefts)), int(np.median(rights))     # the side lines' inner edges
        quarter = (bottom - top) // 4
        inside = np.s_[top + quarter:bottom - quarter + 1, xl + 1:xr]
        fill = np.nonzero(green[inside].sum(axis=0) >= 2)[0]
        if len(fill) == 0 or fill.min() > 6 * sft:
            # no fill at the left end: an empty bar when its inside is seen dark, else not a bar
            # this can measure (a fill of another colour, something on it)
            dark = (r[inside] + g[inside] + b[inside]) < 200
            return 0.0 if dark.mean() > 0.6 else None
        lo = int(fill.min())                                # the gap between a side line and the fill
        return float(min(1.0, max(0.0, (fill.max() - lo + 1) / max(1, (xr - xl - 1) - 2 * lo))))

    # ------------------------------------------------------------------ coins
    def read_coins(self):
        """The balance of 幻想币 on the open 仓库 page: the count under the coin's icon, or None
        when the icon is not on the page (the list's first screen) or the count is not read."""
        self.invalidate_shot()
        color, gs = self.shot()
        icon = get_center_with_path(single_find_map["ZCoinItem"], gs, MATCH_TH)
        if icon is None:
            log("幻想币: its icon is not on the 仓库 page")
            return None
        x0, y0, x1, y1 = COIN_LAYOUT["count"]
        coins = read_bag_count(color[max(0, int((icon.y + y0) * self.sft)):int((icon.y + y1) * self.sft),
                                     max(0, int((icon.x + x0) * self.sft)):int((icon.x + x1) * self.sft)])
        if coins is None:
            log("幻想币: the count under its icon was not read")
        return coins

    def set_pack_limit(self, coins):
        """The run's limit of action packs from the balance `coins` (None: not known); settled."""
        self.coin_limit_settled = True
        old = f"at most {MAX_PACKS_PER_RUN} packs of actions ({MAX_PACKS_PER_RUN * ACTION_PACK_COINS} coins)"
        packs = 0 if coins is None else (coins - COIN_FLOOR) // ACTION_PACK_COINS
        if coins is None:
            log(f"幻想币: balance unknown, so the run buys {old}")
        elif coins < COIN_FLOOR:
            log(f"幻想币 {coins}, under {COIN_FLOOR}: the run buys {old}")
        elif packs <= MAX_PACKS_PER_RUN:
            log(f"幻想币 {coins}, no more than {MAX_PACKS_PER_RUN} packs above {COIN_FLOOR}: the run buys {old}")
        else:
            self.pack_limit = packs
            log(f"幻想币 {coins}: no limit of {MAX_PACKS_PER_RUN * ACTION_PACK_COINS} coins for this run; it may buy "
                f"{packs} packs of actions, which takes the balance down to {COIN_FLOOR}")

    def settle_coin_limit(self):
        """Once a run, as it starts: how many packs of actions the run may buy (pack_limit), by
        the balance of 幻想币 (see COIN_FLOOR). The caller is on the map with nothing in hand:
        from the plain map 星际背包 is opened, the count read and the page closed; nothing is
        tapped on any other page. A dry run buys nothing and does not look. After COIN_LOOKS
        looks without the count (or BAG_MISSES passes without the button) the run keeps
        MAX_PACKS_PER_RUN. True when the page was opened (the caller starts its pass anew).
        仓库 carries the hint 点击空白处关闭 (ZCloseHint), by which on_map does not take it for
        the map and close_popup closes it: a page that stayed open, or opened late, is closed
        by the pass that follows."""
        if self.coin_limit_settled or self.dry_run or not ACTION_BUY_ENABLED:
            return False
        if not self.on_map():
            return False
        button = get_center_with_path(single_find_map["ZBagButton"], self.shot()[1], MATCH_TH)
        if button is None:
            self.bag_misses += 1
            if self.bag_misses == 1:
                log("幻想币: 星际背包 is not found on the map page; looked for again on the next passes")
            if self.bag_misses >= BAG_MISSES:
                self.set_pack_limit(None)
            return False
        self.coin_looks += 1
        coins = None
        try:
            log("幻想币: opening 星际背包 for one look at the balance")
            self.click(button.x, button.y, 1.5, "星际背包", force=True)
            if self.wait_for("ZBagTitle", BAG_WAIT):
                pause(0.5)                      # (the cells are drawn after the frame)
                coins = self.read_coins()
                title = get_center_with_path(single_find_map["ZBagTitle"], self.shot()[1], MATCH_TH)
                if title is not None:
                    self.click(title.x + COIN_LAYOUT["close_dx"], title.y + COIN_LAYOUT["close_dy"], 1.5,
                               "beside 仓库 (close)", force=True)
            else:
                log("幻想币: 仓库 did not open after the tap on 星际背包")
            if not self.on_map():               # (the tap beside the panel did not close it)
                self.close_popup()
            return True
        finally:
            if coins is not None or self.coin_looks >= COIN_LOOKS:
                self.set_pack_limit(coins)

    # ------------------------------------------------------------------ page state
    def elsewhere_at(self, gs=None):
        """The middle of the line 账号在其他设备登录 of the game's dialog, or None when it is not on
        the screen. The page under the dialog is only dimmed, which template matching does not
        see: without this look it passes for the map, with a zoom, energies and actions that
        cannot be read and a map that does not move."""
        if gs is None:
            gs = self.shot()[1]
        return get_center_with_path(single_find_map["ZOtherDevice"], gs, ELSEWHERE_TH)

    def played_elsewhere(self, gs=None):
        return self.elsewhere_at(gs) is not None

    def not_elsewhere(self, gs=None):
        """Raise PlayedElsewhere when the dialog is on the screen (`gs`, or the shared shot)."""
        if self.played_elsewhere(gs):
            raise PlayedElsewhere()

    def take_back(self):
        """PlayedElsewhere was raised: tap the dialog's 确定 until it is gone. The game then loads
        anew and opens on its main screen, from where the run goes on as at a start. True when
        the dialog is gone, False when a stop came first."""
        if self.stop_requested:
            log("账号在其他设备登录 is on the screen and a stop was asked for: the dialog is left up")
            return False
        log("账号在其他设备登录: the account was logged in on another device; 确定 logs in here again")
        taps = 0
        while not self.stop_requested:
            self.invalidate_shot()
            c = self.elsewhere_at()
            if c is None:
                # (one look without it is not enough: a frame between two pages, something in front)
                time.sleep(1)
                self.invalidate_shot()
                if self.elsewhere_at() is None:
                    log(f"账号在其他设备登录 is gone after {taps} tap(s) on 确定: the game loads anew")
                    self.adrift = True          # (the map's position is not known any more)
                    self.login_due = time.monotonic() + LOGIN_FIRST     # (see pass_login)
                    return True
                continue
            if taps and taps % ELSEWHERE_TAPS == 0:
                log(f"账号在其他设备登录 still up after {taps} taps on 确定; again in {ELSEWHERE_POLL} s")
                if not self.nap(ELSEWHERE_POLL):
                    break
                self.invalidate_shot()
                c = self.elsewhere_at()
                if c is None:
                    continue
            taps += 1
            self.click(c.x + ELSEWHERE_OK[0], c.y + ELSEWHERE_OK[1], 3, "确定 (账号在其他设备登录)")
        return False

    def main_screen(self, gs):
        """The game's main screen is on the capture `gs`: 星际探险 in its bottom corner, or 星际玩法
        in the other one. 星际探险 carries a lock while its season is closed and does not match
        then (0.77; jx 2026-12-26: a restart of the game waited 100 s for it on the plain page)."""
        return self.visible("ZStarExplore", gs) or self.visible("ZWbPlay", gs)

    def pass_login(self):
        """The game was started anew: pass the pages before its main screen (LOGIN_PAGES). True
        when one of them was met and the main screen shows in the end; False when none is on the
        screen (nothing is tapped then), in a dry run (开始游戏 would throw out a device the
        account is played on), on a stop, or when the main screen did not come in time.
        Nothing is tapped either while a dice run shows (a visit to another planet is the
        user's). Right after take_back's 确定 the first page is waited for (LOGIN_FIRST): the
        game shows nothing known for some seconds."""
        if self.dry_run:
            return False
        met = False
        end = time.monotonic() + LOGIN_TIMEOUT
        while time.monotonic() < end and not self.stop_requested:
            self.invalidate_shot()
            gs = self.shot()[1]
            self.not_elsewhere(gs)              # (the other device may log in again meanwhile)
            if not met and self.seen("ZAutoThrowing", "ZWbHome", gs=gs) is not None:
                return False
            for key, th, (dx, dy), what in LOGIN_PAGES:
                c = get_center_with_path(single_find_map[key], gs, th)
                if c is not None:
                    if not met:
                        log("The game was started anew: passing its login pages")
                    met = True
                    self.click(c.x + dx, c.y + dy, 2, what)
                    log(f"Login: tapped {what}")
                    break
            else:
                if not met:
                    if time.monotonic() >= getattr(self, "login_due", 0):
                        return False
                    time.sleep(1)               # (after 确定: the game's first page is still to come)
                    continue
                if self.main_screen(gs):
                    # (the event banner comes a moment after the main screen: a second look)
                    time.sleep(1.5)
                    self.invalidate_shot()
                    gs = self.shot()[1]
                    if self.main_screen(gs) and not any(
                            self.visible(key, gs, th) for key, th, _, _ in LOGIN_PAGES):
                        log("Login passed: on the game's main screen")
                        return True
                    continue
                time.sleep(2)                   # (loading)
        if met:
            log("Login: the main screen did not come" + (" (a stop)" if self.stop_requested else f" in {LOGIN_TIMEOUT} s"))
        return False

    def answer_elsewhere(self):
        """take_back for a loop's `except PlayedElsewhere` clause, where nothing would catch an
        error of its own: that is logged, and the round that follows meets the dialog again.
        A dry run does not log in again (it would throw the other device out for a test).
        False when the run is to end (a stop, a dry run)."""
        if self.dry_run:
            log("账号在其他设备登录 is on the screen. Dry run: not logging in here again; ending")
            return False
        try:
            return self.take_back()
        except Exception:
            log("Logging in again failed:\n" + traceback.format_exc())
            return self.nap(ELSEWHERE_POLL)

    def on_map(self):
        """True only when the map is clear: no dialog, no target popup (前往), no fleet panel.
        Template matching ignores dimming, so the map's own markers stay visible under a popup."""
        gs = self.shot()[1]
        self.not_elsewhere(gs)
        f = lambda key: self.visible(key, gs)
        return (f("ZExplore") and not f("ZCloseHint") and not f("ZContinueHint") and not f("ZBuyPrompt")
                and not f("ZGo") and not f("ZFleetSpeed") and not f("ZDispatchTitle") and not f("ZGuardAttack"))

    def plain_spot(self):
        """A calm point on the map area (no icon, no button) to tap for closing popups."""
        region = self.map_region()
        if region is None:
            return None
        x1, y1, x2, y2 = region
        gray = self.shot()[1]
        h = int(DRAG_LAYOUT["finger_half"] * self.sft)
        best = None
        for fx, fy in [(0.1, 0.9), (0.5, 0.9), (0.1, 0.5), (0.5, 0.5), (0.3, 0.7), (0.7, 0.7), (0.1, 0.3)]:
            x, y = x1 + (x2 - x1) * fx, y1 + (y2 - y1) * fy
            px, py = int(x * self.sft), int(y * self.sft)
            win = gray[max(0, py - h):py + h, max(0, px - h):px + h]
            std = float(win.std()) if win.size else 999.0
            if best is None or std < best[0]:
                best = (std, x, y)
        return Point(best[1], best[2])

    # modal dialogs that take a tap for themselves; checked first: they sit over popups that
    # template matching still sees through the dimming
    MODAL_KEYS = ("ZBuyPrompt", "ZContinueHint", "ZEstimateLabel", "ZCancel")
    TAB_DIM_LOOKS = FLEET_PAGE_LAYOUT["dim_retries"]    # looks at a dimmed 我的舰队 before the dialog check
    # the close hint before 袭击: on the map the fortress icon's popup carries both and closes
    # with a tap under its hint
    # 我的舰队 before the close hint and the back arrow: on a phone its hint lies at the bottom edge
    # of the screen, cut off, and the ornament left of its title passes for the arrow. The
    # dispatch list before 前往: it lies over the target's popup, whose button shows through.
    DIALOGS = MODAL_KEYS + ("ZMyFleet", "ZDispatchTitle", "ZCloseHint", "ZBackArrow", "ZFleetSpeed", "ZGo",
                            "ZGuardAttack")

    def above_title(self, key, gs=None):
        """The dimmed top bar above the title `key` of a page that closes by a tap there (我的舰队,
        派遣舰队); None when that title is not on screen."""
        title = self.anchor(key, gs)
        if title is None:
            return None
        return Point(title.x + FLEET_PAGE_LAYOUT["close_dx"], title.y + FLEET_PAGE_LAYOUT["close_dy"])

    def blank_spot(self, k=None, gs=None):
        """Where to tap to close the popup `k`, which has no button of its own: a calm point of
        the map; for the dispatch list the bar above its title (the list covers the map: a
        point of the map area is one of its fleet cards)."""
        return (self.above_title(k, gs) if k == "ZDispatchTitle" else None) or self.plain_spot()

    def dismiss(self, k, gs=None):
        """Close the dialog `k` (a key of DIALOGS) found on the capture `gs`."""
        if k == "ZBuyPrompt":
            self.click_button("ZBuyCancel", force=True)
        elif k == "ZContinueHint":
            self.press("ZContinueHint", "点击任意处继续", gone="ZContinueHint", dy=CONTINUE_TAP_DY, tries=1)
        elif k in ("ZCancel", "ZEstimateLabel"):    # the estimate dialog closes with its 取消
            self.click_button("ZCancel", force=True)
        elif k == "ZMyFleet":               # (in every subclass: not a matter of blank_spot)
            p = self.above_title(k, gs)
            if p is not None:
                self.click(p.x, p.y, 1.5, "dimmed top bar (close 我的舰队)", force=True)
        elif k == "ZCloseHint":
            c = get_center_with_path(single_find_map["ZCloseHint"], gs if gs is not None else self.shot()[1], MATCH_TH)
            if c is not None:
                self.click(c.x, c.y + 30, 1.5, "empty space", force=True)
        elif k == "ZBackArrow":
            self.click_button("ZBackArrow", force=True)
        elif k == "ZFleetSpeed":
            self.close_fleet_panel(self.last_dispatched or 1)
        else:                               # 前往 popup / dispatch list / guard popup
            p = self.blank_spot(k, gs)
            if p is not None:
                self.click(p.x, p.y, 1.5, "blank spot (close popup)", force=True)

    def dismiss_all(self, keys, tries, done=None, first=None, idle=1.0):
        """Dismiss whatever of `keys` is on top, up to `tries` times. With `done` the loop ends
        when done() holds (waiting `idle` seconds when nothing is seen); without it, when
        nothing of `keys` is seen. `first` is a key the caller has already detected."""
        for _ in range(tries):
            self.invalidate_shot()
            if done is not None and done():
                return True
            gs = None
            if first is None:
                gs = self.shot()[1]
                k = self.seen(*keys, gs=gs)
            else:
                k, first = first, None          # no capture needed: dismiss() takes one for the close hint
            if k is not None:
                self.dismiss(k, gs)
            elif done is None:
                return True
            else:
                pause(idle)
        return done() if done is not None else self.seen(*keys, fresh=True) is None

    def close_popup(self, tries=6):
        """Get back to the map from any dialog. Clicks for real even in dry runs."""
        return self.dismiss_all(self.DIALOGS, tries, done=self.on_map)

    def wait_seen(self, keys, timeout):
        """Poll until one of `keys` (in their order of precedence) is on screen; the key or None."""
        start = time.time()
        while True:
            k = self.seen(*keys, fresh=True)
            if k is not None:
                return k
            if time.time() - start >= timeout:
                # (the panel app's bubble may lie on it, wherever the user dragged it: aside, one look)
                device = current_device()
                if device is not None and hasattr(device, "clear_view") and device.clear_view():
                    k = self.seen(*keys, fresh=True)
                    if k is not None:
                        log(f"{k} was under the panel app's bubble")
                if k is None:
                    self.not_elsewhere()        # (what was waited for cannot come under that dialog)
                return k
            pause(0.5)

    def zoom75_selected(self):
        """True when the 75% label sits on the purple (selected) pill. Returns None if the
        zoom bar is not visible."""
        c = self.ui("zoom50")
        if c is None:
            return None
        color = np.array(pyautogui.screenshot())
        cx, cy = c.x + ZOOM_LAYOUT["dx75"], c.y
        x1, x2 = int((cx - ZOOM_LAYOUT["half_w"]) * self.sft), int((cx + ZOOM_LAYOUT["half_w"]) * self.sft)
        y1, y2 = int((cy - ZOOM_LAYOUT["half_h"]) * self.sft), int((cy + ZOOM_LAYOUT["half_h"]) * self.sft)
        mean = color[y1:y2, x1:x2, :3].reshape(-1, 3).mean(axis=0)   # RGB
        return bool(mean[0] > ZOOM_LAYOUT["selected_min_r"] and mean[2] > ZOOM_LAYOUT["selected_min_b"])

    def ensure_zoom(self):
        """Keep the map at 75%. Template matching cannot tell the selected label apart (same
        glyphs, different background), so the pill color decides. Clicks even in dry mode:
        detection needs the right zoom."""
        sel = self.zoom75_selected()
        if sel is None:
            log("Zoom bar not found")
            return False
        if sel:
            return True
        c = self.ui("zoom50")
        log("Zoom is not 75% -> clicking 75%")
        self.raw_click(c.x + ZOOM_LAYOUT["dx75"], c.y)
        pause(2)
        return bool(self.zoom75_selected())

    # ------------------------------------------------------------------ ships
    def scan_ships(self):
        """Return dict index -> {'status','idle','hp','x','y'} read from the top bar."""
        base = self.anchor("ZBase")
        if base is None:
            log("Ship bar anchor (ZBase) not found")
            self.last_ships = {}
            return {}
        gray = screen_shot()
        self.not_elsewhere(gray)                # (the bar's states would be read, the energies not)
        color = np.array(pyautogui.screenshot())
        status_pts = []
        for key, name, th in SHIP_STATUS:
            path = single_find_map.get(key)
            if path is None or not os.path.exists(path):
                continue
            for cx, cy, conf in find_all_with_path(path, gray, th):
                status_pts.append((name, cx / self.sft, cy / self.sft, conf))

        ships = {}
        for i in range(SHIP_LAYOUT["slots"]):
            sx = base.x + SHIP_LAYOUT["status_dx0"] + i * SHIP_LAYOUT["spacing"]
            sy = base.y + SHIP_LAYOUT["status_dy"]
            status, best = "unknown", 0
            for name, px, py, conf in status_pts:
                if abs(px - sx) < SHIP_LAYOUT["spacing"] / 2 and abs(py - sy) < 30 and conf > best:
                    status, best = name, conf
            # the digits on the bar, checked against the bar itself: the OCR returns scattered
            # digits now and then, three of them pass for "100", and a fleet read full is sent
            # out again without a repair (jx: 18 fleets back from an attack were read 100% in
            # two days; 15 of them did not survive the next one)
            try:
                fill = self.bar_fill(color, sx, sy + SHIP_LAYOUT["hp_bar_dy"])
            except Exception as e:              # (a measure that fails is no measure: the digits alone)
                log(f"S{i + 1} energy bar not measured ({e})")
                fill = None
            refused = []

            def fits(t):
                v = hp_value(t)
                if v is None:
                    return False
                if fill is not None:
                    ok = hp_agrees(v, fill)
                else:
                    # no bar to go by: as before, but a 100 only as it is written or misread
                    # ("100", "1005", "130%"), not three digits of any kind
                    plain = t.replace(" ", "")
                    ok = v < 100 or plain.startswith("100") or re.match(r"\d{3}%", plain) is not None
                if not ok:
                    refused.append(t)
                return ok

            txt = self.ocr_digits(color, sx, sy + SHIP_LAYOUT["hp_bar_dy"],
                                  SHIP_LAYOUT["hp_bar_half_w"], SHIP_LAYOUT["hp_bar_half_h"], accept=fits)
            hp = hp_value(txt) if txt else None
            how = ""
            if hp is None and fill is not None:
                bar = round(fill * 100)
                if (fill >= SHIP_LAYOUT["hp_plain_100"]
                        and sum(t.replace(" ", "") in ("100", "100%") for t in refused) >= 2):
                    hp, how = 100, " (a plain 100% read twice: the bar's measure is the one that is off)"
                elif fill < SHIP_LAYOUT["hp_full_fill"]:
                    # no digits that fit: the bar's own measure, which is short under the digits
                    hp = max(1, min(99, bar + (5 if 25 <= bar <= 70 else 0)))     # (the digits' part of the bar)
                    how = " (the bar's measure)"
            if refused:
                log(f"S{i + 1} energy: read {', '.join(map(repr, refused))}, which "
                    + (f"its bar (filled to {round(fill * 100)}%) does not bear out" if fill is not None
                       else "may be 100% or not, with no bar made out to tell")
                    + f"; taken as {'unknown' if hp is None else f'{hp}%'}{how}")
            if hp is None and self.ocr and status == "idle":    # (ships out show no hp bar)
                log(f"S{i + 1} hp unreadable (OCR {self.ocr_raw})")
            ships[i + 1] = {"status": status, "idle": status == "idle", "hp": hp, "x": sx, "y": sy}
        log("Ships: " + ", ".join(
            f"S{i}:{s['status']}" + ("" if s["hp"] is None else f"({s['hp']}%)") for i, s in ships.items()))
        self.last_ships = ships
        return ships

    def idle_ships(self, ships):
        return [i for i, s in ships.items() if s["idle"] and (s["hp"] is None or s["hp"] >= REPAIR_BELOW)]

    def read_actions(self):
        """Read the 'n/25' action counter under the base icon. Returns (left, max) or None."""
        base = self.anchor("ZBase")
        if base is None:
            return None
        color = np.array(pyautogui.screenshot())
        reading = lambda t: ACTIONS_RE.fullmatch(t.replace(" ", ""))
        m = reading(self.ocr_digits(color, base.x + SHIP_LAYOUT["actions_dx"], base.y + SHIP_LAYOUT["actions_dy"],
                                    SHIP_LAYOUT["actions_half_w"], SHIP_LAYOUT["actions_half_h"],
                                    accept=lambda t: reading(t) is not None, levels=ACTION_OCR_LEVELS))
        if m is None:
            if self.ocr:
                log(f"Action counter unreadable (OCR {self.ocr_raw})")
            return None
        self.actions = (int(m.group(1)), int(m.group(2)))
        log(f"Actions: {self.actions[0]}/{self.actions[1]}")
        return self.actions

    # ------------------------------------------------------------------ map area / dragging
    def map_region(self):
        """(x_min, y_min, x_max, y_max) in logical px of the draggable map area, or None."""
        top = self.anchor("ZBase")
        if top is None:
            return None
        bottom = self.ui("team")
        return (top.x + MAP_LAYOUT["x_min_dx"], top.y + MAP_LAYOUT["y_min_dy"],
                top.x + MAP_LAYOUT["x_max_dx"], bottom.y + MAP_LAYOUT["y_max_team_dy"])

    def measure_region(self):
        """The map area without the fixed right-hand UI column: static icons inside the
        overlap strip would otherwise match at zero shift and hide a real move."""
        region = self.map_region()
        base = self.anchor("ZBase")
        if region is None or base is None:
            return region
        return (region[0], region[1], min(region[2], base.x + MEASURE_X_MAX_DX), region[3])

    def measure_regions(self):
        """The areas a drag can be measured on: measure_region(), and the rows between the two
        blocks of the right-hand column at the map's whole width. A row step leaves 35 px of
        the first in both captures, too little to match, and 100 of the second; a step down
        leaves nothing of the second."""
        first = self.measure_region()
        region = self.map_region()
        base = self.anchor("ZBase")
        if first is None or region is None or base is None:
            return [first] if first is not None else []
        y0, y1 = (max(region[1], min(region[3], base.y + dy)) for dy in MEASURE_BAND_DYS)
        return [first, (region[0], y0, region[2], y1)] if y1 - y0 >= 60 else [first]

    def measure_drag(self, regions, before, dx, dy):
        """How far the content moved (measure_shift), on the first of `regions` that can tell,
        the one that keeps most of itself in both captures first (`before`: their crops from
        before the drag); None when none can."""
        def kept(i):
            x1, y1, x2, y2 = regions[i]
            return max(0.0, x2 - x1 - abs(dx)) * max(0.0, y2 - y1 - abs(dy))
        for i in sorted(range(len(regions)), key=kept, reverse=True):
            shift = self.measure_shift(before[i], self.grab_region(regions[i]), dx, dy)
            if shift is not None:
                return shift
        return None

    def grab_region(self, region):
        """Grayscale physical-pixel crop of the map area."""
        gray = self.shot()[1]
        x1, y1, x2, y2 = (int(v * self.sft) for v in region)
        return gray[y1:y2, x1:x2]

    def measure_shift(self, before, after, dx, dy):
        """How far the content really moved between two crops of the map area, in logical px.
        The part of `before` that should still be visible after moving by (dx, dy) is matched
        in `after`; among equally good peaks (the grid repeats) the one nearest the expected
        movement wins. Returns (sx, sy) or None when it cannot be measured."""
        h, w = before.shape
        px, py = int(round(dx * self.sft)), int(round(dy * self.sft))
        inset = int(DRAG_LAYOUT["strip_inset"] * self.sft)
        # visible part of `before`: x in [max(0,-px), w + min(0,-px)], same for y
        x1, x2 = max(0, -px) + inset, w + min(0, -px) - inset
        y1, y2 = max(0, -py) + inset, h + min(0, -py) - inset
        if x2 - x1 < 60 or y2 - y1 < 60:
            return None
        strip = before[y1:y2, x1:x2]
        if float(strip.std()) < DRAG_LAYOUT["patch_min_std"]:
            # plain grid in the overlap strip: decide between "did not move" and "moved as
            # asked" by comparing the whole area aligned both ways. An area that is itself
            # plain grid looks the same after any move, so "did not move" needs structure.
            diff0 = self.frame_diff(before, after)
            if diff0 < DRAG_LAYOUT["static_diff"]:
                return (0.0, 0.0) if float(before.std()) >= DRAG_LAYOUT["area_min_std"] else None
            moved = after[y1 + py:y2 + py, x1 + px:x2 + px] if 0 <= y1 + py and 0 <= x1 + px else None
            if moved is not None and moved.shape == strip.shape:
                diff1 = self.frame_diff(strip, moved)
                if diff1 < diff0 * 0.5:
                    return float(dx), float(dy)
            return None
        res = cv2.matchTemplate(after, strip, cv2.TM_CCOEFF_NORMED)
        _, peak, _, _ = cv2.minMaxLoc(res)
        if peak < DRAG_LAYOUT["patch_th"]:
            diff = self.frame_diff(before, after)
            if diff < DRAG_LAYOUT["static_diff"] and float(before.std()) >= DRAG_LAYOUT["area_min_std"]:
                return 0.0, 0.0
            return None
        # expected top-left of the strip in `after`
        ex, ey = x1 + px, y1 + py
        ys, xs = np.where(res >= max(DRAG_LAYOUT["patch_th"], peak - 0.05))
        best = min(zip(xs, ys), key=lambda p: abs(p[0] - ex) + abs(p[1] - ey))
        return (best[0] - x1) / self.sft, (best[1] - y1) / self.sft

    def boundary_sides(self, region=None):
        """Which purple frame lines are visible inside the map area: {'left': x, 'right': x,
        'top': y, 'bottom': y} in logical px."""
        region = region or self.map_region()
        if region is None:
            return {}
        color = self.shot()[0]
        x1, y1, x2, y2 = (int(v * self.sft) for v in region)
        rgb = color[y1:y2, x1:x2].astype(int)
        r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
        mask = ((r > BOUNDARY_LAYOUT["min_r"]) & (b > BOUNDARY_LAYOUT["min_b"]) & (g < BOUNDARY_LAYOUT["max_g"])
                & (b - g > BOUNDARY_LAYOUT["min_bg_diff"]))
        h, w = mask.shape
        cols = mask.sum(axis=0) / h
        rows = mask.sum(axis=1) / w
        sides = {}
        cx, cy = w / 2, h / 2
        for x in np.where(cols >= BOUNDARY_LAYOUT["min_ratio"])[0]:
            side = "left" if x < cx else "right"
            sides.setdefault(side, (x1 + x) / self.sft)
        for y in np.where(rows >= BOUNDARY_LAYOUT["min_ratio"])[0]:
            side = "top" if y < cy else "bottom"
            sides.setdefault(side, (y1 + y) / self.sft)
        return sides

    def pick_gesture(self, region, dx, dy):
        """Start/end of the drag gesture. Several candidate lines are tried and the first whose
        start and end land on plain map (no icon, no button) is used: a finger on an icon or on
        a UI button (通缉榜/任务榜 on the right) opens something instead of dragging."""
        x1, y1, x2, y2 = region
        m = DRAG_LAYOUT["margin"]
        cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
        clamp = lambda v, lo, hi: max(lo, min(hi, v))
        base = self.anchor("ZBase")
        # the finger must stay inside the map frame: a gesture that ends beyond a visible frame
        # line (outside the zone) is not accepted by the game, so the usable span shrinks there
        sides = self.boundary_sides(region)
        fx1 = max(x1 + m, sides["left"] + 15) if "left" in sides else x1 + m
        fx2 = min(x2 - m, sides["right"] - 15) if "right" in sides else x2 - m
        fy1 = max(y1 + m, sides["top"] + 15) if "top" in sides else y1 + m
        fy2 = min(y2 - m, sides["bottom"] - 15) if "bottom" in sides else y2 - m
        x1, x2, y1, y2 = fx1 - m, fx2 + m, fy1 - m, fy2 + m      # so that x1 + m == fx1 below
        cands = []
        if dy == 0 and base is not None:
            bx1 = max(base.x + DRAG_LAYOUT["band_x_min_dx"], fx1)
            bx2 = min(base.x + DRAG_LAYOUT["band_x_max_dx"], fx2)
            bcx = (bx1 + bx2) / 2
            for ddy in DRAG_LAYOUT["band_y_dys"]:
                by = base.y + ddy
                if y1 + m <= by <= y2 - m:
                    cands.append((clamp(bcx - dx / 2, bx1, bx2), by, clamp(bcx + dx / 2, bx1, bx2), by))
        elif dx == 0:
            for ddx in DRAG_LAYOUT["vert_x_dxs"]:
                vx = clamp(cx + ddx, x1 + m, x2 - m)
                cands.append((vx, clamp(cy - dy / 2, y1 + m, y2 - m), vx, clamp(cy + dy / 2, y1 + m, y2 - m)))
        else:
            cands.append((clamp(cx - dx / 2, x1 + m, x2 - m), clamp(cy - dy / 2, y1 + m, y2 - m),
                          clamp(cx + dx / 2, x1 + m, x2 - m), clamp(cy + dy / 2, y1 + m, y2 - m)))
        gray = self.shot()[1]
        h = int(DRAG_LAYOUT["finger_half"] * self.sft)

        def busy(x, y):
            px, py = int(x * self.sft), int(y * self.sft)
            win = gray[max(0, py - h):py + h, max(0, px - h):px + h]
            return float(win.std()) if win.size else 999.0

        scored = sorted(cands, key=lambda c: max(busy(c[0], c[1]), busy(c[2], c[3])))
        best = scored[0]
        if max(busy(best[0], best[1]), busy(best[2], best[3])) > DRAG_LAYOUT["plain_std"]:
            log("No plain spot for the drag gesture, using the calmest candidate")
        return best

    def drag_map(self, dx, dy):
        """Move the map content by (dx, dy) logical px. Returns 'moved', 'edge' or 'fail'."""
        region = self.map_region()
        if region is None:
            log("Map area anchors not found, cannot drag")
            return "fail"
        x1, y1, x2, y2 = region
        sides = self.boundary_sides(region)
        for cond, side in ((dx < 0, "right"), (dx > 0, "left"), (dy < 0, "bottom"), (dy > 0, "top")):
            if cond and side in sides:
                log(f"Drag ({dx:.0f},{dy:.0f}): {side} frame line visible at {sides[side]:.0f} -> edge")
                return "edge"
        sx, sy, ex, ey = self.pick_gesture(region, dx, dy)
        dx, dy = ex - sx, ey - sy

        asked = (dx ** 2 + dy ** 2) ** 0.5
        want_side = "right" if dx < 0 else "left" if dx > 0 else "bottom" if dy < 0 else "top"
        for attempt in range(DRAG_LAYOUT["edge_retries"] + 1):
            if attempt:
                # a drag that did not move the map without the frame line in view: a popup may
                # have opened, or the finger landed on something. Close popups, pick again.
                sx, sy, ex, ey = self.pick_gesture(region, dx, dy)
                dx, dy = ex - sx, ey - sy
            if not self.on_map():
                self.close_popup()
            mregions = self.measure_regions()
            before = [self.grab_region(r) for r in mregions]    # (crops of one capture)
            rsx, rsy = self.to_real(sx, sy)
            rex, rey = self.to_real(ex, ey)
            drag(rsx, rsy, rex, rey)
            self.invalidate_shot()
            pause(DRAG_LAYOUT["settle"])
            self.wait_still()
            shift = self.measure_drag(mregions, before, dx, dy)
            if shift is None:
                pause(1.0)          # maybe still animating (rubber band at the edge); look again
                self.invalidate_shot()
                shift = self.measure_drag(mregions, before, dx, dy)
            self.last_drag_unknown = shift is None
            self.unmeasured = self.unmeasured or shift is None
            if shift is None:
                log(f"Drag ({dx:.0f},{dy:.0f}): movement unknown (plain map), assuming it worked")
                self.offset[0] += dx
                self.offset[1] += dy
                return "moved"
            got = (shift[0] ** 2 + shift[1] ** 2) ** 0.5
            if got < DRAG_LAYOUT["edge_frac"] * asked:
                self.debug_drag(before[0], self.grab_region(mregions[0]), dx, dy, shift)
            self.offset[0] += shift[0]
            self.offset[1] += shift[1]
            if got >= DRAG_LAYOUT["edge_frac"] * asked:
                log(f"Drag ({dx:.0f},{dy:.0f}): moved ({shift[0]:.0f},{shift[1]:.0f})")
                return "moved"
            if not self.on_map():
                log(f"Drag ({dx:.0f},{dy:.0f}): a dialog opened instead of dragging, closing it and retrying")
                self.close_popup()
                continue
            sides = self.boundary_sides(region)
            if want_side in sides:
                log(f"Drag ({dx:.0f},{dy:.0f}): moved ({shift[0]:.0f},{shift[1]:.0f}), {want_side} frame line at {sides[want_side]:.0f} -> edge")
                return "edge"
            if want_side in DRAG_LAYOUT["hidden_sides"]:
                log(f"Drag ({dx:.0f},{dy:.0f}): moved ({shift[0]:.0f},{shift[1]:.0f}), {want_side} frame line is hidden by the UI -> edge")
                return "edge"
            log(f"Drag ({dx:.0f},{dy:.0f}): moved ({shift[0]:.0f},{shift[1]:.0f}) but no {want_side} frame line in view, retrying")
        log(f"Drag ({dx:.0f},{dy:.0f}): no movement after retries -> edge assumed")
        return "edge"

    def go_to_corner(self, dx, dy):
        """Drag to a corner and anchor the map frame there: map (0,0) = the frame lines when
        they are visible (of the side the drag led to: the right one after dx < 0), otherwise
        the view itself. Repeatable, so spots survive zone switches."""
        self.drag_to_edge(dx, 0)
        self.drag_to_edge(0, dy)
        self.offset = [0.0, 0.0]
        sides = self.boundary_sides()
        side = "right" if dx < 0 else "left"
        if side in sides:
            self.offset[0] = sides[side]
        elif side == "right":
            region = self.map_region()          # (the line is at most this far right)
            self.offset[0] = region[2] if region else 0.0
        if "top" in sides:
            self.offset[1] = sides["top"]
        self.prev_landmarks = self.prev_offset = None   # (a new anchor: no stop before it counts)
        self.unmeasured = self.adrift = False
        log(f"Corner reached, frame lines { {k: round(float(v)) for k, v in sides.items()} }, "
            f"offset ({self.offset[0]:.0f},{self.offset[1]:.0f})")

    def home_corner(self):
        """(dx, dy) for go_to_corner to the corner the map coordinates are anchored at: the top
        left one, the top right one when only the right half is searched. None without anchors."""
        steps = self.drag_steps()
        if steps is None:
            return None
        return (-steps[0] if self.half == "right" else steps[0]), steps[1]

    def half_reach(self):
        """Simple search: how far the view reaches from the half's frame line into the map."""
        region = self.map_region()
        if region is None:
            return 0.0
        return self.offset[0] - region[0] if self.half == "right" else region[2] - self.offset[0]

    def in_half(self, x):
        """Simple search: the screen position x lies in the half that is searched."""
        mx = x - self.offset[0]
        return -CENTRAL_MAP_WIDTH / 2 <= mx if self.half == "right" else mx <= CENTRAL_MAP_WIDTH / 2

    def anchor_half(self):
        """Simple search: the half's frame line is map x = 0. Whenever it is in view the offset
        is set by it, so that drags which could not be measured do not add up over the rows."""
        line = self.boundary_sides().get(self.half) if self.half else None
        if line is None:
            return
        if abs(line - self.offset[0]) > 8:
            log(f"The {self.half} frame line is at {line:.0f}, not at {self.offset[0]:.0f}: offset corrected")
        self.offset[0] = float(line)

    def drag_steps(self):
        """Step sizes so that consecutive stops overlap by one icon width only."""
        region = self.map_region()
        if region is None:
            return None
        x1, y1, x2, y2 = region
        return (x2 - x1 - DRAG_LAYOUT["overlap_x"], y2 - y1 - DRAG_LAYOUT["overlap_y"])

    def drag_to_edge(self, dx, dy):
        unknown = 0
        for _ in range(DRAG_LAYOUT["max_drags"]):
            r = self.drag_map(dx, dy)
            if r != "moved":
                return r == "edge"
            unknown = unknown + 1 if self.last_drag_unknown else 0
            if unknown >= DRAG_LAYOUT["max_unknown_edge"]:
                log("Several drags in a row could not be measured on plain map -> treating as the edge")
                return True
            if not self.on_map():
                self.close_popup()
        return False

    # ------------------------------------------------------------------ resources
    def route_endpoints(self, color, region, line="white"):
        """End points (logical px) of dashed route lines inside the map area. "white" lines are
        our own fleets, "blue" (light cyan) lines are other lords' fleets."""
        x1, y1, x2, y2 = (int(v * self.sft) for v in region)
        rgb = color[y1:y2, x1:x2].astype(int)
        mn, mx = rgb.min(axis=2), rgb.max(axis=2)
        if line == "blue":
            # rival dashes are light blue (B > G > R); the teal box icons (G > B) must not count,
            # rows of them would otherwise form fake lines
            # (dash pixels ~R104 G187 B213; the purple-blue tile frames ~R110 G146 B195 are out)
            r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
            mask = ((b > r + 50) & (b > g + 5) & (b > 185) & (g > 160) & (r < 135)).astype(np.uint8) * 255
        else:
            mask = ((mn > ROUTE_LAYOUT["white_min"]) & (mx - mn < ROUTE_LAYOUT["white_spread"])).astype(np.uint8) * 255
        lines = cv2.HoughLinesP(mask, 1, np.pi / 360, threshold=40,
                                minLineLength=ROUTE_LAYOUT["min_seg"], maxLineGap=ROUTE_LAYOUT["max_gap"])
        if lines is None:
            return []
        merged = []
        for ax, ay, bx, by in (l[0] for l in lines):
            ang = math.atan2(by - ay, bx - ax) % math.pi
            cx, cy = (ax + bx) / 2, (ay + by) / 2
            for m in merged:
                da = abs(ang - m["ang"])
                da = min(da, math.pi - da)
                px, py = m["pts"][0]
                d = abs(math.cos(m["ang"]) * (py - cy) - math.sin(m["ang"]) * (px - cx))
                if da < 0.06 and d < 10:
                    m["pts"] += [(ax, ay), (bx, by)]
                    break
            else:
                merged.append({"ang": ang, "pts": [(ax, ay), (bx, by)]})
        ends = []
        h, w = mask.shape
        self._route_masks[line] = (mask, (x1, y1))
        for m in merged:
            ux, uy = math.cos(m["ang"]), math.sin(m["ang"])
            a = min(m["pts"], key=lambda p: p[0] * ux + p[1] * uy)
            b = max(m["pts"], key=lambda p: p[0] * ux + p[1] * uy)
            n = int(math.hypot(b[0] - a[0], b[1] - a[1]))
            if n < ROUTE_LAYOUT["min_len"]:
                continue
            on, trans, prev = 0, 0, 0
            for i in range(n):
                x = min(w - 1, int(a[0] + (b[0] - a[0]) * i / n))
                y = min(h - 1, int(a[1] + (b[1] - a[1]) * i / n))
                v = 1 if mask[y, x] else 0
                on += v
                trans += v != prev
                prev = v
            if trans < ROUTE_LAYOUT["min_transitions"] or on / n > ROUTE_LAYOUT["max_on"]:
                continue
            if line == "blue" and on / n < ROUTE_LAYOUT["blue_min_on"]:
                continue        # rows of icon frames leave sparse pixels along a Hough line
            # each end with the outward direction (from the other end towards it)
            for p, q in ((a, b), (b, a)):
                L = math.hypot(p[0] - q[0], p[1] - q[1]) or 1
                ends.append((Point((x1 + p[0]) / self.sft, (y1 + p[1]) / self.sft),
                             ((p[0] - q[0]) / L, (p[1] - q[1]) / L)))
        return ends

    def line_continues(self, x, y, ux, uy, line="white"):
        """True if the dashes keep going past (x, y) in direction (ux, uy): the line only
        crosses this icon instead of ending at it."""
        entry = self._route_masks.get(line)
        if entry is None:
            return False
        mask, (ox, oy) = entry
        h, w = mask.shape
        on = n = 0
        for d in range(ROUTE_LAYOUT["beyond_from"], ROUTE_LAYOUT["beyond_to"], 2):
            px = int((x + ux * d) * self.sft) - ox
            py = int((y + uy * d) * self.sft) - oy
            if 0 <= px < w and 0 <= py < h:
                n += 1
                on += 1 if mask[py, px] else 0
        return n > 10 and on / n > ROUTE_LAYOUT["beyond_min_on"]

    def targeted_by_route(self, x, y, ends, line="white"):
        for e, (ux, uy) in ends:
            if abs(e.x - x) < ROUTE_LAYOUT["end_radius"] and abs(e.y - y) < ROUTE_LAYOUT["end_radius"]:
                if not self.line_continues(x, y, ux, uy, line):
                    return True
        return False

    def icon_rgb(self, color, x, y, half=ICON_COLOR_HALF):
        """Mean RGB of the bright pixels around a logical point."""
        x1, x2 = int((x - half) * self.sft), int((x + half) * self.sft)
        y1, y2 = int((y - half) * self.sft), int((y + half) * self.sft)
        p = color[max(0, y1):y2, max(0, x1):x2, :3].reshape(-1, 3).astype(int)
        bright = p[p.sum(axis=1) > 400]
        return tuple(bright.mean(axis=0)) if len(bright) else (0, 0, 0)

    def color_ok(self, kind, color, x, y):
        rule = KIND_COLOR_RULES.get(kind)
        if rule is None:
            return True
        r, g, b = self.icon_rgb(color, x, y)
        return bool(rule(r, g, b))

    def full_template(self, kind):
        if kind not in self.full_templates:
            path = single_find_map.get(kind)
            self.full_templates[kind] = cv2.imread(path, 0) if path and os.path.exists(path) else None
        return self.full_templates[kind]

    def partial_templates(self, kind):
        if kind not in self.partials:
            path = single_find_map.get(kind)
            t = cv2.imread(path, 0) if path and os.path.exists(path) else None
            if t is None:
                self.partials[kind] = []
            else:
                h, w = t.shape
                self.partials[kind] = [("top", t[:h // 2]), ("bottom", t[h // 2:]),
                                       ("left", t[:, :w // 2]), ("right", t[:, w // 2:])]
        return self.partials[kind]

    def scan_resources(self, kinds=None, light=False):
        """Find every scoreable resource visible on the map, best first. `kinds` restricts the
        templates; `light` skips the route-line checks (outer-zone survey)."""
        color, gray = self.shot()
        self._scan_frame = color
        region = self.map_region()
        x_min, y_min, x_max, y_max = region if region else (0, 0, 10 ** 6, 10 ** 6)
        base = self.anchor("ZBase", gray)
        ends = self.route_endpoints(color, region) if region and not light else []
        if ends:
            log("Route line ends: " + ", ".join(f"({e.x:.0f},{e.y:.0f})" for e, _ in ends))
        blue_ends = self.route_endpoints(color, region, "blue") if region and not light else []
        if blue_ends:
            log("Rival line ends: " + ", ".join(f"({e.x:.0f},{e.y:.0f})" for e, _ in blue_ends))
        contested = 0

        # Match inside the map area only (plus a margin for icons on the border): ~7x faster.
        pad = 60
        gx1, gy1 = int(max(0, (x_min - pad) * self.sft)), int(max(0, (y_min - pad) * self.sft))
        gx2, gy2 = int(min(gray.shape[1], (x_max + pad) * self.sft)), int(min(gray.shape[0], (y_max + pad) * self.sft))
        sub = gray[gy1:gy2, gx1:gx2]
        found = []
        landmarks = []
        targeted = 0
        wrong_color = 0
        skipped_visited = 0
        skipped_ui = 0
        other_half = 0
        for kind, score in RESOURCE_SCORES.items():
            if kinds is not None and kind not in kinds:
                continue
            path = single_find_map.get(kind)
            if path is None or not os.path.exists(path):
                continue
            full_t = self.full_template(kind)
            hits = [((gx1 + cx) / self.sft, (gy1 + cy) / self.sft, "full") for cx, cy, _ in match_all(sub, full_t, MATCH_TH)]
            if kind in PARTIAL_KINDS:
                for name, tmpl in self.partial_templates(kind):
                    for cx, cy, _ in match_all(sub, tmpl, PARTIAL_TH):
                        x, y = (gx1 + cx) / self.sft, (gy1 + cy) / self.sft
                        if any(abs(x - hx) < 35 and abs(y - hy) < 35 for hx, hy, _ in hits):
                            continue
                        hits.append((x, y, name))
            for x, y, how in hits:
                if not (y_min < y < y_max and x_min < x < x_max):
                    continue
                landmarks.append((kind + ("" if how == "full" else f"[{how}]"), x, y))
                if self.half and not self.in_half(x):
                    other_half += 1             # (a landmark all the same)
                    continue
                if base is not None and any(base.x + ex0 < x < base.x + ex1 and base.y + ey0 < y < base.y + ey1
                                            for ex0, ex1, ey0, ey1 in MAP_EXCLUDE):
                    skipped_ui += 1
                    continue
                if not self.color_ok(kind, color, x, y):     # cheap, kept in light mode too
                    wrong_color += 1
                    if DEBUG_SHOT_DIR and kind == "ZBox":
                        rgb = self.icon_rgb(color, x, y)
                        if rgb[2] > rgb[1]:                  # bluish: a purple box the rule rejected?
                            log(f"  colour reject {kind} at ({x:.0f},{y:.0f}) RGB={tuple(round(v) for v in rgb)} shape={color.shape} dtype={color.dtype}")
                    continue
                if self.spot_key(x, y) in self.visited or self.was_missed(x, y):
                    skipped_visited += 1
                    continue
                if self.targeted_by_route(x, y, ends):
                    targeted += 1
                    continue
                if blue_ends and self.targeted_by_route(x, y, blue_ends, "blue"):
                    if kind in FACTORY_KINDS or self.zone == "central":
                        # a rival is on the way: still go, and boost if it would arrive first
                        self.contested[self.spot_key(x, y)] = time.time()
                    else:
                        contested += 1      # outer zone, ordinary resource: not worth the race
                        continue
                if any(abs(f.x - x) < 35 and abs(f.y - y) < 35 for f in found):
                    continue   # the same icon matched by two kinds (e.g. two factory templates)
                found.append(Candidate(kind + ("" if how == "full" else f"[{how}]"), score, x, y))
        found.sort(key=lambda c: (-c.score, c.y, c.x))
        self.last_landmarks = landmarks
        log(f"Resources: {len(found)}" + (f" (+{targeted} already targeted by our ships)" if targeted else "")
            + (f" (+{wrong_color} same shape, wrong colour)" if wrong_color else "")
            + (f" (+{contested} with a rival on the way)" if contested else "")
            + (f" (+{skipped_visited} visited recently)" if skipped_visited else "")
            + (f" (+{skipped_ui} under the UI column)" if skipped_ui else "")
            + (f" (+{other_half} in the other half)" if other_half else "")
            + (f" [kinds={len(kinds)}]" if kinds is not None else "")
            + " -> " + ", ".join(f"{c.kind}@({c.x:.0f},{c.y:.0f})" for c in found[:8]))
        return found

    # ------------------------------------------------------------------ dispatch
    def pick_idle_fleet(self):
        """On the '派遣舰队' list, click the first idle fleet card (the one showing 能量)."""
        cards = get_all("ZEnergy", "Single")
        if not cards:
            log("No idle fleet in the list")
            return False
        cards.sort(key=lambda p: p.y)
        self.click(cards[0].x, cards[0].y, 2, "idle fleet")
        return True

    def wait_after_pick(self, timeout=6):
        """After clicking a fleet card: 'estimate' (battle dialog), 'map' (sent), 'factory'
        (back on the factory page) or 'unknown'. Polls instead of trusting a fixed sleep,
        otherwise a late estimate dialog would be cancelled by close_popup()."""
        start = time.time()
        while time.time() - start < timeout:
            gs = screen_shot()
            f = lambda key: self.visible(key, gs)
            if f("ZEstimateLabel"):
                return "estimate"
            if f("ZBuyPrompt") or f("ZContinueHint"):
                return "unknown"
            if f("ZExplore") and not f("ZDispatchTitle") and not f("ZCloseHint"):
                return "map"
            if f("ZFactoryPage"):
                return "factory"
            pause(0.5)
        return "unknown"

    def read_estimate(self):
        for est in WIN_ESTIMATES:
            if self.find(est):
                return est, True
        for est in LOSS_ESTIMATES:
            if self.find(est):
                return est, False
        return "unknown", False

    def handle_buy_prompt(self, allow_buy):
        """'是否花费150幻想币购买星级指令x5?' -> 确定, then '点击任意处继续'. Returns True only when
        the purchase receipt (the 继续 hint) was seen. Dry runs never spend coins."""
        if self.dry_run:
            log("[DRY] action purchase prompt -> cancel")
            self.press("ZBuyCancel", "取消 (dry run)", gone="ZBuyPrompt")
            return False
        self.actions_out_at = time.time()       # (no action left; cleared below once a pack is bought)
        if not allow_buy or self.packs_bought >= self.pack_limit:
            log("Action purchase prompt -> cancel (not allowed for this target)" if not allow_buy else
                f"Action purchase prompt -> cancel (the run's {self.pack_limit} packs are bought)")
            self.press("ZBuyCancel", "取消 (buy actions)", gone="ZBuyPrompt")
            return False
        log(f"Buying {ACTION_PACK_SIZE} actions for {ACTION_PACK_COINS} coins")
        if not self.press("ZBuyOk", "确定 (buy actions)", gone="ZBuyPrompt"):
            log("The purchase prompt did not close")
            self.close_popup()
            return False
        if not self.wait_for("ZContinueHint", 10):
            # the prompt closed without the receipt (e.g. not enough coins): nothing was bought
            log("No purchase receipt after 确定; treating the purchase as failed")
            self.close_popup()
            return False
        self.actions_out_at = 0.0
        self.packs_bought += 1          # the receipt is the proof of a purchase
        # tapping the hint text itself does nothing; tap the empty area below it
        self.press("ZContinueHint", "点击任意处继续", gone="ZContinueHint", dy=CONTINUE_TAP_DY)
        return True

    def dispatch(self, cand, allow_buy=False):
        """Drive the pages after clicking a resource until the fleet is sent or we give up."""
        log(f"Dispatch -> {cand.kind} at ({cand.x:.0f},{cand.y:.0f}) allow_buy={allow_buy}")
        self.visited[self.spot_key(cand.x, cand.y)] = time.time()
        contested = self.contested.pop(self.spot_key(cand.x, cand.y), None) is not None
        idle_before = set(self.idle_ships(self.scan_ships()))
        view = self.view_before()
        started = time.time()
        ok = self._dispatch(cand, allow_buy)
        # ended at the purchase prompt without a pack: the target is as it was, and is gone to
        # again once an action has regrown
        self.no_action = not ok and self.actions_out_at >= started
        if self.no_action:
            self.visited.pop(self.spot_key(cand.x, cand.y), None)
        # the game sometimes recenters the view after a dispatch: keep offsets and the
        # candidate's position consistent for everything that follows
        self.last_shift = self.follow_view(view, "the dispatch")
        if ok:
            self.sent_total += 1
            pause(2)
            idle_after = set(self.idle_ships(self.scan_ships()))
            gone = sorted(idle_before - idle_after)
            self.last_dispatched = gone[0] if gone else None
            is_factory = cand.kind.split("[")[0] in FACTORY_KINDS
            # (not with the position lost: the target could not be tapped again)
            if self.last_dispatched and (is_factory or contested) and not self.adrift:
                now = Candidate(cand.kind, cand.score, cand.x + self.last_shift[0], cand.y + self.last_shift[1])
                if FACTORY_BOOST == "always" and is_factory:
                    self.boost_ship(self.last_dispatched)
                elif FACTORY_BOOST != "never":
                    self.check_rivals_and_boost(now)
        return ok

    def view_before(self):
        """What follow_view needs from before a step that may move the view: the measuring area
        and its crop (None without the map's anchors)."""
        region = self.measure_region()
        return (region, self.grab_region(region)) if region else None

    def follow_view(self, view, what):
        """After a step in which the game may have moved the view by itself (a dispatch; a tap
        on a target one of our fleets is heading to shows that fleet, wherever it is): a small
        move is measured and the offsets follow it; anything else leaves the position unknown
        (self.adrift) until the next go_to_corner. Returns the measured move."""
        if view is None or not self.on_map():
            self.adrift = True
            return 0.0, 0.0
        region, before = view
        self.invalidate_shot()
        shift = self.measure_shift(before, self.grab_region(region), 0, 0)
        if shift is None:
            log(f"The map view after {what} is not the one before it: the position is taken anew at the corner")
            self.adrift = True
            return 0.0, 0.0
        if abs(shift[0]) > 5 or abs(shift[1]) > 5:
            self.offset[0] += shift[0]
            self.offset[1] += shift[1]
            log(f"Map view moved after {what} by ({shift[0]:.0f},{shift[1]:.0f}), offsets corrected")
            return shift
        return 0.0, 0.0

    # ------------------------------------------------------------------ rivals
    def ocr_times(self, color, x1, y1, x2, y2):
        """All hh:mm:ss values inside a logical-px box, as seconds."""
        try:
            import pytesseract
            import re
            px1, py1 = int(max(0, x1 * self.sft)), int(max(0, y1 * self.sft))
            px2, py2 = int(x2 * self.sft), int(y2 * self.sft)
            g = cv2.cvtColor(color[py1:py2, px1:px2], cv2.COLOR_RGB2GRAY)
            g = cv2.resize(g, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
            g = cv2.threshold(g, 150, 255, cv2.THRESH_BINARY_INV)[1]
            g = cv2.copyMakeBorder(g, 10, 10, 10, 10, cv2.BORDER_CONSTANT, value=255)
            txt = pytesseract.image_to_string(g, config="--psm 6 -c tessedit_char_whitelist=0123456789:")
            out = []
            for h, m, s in re.findall(r"(\d{1,2}):(\d{2}):(\d{2})", txt):
                out.append(int(h) * 3600 + int(m) * 60 + int(s))
            return out
        except Exception as e:
            log(f"Time OCR failed: {e}")
            return []

    def read_rival_etas(self):
        """Arrival times (seconds) of the rival fleets listed on the target popup."""
        p = get_center("ZRivalPanel", "Single")
        if p is None:
            return []
        color = np.array(pyautogui.screenshot())
        return self.ocr_times(color, p.x + RIVAL_LAYOUT["etas_dx0"], p.y + RIVAL_LAYOUT["etas_dy0"],
                              p.x + RIVAL_LAYOUT["etas_dx1"], p.y + RIVAL_LAYOUT["etas_dy1"])

    def read_ship_countdown(self, index):
        """Remaining travel time (seconds) shown under ship `index` in the top bar, or None."""
        base = self.anchor("ZBase")
        if base is None:
            return None
        sx = base.x + SHIP_LAYOUT["status_dx0"] + (index - 1) * SHIP_LAYOUT["spacing"]
        sy = base.y + SHIP_LAYOUT["status_dy"] + RIVAL_LAYOUT["countdown_dy"]
        color = np.array(pyautogui.screenshot())
        times = self.ocr_times(color, sx - RIVAL_LAYOUT["countdown_half_w"], sy - RIVAL_LAYOUT["countdown_half_h"],
                               sx + RIVAL_LAYOUT["countdown_half_w"], sy + RIVAL_LAYOUT["countdown_half_h"])
        return times[0] if times else None

    def check_rivals_and_boost(self, cand):
        """After sending a fleet: open the target again, read the rivals' arrival times and, if
        the fastest rival beats our countdown, boost by the user's rule (BOOST_PLAN): rival under
        1 min -> one quantum; 1-3 min -> super boosters, up to 3; over 3 min -> large boosters,
        up to 5. After every booster our countdown is re-read and boosting stops as soon as we
        arrive first."""
        pause(3)
        view = self.view_before()
        self.click(cand.x, cand.y, 2, "target again (rival check)")
        if not self.wait_for("ZGo", 6):
            # (without a rival the tap shows our own fleet's panel, the map moved to the fleet)
            log("Target popup did not open for the rival check")
            self.close_popup()
            self.follow_view(view, "the rival check")
            return False
        etas = self.read_rival_etas() if single_find("ZRivalPanel") else []
        ours = self.read_ship_countdown(self.last_dispatched)
        log(f"Rival arrival times {etas}s, ours {ours}s")
        self.close_popup()
        self.follow_view(view, "the rival check")
        if not etas or (ours is not None and ours < min(etas)):
            return False
        rival = min(etas)
        booster, max_n = next((b, n) for limit, b, n in BOOST_PLAN if rival < limit)
        log(f"A rival arrives in {rival}s -> up to {max_n} x {booster}")
        used = 0
        for _ in range(max_n):
            if not self.boost_ship(self.last_dispatched, booster):
                break
            used += 1
            ours = self.read_ship_countdown(self.last_dispatched)
            log(f"After {used} booster(s): ours {ours}s vs rival {rival}s")
            if ours is not None and ours < rival:
                break
        return used > 0

    def _dispatch(self, cand, allow_buy):
        self.click(cand.x, cand.y, 1.5, cand.kind)
        if self.dry_run:
            return True

        picked = False
        repick = False              # the list came back after a purchase: its card is tapped again
        ok = False
        for step in range(DISPATCH_STEPS):
            if single_find("ZBuyPrompt"):
                if not self.handle_buy_prompt(allow_buy):
                    break
                repick = True
                continue
            if single_find("ZContinueHint"):
                self.press("ZContinueHint", "点击任意处继续", gone="ZContinueHint", dy=CONTINUE_TAP_DY, tries=1)
                continue
            if single_find("ZEstimateLabel"):
                est, win = self.read_estimate()
                if win:
                    log(f"Estimate {est} -> attack")
                    self.click_button("ZAttack")
                    ok = True
                else:
                    log(f"Estimate {est} -> cancel")
                    self.click_button("ZCancel")
                break
            if single_find("ZDispatchTitle") or single_find("ZFleetDetail"):
                if picked and not repick:
                    pause(1)
                    continue
                if not self.pick_idle_fleet():
                    if not repick:
                        break
                    pause(1)                    # (the list is still coming back: its cards are
                    continue                    # looked for again, the pack is paid)
                picked, repick = True, False
                # boxes finish here (back on the map); battles continue to the estimate dialog
                state = self.wait_after_pick()
                if state == "map":
                    ok = True
                    break
                continue
            if single_find("ZFactoryPage"):
                ok = self.handle_factory()
                break
            if single_find("ZGo"):
                self.click_button("ZGo", 2)
                continue
            if single_find("ZTargetPage") or single_find("ZAttackPage"):
                # friendly targets also offer 同盟交流; the user wants 袭击 for every target
                self.click_button("ZAttackPage", 2)
                continue
            if single_find("ZAttack"):
                self.click_button("ZAttack", 2)
                continue
            if self.on_map():
                ok = picked
                if not picked:
                    log("The tap on the target opened nothing")
                break
            pause(1)
        else:
            log("The target's pages did not come to an end")
        self.close_popup()
        log(f"Dispatch {'ok' if ok else 'failed'}")
        return ok

    def read_attack_quota(self):
        marker = self.anchor("ZFactoryPage")
        if marker is None:
            return None
        color = np.array(pyautogui.screenshot())
        txt = self.ocr_digits(color, marker.x + FACTORY_LAYOUT["quota_dx"], marker.y + FACTORY_LAYOUT["quota_dy"],
                              FACTORY_LAYOUT["quota_half_w"], FACTORY_LAYOUT["quota_half_h"])
        if "/" in txt:
            left = "".join(ch for ch in txt.split("/")[0] if ch.isdigit())
            if left:
                return int(left)
        return None

    def handle_factory(self):
        """Factory page: skip if our fleet is already inside, take a free slot, else attack
        the occupant whose estimate is a win. Returns True when a fleet was sent."""
        if single_find("ZOccupied") or single_find("ZOurGoing"):
            log("Our fleet already occupies / is heading to this factory")
            return False
        marker = self.anchor("ZFactoryPage")
        if marker is None:
            return False
        self.attack_quota = self.read_attack_quota()
        log(f"Factory: attack quota left = {self.attack_quota}")

        slots = []
        for i in range(FACTORY_LAYOUT["slots"]):
            slots.append(Point(marker.x + FACTORY_LAYOUT["dx0"] + i * FACTORY_LAYOUT["spacing"],
                               marker.y + FACTORY_LAYOUT["dy"]))
        # A free slot shows a "+" with "可派舰队" under it; the "+" sits above the label.
        # The description text above also contains "可派遣舰队" (0.85), so only the slot row counts.
        row_y = marker.y + FACTORY_LAYOUT["dy"]
        free = [Point(p.x, p.y + FACTORY_LAYOUT["free_plus_dy"]) for p in get_all("ZSlotFree", "Single")
                if abs(p.y - row_y) < 80]
        occupied = get_all("ZSlotPower", "Single")
        taken = [s for s in slots
                 if any(abs(o.x - s.x) < FACTORY_LAYOUT["spacing"] / 2 for o in occupied)
                 and not any(abs(f.x - s.x) < FACTORY_LAYOUT["spacing"] / 2 for f in free)]
        log(f"Factory slots: {len(free)} free, {len(taken)} occupied")

        # Any free slot can be clicked; otherwise attack occupants. Quota is ignored.
        order = free + taken
        for s in order:
            self.click(s.x, s.y, 2, "factory slot")
            for step in range(DISPATCH_STEPS):
                if single_find("ZBuyPrompt"):
                    if not self.handle_buy_prompt(True):
                        return False
                    continue
                if single_find("ZContinueHint"):
                    self.press("ZContinueHint", "点击任意处继续", gone="ZContinueHint", dy=CONTINUE_TAP_DY, tries=1)
                    continue
                if single_find("ZEstimateLabel"):
                    est, win = self.read_estimate()
                    if win:
                        log(f"Estimate {est} -> attack occupant")
                        self.click_button("ZAttack")
                        return True
                    log(f"Estimate {est} -> cancel, try next slot")
                    self.click_button("ZCancel")
                    break
                if single_find("ZDispatchTitle") or single_find("ZFleetDetail"):
                    if not self.pick_idle_fleet():
                        return False
                    state = self.wait_after_pick()
                    if state == "map" or (s in free and state == "factory"):
                        return True
                    continue
                if single_find("ZTargetPage") or single_find("ZAttackPage"):
                    self.click_button("ZAttackPage", 2)
                    continue
                if single_find("ZAttack"):
                    self.click_button("ZAttack", 2)
                    continue
                if single_find("ZGo"):
                    self.click_button("ZGo", 2)
                    continue
                if single_find("ZFactoryPage"):
                    pause(1)
                    if step >= 3:
                        break   # the click did nothing
                    continue
                pause(1)
            if not single_find("ZFactoryPage"):
                self.close_popup()
                return False
        log("No usable factory slot")
        return False

    # ------------------------------------------------------------------ boost
    def open_fleet_panel(self, index):
        """Click a ship's rocket icon in the top bar until the fleet panel ("当前速度") shows."""
        base = self.anchor("ZBase")
        if base is None:
            return False
        x = base.x + SHIP_LAYOUT["status_dx0"] + (index - 1) * SHIP_LAYOUT["spacing"]
        y = base.y + SHIP_LAYOUT["status_dy"] + BOOST_LAYOUT["icon_dy"]
        self.adrift = True                  # (the panel comes with the map moved to that fleet)
        for _ in range(BOOST_LAYOUT["max_clicks"]):
            self.raw_click(x, y)
            pause(1.5)
            if single_find("ZFleetSpeed"):
                return True
        return single_find("ZFleetSpeed")

    def close_fleet_panel(self, index):
        """The panel is dismissed by clicking the same ship again; fall back to close_popup."""
        if not single_find("ZFleetSpeed"):
            return True
        base = self.anchor("ZBase")
        if base is not None:
            self.raw_click(base.x + SHIP_LAYOUT["status_dx0"] + (index - 1) * SHIP_LAYOUT["spacing"],
                           base.y + SHIP_LAYOUT["status_dy"] + BOOST_LAYOUT["icon_dy"])
            pause(1.5)
        if single_find("ZFleetSpeed"):
            region = self.map_region()
            if region:
                self.click(region[0] + 15, region[1] + 15, 1.5, "map (close fleet panel)", force=True)
        return not single_find("ZFleetSpeed")

    def boost_ship(self, index, booster="ZQuantumBoost"):
        """Use one booster on a sailing fleet. Returns True when 使用 was clicked."""
        log(f"Boost ship {index} with {booster}")
        if not self.open_fleet_panel(index):
            log("Fleet panel did not open (ship not sailing?)")
            return False
        if not self.click_button("ZAccelerate", 2) or not self.wait_for("ZBoostPage", 8):
            log("Boost dialog did not open")
            self.close_fleet_panel(index)
            return False
        row = get_center(booster, "Single")
        if row is None:
            log(f"{booster} row not found")
            self.close_popup()
            self.close_fleet_panel(index)
            return False
        if self.dry_run:
            log(f"[DRY] would click 使用 at ({row.x + BOOST_LAYOUT['use_dx']:.0f},{row.y + BOOST_LAYOUT['use_dy']:.0f})")
            ok = False
        else:
            self.click(row.x + BOOST_LAYOUT["use_dx"], row.y + BOOST_LAYOUT["use_dy"], 2, "使用")
            ok = True
            if single_find("ZContinueHint"):
                self.press("ZContinueHint", "点击任意处继续", gone="ZContinueHint", dy=CONTINUE_TAP_DY, tries=1)
        self.close_popup()
        self.close_fleet_panel(index)
        log("Boost used" if ok else "Boost not used")
        return ok

    # ------------------------------------------------------------------ repair
    def repair_ship(self, index):
        log(f"Repair ship {index}")
        if self.dry_run:
            return True
        team = self.ui("team")
        if team is not None:
            self.click(team.x, team.y, 2, "队伍")
        if team is None or not self.wait_for("ZMyFleet", 8):
            log("Fleet page did not open")
            self.close_popup()
            return False
        ok = self.confirm_repair(index)
        self.close_popup()
        return ok

    def burst(self, x, y, times=3, gap=0.1):
        """Tap the same spot several times quickly. For idempotent targets (tabs, removal slots,
        a button that opens a page) a dropped tap is then harmless."""
        rx, ry = self.to_real(x, y)
        device = current_device()
        if device is not None and hasattr(device, "taps"):
            device.taps(rx, ry, times, gap)         # (a few shell commands: no round trip per tap)
        else:
            for _ in range(times):
                click_at(rx, ry)
                pause(gap)
        self.invalidate_shot()
        return times

    def band(self, cx, cy, half_w, half_h, gray=None):
        """Gray crop around a reference-frame point from `gray` or the current shot (may be empty)."""
        if gray is None:
            gray = self.shot()[1]
        x1, x2 = int((cx - half_w) * self.sft), int((cx + half_w) * self.sft)
        y1, y2 = int((cy - half_h) * self.sft), int((cy + half_h) * self.sft)
        return gray[max(y1, 0):max(y2, 0), max(x1, 0):max(x2, 0)]

    def select_until(self, what, shown, tap, retries, settle=0.8):
        """Tap until `shown()` holds, checking before the first tap and after every tap."""
        if shown():
            return True
        for attempt in range(retries):
            tap()
            pause(settle)
            if shown():
                return True
            log(f"  {what} not shown after tap {attempt + 1}")
        return False

    def fleet_tab_brightness(self, title, gray):
        """Mean brightness under each tab label of 我的舰队 (index -> value) on the capture
        `gray` (the one `title` was located on)."""
        L = FLEET_PAGE_LAYOUT
        out = {}
        for i in range(1, SHIP_LAYOUT["slots"] + 1):
            b = self.band(title.x + L["tab_dx0"] + (i - 1) * L["tab_spacing"], title.y + L["tab_sel_dy"],
                          L["tab_sel_half_w"], 2, gray)
            out[i] = round(float(b.mean())) if b.size else 0
        return out

    def read_tabs(self, looks):
        """(title, brightness per tab) of 我的舰队 once the page is bright, looking up to `looks`
        times a second apart (a fade, the panel sliding in); still dim after that, a purchase
        prompt or 点击任意处继续 on top is closed and the page is looked at once more. (None,
        None) when the page is not there or stays dim."""
        L = FLEET_PAGE_LAYOUT
        looks = max(1, looks)

        def look():
            self.invalidate_shot()
            gray = self.shot()[1]               # one capture per look
            title = self.anchor("ZMyFleet", gray)
            bright = self.fleet_tab_brightness(title, gray) if title is not None else None
            return title, bright, gray

        for i in range(looks):
            title, bright, gray = look()        # no title yet: the panel may still be sliding in
            if title is not None and max(bright.values()) >= L["tab_sel_min"]:
                return title, bright
            if i < looks - 1:
                time.sleep(1.0)                 # (a fade is the game's time: not paced)
        if title is None:
            log("我的舰队 title not found")
            return None, None
        # a prompt that is safe to close (never 取消: that could discard a confirmation the flow
        # is about to give)
        k = self.seen("ZBuyPrompt", "ZContinueHint", gs=gray)
        log(f"我的舰队 stays dimmed (tab brightness {bright}); dialog on top: {k}")
        if k is None:
            return None, None
        self.dismiss(k, gray)
        time.sleep(1.0)                    # the overlay fades (the game's time: not paced)
        title, bright, _ = look()
        if title is None or max(bright.values()) < L["tab_sel_min"]:
            return None, None
        return title, bright

    def select_tab(self, index):
        """Fleet tab on 我的舰队: tapped only when another tab is shown, verified afterwards (a
        dropped tap is retried). Confirming an edit sub-page returns to the same tab, so going
        through the gear slots of one fleet costs no tab taps. Exactly one tab is bright on the
        page itself; none is when a dialog dims it (see read_tabs)."""
        L = FLEET_PAGE_LAYOUT
        title, bright = self.read_tabs(self.TAB_DIM_LOOKS)
        for tap in range(L["tab_retries"] + 1):
            if title is None:
                log(f"我的舰队 is dimmed or gone; giving up tab {index}")
                break
            if bright[index] >= L["tab_sel_min"]:
                return True
            if tap == L["tab_retries"]:
                log(f"  fleet tab {index} not shown after {tap} taps")
                break
            self.burst(title.x + L["tab_dx0"] + (index - 1) * L["tab_spacing"], title.y + L["tab_dy"])
            pause(1.0)
            title, bright = self.read_tabs(self.TAB_DIM_LOOKS)  # dim after a tap: a transient, or a dialog it opened
        self.save_debug(f"fleet_tab_{index}")
        return False

    def confirm_repair(self, index):
        """On 我的舰队: press 修理舰队 on fleet `index`, confirm, and verify that the tab now
        shows "舰队修理中..."; retried, because a dropped tap here leaves the fleet damaged for
        good (only full-hp fleets are ever picked again). Returns True when the repair runs."""
        for attempt in range(3):
            if not self.select_tab(index):
                log(f"Fleet {index}: its tab could not be selected on 我的舰队")
                return False
            if single_find("ZFleetRepairing"):
                log(f"Fleet {index} is under repair")
                return True
            if not self.press("ZRepair", f"修理舰队 (fleet {index})", appears="ZRepairPrompt", tries=1):
                log(f"Fleet {index}: 修理舰队 did not open its prompt (attempt {attempt + 1})")
                continue
            self.press("ZRepairOk", "确认 (repair)", gone="ZRepairPrompt", tries=2)
            if self.wait_for("ZFleetRepairing", 3):     # (looked for until it shows: no fixed wait)
                log(f"Fleet {index} repair confirmed")
                return True
            log(f"Fleet {index}: repair not running after confirming (attempt {attempt + 1})")
            if single_find("ZRepairPrompt"):
                # dismiss the stuck prompt only (close_popup would close the fleet page as well)
                self.press("ZCancel", "取消 (stuck repair prompt)", gone="ZRepairPrompt", tries=2)
        log(f"Fleet {index} repair failed")
        return False

    # ------------------------------------------------------------------ main loop
    def process_screen(self):
        """Dispatch to everything worth it on the current screen.
        Returns False when the sweep should stop (no idle ship / no usable action)."""
        if not self.on_map() and not self.close_popup():
            return False
        for _ in range(SHIP_LAYOUT["slots"]):
            ships = self.scan_ships()
            if not ships:
                return False
            if not self.idle_ships(ships):
                log("No idle ship")
                return False
            actions = self.read_actions()
            free_left = actions[0] if actions else None
            allow_buy = False
            if free_left is not None and free_left <= 0:
                if not self.may_buy():
                    log("No free actions left and buying is off -> wait for regeneration")
                    return False
                min_score = MIN_SCORE_BOUGHT_ACTION
                allow_buy = True
            else:
                min_score = MIN_SCORE_FREE_ACTION
            cands = [c for c in self.scan_resources() if c.score >= min_score]
            if not cands:
                return True
            if self.dry_run:
                log(f"[DRY] would dispatch to {cands[0]} (min score {min_score})")
                return True
            self.dispatch(cands[0], allow_buy=allow_buy)
            pause(2)
        return True

    def sweep(self, on_screen=None):
        """Serpentine sweep over the map, calling on_screen() at every stop (it returns False to
        stop early). The whole map: rows from the left frame line to the right one, starting by
        turns at the top-left and the bottom-left corner to save drags. The simple search
        (self.half): rows from that half's frame line to the middle of the map, from the top."""
        on_screen = on_screen or self.process_screen
        steps = self.drag_steps()
        if steps is None:
            log("Map area anchors not found")
            return False
        step_x, step_y = steps
        if self.half or on_screen == self.survey_screen:    # bound methods compare equal, never `is`
            self.sweep_from_top = True          # map coordinates are anchored at a top corner
        vdir = 1 if self.sweep_from_top else -1    # content movement for the next row (up = -step_y)
        start = self.half or "left"             # the side whose frame line the rows start at
        away = 1 if start == "right" else -1    # content moves left (-1) -> we look further right
        log(f"Sweep: to the {'top' if self.sweep_from_top else 'bottom'}-{start} corner"
            + (f"; rows end {CENTRAL_MAP_WIDTH / 2:.0f} px from the {start} frame line" if self.half else ""))
        self.go_to_corner(-away * step_x, step_y * vdir)
        hdir = away
        rows = 0
        last_row = False                        # the row at the far edge, reached by a short move
        while rows < DRAG_LAYOUT["max_drags"]:
            rows += 1
            for _ in range(DRAG_LAYOUT["max_drags"]):
                self.anchor_half()
                if self.stop_requested or not on_screen():
                    log("Sweep stopped early")
                    self.sweep_from_top = not self.sweep_from_top
                    return True
                if self.half and hdir == away and self.half_reach() >= CENTRAL_MAP_WIDTH / 2:
                    break                       # the view has reached the middle of the map
                r = self.drag_map(step_x * hdir, 0)
                if r == "fail":
                    return False
                if r == "edge":
                    break
            if last_row:
                break
            y = self.offset[1]
            r = self.drag_map(0, -step_y * vdir)
            if r == "fail":
                return False
            if r == "edge":
                # a move too short to count as one still brought a strip of the map into view
                # (the frame line stops up to 100 px from where it came into sight): that strip
                # gets its row
                if abs(self.offset[1] - y) < SHORT_ROW_MIN:
                    break
                last_row = True
            hdir = -hdir
        log(f"Sweep finished ({rows} rows)")
        self.sweep_from_top = not self.sweep_from_top
        return True

    # ------------------------------------------------------------------ zones
    def title_crop(self):
        """Grayscale crop (reference physical px) of the zone title box, or None."""
        base = self.anchor("ZBase")
        if base is None or not single_find("ZExplore"):
            return None
        gray = screen_shot()
        cx, cy = base.x + ZONE_LAYOUT["title_dx"], base.y + ZONE_LAYOUT["title_dy"]
        hw, hh = ZONE_LAYOUT["title_half_w"], ZONE_LAYOUT["title_half_h"]
        x1, x2 = int((cx - hw) * self.sft), int((cx + hw) * self.sft)
        y1, y2 = int((cy - hh) * self.sft), int((cy + hh) * self.sft)
        return gray[y1:y2, x1:x2]

    def learned_titles(self):
        titles = {}
        if os.path.isdir(ZONE_TITLE_DIR):
            for fn in os.listdir(ZONE_TITLE_DIR):
                if fn.endswith(".png"):
                    titles[fn[:-4]] = cv2.imread(os.path.join(ZONE_TITLE_DIR, fn), 0)
        return titles

    def learn_title(self, name):
        crop = self.title_crop()
        if crop is None:
            return False
        os.makedirs(ZONE_TITLE_DIR, exist_ok=True)
        cv2.imwrite(os.path.join(ZONE_TITLE_DIR, f"{name}.png"), crop)
        log(f"Learned the title of zone {name}")
        return True

    def read_zone(self):
        """Zone name from the map title. Central ("深寒战场") is matched as a whole; outer zones
        differ only in two digits, so after aligning a learned title on the crop only the digit
        glyphs are compared. OCR of those glyphs is the fallback for zones not learned yet."""
        self._title_ocr = None
        crop = self.title_crop()
        if crop is None:
            return None
        pad = 8
        padded = cv2.copyMakeBorder(crop, pad, pad, pad, pad, cv2.BORDER_REPLICATE)
        titles = {n: t for n, t in self.learned_titles().items()
                  if t is not None and t.shape[0] <= padded.shape[0] and t.shape[1] <= padded.shape[1]}
        central = titles.pop("central", None)
        central_conf = 0.0
        if central is not None:
            central_conf = cv2.minMaxLoc(cv2.matchTemplate(padded, central, cv2.TM_CCOEFF_NORMED))[1]
            if central_conf >= ZONE_LAYOUT["title_match_th"]:
                return "central"
        # Only the second digit glyph is compared: the leading "0" is identical for every outer
        # zone and would make e.g. 05 and 06 look 96% alike.
        g0, g1 = ZONE_LAYOUT["glyph_c0"], ZONE_LAYOUT["glyph_c1"]
        scores, aligned = {}, {}
        for name, t in titles.items():
            r = cv2.matchTemplate(padded, t, cv2.TM_CCOEFF_NORMED)
            _, _, _, loc = cv2.minMaxLoc(r)
            al = padded[loc[1]:loc[1] + t.shape[0], loc[0]:loc[0] + t.shape[1]]
            aligned[name] = al
            scores[name] = float(cv2.matchTemplate(al[:, g0:g1], t[:, g0:g1], cv2.TM_CCOEFF_NORMED).max())
        ranked = sorted(scores.items(), key=lambda kv: -kv[1])
        best = ranked[0][1] if ranked else 0.0
        close = [n for n, s in ranked if best - s < ZONE_LAYOUT["digit_margin"]] if best >= ZONE_LAYOUT["digit_match_th"] else []
        if len(close) == 1:
            return close[0]                     # one learned title clearly matches
        # no clear learned match (a zone not learned yet, or learned titles tied): OCR of the
        # digit glyphs decides, resolved to a real zone name (tesseract confuses 3/8, 4/0 and
        # 5/9 on this font)
        digits = self.ocr_title_digits(aligned[ranked[0][0]] if ranked else crop)
        self._title_ocr = digits
        zone = _zone_from_ocr(digits) if digits else None
        if zone in close:
            return zone                         # OCR picks among the tied learned titles
        if zone is not None and not close:
            # a zone not learned yet, or a learned title that no longer matches (captured
            # with an overlay, or at another window size): the stored title is stale
            if self.title_learned(zone):
                log(f"Learned title of zone {zone} did not match the screen; replacing it")
                self.learn_title(zone)
            return zone
        if central_conf >= 0.8 and digits in (None, ""):
            return "central"
        return None                             # tied learned titles that OCR could not separate

    def ocr_title_digits(self, title):
        """OCR of the two digit glyphs of an (aligned) outer-zone title crop -> '05' or ''."""
        c0, c1 = ZONE_LAYOUT["digit_c0"], ZONE_LAYOUT["digit_c1"]
        dg = title[:, c0:c1]
        if dg.size == 0:
            return None
        try:
            import pytesseract
            dg = cv2.resize(dg, None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC)
            dg = cv2.threshold(dg, 150, 255, cv2.THRESH_BINARY_INV)[1]
            dg = cv2.copyMakeBorder(dg, 20, 20, 20, 20, cv2.BORDER_CONSTANT, value=255)
            txt = pytesseract.image_to_string(dg, config="--psm 7 -c tessedit_char_whitelist=0123456789")
        except Exception:
            return None                     # OCR unavailable: unknown, not "no digits"
        digits = "".join(ch for ch in txt if ch.isdigit())
        return digits[-2:].zfill(2) if digits else ""

    def switch_zone(self, name):
        """Open the zone chooser and enter the named zone. Returns True when on that zone's map."""
        if name not in ZONE_LAYOUT["cards"]:
            log(f"Unknown zone {name}")
            return False
        if self.zone is None:
            self.zone = self.read_zone()
        if self.zone == name and self.on_map():
            return True
        log(f"Switch zone {self.zone} -> {name}")
        if self.dry_run:
            log("[DRY] zone switching is skipped in dry mode")
            return False
        self.close_popup()
        if name == "central":
            # the base icon at the top left jumps straight to our base in the central zone
            base = self.anchor("ZBase")
            if base is not None:
                self.click(base.x, base.y, 3, "base icon -> central")
        else:
            sel = self.ui("select_zone")
            if sel is None:
                return False
            self.click(sel.x, sel.y, 2.5, "zone chooser")
            if not self.wait_for("ZZoneList", 8):
                log("Zone chooser did not open")
                self.close_popup()
                return False
            base = self.anchor("ZBase")
            dx, dy = ZONE_LAYOUT["cards"][name]
            self.click(base.x + dx, base.y + dy, 3, f"zone {name}")
        if not self.wait_for("ZExplore", 12):
            log("Map did not appear after choosing the zone")
            self.close_popup()
            return False
        pause(1)
        self.ensure_zoom()
        seen = self.read_zone()
        learned = self.title_learned(name)
        if seen == name or (not learned and seen is None and self.title_looks_like(name)):
            if not learned:
                self.learn_title(name)      # first visit (recognised by OCR): keep the title
            self.zone = name
            return True
        log(f"Landed on zone {seen}, expected {name}")
        self.zone = seen
        return False

    @staticmethod
    def title_learned(name):
        return os.path.exists(os.path.join(ZONE_TITLE_DIR, f"{name}.png"))

    def title_looks_like(self, name):
        """Before learning a title that read_zone could not name: the OCR of the digit glyphs
        (or their absence for central) must agree with the requested zone. Reuses the reading
        read_zone just made on the aligned crop; an unavailable OCR never allows learning."""
        digits = self._title_ocr
        if digits is None:
            crop = self.title_crop()
            digits = self.ocr_title_digits(crop) if crop is not None else None
        if digits is None:
            return False
        if name == "central":
            return digits == ""
        return _zone_from_ocr(digits) == name

    # ------------------------------------------------------------------ survey then dispatch
    def to_map(self, x, y):
        return x - self.offset[0], y - self.offset[1]

    def to_screen(self, mx, my):
        return mx + self.offset[0], my + self.offset[1]

    def may_buy(self):
        return ACTION_BUY_ENABLED and self.packs_bought < self.pack_limit

    def actions_out(self):
        """True while nothing is sent for want of an action: the purchase prompt came less than
        ACTIONS_OUT_WAIT ago and no pack was bought (the run's packs are used up, buying is
        off, or the purchase did not go through). The prompt tells that the actions are used
        up; the counter on screen is only logged (its 5 has been read as 0)."""
        out = time.time() - self.actions_out_at < ACTIONS_OUT_WAIT
        if out:
            log("The actions are used up and none could be bought -> waiting for one to regrow")
        return out

    def takeable(self, spots):
        """Those of the memorized `spots` a fleet may be sent to now (can_take)."""
        return [s for s in spots if self.can_take(s.kind.split("[")[0])]

    def survey_ttl(self, entry):
        """Seconds the survey `entry` of a zone stays valid: SURVEY_TTL; in the simple search
        HALF_RESURVEY once none of its spots is left to go to (ships are idle, boxes keep
        coming)."""
        return HALF_RESURVEY if self.half and not self.takeable(entry["spots"]) else SURVEY_TTL

    def search_due(self):
        """Whether a round has anything to do: a zone to survey (never surveyed, or its survey
        too old) or a memorized spot a fleet may go to."""
        now = time.time()
        for name in self.zones:
            entry = self.zone_spots.get(name)
            if not entry or self.takeable(entry["spots"]) or now - entry["time"] >= self.survey_ttl(entry):
                return True
        return False

    def search_cut(self):
        """Looked at before every memorized spot, after the ships were scanned: True ends the
        dispatching there, the spots left stay memorized (for a subclass with other work)."""
        return False

    def can_take(self, kind):
        """Whether a resource of `kind` may get a fleet now (for a subclass that keeps some
        fleets from some kinds); one that may not is left where it is."""
        return True

    def can_dispatch(self):
        """(idle ship count, allow_buy) or (0, False) when nothing can be sent right now.
        A dry run pretends all ships are idle so the whole flow can be exercised any time."""
        ships = self.scan_ships()
        idle = self.idle_ships(ships) if ships else []
        if self.dry_run:
            return SHIP_LAYOUT["slots"], False
        if not idle or self.actions_out():
            return 0, False
        self.read_actions()
        return len(idle), self.may_buy()

    def debug_drag(self, before, after, dx, dy, shift):
        """With --debug-shots: save the before/after map crops of a drag judged as 'no move'."""
        if not DEBUG_SHOT_DIR:
            return
        os.makedirs(DEBUG_SHOT_DIR, exist_ok=True)
        gap = np.full((before.shape[0], 20), 128, np.uint8)
        img = np.hstack([before, gap, after])
        cv2.putText(img, f"asked ({dx:.0f},{dy:.0f}) measured ({shift[0]:.0f},{shift[1]:.0f})", (10, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.2, 255, 2)
        path = os.path.join(DEBUG_SHOT_DIR, f"{time.strftime('%H%M%S')}_drag_{self.zone}.png")
        cv2.imwrite(path, img)
        log(f"Debug drag shot saved: {path}")

    def debug_shot(self, cands):
        """With --debug-shots: save the frame the scanner used, detections boxed, so a "the log
        says 0 but I see a box" report can be checked against exactly what the program saw."""
        if not DEBUG_SHOT_DIR:
            return
        color = self._scan_frame if self._scan_frame is not None else self.shot()[0]
        np.save(os.path.join(DEBUG_SHOT_DIR, "last_scan_frame.npy"), color) if os.path.isdir(DEBUG_SHOT_DIR) else None
        img = cv2.cvtColor(color, cv2.COLOR_RGB2BGR).copy()
        region = self.map_region()
        if region:
            x1, y1, x2, y2 = (int(v * self.sft) for v in region)
            cv2.rectangle(img, (x1, y1), (x2, y2), (0, 255, 255), 2)
        for c in cands:
            cx, cy = int(c.x * self.sft), int(c.y * self.sft)
            cv2.rectangle(img, (cx - 40, cy - 40), (cx + 40, cy + 40), (0, 0, 255), 3)
            cv2.putText(img, c.kind, (cx - 40, cy - 48), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
        os.makedirs(DEBUG_SHOT_DIR, exist_ok=True)
        path = os.path.join(DEBUG_SHOT_DIR, f"{time.strftime('%H%M%S')}_{self.zone}_{len(cands)}.png")
        cv2.imwrite(path, img)
        log(f"Debug shot saved: {path}")

    def survey_screen(self):
        """Memorize everything on this screen; dispatch IMMEDIATE_KINDS right away."""
        if not self.on_map() and not self.close_popup():
            return False
        for _ in range(4):                  # re-scan after each immediate dispatch (the view may
            dispatched = False              # have moved and the candidate list is stale)
            outer = self.zone is not None and self.zone != "central"
            cands = self.scan_resources(kinds=OUTER_KINDS if outer else None, light=outer)
            self.debug_shot(cands)
            # the offsets are only doubted after a drag that could not be measured: the landmarks
            # vote first, the per-spot fallback stays otherwise
            corrected = self.correct_offset_from_landmarks() or not self.unmeasured
            tol = RESEEN_TOLERANCE if self.unmeasured else RESEEN_MEASURED
            for c in cands:
                mx, my = self.to_map(c.x, c.y)
                same = [s for s in self.spots
                        if s.kind == c.kind and abs(s.mx - mx) < tol and abs(s.my - my) < tol]
                if same:
                    # the same resource seen again in the overlap: its memorized position is the
                    # truth, so a drift of the drag offsets (an unmeasurable drag) is corrected
                    # here instead of accumulating
                    s = same[0]
                    ddx, ddy = mx - s.mx, my - s.my
                    if not corrected and (abs(ddx) > 4 or abs(ddy) > 4):
                        self.offset[0] += ddx
                        self.offset[1] += ddy
                        corrected = True
                        log(f"Offset corrected by ({ddx:.0f},{ddy:.0f}) from a re-seen {c.kind}")
                    continue
                base_kind = c.kind.split("[")[0]
                if base_kind in IMMEDIATE_KINDS and not self.dry_run:
                    n, allow_buy = self.can_dispatch()
                    if n > 0 and not self.can_take(base_kind):
                        continue                # (seen again by the next survey)
                    if n > 0:
                        self.dispatch(c, allow_buy=allow_buy)
                        if self.adrift:
                            return False        # (what follows would be memorized at wrong places)
                        dispatched = True
                        break
                self.spots.append(Spot(c.kind, c.score, mx, my, self.zone))
            if not dispatched:
                break
        self.prev_landmarks = list(self.last_landmarks)
        self.prev_offset = list(self.offset)
        self.unmeasured = False
        return True

    def correct_offset_from_landmarks(self):
        """After a drag that could not be measured: the icons seen at the previous stop that are
        still on screen tell how far the map moved. Every same-kind pair votes for a
        displacement, the biggest cluster wins, and the offsets are corrected by it, so that the
        same resource is not memorized twice. The 3-point boxes (ZBox) have no vote: their
        template matches the teal ones too, the map is full of those, a cell apart, and any two
        pair up, so that a wrong displacement gets more votes than the right one (16 against
        the few in the overlap of two stops). The other kinds are few on a screen: one pair is
        enough, as it always was for them. A drag that was measured is exact to a pixel and is
        not corrected."""
        if not self.unmeasured or not self.prev_landmarks or self.prev_offset is None or not self.last_landmarks:
            return False
        assumed = (self.offset[0] - self.prev_offset[0], self.offset[1] - self.prev_offset[1])
        votes = []
        for pk, px, py in self.prev_landmarks:
            if pk.split("[")[0] == "ZBox":
                continue
            for ck, cx, cy in self.last_landmarks:
                if pk == ck:
                    votes.append((cx - px, cy - py))
        best, best_n = None, 0
        for vx, vy in votes:
            n = sum(1 for ox, oy in votes if abs(ox - vx) < 8 and abs(oy - vy) < 8)
            if n > best_n:
                best, best_n = (vx, vy), n
        if best is None:
            return False
        step_x, step_y = self.drag_steps() or (400, 600)
        if abs(best[0]) > 1.3 * step_x or abs(best[1]) > 1.3 * step_y:
            return False
        ddx, ddy = best[0] - assumed[0], best[1] - assumed[1]
        if abs(ddx) > 4 or abs(ddy) > 4:
            self.offset[0] += ddx
            self.offset[1] += ddy
            log(f"Landmarks ({best_n} votes) say the map moved ({best[0]:.0f},{best[1]:.0f}), "
                f"not ({assumed[0]:.0f},{assumed[1]:.0f}) -> offset corrected by ({ddx:.0f},{ddy:.0f})")
            return True
        return False

    def navigate_to(self, spot):
        """Drag until the memorized spot is near the center of the map area, switching zone and
        re-anchoring at the home corner first when needed. One axis at a time, in steps no
        longer than the sweep's: those can be measured. (A drag across most of the screen in
        both directions leaves nothing of either measuring area in both captures; two of them
        were "assumed", and the spots that followed were not where the offsets said.)"""
        if spot.zone is not None and spot.zone != self.zone:
            if not self.switch_zone(spot.zone):
                return False
            self.adrift = True                  # (another map: anchored anew below)
        if self.adrift:
            corner = self.home_corner()
            if corner is None:
                return False
            self.go_to_corner(*corner)
        region = self.map_region()
        steps = self.drag_steps()
        if region is None or steps is None:
            return False
        cx, cy = (region[0] + region[2]) / 2, (region[1] + region[3]) / 2
        base = self.anchor("ZBase")
        stuck = set()                           # axes along which the map cannot move further
        for _ in range(DRAG_LAYOUT["max_drags"]):
            self.anchor_half()
            sx, sy = self.to_screen(spot.mx, spot.my)
            ax = cx
            if base is not None and sy - base.y < CHAT_LINE["y1"]:      # the map's first row
                ax = min((base.x + dx for dx in CHAT_LINE["aims"]), key=lambda x: abs(x - sx))
            want = {"y": cy - sy, "x": ax - sx}
            todo = [a for a in ("y", "x") if abs(want[a]) >= 15 and a not in stuck]
            if not todo:
                # (at an edge of the map the spot cannot be centred; on screen is enough)
                return region[0] < sx < region[2] and region[1] < sy < region[3]
            axis = todo[0]
            step = steps[1] if axis == "y" else steps[0]
            d = max(-step, min(step, want[axis]))
            r = self.drag_map(d if axis == "x" else 0, d if axis == "y" else 0)
            if r == "fail":
                return False
            if r == "edge":
                stuck.add(axis)
        return False

    def verify_spot(self, spot):
        """Re-detect a memorized resource around its expected screen position only (fast), with
        the colour and route-line checks. Returns [Candidate] or []."""
        sx, sy = self.to_screen(spot.mx, spot.my)
        base_kind = spot.kind.split("[")[0]
        color = np.array(pyautogui.screenshot())
        gray = cv2.cvtColor(color, cv2.COLOR_RGB2GRAY)
        tol = NAV_TOLERANCE
        x1, y1 = int(max(0, (sx - tol) * self.sft)), int(max(0, (sy - tol) * self.sft))
        x2, y2 = int(min(gray.shape[1], (sx + tol) * self.sft)), int(min(gray.shape[0], (sy + tol) * self.sft))
        sub = gray[y1:y2, x1:x2]
        hits = [((x1 + cx) / self.sft, (y1 + cy) / self.sft) for cx, cy, _ in match_all(sub, self.full_template(base_kind), MATCH_TH)]
        if not hits and base_kind in PARTIAL_KINDS:
            for _, tmpl in self.partial_templates(base_kind):
                hits += [((x1 + cx) / self.sft, (y1 + cy) / self.sft) for cx, cy, _ in match_all(sub, tmpl, PARTIAL_TH)]
        region = self.map_region()
        ends = self.route_endpoints(color, region) if region else []
        # the survey may be minutes old: re-check for rival (blue) lines right before going
        blue_ends = self.route_endpoints(color, region, "blue") if region else []
        out = []
        for x, y in hits:
            if not self.color_ok(base_kind, color, x, y):
                continue
            if self.targeted_by_route(x, y, ends):
                log("Memorized spot already has one of our ships on the way")
                continue
            if blue_ends and self.targeted_by_route(x, y, blue_ends, "blue"):
                if base_kind in FACTORY_KINDS or self.zone == "central":
                    log("Memorized spot has a rival on the way -> go and race (boost if needed)")
                    self.contested[self.spot_key(x, y)] = time.time()
                else:
                    log("Memorized spot now has a rival on the way -> skip")
                    continue
            out.append(Candidate(spot.kind, spot.score, x, y))
        out.sort(key=lambda c: abs(c.x - sx) + abs(c.y - sy))
        return out

    def forget_spot(self, spot):
        entry = self.zone_spots.get(spot.zone)
        if entry and spot in entry["spots"]:
            entry["spots"].remove(spot)

    def survey_zones(self):
        """Survey the zones whose memory is older than SURVEY_TTL (or was invalidated) and collect
        all spots. The central zone is the main one; outer zones are only surveyed while at least
        MIN_IDLE_FOR_OTHER_ZONES ships are idle."""
        now = time.time()
        for name in self.zones:
            if self.stop_requested:
                break
            entry = self.zone_spots.get(name)
            if entry and now - entry["time"] < self.survey_ttl(entry):
                continue
            if name != "central":
                n, _ = self.can_dispatch()
                if n < MIN_IDLE_FOR_OTHER_ZONES:
                    log(f"Zone {name}: only {n} idle ship(s), outer zones need {MIN_IDLE_FOR_OTHER_ZONES} -> skipped")
                    break
            if self.dry_run and name != (self.zone or name):
                log(f"[DRY] would switch to zone {name} and survey it")
                continue
            if not self.switch_zone(name):
                if self.dry_run and self.zone_spots.get(name) is None and name == self.zone:
                    pass
                else:
                    continue
            self.spots = []
            self.zone_spots.pop(name, None)     # (expired: not to be used if this sweep comes to nothing)
            if not self.sweep(self.survey_screen) or self.stop_requested:
                continue                        # (a sweep cut short by a stop is no survey)
            if self.adrift:
                log(f"Zone {name}: the survey lost its position at a dispatch; it is made again next round")
                continue
            self.zone_spots[name] = {"time": time.time(), "spots": list(self.spots)}
            log(f"Zone {name}: {len(self.spots)} spot(s) memorized")
            n, _ = self.can_dispatch()
            if n <= 0:
                break
        self.spots = [s for e in self.zone_spots.values() for s in e["spots"]]
        return True

    def dispatch_memorized(self):
        """Go back to the memorized spots best-first while ships and actions last. A spot that
        is not found drops its zone's memory (a new survey follows), and the round still goes on
        through that zone's spots it began with: each is looked for on the screen before a fleet
        goes, and one that is there gets its fleet minutes before a new survey would find it."""
        rank = {z: i for i, z in enumerate(ZONES)}
        self.spots.sort(key=lambda s: (-s.score, rank.get(s.zone, 99), abs(s.mx) + abs(s.my)))
        log("Survey: " + ", ".join(f"{s.kind}@{s.zone}({s.mx:.0f},{s.my:.0f})" for s in self.spots[:10])
            + (f" ... {len(self.spots)} total" if len(self.spots) > 10 else ""))
        sent = 0
        for spot in list(self.spots):
            if self.stop_requested:
                break
            n, allow_buy = self.can_dispatch()
            if n <= 0:
                log("No idle ship or no usable action left")
                break
            if self.search_cut():
                break
            if not self.can_take(spot.kind.split("[")[0]):
                continue                        # (it stays memorized)
            if self.dry_run:
                log(f"[DRY] would navigate to {spot} and dispatch")
                sent += 1
                if sent >= n:
                    break
                continue
            if not self.navigate_to(spot):
                log(f"Could not navigate to {spot}")
                continue
            sx, sy = self.to_screen(spot.mx, spot.my)
            near = self.verify_spot(spot)
            if not near:
                log(f"{spot.kind} no longer at {spot.zone}({spot.mx:.0f},{spot.my:.0f}) -> zone memory invalidated")
                if spot in self.spots and not self.adrift and not self.unmeasured:
                    # taken by someone, or seen by the survey through something that lay over it:
                    # the survey that follows must not bring it back, round after round. (Only
                    # with every drag since the corner measured: else the view may be elsewhere.
                    # And only the zone's first miss of a round: were the view elsewhere all the
                    # same, every spot after it would miss too and be kept out of the new survey)
                    self.missed.append((spot.zone, spot.mx, spot.my, time.time()))
                self.spots = [s for s in self.spots if s.zone != spot.zone]
                self.zone_spots.pop(spot.zone, None)
                self.rescan_needed = True
                continue
            if self.dispatch(near[0], allow_buy=allow_buy):
                sent += 1
            elif self.no_action:
                break                           # (the spots stay for when an action has regrown)
            # sent to or not, the spot is done with: dispatch() keeps a target it tried out of
            # the surveys for visited_ttl (one whose estimate is a loss, or that takes no fleet,
            # would be gone to round after round), and the log names why a try failed
            if spot in self.spots:              # (not when a miss before it dropped its zone's memory)
                self.spots.remove(spot)
            self.forget_spot(spot)
            pause(2)
        log(f"Dispatched {sent} fleet(s) this round")
        return True

    def open_map(self):
        """The zone map with nothing on top: a dialog or a page of 星际探险 closed, or the map
        entered from the game's main page (the dice board, a dice run stopped). False from any
        other screen; None, with nothing tapped, while a dice run is visiting another planet
        (a page with the run's text or 回家 and without 星际探险): the visit is the user's, and
        the main page comes back when it is over."""
        if self.on_map():
            return True
        self.invalidate_shot()
        gs = self.shot()[1]
        if not self.visible("ZStarExplore", gs) and self.seen("ZAutoThrowing", "ZWbHome", gs=gs) is not None:
            log("The dice run is visiting another planet: it is left alone, the map is entered once the "
                "main page is back")
            return None
        if self.visible("ZStarExplore", gs) or self.pass_login():   # (the game started anew: its login first)
            log("Main screen -> 星际探险")
            return self.enter_zone_explore() and (self.on_map() or self.close_popup())
        if self.close_popup():
            return True
        log("Not on the zone map, and on no page that leads to it")
        return False

    def single_round(self):
        opened = self.open_map()
        if not opened:
            return opened is None               # (waiting for a visit to end is no failure)
        self.calibrate_scale()
        self.ensure_zoom()
        # (once a run, with the capture's scale known: 星际背包 is opened for a look at the 幻想币)
        if self.settle_coin_limit():
            opened = self.open_map()
            if not opened:
                return opened is None
        self.prune_visited()
        self.zone = self.read_zone()
        log(f"Current zone: {self.zone}")

        ships = self.scan_ships()
        if not ships:
            return False
        for i, s in ships.items():
            if s["idle"] and s["hp"] is not None and s["hp"] < REPAIR_BELOW:
                self.repair_ship(i)
                ships = self.scan_ships()
                break
        if not self.idle_ships(ships):
            log("No idle ship" + (" (dry run continues anyway)" if self.dry_run else ""))
            if not self.dry_run:
                return True
        self.read_actions()
        if not self.dry_run and self.actions_out():
            return True
        return self.search_and_dispatch()

    def search_and_dispatch(self):
        """A round's work on the open map, once the ships and the actions allow one: the
        survey, then the fleets to what it memorized."""
        if not SWEEP_ENABLED:
            return self.process_screen() or True
        if DISPATCH_MODE != "survey":
            return self.sweep()
        # survey -> dispatch; when a memorized resource turned out to be gone, that zone is
        # re-surveyed and dispatching continues from the fresh list (once per round)
        for _ in range(2):
            self.rescan_needed = False
            if not self.survey_zones():
                return False
            if not self.dispatch_memorized():
                return False
            n, _ = self.can_dispatch()
            if not self.rescan_needed or n <= 0:
                break
            log("Memorized resources disappeared -> rescanning")
        return True

    def stop_dice_run(self, key="ZStarExplore"):
        """The game's own dice run ("自动投掷中...") swallows a tap and ends by it. It is ended by
        taps on `key`: a button of the main page that the caller is about to press anyway and
        that lies in a bottom corner (星际探险, 星际玩法). Never by a tap on the run's text or on
        the board: when a run ends for want of dice the 更多骰子 popup opens there, 购买 34 px
        from the text's centre, and a tap sent a moment before lands on it; the bottom corners
        are outside that popup, a tap there only closes it. (Its own empty spot, beside the
        board, does not end a run.) The board takes no tap in some moments of a throw, one tap
        in two was lost: it is repeated until the text is gone. True when no run is on (any
        more); the last tap may already have opened what `key` opens."""
        end = time.time() + DICE_STOP_WAIT
        first = True
        while True:
            self.invalidate_shot()
            gs = self.shot()[1]
            if not self.visible("ZAutoThrowing", gs) or self.visible("ZMoreDice", gs):
                return True                     # (with the popup: the dice ran out, the text is fading)
            if time.time() >= end:
                log("The dice run did not stop")
                return False
            c = get_center_with_path(single_find_map[key], gs, MATCH_TH)
            if c is None:
                pause(0.5)
                continue
            if first:
                log("The dice are being thrown automatically: stopping that")
                first = False
            self.click(c.x, c.y, DICE_STOP_RETAP, "stop the dice run", force=True)

    def enter_zone_explore(self):
        """From the main (dice) page: stop a dice run, close the dice popup and click 星际探险
        until the map shows."""
        self.stop_dice_run()
        for _ in range(3):
            gs = self.shot()[1]
            c = get_center_with_path(single_find_map["ZMoreDice"], gs, MATCH_TH)   # None once the popup is gone
            if c is None:
                break
            self.click(c.x + MORE_DICE_LAYOUT["close_dx"], c.y + MORE_DICE_LAYOUT["close_dy"], 1.5,
                       "close dice popup", force=True)
        # navigation, harmless: a dry run clicks it too. Pressed again when the map does not show:
        # right after a dice run was stopped the board is still moving and the tap is lost
        if self.press("ZStarExplore", "星际探险", appears="ZExplore") or self.wait_for("ZExplore", 8):
            log("Entered zone explore")
            return True
        self.invalidate_shot()
        self.not_elsewhere()
        log("Map page did not appear after 星际探险 (screenshot the page that opened)")
        return False

    def monitor(self):
        """Watch the dice run; when it ends, enter 星际探险 and keep dispatching fleets."""
        log("Monitor: waiting for the dice run to end")
        idle_since = None
        while True:
            try:
                self.invalidate_shot()
                self.not_elsewhere()            # (the board's buttons match through the dimming)
                if single_find("ZExplore"):
                    self.rounds += 1
                    log(f"=== round {self.rounds} ===")
                    ok = self.single_round()
                    self.fails = 0 if ok else self.fails + 1
                    if self.fails >= 5:
                        log("Too many failures, trying to recover")
                        self.close_popup()
                        self.fails = 0
                    if self.dry_run or self.stop_requested:
                        return
                    log(f"Sleep {POLL_SECONDS}s")
                    if not self.nap(POLL_SECONDS):
                        return
                    continue
                if single_find("ZMoreDice"):
                    log("Dice ran out -> entering 星际探险")
                    if self.dry_run:
                        log("[DRY] would close the popup and click 星际探险")
                        return
                    self.enter_zone_explore()
                    pause(3)
                    continue
                if single_find("ZAutoThrowing"):
                    idle_since = None
                    log("Run in progress")
                elif single_find("ZLongPressAuto"):
                    idle_since = idle_since or time.time()
                    waited = time.time() - idle_since
                    log(f"Run button idle for {waited:.0f}s")
                    if waited >= RUN_IDLE_SECONDS:
                        log("Run has been idle long enough -> entering 星际探险")
                        if self.dry_run:
                            return
                        self.enter_zone_explore()
                        idle_since = None
                        pause(3)
                        continue
                elif not self.pass_login():     # (the game started anew: its login, then the board)
                    log("Unknown page, waiting")
            except PlayedElsewhere:
                if not self.answer_elsewhere():
                    return
                continue
            except Exception as e:
                log(f"Monitor error: {e}")
            if not self.nap(MONITOR_POLL):
                return

    def run(self):
        """Round after round until a stop is requested (a dry run: one round)."""
        while True:
            self.rounds += 1
            log(f"=== round {self.rounds} ===")
            try:
                ok = self.single_round()
            except PlayedElsewhere:
                # not a failure of the round, and no page to close: only the dialog answers
                if not self.answer_elsewhere():
                    return
                continue
            except AdbLost as e:
                # the device dropped out and is back: not a failure of the round, which starts
                # again (a tap that may not have arrived is not repeated blindly: the pages are
                # closed, and the next round looks first)
                log(f"adb: a tap or drag {e}; the round starts again")
                try:
                    self.close_popup()
                except PlayedElsewhere:
                    pass                        # (the round that follows waits for it)
                except Exception:
                    log("Closing the pages after that failed too:\n" + traceback.format_exc())
                self.adrift = True
                if self.dry_run or not self.nap(ADB_LOST_WAIT):
                    return
                continue
            except Exception:
                log("Round error:\n" + traceback.format_exc())
                ok = False
            self.fails = 0 if ok else self.fails + 1
            if self.fails >= 5 and not self.stop_requested:
                log("Too many failures, trying to recover")
                try:
                    self.close_popup()
                except PlayedElsewhere:
                    pass                        # (the round that follows answers it)
                except Exception:
                    log("The recovery failed too:\n" + traceback.format_exc())
                self.fails = 0
            if self.dry_run or self.stop_requested:
                return
            log(f"Sleep {POLL_SECONDS}s")
            if not self.nap(POLL_SECONDS):
                return

    def click_test(self):
        """Click 50% then 75% on the zoom bar and report whether the game reacted."""
        c = self.ui("zoom50")
        if c is None:
            log("Zoom bar not found")
            return
        log(f"zoom 75% selected before: {self.zoom75_selected()}")
        self.raw_click(c.x, c.y)
        pause(2)
        log(f"after clicking 50%: zoom 75% selected = {self.zoom75_selected()}  (expect False)")
        self.raw_click(c.x + ZOOM_LAYOUT["dx75"], c.y)
        pause(2)
        log(f"after clicking 75%: zoom 75% selected = {self.zoom75_selected()}  (expect True)")

    def drag_test(self):
        """One drag left, one drag right; prints what the measurement sees."""
        self.ensure_zoom()
        steps = self.drag_steps()
        log(f"Map area {self.map_region()} steps {steps}")
        if steps is None:
            return
        self.drag_map(-steps[0], 0)
        self.scan_resources()
        self.drag_map(steps[0], 0)
        self.drag_map(0, -steps[1])
        self.scan_resources()
        self.drag_map(0, steps[1])
        log(f"Net offset after the round trip: ({self.offset[0]:.0f},{self.offset[1]:.0f})")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry", action="store_true", help="Drag and detect only, no dispatch clicks")
    parser.add_argument("--drag-test", action="store_true", help="One drag each way, print the measured movement")
    parser.add_argument("--click-test", action="store_true", help="Click 50%% then 75%% on the zoom bar")
    parser.add_argument("--boost-test", type=int, metavar="SHIP",
                        help="Open the boost dialog of ship 1-5 (with --dry: stop before 使用)")
    parser.add_argument("--debug-shots", action="store_true",
                        help="Save every survey stop's frame with detections to pics/<platform>/zone/debug/")
    parser.add_argument("--zone-test", metavar="ZONE",
                        help="Switch to a zone (central, 02..07) and report which zone the map shows")
    parser.add_argument("-m", "--monitor", action="store_true",
                        help="Watch the dice run; enter 星际探险 when the dice run out, then dispatch fleets")
    parser.add_argument("--delay", type=int, default=3, help="Seconds to switch to the game window")
    parser.add_argument("--half", choices=("left", "right"),
                        help="The simple search: the central zone only, and of its map only this half (the one "
                             "the account's fortress stands in: right for 星炽要塞, left for 铸械要塞); "
                             "no outer zone is visited")
    parser.add_argument("--pace", type=float, default=None,
                        help="Multiply the fixed waits for the game by this (default 1; "
                             f"{PHONE_PACE} when the script runs on the phone itself)")
    parser.add_argument("--adb", metavar="SERIAL",
                        help="Play on an Android device over adb instead of the emulator window, e.g. "
                             "127.0.0.1:5555 (inside the cloud phone, see cloudphone/)")
    args = parser.parse_args()
    device = None
    if args.adb:
        from adb_device import AdbDevice
        from click import use_device
        device = AdbDevice(args.adb)
        use_device(device)                  # before ZoneExplore: it keeps pyautogui.screenshot
        if args.pace is None and device.shared:     # (on the phone itself: it answers faster)
            args.pace = PHONE_PACE
    if args.pace is not None:
        if not 0.2 <= args.pace <= 3:
            parser.error("--pace is a factor between 0.2 and 3")
        PACE = args.pace
        log(f"Pace {args.pace:g}: fixed waits for the game times that")
    time.sleep(args.delay)
    if args.debug_shots:
        DEBUG_SHOT_DIR = os.path.join(os.path.dirname(single_find_map["ZBase"]), "debug")
    z = ZoneExplore(dry_run=args.dry, half=args.half)
    signal.signal(signal.SIGTERM, z.on_term)
    try:
        if args.click_test:
            z.click_test()
        elif args.boost_test:
            z.boost_ship(args.boost_test)
        elif args.zone_test:
            z.calibrate_scale()
            z.zone = z.read_zone()
            log(f"Current zone: {z.zone}")
            log(f"switch_zone({args.zone_test}) -> {z.switch_zone(args.zone_test)}; now on zone {z.zone}")
        elif args.monitor:
            z.monitor()
        elif args.drag_test:
            z.drag_test()
        else:
            z.run()
    finally:
        if device is not None:
            device.show_overlay()           # (the panel's bubble back, whatever ended the run)
    if z.stop_requested:
        log("Stopped on request: nothing is half done")
        sys.exit(143)                       # (ended by a SIGTERM, as a kill would: callers tell it from a finish)
