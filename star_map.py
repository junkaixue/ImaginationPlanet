"""开图: a zone's fog is opened block by block, `star_map.py --adb SERIAL --pattern KIND [--zone N]`,
the script behind the panel's 星际探险 entries on the cloud phone (the game's 8.0.0, 2026-12-30).

The user's rules. There are three kinds of 开图 and nothing else ("开图只有那种5x5, 3x3隔一个，3x3隔两格
这种，不要太多specific"), one entry of the panel each (`--pattern`, PATTERNS), laid out from the map's
top-left corner on: 5x5, for a map where an exploration opens the 5x5 cells around the cell a
fleet is sent to (彼岸争夺战场), block beside block with no gap and no overlap ("无缝开图": only the
middle cell of each block is visited); 3x3-1, where it opens 3x3 only (彼岸01区 to 彼岸06区), the
cells that fleets are sent to four apart, so that a row and a column of cells stay under fog
between two explorations; 3x3-2, five apart: two rows and two columns stay ("留 2 行迷雾（更省）").
The kind is the user's pick for the map the base stands in; nothing about it hangs on the
zone, and a plan's blocks are named by what is opened and their middle cells (block_key), so
that a zone's plan goes on from one 3x3 kind to the other. A run whose kind takes an
exploration to open more than it does on the map (5x5 where it opens 3x3: a wrong pick, or
the base moved to such a map with the run on) ends and says so before it fills the blocks
cell by cell (opened_less). The zone is the one our base stands in (`--zone auto`), or the
one named (`battle`, `1` to `6`). All
five fleets; when the actions run out they are bought for 幻想币 (not in the script yet). A
timed slot's task goes first: the supervisor stops this script for it and starts it again
afterwards (it restarts: its entry in the list has no "restart": false), and the script goes
on where the map stands.

The map (50% zoom, the reference capture's logical px): cells of CELL px; its top-left corner
stands at ORIGIN_TL once the view is dragged as far as it goes, its bottom-right corner at
EDGE_BR at the other end. A cell's place in the game's own coordinates is (x0 + column,
y0 + row), which the cell's popup shows ("坐标: x7048,y8537,z6966"): read back before every
dispatch, so that a view that slipped by a cell is found out and no fleet goes to a cell
beside the one that was meant. The battlefield is 60 x 60 cells from (7046, 8535). Another
zone is measured on its first visit (survey): two cells near the top-left corner give its
top-left cell's coordinates, one near the bottom-right corner its numbers of columns and rows;
kept in star_map.json. Such a zone is opened from the galaxy's page (彼岸星河, the round button
at the bottom right), where its label is seen at its place before its island is tapped; its
number in the title over the map is cut then and looked for on every capture after.

A cell is tapped at its place (the grid: fixed coordinates from the view's origin), and so are
探索 (83.5 px right of the cell), the fleet's card in 派遣舰队 (five cards at fixed places, all
five always listed; one that is under way has no 能量 line) and the page's own buttons. The
captures tell the page, which fleets are idle (空闲中 under them in the bar on top), whether a
cell is still under fog (its colour), and the coordinates.

The dice go first (the user, 2026-12-30: "骰子跑完就开", "把筛子跑完"): while the game's dice run
is on, or visiting another planet, the script only looks, without a tap, every DICE_POLL
seconds; the map is opened once the run is over (the dice at rest on the main page, or
更多骰子). It never ends a dice run, and it starts one itself when it finds the run off (the
game ends a run with a visit; dice that came back meanwhile): the map's turn is when the dice
are used up, which the game says by 更多骰子 (fewer dice than one throw takes at the multiplier
that is set; the multiplier is the user's and is never changed: "我设置的倍数不要更改"). The
button is not pressed again while the count of dice and the multiplier are what they were
when the press was last answered that way. With the fleets under way the script stays on the
map page and sends every fleet on as soon as it is back (a look at the fleets every FLEET_POLL
seconds: the dice are used up then, and there is nothing to wait for on the main page); every
MAP_STAY seconds it goes to the main page to see whether dice came back, and waits again when
a dice run was started meanwhile (a timed task's, the user's, its own). What was sent where
and when is kept in star_map.json beside this script; a block that is no fog any more is
open, whoever opened it.
"""
import argparse
import json
import math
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
import daily_tasks
from click import current_device
from daily_tasks import BANNER_WAIT, BASE_WAY, BRIGHT, DT, LABEL_TH, PAGE_WAIT, DailyTasks, drag, fixed_picture, game_day
from log_helper import log
from world_boss import SALE_WHAT, WorldBoss
from restart_game import before_today
from zone_explore import PlayedElsewhere, pause

CELL = 20.725               # logical px a cell is wide and high at 50% (41.45 px of the capture)
SIDE = 60                   # cells along each side of the battlefield
# The kinds of 开图, and there are no others (the user, 2027-01-01: "开图只有那种5x5, 3x3隔一个，3x3隔两格这种，不要太多
# specific"): the cells an exploration opens (reveal x reveal) and how far apart the cells are that fleets are sent to
# (step). The kind is the run's own (--pattern, one entry of the panel each), not a zone's: the user picks the one that
# fits the map the base stands in.
PATTERNS = {"5x5": (5, 5),      # block beside block, no fog left and no cell opened twice ("无缝开图")
            "3x3-1": (3, 4),    # a row and a column of cells stay under fog between two explorations ("隔一个")
            "3x3-2": (3, 5)}    # two rows and two columns ("隔两格", "留 2 行迷雾（更省）")
ORIGIN_TL = (103.0, 141.5)  # where the map's top-left corner stands with the view dragged to it
EDGE_BR = (393.5, 711.0)    # ... and its bottom-right corner with the view dragged to that
X0, Y0 = 7046, 8535         # the game's coordinates of the top-left cell (one more a cell, right and down)
BASE = (30, 51)             # our base there (column, row): the blocks nearest to it are opened first, a fleet is back from
                            # them in a minute or two and from the far corner in half an hour (the user, 2026-12-30: "越近开图越快")
PREFER = (190.0, 430.0)     # where a block's middle cell is brought to before it is tapped: clear of the page's buttons
SAFE = (124.0, 395.0, 300.0, 663.0)     # the part of the page that cell may lie in for that (its 探索 comes at its right)
PAN_TOP, PAN_RIGHT = 347.5, 362.0       # the game itself moves the map when a cell's popup opens, so that the cell stands no
                            # higher than the one and no further right than the other (jx, 2026-12-30: a cell tapped at y 284
                            # was at 347.5 with its popup open, the map 64 px lower, and stayed there; one tapped at x 400
                            # was at 362). Not at the map's top and right ends, where it cannot move. Down to y 690 and
                            # left to x 144 nothing moves. Above our base this put the view off by 8 to 13 rows, tap after
                            # tap, until every cell of a block is brought below PAN_TOP before it is tapped (SAFE)
PAN_LEFT = 154.5            # ... and no further left than this, as far as the map has room before its left end (left_move):
                            # the popup's lines stand left of its cell and want their room
                            # (jx, 2026-12-31, 彼岸06区: a cell tapped at x 111 was at 154.5 with its popup open. The move was
                            # not known here: "no 探索 came" three taps in a row, the view seven cells off after them, and the
                            # block put off as one whose cells give none; so on every visit, for the blocks left of the view).
                            # Not at the map's left end
CLEAR = (74.0, 165.0, 420.0, 715.0)     # the part of the page that shows only map: a cell's colour is read there only
DRAG_MAX = 7.5 * CELL       # a drag moves the map this far at most (measured afterwards by the grid's lines) ...
REST = 0.45                 # the view is where it should be to this part of a cell: no drag for less (a drag is shortened
                            # by up to 0.4 of a cell to keep it off whole numbers of cells: what that leaves is not gone after)
OFF_GRID = 0.3              # ... and never by a whole number of cells, nor nearer to one than this part of a cell: under fog
                            # all cells look alike, and such a move could not be told from a drag the game did not take
CORNER_DRAG = (11.5 * CELL, 14.5 * CELL)    # a drag towards a corner of the map, for the same reason
MIN_DRAG = 2.5 * CELL       # no drag is shorter than this: the game took one of 12 px for a tap (jx, 2026-12-30: the popup of
                            # the cell under the finger came up, at the map's right end where the last bit to go was that short)
SIDE_X = 424.0              # the buttons at the page's right side begin here (启明探索礼, 通缉榜, 任务榜): they lie over the right part
                            # of the 探索 of a cell at the map's right end (jx, 2026-12-30: 任务榜 over that of the cell 7103,8542)
DRAG_STARTS = ((245.0, 420.0), (205.0, 540.0), (300.0, 330.0), (160.0, 300.0), (330.0, 560.0), (250.0, 620.0))
                            # where a drag of the map may begin: tried in turn, a spot with nothing on it first. Around our
                            # base the open cells are full of things (chests, ships, buildings), and a finger put down on one
                            # does not move the map (jx, 2026-12-30: whole drags lost, the view 8 and 4 rows off)
PLAIN_STD = 10.0            # a spot has nothing on it: its colours vary less than this (fog, an empty open cell, a grid line)
REST_DIFF = 2.0             # two looks show the map at rest: their pictures differ by less than this (fleets flying over it
                            # make a fraction of that; a move of the map 13 and more)
SETTLE_LOOKS, SETTLE_GAP = 5, 0.4   # after a drag the map may still be moving (jx, 2026-12-30: above our base it went back
                            # by itself, a cell, after the look that measured it): looked at until two looks show the grid's
                            # lines at the same place, this many at the most, this many seconds apart
UNMOVED_PHASE = 0.1         # the grid's lines stand where they did, to this part of a cell, after a drag: it was not taken
                            # (a drag that is taken moves the map as far as the finger, to 0.2 px in ten drags measured on jx,
                            # and no drag is nearer than OFF_GRID, 0.3 of a cell, to a whole number of cells)
NUDGE = 3.5 * CELL          # where less than MIN_DRAG is left to go and the cell cannot be tapped where it is: this far back
                            # first, so that the way there is a drag again
TOP_LINE = ((345.0, 390.0), (108.0, 160.0)) # the stretches of the page along which the map's upper frame line is looked for:
                            # right of the chat line, and left of it. A zone that was never explored shows a hint over
                            # the first (点击任意迷雾区域探索吧！, hanging from the chest beside 探索度): jx, 2027-01-01,
                            # 彼岸04区: the corner was reached and not known for it, "its grid is not measured"
LINE_RED, LINE_OVER_GREEN = 70.0, 30.0      # the frame's line around the map (purple, about (148, 62, 184)): its red, and
                            # how far that is over its green (fog is (20, 23, 60), an open cell (7, 33, 78))
FRAME_WIDE = 8              # px of the capture: the frame's line is 1 to 4 wide, and what is purple and wider is something else
FRAME_WHOLE = 0.9           # ... and it is purple along this part of the stretch it is looked for on, or more (1.0 on every page
                            # that shows one): a thing that is purple on the stretch's average is not the line
FRAME_BELOW = 11.0          # the frame's lower line is looked for down to this far under its place at the map's end (then the
                            # zoom's bar begins); its upper line only at its place: over it lies the page's bar
BANNER = (136.5, 158.0, 360.0, 210.0)   # the banner of the task that is tracked (任务榜: 使用星际指令31次 and its count), which the
                            # page draws over the map under the chat line: a cell whose middle lies in this box is under it
                            # (x1, y1, x2, y2). A tap there is the banner's and the cell's colour is not seen: jx, 2026-12-31,
                            # 彼岸06区, the cells of the first row of blocks gave no 探索, block after block. The map's
                            # first rows cannot come lower, so their cells are taken beside the banner (BANNER_SIDE)
BANNER_LINES = (162.0, 205.0)           # the banner is there when its outline is: a line of bright purple at its top and one at
BANNER_ALONG = (190.0, 330.0)           # its foot, along this stretch (the banner itself is see-through: what lies under it shows) ...
BANNER_RED = 60.0           # ... the red of such a line is this much over its green in the middle one of its columns (119 on both
                            # lines, with fog under the banner and with the open map; without the banner: 1 at the most)
BANNER_SIDE = 112.0         # where a cell that would lie under the banner is brought to: left of it (the three columns of a
                            # block of 3 x 3 fit between the buttons of the page's left side and the banner)
FOG_RGB = (20.0, 23.0, 60.0)            # a cell under fog; one that is open: (7, 33, 78) and brighter
FOG_SLACK = (9.0, 6.0, 8.0)
POLL = 300                  # seconds on the main page between two visits of the map, after a visit that could send nothing
MAP_STAY = 600              # seconds the script stays on the map page with the fleets under way, before it looks at the dice
                            # again (the user, 2026-12-30: "为什么卡在主界面了", "先开完主图": a fleet that is back is sent
                            # on at once, not at the next look five minutes later)
FLEET_POLL = 15             # ... seconds between two looks at the fleets there
BOOK_EVERY = 30 * 60        # seconds between two looks into 探索手册 while its button shows no red dot; and how long a red dot
                            # is not gone by after a look that found nothing to claim (集结啦星友圈's 点击充能 keeps it lit)
BOOK_SOON = 120             # ... after a look that claimed something, the dot is gone by again this soon
BOOK_CLAIMS = 30            # 领取 taps in one look at the most (a task goes on to its next mark and can be claimed again)
DOT_PIXELS = 150            # the red dot on 探索手册's button: so many of its box's pixels are red (460 with it, none without)
ENTER_TRIES, ENTER_NAP = 4, 20      # 星际探险 that did not open from the main page (a row of gift banners over the labels
                            # that tell the page, jx 2026-12-30 18:28) is tried again this often, this many seconds apart
DICE_POLL = 60              # seconds between two looks at a dice run that is on: the map waits for it to be over
DICE_UNKNOWN = 300          # seconds a page that is neither the dice run nor the main page is looked at before the
                            # map is gone to all the same (the way to the main page sorts it out, or says why not)
RESEND = 45 * 60            # a block that a fleet was sent to and that is still fog after this long gets another
OPEN_TRUST = 3 * 86400      # a block that was seen open is looked at again after this long (the fog may be back)
MISFIT_BLOCKS = 2           # blocks that show an exploration opened less than the run's kind says (opened_less), before the run ends
RING_READ, RING_FOG = 0.75, 0.75    # ... of such a block's outer cells: the share that has to be read, and of those the share under fog
STUCK_TRUST = 30 * 60       # a block whose cells look like fog but gave no 探索 is left alone this long (jx, 2026-12-30: the
                            # same cell was tapped five times a visit, half a minute each time; a fleet's picture was passing
                            # over it, or a building of ours stands in the fog there)
STUCK_CELLS = 3             # ... after this many of its cells were tapped for nothing
LOW_COINS = 300             # with fewer 幻想币 than this the fleets only sit in mines: no block of fog is opened and no ship
                            # fought, which take 星际指令 that then have to be bought (the user, 2027-01-01: "如果币少于300，
                            # 就专门去坐矿，不应该在开图或者打怪这种耗币的"; the day before the coins had run out at 20:24
                            # and the run ended, seven hours with nothing done). Nothing is bought under it
ACTION_COINS = 150          # what five 星际指令 cost
ACTION_NAP = 25 * 60        # seconds on the main page after a visit that ran out of 星际指令 with none to buy: one grows
                            # back in about half an hour
HERE = ((-2.0, -35.0), (0.0, -74.0), 14.0)  # on the galaxy's page the player's own face stands over the zone our base is in: this
                            # far from a numbered zone's label, this far from the battlefield's (over its island), in
                            # a box of this half width ...
HERE_WHITE, HERE_SHARE = 170, 0.10          # ... told by how much of the box is white (every channel over the one; jx: 0.14
                            # to 0.19 of the box with the face there, 0.035 at most without): this share at least,
                            # and three times the next zone's ...
HERE_CHAT = (133.0, 152.0)  # ... of the box's rows outside the chat line's, whose white words lie over the place above
                            # 彼岸02区 (jx, 2027-01-01: 0.086 there with the face over 彼岸04区 at 0.143, "the galaxy's
                            # page does not show over which zone our base stands", and no map was opened). A box that
                            # loses rows to it (彼岸02区's: 16 of 28 are left) needs half the share: the upper part of
                            # a face holds 0.08 to 0.20 on the saved pages. No page with the base in 彼岸02区 was seen
BASE_TRUST = 6 * 3600       # a base's cell that the plan remembers is gone by, its marker out of sight, when the marker was seen
                            # there less than this long ago (find_base)
ZONE_AGAIN = 30 * 60        # the generic run reads the galaxy's page anew this long after it last did: a base that moved
                            # while the run went on is followed (its fleets would fly forty minutes to the old zone's blocks)
BASE_TH = 0.9               # our own base's marker on a zone's map, the green pin in its cell, counts from this score on (the
                            # saved pages that show it: 0.93 to 1.00, on the battlefield's map as on a zone's)
MINE_TH = 0.9               # the crossed swords that mark a mine on the map count from this score on (the nine mines of the
                            # saved pages: 0.95 to 1.00)
MINE_RANK = {"workshop": 0, "xyb": 1, "core": 2, "dice": 3}     # which a fleet sits in first, by what it gives. A 船坞工坊 (WORKSHOP)
                            # before every mine (the user, 2027-01-01: "坐矿工厂优先"; none stood on the open maps that day, and
                            # nothing tells one yet), 星域币 first of the mines ("星域币是最高优先级的矿，但是要考虑时间"), then
                            # 星核, then 骰子 ("矿尽量是星核，其次是骰子，其他的资源都不怎么样"), then any other (one whose picture
                            # is not known: better than a fleet at home with nothing it may do). No picture of 骰子 is known yet
MINE_SHORT = 30 * 60        # "要考虑时间": a mine that is gone sooner than this comes after every mine that lasts longer, whatever
                            # it gives (a fleet mines some 2500 points a minute: half an hour is the least that pays a flight)
SEAT_TRIES = 2              # holders of a mine without a free seat that a fleet's forecast was no 大胜 over, before the mine
                            # is left for MINE_FULL (what was found of a holder counts as long: it may be another by then)
FIGHT_ROW = 3               # in a big mine (大型, 超大: big_mine) a seat is fought for from this row of the page's grid on: the
                            # user, 2027-01-02, "大矿抢的打是按3排以后" (no reason given). The holders of its rows above are
                            # not fought; a free seat there is sat in as before (back_rows)
BARRED_TH = 0.6             # a place of a mine page's grid is no seat from this score of the crossed circle on (the saved
                            # pages: 0.81 to 1.00 where one is, 0.21 at most over a free seat, a guard, a player)
SEAT_HOLD = 45 * 60         # a seat that a fleet of ours set out to fight for is no other fleet's to fight for this long (the
                            # fleet may be forty minutes on its way from another zone; after that a holder there is another's)
MINE_SCAN = 20 * 60         # the zone's map is walked for mines no more often than this (17 drags, 50 s on 彼岸06区)
MINE_KEEP = 2 * 3600        # a mine that was seen is forgotten after this long (jx: one had 26 min left, one 1 h 36 min)
MINE_LEFT = 12 * 60         # a mine that is gone sooner than this is not worth a 星际指令: the flight there takes five minutes
MINE_FAR_LEFT = 60 * 60     # ... and one in another zone with less than this: a fleet is forty minutes on its way there (jx,
                            # from 彼岸06区 to the battlefield: 跨区域前往中)
MINE_FAR_AGAIN = 20 * 60    # the other zones are looked at for mines no more often than this
MINE_FULL = 15 * 60         # a mine without a free seat is looked at again after this long
MINE_NEAR = 2 * CELL        # a mine that was noted is looked for this near its cell's place once that is in view
THING_CLEAR = 9             # cells above or below a thing's mark that a tap keeps clear of to close its popup: a 超大 mine is
                            # some eight cells a side, and its mark is its top-left cell
MINE_TAP = (160.0, 180.0, 257.0, 663.0)     # a mine is tapped as it stands when its mark is in this part of the page: its popup
                            # fits there (jx: marks at 207, 190 and 165.5, 604: the name begins some 145 px left of
                            # the mark, 前往 ends 167 px right of it, short of the page's right-side buttons); from
                            # elsewhere its cell is brought to the page's middle first
MINE_RETRY = 5 * 60         # a walk of the zone that was cut short is made again after this long
MINE_OTHER = 2 * 3600       # a thing with the mines' mark whose popup did not show a mine's name is left alone this long
CLOCK_SCALE = 0.85          # the digits of a mine's 存在时间 are those of a cell's coordinates, a little bigger: brought to
                            # this size they are read by the same sheet (0.8 to 0.9 read both saved popups, 1.0 neither)
FOG_FLEETS = (3, 4)         # with few 幻想币 only these two open fog, with the 星际指令 that have grown back (nothing is bought):
                            # the two weakest, the last two of the list (jx: 441万 and 414万; the others 612, 502, 486).
                            # The user, 2027-01-01, to "should what grows back open fog?": "可以但是只留最小的两条船，
                            # 你要算个动态平衡，太多船留着开图也很浪费"
WORKSHOP = "workshop"       # a 船坞工坊, as a kind of the things fleets sit in (MINE_RANK). The user, 2027-01-01: "如果有工厂，提前
                            # 排船坐": one that is known is gone to before the fog and before the big yellow ships, also in a
                            # round that has the coins for those (workshop_first): every idle fleet but FOG_FLEETS, which go
                            # on opening fog. No 船坞工坊 was seen yet: nothing names a thing one, so far
FOG_TWO = 8                 # ... both of them only with this many 星际指令 left once the mines have their share: a fleet
                            # opens a block in some eight minutes, so two spend fifteen an hour, and one grows back in
                            # half an hour to three quarters. With fewer, one of them; with none, none: a fleet kept
                            # for fog that has nothing to spend is a fleet that could sit in a mine
ACTION_BOX = (27.0, 126.0, 74.0, 147.0)     # the count of 星际指令 at the map page's top left (9/31), between its scroll and its
                            # question mark: cyan digits on the dark panel ...
ACTION_GLYPH = (26, 20)     # ... each cut to a cell this high and wide (px of the capture) and compared with the sheet
ACTION_CHARS = "0123456789/"        # (the sheet's cells: made of seventeen of jx's pages; its 6 is the 9 turned round, none was seen)
HUNT_FLEET = 0              # the fleet that fights the big yellow ships: the first of the list, jx's strongest (612万; the
                            # user, 2026-12-31: "只拿最大的船打，省血"). No other fleet is sent to one. It goes to a ship
                            # that is known before it opens a block, and not with less energy than REPAIR_BELOW
REPAIR_BELOW = 60.0         # a fleet that is idle with less energy than this many % is repaired before anything else (the
                            # user: "血掉到60%以下自动修"): 修理舰队 costs nothing but time (jx: 5 minutes for 21%)
ENERGY_FROM, ENERGY_LONG = -20.0, 40.5      # a fleet's energy in the bar on top is a bar: its fill begins this far from the
                            # fleet's x and is this long when full (jx: 79% read 79.0, 94% 95.1, 96% 98.8, 100% 101.2) ...
ENERGY_ROWS = (45.0, 54.0)  # ... read along these two rows of it, over and under its digits
SHIP_SIZE = (24.0, 38.0)    # a big yellow ship (满载的远航哨舰: two cells by two, yellow blocks; jx 彼岸06区, 367万, 4 points,
                            # 钻石 x444) is a cluster of strong yellow this wide and high (30 x 28.5); the one-cell things in
                            # yellow are 15 at the most, one half under fog 15 wide, a mine's yellow crystals 59
SHIP_TRIES = 2              # times a ship that is known is gone to and not fought before it is left alone ...
SHIP_OFF = 30 * 60          # ... for this long (also one whose forecast is no 大胜: the fleet may be repaired by then) ...
OTHER_OFF = 6 * 3600        # ... and a yellow thing of a ship's size whose popup is not a 远航哨舰's for this long (it is
                            # tapped once and its popup closed: not every half hour). Not noted again meanwhile
SHIP_FLIGHT = 10 * 60       # a ship the fleet was sent to stands on the map until the fleet has come and fought (jx: 2 min
                            # 18 s of flight): not noted again for this long
SHIP_NEAR = 2 * CELL        # a ship that was noted is looked for this near its cell's place once that is in view: another
                            # yellow thing further off is not it
SHIP_TAP = (180.0, 395.0, 300.0, 663.0)     # a ship in sight is tapped as it stands in this part of the page (jx: at 186.5,
                            # 596.8 its popup fits, name from x 15 on, and the map stays); elsewhere its cell is brought in
BASE_AGAIN = 30 * 60        # seconds after a turn at our army's base that brought nothing (no fleet went, a page did not
                            # open) before the next one: the map's own work is not held up by it visit after visit
STATE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "star_map.json")
GLYPHS = "0123456789xyz,"
GLYPH_H, GLYPH_W = 24, 14
GLYPH_TH, GLYPH_MARGIN = 0.8, 0.05      # a character is read from this score on, this far over the next best one
LINE_LEFT = 148.0           # a cell's coordinate line begins this far left of the cell: cut off by the screen's edge for a
                            # cell nearer to it
GALAXY_TH = 0.93            # a zone's number in its label on the galaxy's page counts from this score on (another zone's
                            # number scores 0.85 at the most there)
LABEL_DIGIT = (59, 76)      # ... the columns of the label's picture that hold the number's second digit
ISLAND_DY = 38.0            # a zone's island on the galaxy's page, under its label
ASK_PARTS = ((123, 181), (450, 489))    # the columns of the prompt's picture that hold its price (150) and its number (×5) ...
ASK_EXACT = 0.97            # ... each has to be the picture's own to this score before 确定 is tapped (another digit: far below)
HALF_TH = 0.85              # the left half of 探索 (the other half under a button of the page's right side)
EXPLORE_TH = 0.8            # 探索 of a cell's popup counts from this score on in the part of the page it can stand in. The
                            # button is see-through: a bright thing under it (jx, 2027-01-02 02:31 to 02:42: ice that stood
                            # in the open cells beside the tapped one, under the button's left part) took its score to
                            # 0.87, 0.88 and 0.90, under a label's 0.9, and five taps that each brought 探索 were read as
                            # "no 探索 came". The saved popups score 0.87 to 1.00 there; of the 188 saved pages without one
                            # the best is 0.745 (a fleet's popup on the galaxy's page), a base's popup 0.70, a mine's 0.68
EXPLORE_FROM = (150.0, 125.0)       # ... that part of the page: a cell stands no further left than x 74, its 探索 83.5 px right
                            # of it; above y 125 is the bar on top, whose 探索度 scores 0.75 to 0.79, and left of x 150 a
                            # page of 远征军 scores 0.85
ENEMY_NAME = 100            # a seat of a mine's page is held by a player of another army when the name under it is written
                            # in red: this many pixels of that red in the name's line (jx, 2027-01-01 23:36: 866 to 943 under
                            # the six seats that players of 铸星 held, 805 to 887 on that page at 0.8 of its brightness; the
                            # server's mark that every name begins with, "S4 · ", alone gives some 190, a character after it
                            # 150 more. None under a guard's white name, a player of our own army's green one, a fleet of
                            # ours or a free seat, on any saved page of a mine) ...
ENEMY_RED = ((0.45, 0.70), (0.40, 0.66))    # ... that red by its colours' shares, not their height (230, 132, 121: green 0.57
                            # and blue 0.53 of its red), so that a page which is still coming up is read as the full one
TITLE_TH = 0.9              # the zone's number in the title over the map is the one cut when the zone was opened
DICE_OFF, DICE_PIXELS = 40, 12      # the dice count and the multiplier are as they were: fewer pixels than this differ by
                            # more than that (two counts that differ in one digit: some hundred)
SLOW_PICK = 25              # a pick that took this many seconds says so in the log, with its drags
CARD_MISSES = 6             # ... and after so many fleets in a row whose cards took none of them the run ends
CARD_TAPS = 3               # a fleet's card in 派遣舰队 is tapped again when the list stays as it was: this often in all
GIFT_DIM = 0.3              # the bar's 商店 under a gift page is at most this bright, as a share of its picture: 0.22 under
                            # a gift over the plain map, 0.09 under one over a cell's popup; a cell's popup alone leaves it
                            # at 0.40, the plain map at 1.00 (the saved pages). Only a page as dark is searched for a gift
GIFT_AGAIN = 3              # 探索 is tapped again after a gift that took its tap: this often in a dispatch at the most
OVER_MAP = 4                # things over the map after a fleet's card was tapped (a thing for sale, a gift) that are closed
                            # one after the other before the fleet is looked for
ASK_TRIES = 3               # cells that are asked for their coordinates, one after the other, until one is read
SURVEY_TRIES = 3            # rounds in which a zone's grid is tried to be measured before the run ends for it

SM = {
    "zone": (85.0, 106.0),              # 彼岸争夺战场 over the map (where its picture is)
    "zone_sub": (72.0, 106.0),          # 彼岸0 of another zone's title, 彼岸0N区 (where its picture is) ...
    "zone_digit": (93.0, 97.0, 104.5, 115.0),   # ... and the box of the N after it: x1, y1, x2, y2
    "galaxy_title": (210.25, 106.5),    # 彼岸星河, the title of the galaxy's page (where its picture is)
    "book": (38.0, 652.0),              # 探索手册 at the map page's left side (where it is tapped) ...
    "book_dot": (55.0, 611.0, 77.0, 634.0),     # ... the box of its red dot ...
    "book_title": (248.0, 154.0),       # ... the handbook's title (where its picture is) ...
    "book_tabs": ((137.0, "手册任务"), (360.0, "补给礼包")), "book_tab_y": 208.0,   # ... the tabs with things to claim ...
    "book_list": (330.0, 240.0, 430.0, 730.0),  # ... where a 领取 may stand in them: x1, y1, x2, y2 ...
    "book_hint": (248.0, 810.0),        # ... and its 点击空白处关闭
    "buy_ask": DT["zs_buy_ask"],        # 是否花费150幻想币购买星际指令×5? (where its picture is) ...
    "buy_ok": (353.0, 551.0), "buy_cancel": DT["zs_buy_cancel"],        # ... and that prompt's 确定 and 取消
    "dice_count": (215.0, 810.0, 310.0, 828.0), # the main page: the count of dice under the dice button ("3/1678") ...
    "dice_mult": (194.0, 638.0, 223.0, 659.0),  # ... and the multiplier that is set, over 倍数 (read only: never tapped)
    "zoom50": DT["zs_zoom50"],          # the zoom's 50% (its picture while it is the chosen one; where it is tapped;
                                        # DailyTasks.zoom50_chosen tells the chosen one)
    "overview": (460.0, 733.0),         # the round button at the bottom right: the galaxy's zones
    "fleets_x": DT["zs_fleets_x"], "fleet_y": DT["zs_fleet_y"],         # 空闲中 under each fleet of the bar on top
    "explore": (83.5, -0.5),            # a cell's 探索, from the cell's middle
    "coords": (-152.0, -30.0, 8.0, 28.0),       # the line of a cell's coordinates, from the cell's middle: x1, x2, y1, y2
    "list_title": DT["zs_list_title"],  # 派遣舰队 (where its picture is)
    "card_energy": (76.0, 235.5), "card_dy": DT["zs_card_dy"],  # 能量 of the first fleet's card, and the cards' distance
    "card": (230.0, 235.5),             # the first card's middle (where it is tapped)
    "list_close": DT["zs_list_close"],  # above the list: closes it, no fleet is sent
    "drag_from": (245.0, 420.0),        # a drag of the map begins here (fog or open cells: no button)
    "bag": (38.0, 735.0),               # 星际背包 at the map page's left side (where it is tapped) ...
    "bag_title": DT["zs_bag_title"], "bag_blank": DT["zs_bag_blank"],   # ... its page's title, and its 点击空白处关闭
    "mine_name": (-345.0, -150.0, -125.0, -75.0),       # a mine's popup: where 河矿脉- of its name lies from 前往: dx from, dx to,
                                        # dy from, dy to. The mine's picture lies between the two, so the bigger the mine, the
                                        # farther left its name (jx: -207.5, -98.25 for a 基础 and a 中型; -290.0, -98.25 for a
                                        # 超大, 2027-01-01, which the box of then, from -260 on, did not take for a mine) ...
    "mine_clock": (-8.5, 59.5, 162.25, 185.25),         # ... and the digits of its 存在时间 (hours, minutes, seconds) from 河矿脉-: the
                                        # popup's lines stand under one another, whatever the mine's size
    "mine_title": DT["zs_mine_title"], "mine_blank": DT["zs_mine_blank"],       # a mine's page: its title's end, its 点击空白处关闭
    "mine_gain": (284.5, 269.0), "mine_icon_dx": 45.5,  # 点可获得 of its line 每开采N点可获得, and the resource's picture right of it
    "mine_seats": (70.0, 390.0, 430.0, 755.0),          # the part of the page its seats' 可派舰队 stand in: the whole grid of five by
                                        # five (a mine of six or nine has them at x 170.5, 249.5, 328; y 498, 577, 656; one of
                                        # twenty-five in the outer rows and columns too: a fleet is not sent to fight for a
                                        # seat while one of those is free)
    "mine_seat_dy": -14.0,              # a free seat is tapped this far from its 可派舰队 (on its plus) ...
    "mine_free_dy": 34.0,               # ... which stands this far under the seat's middle (jx: 498 under a seat at 464)
    "seat_held": (23.0, -44.5),         # a seat that another holds: its middle from 战力: of the label under it (jx: the label at
                                        # 147, 509.5 under the seat at 170, 465) ...
    "seat_grid": (70.0, 360.0, 430.0, 720.0),   # ... the part of the page the seats stand in (five by five) ...
    "seat_first": (91.75, 385.25), "seat_step": 78.75,  # ... the middle of the grid's first seat, and a seat's width and height ...
    "seat_barred": 14.75,               # ... the crossed circle of a place that is no seat: its middle this far under a seat's ...
    "seat_name": (30.0, 36.0, 6.0),     # ... the name under a seat: this far under its middle, half its line's width and height ...
    "seat_attack": 68.0,                # ... 袭击, which a tap on such a seat brings, this far under the seat's middle ...
    "seat_teal": (-32.0, -6.0, -18.0, 6.0),     # ... and the part of that button left of its word, from the button's middle: its
                                        # colour tells it (jx: 22, 135, 142; the page's own there: 13, 53, 94)
    "fleets": (335.0, 820.0),           # 队伍 of the map page's bar: 我的舰队 ...
    "fleets_title": DT["zs_fleets_title"],      # ... its title (where its picture is) ...
    "fleet_tabs": (99.0, 172.0, 248.0, 324.0, 400.0), "fleet_tab_y": 177.0,     # ... its five tabs (where they are tapped) ...
    "fleet_tab_mark": (163.0, 22.0),    # ... a tab is the chosen one by its colour: the row its upper rim is in, half the stretch
    "repair": (163.0, 775.5),           # ... 修理舰队 at its foot (where its picture is, and where it is tapped) ...
    "repairing": (165.5, 775.5),        # ... 舰队修理中 in its place once the repair is on (立即修理 beside it: never tapped)
    "repair_ask": DT["zs_repair_ask"],  # 是否确认修理舰队 ... (where its picture is)
    "repair_ok": (339.0, 529.0), "repair_cancel": DT["zs_repair_cancel"],       # ... and that prompt's 确认 and 取消
    "fleets_blank": DT["zs_fleets_blank"],      # 我的舰队's 点击空白处关闭
    "ship_name": (-260.0, -130.0, -105.0, -60.0),       # a ship's popup: where its name's end lies from 前往 (jx: -202.5,
                                        # -80.5): dx from, dx to, dy from, dy to
    "ship_attack": DT["zs_ship_attack"],        # 袭击 at the foot of a ship's page (where its picture is, and where it is tapped) ...
    "ship_blank": DT["zs_ship_blank"],  # ... and that page's 点击空白处关闭
    "forecast_win": (285.0, 256.75),    # 大胜 of 战斗预估 (where its picture is)
    "forecast_go": DT["zs_forecast_go"], "forecast_cancel": DT["zs_forecast_cancel"],   # its 袭击 (picture and tap) and its 取消
}

# The zones: the zone's label on the galaxy's page (its picture and where it is) and its island there (where it is
# tapped). The battlefield's grid is known; another zone's is measured on its first visit (StarMap.survey). How a
# zone is opened is no zone's matter: PATTERNS.
ZONES = {"battle": {"name": "彼岸争夺战场", "x0": X0, "y0": Y0, "cols": SIDE, "rows": SIDE,
                    "base": BASE, "label": "ZZsGalaxyBattle", "label_at": (247.25, 531.5), "island": (248.0, 480.0)}}
for _n, _at in ((1, (129.5, 309.0)), (2, (247.5, 166.0)), (3, (365.0, 309.0)), (4, (365.0, 449.0)), (5, (247.5, 604.75)), (6, (129.5, 449.0))):
    ZONES[f"{_n:02d}"] = {"name": f"彼岸{_n:02d}区", "label": f"ZZsGalaxy{_n:02d}", "label_at": _at, "island": (_at[0], _at[1] + ISLAND_DY)}


def off_grid(move):
    """The move of `move` px along an axis, shortened where needed so that it is no whole number
    of cells, nor near one (OFF_GRID)."""
    cells = abs(move) / CELL
    whole, part = int(cells), cells - int(cells)
    if part < OFF_GRID and whole >= 1:
        cells = whole - 0.4
    elif part > 1 - OFF_GRID:
        cells = whole + 0.6
    return cells * CELL if move >= 0 else -cells * CELL


def next_move(d, near, nudged):
    """The next drag along an axis when the view is `d` px from where it should be: (the move
    in px or None for no drag, nudged). Never shorter than MIN_DRAG nor longer than DRAG_MAX,
    never a whole number of cells: what is left after the long drags is shared by the last two
    where it would be too short for one; a way that is too short from the start is left alone
    when the cell can be tapped where it is (`near`), else gone back on by NUDGE once."""
    size = abs(d)
    if size < REST * CELL:
        return None, nudged
    if size < MIN_DRAG:
        if near or nudged:
            return None, nudged
        return off_grid(-NUDGE if d > 0 else NUDGE), True
    move = size if size <= DRAG_MAX else size / 2 if size < DRAG_MAX + MIN_DRAG else DRAG_MAX
    return off_grid(move if d > 0 else -move), nudged


def block_key(reveal, col, row):
    """A block's name in a plan: what an exploration opens and the block's middle cell, counted
    from the zone's top-left one ("3:16,6": the 3 x 3 around the cell (16, 6)). It says the same
    under both 3x3 kinds, so a zone's plan goes on from the one to the other; a 5 x 5 around the
    same cell is another block (one seen open as 3 x 3 is not open as 5 x 5)."""
    return f"{reveal}:{col},{row}"


def by_cell(marks, reveal, step):
    """`marks` ({block: when}) with every block named by its middle cell (block_key). Until
    2027-01-01 a block was named by its place in its zone's layout ("3,1": the fourth of the
    second row), which only the layout of then can read: `reveal` and `step`."""
    out = {}
    for key, when in marks.items():
        m = re.fullmatch(r"(\d+),(\d+)", str(key))
        out[block_key(reveal, reveal // 2 + step * int(m.group(1)), reveal // 2 + step * int(m.group(2))) if m else str(key)] = when
    return out


def load_state(path=None):
    """{"sent": {block: when}, "open": {block: when}} of the battlefield, and under "zones" the
    same for each other zone, with its "grid" once it is measured. The blocks by block_key."""
    def plan(d, reveal, step):
        seen = d.get("open", {})
        if isinstance(seen, list):          # (the first form: no dates)
            seen = {key: time.time() for key in seen}
        if d.get("step") in (4, 5):         # (a zone's plan of before block_key said how far apart its blocks were; one
            step = d["step"]                # that did not was laid out four apart)
        out = {"sent": by_cell(d.get("sent", {}), reveal, step), "open": by_cell(seen, reveal, step)}
        if isinstance(d.get("grid"), dict):
            out["grid"] = dict(d["grid"])
        if isinstance(d.get("stuck"), dict):
            out["stuck"] = by_cell(d["stuck"], reveal, step)
        if isinstance(d.get("base"), list) and len(d["base"]) == 2 and all(isinstance(v, int) for v in d["base"]):
            out["base"] = list(d["base"])   # (our base's cell there, as the script found it: find_base)
            if isinstance(d.get("base_seen"), (int, float)):
                out["base_seen"] = d["base_seen"]       # (... and when its marker was last seen there)
        return out
    try:
        with open(path or STATE_FILE, encoding="utf-8") as f:
            state = json.load(f)
        out = plan({k: v for k, v in state.items() if k != "step"}, 5, 5)   # (the battlefield's old names: 5 x 5, block beside block)
        out.pop("grid", None)
        out["zones"] = {str(k): plan(v, 3, 4) for k, v in state.get("zones", {}).items() if isinstance(v, dict)}
        if state.get("here") in ZONES:
            out["here"] = state["here"]     # (the zone our base was last read in: StarMap.find_zone)
        return out
    except (OSError, ValueError, AttributeError, TypeError):
        return {"sent": {}, "open": {}, "zones": {}}


def save_state(state, path=None):
    tmp = (path or STATE_FILE) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f)
    os.replace(tmp, path or STATE_FILE)


def glyph_sheet():
    sheet = cv2.imread(single_find_map["ZZsGlyphs"], 0)
    return [sheet[:, k * GLYPH_W:(k + 1) * GLYPH_W].astype(float) / 255 for k in range(len(GLYPHS))]


def line_glyphs(color, cx, cy, sft=2):
    """The glyphs of the coordinate line of the popup of the cell at (cx, cy): see box_glyphs."""
    dx1, dx2, dy1, dy2 = SM["coords"]
    return box_glyphs(color, (cx + dx1, cy + dy1, cx + dx2, cy + dy2), sft)


def box_glyphs(color, box, sft=2):
    """The white glyphs of a line of a popup in `box` (x1, y1, x2, y2): each GLYPH_H x GLYPH_W,
    how white a pixel is (0 to 1), cut where the line has columns without white. A popup's
    labels are cyan and are not among them: only its values are white."""
    x1, x2 = max(int(box[0] * sft), 0), max(int(box[2] * sft), 0)
    y1, y2 = max(int(box[1] * sft), 0), max(int(box[3] * sft), 0)
    low = color[y1:y2, x1:x2, :3].min(2).astype(float)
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


def read_chars(color, cx, cy, sheet, sft=2):
    """The characters of the coordinate line in the popup of the cell at (cx, cy), "?" for one
    that is not clearly one of the sheet's."""
    return read_glyphs(line_glyphs(color, cx, cy, sft), sheet)


_action_sheet = None


def action_sheet():
    """The cells of the 星际指令 count's sheet (ZZsActionDigits), 0 to 1."""
    global _action_sheet
    if _action_sheet is None:
        sheet = cv2.imread(single_find_map["ZZsActionDigits"], 0)
        h, w = ACTION_GLYPH
        if sheet is None or sheet.shape != (h, w * len(ACTION_CHARS)):
            raise RuntimeError(f"the digit sheet {single_find_map['ZZsActionDigits']} is missing or not {w * len(ACTION_CHARS)} x {h}")
        _action_sheet = [sheet[:, k * w:(k + 1) * w].astype(float) / 255 for k in range(len(ACTION_CHARS))]
    return _action_sheet


def read_actions(color, sft=2):
    """(星际指令 left, their cap) as the map page's top left shows them (9/31), from the capture
    `color` (RGB); None unless every glyph is clearly one of the sheet's and the two numbers
    make sense. The glyphs are cyan: blue and green far over red, cut where a column has none."""
    x1, y1, x2, y2 = (int(v * sft) for v in ACTION_BOX)
    part = color[y1:y2, x1:x2, :3].astype(int)
    if part.size == 0:
        return None
    soft = np.clip((np.minimum(part[..., 2], part[..., 1]) - part[..., 0] - 60) / 110.0, 0, 1)
    on = soft > 0.55
    rows = np.where(on.sum(1) > 0)[0]
    if not len(rows):
        return None
    top, bottom = int(rows.min()), int(rows.max()) + 1
    (gh, gw), cells, start = ACTION_GLYPH, [], None
    for i, v in enumerate(list(on[top:bottom].sum(0)) + [0]):
        if v and start is None:
            start = i
        elif not v and start is not None:
            cell = np.zeros((gh, gw))
            w, h = min(i - start, gw), min(bottom - top, gh)
            cell[:h, (gw - w) // 2:(gw - w) // 2 + w] = soft[top:top + h, start:start + w]
            cells.append(cell)
            start = None
    def ncc(a, b):
        a, b = a - a.mean(), b - b.mean()
        d = np.sqrt((a * a).sum() * (b * b).sum())
        return float((a * b).sum() / d) if d else 0.0
    text = ""
    for g in cells:
        scores = sorted(((max(ncc(np.roll(g, (dy, dx), (0, 1)), t) for dy in (-1, 0, 1) for dx in (-1, 0, 1)), c)
                         for t, c in zip(action_sheet(), ACTION_CHARS)), reverse=True)
        text += scores[0][1] if scores[0][0] >= GLYPH_TH and scores[0][0] - scores[1][0] >= GLYPH_MARGIN else "?"
    m = re.fullmatch(r"(\d{1,2})/(\d{1,2})", text)
    if m is None or not (int(m.group(1)) <= int(m.group(2)) <= 60 and int(m.group(2)) >= 10):
        return None
    return int(m.group(1)), int(m.group(2))


def read_glyphs(glyphs, sheet):
    """The characters of `glyphs` (box_glyphs), "?" for one that is not clearly one of the sheet's."""
    def ncc(a, b):
        a, b = a - a.mean(), b - b.mean()
        d = np.sqrt((a * a).sum() * (b * b).sum())
        return float((a * b).sum() / d) if d else 0.0
    text = ""
    for g in glyphs:
        scores = sorted(((max(ncc(np.roll(g, (dy, dx), (0, 1)), t) for dy in (-1, 0, 1) for dx in (-1, 0, 1)), c)
                         for t, c in zip(sheet, GLYPHS)), reverse=True)
        text += scores[0][1] if scores[0][0] >= GLYPH_TH and scores[0][0] - scores[1][0] >= GLYPH_MARGIN else "?"
    return text


def read_place(color, cx, cy, sheet, sft=2):
    """(x, y, z) of the game's coordinates in the popup of the cell at (cx, cy), or None when the
    line is not read: every character has to be clearly one of the sheet's."""
    m = re.fullmatch(r"x(\d{3,5}),y(\d{3,5}),z(\d{3,5})", read_chars(color, cx, cy, sheet, sft))
    return tuple(int(v) for v in m.groups()) if m else None


def read_coords(color, cx, cy, sheet, sft=2):
    """(x, y) of them, or None."""
    got = read_place(color, cx, cy, sheet, sft)
    return None if got is None else got[:2]


class StarMap(DailyTasks):
    framed = 0                  # how often the frame's lines put the view right (pick: the cells tried on the view before are tried again)
    banner = False              # the banner of a tracked task lies over the map's top (the last look at the plain map says)
    ships = None                # the big yellow ships that were seen: {(column, row) of the cell under their middle: tries}
    ships_off = None            # those left alone for a while: {cell: until when}
    energy_unread = False       # an idle fleet's energy bar was not read (said once a run)
    coins = None                # 幻想币 as 星际背包 showed them on this visit of the map, less what was spent since; None: not read
    short = False               # a dispatch asked for 星际指令 and none were bought (few 幻想币): the visit ends, and the
                                # next one waits for one to grow back
    mines = None                # the mines that were seen on the zone's map: {(column, row) of the cell of their mark:
                                # {"seen": when, "kind": what they give, "full": no free seat until, "gone": when they go}}
    mine_scan = 0.0             # when the zone's map was last walked for them
    far = None                  # the same two of the other zones whose maps were looked at for mines: {zone: (mines, when)}
    far_looked = 0.0            # when the other zones were last looked at
    kind_kept = False           # a picture of a mine page whose resource is not known was kept (once a run)
    mined = 0                   # how many fleets the last mine_round sent ...
    astray = False              # ... and it left the page away from the own zone's map (the way back from another zone failed)
    done_said = False           # with few coins: that no block is left was said (the run goes on for the mines)
    need_base = False           # a numbered zone without --base: our base is looked for on its map, nothing is sent before
    base_guess = False          # ... and the cell in use is the one the plan remembers, its marker not seen on the last look
    auto = False                # --zone auto: the zone is the one our base stands in (find_zone)
    zone_sure = True            # ... and it was read from the galaxy's page since the base was last missed on the map
    zone_read = 0.0             # ... when
    base_after = 0.0            # no turn at our army's base before this (time.monotonic(); base_turn)
    misfits = None              # the blocks that showed an exploration opened less than the run's kind says: {block: when first}
    gifts = 0                   # gift pages that the game put over the map by itself and this run closed (take_gift)
    covered_said = False        # that the page is not the plain map any more was said on this visit (say_covered)
    pattern = "5x5"             # --pattern, the kind of 开图 (PATTERNS): what an exploration opens ...
    reveal, step = PATTERNS[pattern]    # ... and how far apart the cells are that fleets are sent to

    def __init__(self, dry_run=False, rounds=0, zone="battle", resurvey=False, base=None, pattern="5x5"):
        super().__init__(dry_run=dry_run, steps=(), any_game=True)
        self.pattern = pattern
        self.reveal, self.step = PATTERNS[pattern]
        self.misfits = {}
        self.rounds = rounds                # --rounds: the visits of the map this run makes (0: until the map is open)
        self.origin = None                  # where the map's top-left corner is on the screen (None: not known)
        self.verified = False               # the origin is borne out by a cell's coordinates since the last drag
        self.sheet = glyph_sheet()
        self.state = load_state()
        # (--zone auto, the panel's one entry: the zone is the one our base stands in, read from the galaxy's page by
        # the first enter() and again whenever the base is not found on the map. The user, 2027-01-01, of an entry
        # named after a zone: "名字不要带区域的，要be generic")
        self.auto = zone == "auto"
        self.zone_sure = not self.auto
        self.set_zone("battle" if self.auto else zone)
        if self.auto:
            self.base = None                # (the battlefield's known cell is where our base was once)
        if base is not None:
            self.base = base                # --base: our base's cell in the zone (an account's own: in its list of scripts)
        self.need_base = base is None and (self.auto or self.zone != "battle")      # (the base is looked for on the zone's
                                            # map, and nothing is sent while it is not there: round)
        self.resurvey = resurvey            # --survey: the zone's grid is measured anew by this run's first round
        self.blocked = None                 # why no more fleets are sent in this run
        self.refused = None                 # the dice count and the multiplier as they were when a press of the dice
                                            # button was last answered by 更多骰子 (gray crops)
        self.misses = 0                     # rounds in which the zone's grid could not be measured
        self.plain_color = self.plain_origin = None     # the last capture of the plain map, and the view's origin then
        self.skip_fleets = set()            # fleets that show 空闲中 but could not be sent on this visit of the map
        self.buys = 0                       # times this run bought five 星际指令 for 150 幻想币
        self.card_misses = 0                # fleets in a row whose cards in 派遣舰队 took no tap
        self.drags = 0                      # drags of the map made by this run
        self.no_icon = False                # the last enter() failed at the tap on 星际探险 (the main page was there)
        self.book_after = self.book_due = 0.0       # 探索手册 is looked into: not before the one, at the latest at the other
        self.round_idle = 0                 # the fleets the last round found idle (those apart)
        self.bring_why = "page"             # why the last bring() gave up

    def set_zone(self, zone):
        """The zone this run opens: its part of the state and its grid as far as it is known (the
        battlefield's, or what an earlier run measured)."""
        z = ZONES[zone]
        self.zone, self.name = zone, z["name"]
        self.plan = self.state if zone == "battle" else self.state.setdefault("zones", {}).setdefault(zone, {})
        self.plan.setdefault("sent", {})
        self.plan.setdefault("open", {})
        grid = z if "cols" in z else self.plan.get("grid") or {}
        self.x0, self.y0, self.cols, self.rows = (grid.get(k) for k in ("x0", "y0", "cols", "rows"))
        self.base = z.get("base")           # our base's cell in the zone, where it is known ...
        if self.auto:
            self.base = None                # (... which the generic run finds on the map itself: find_base)
        self.title = None                   # the zone's number in the title over the map, cut when the zone was opened

    # ------------------------------------------------------------------ 幻想币: with few of them the fleets only sit in mines
    def count_coins(self):
        """幻想币 as 星际背包 shows them: its button at the map page's left side, the count under the
        coin's picture (ZoneExplore.read_coins: the reader of the old map's 仓库 reads this page
        too, every count of jx's page of 2026-12-31), the page closed by its 点击空白处关闭. Kept
        in self.coins, and returned; None when the page did not open or the count is not read
        (said, with a picture kept): the run then buys as it did before it knew of coins, and
        takes a purchase that fails for none left."""
        page = lambda gs: self.zs_top("ZZsBagTitle", gs, SM["bag_title"])
        self.coins = None
        if not self.tap_to(SM["bag"], "星际背包", page, frm=self.on_zone, wait=PAGE_WAIT):
            log("星际背包 did not open: 幻想币 are not counted on this visit")
            self.save_debug("zs_odd")
        else:
            self.coins = self.read_coins()
            if self.coins is None:
                self.save_debug("zs_odd")
            else:
                log(f"幻想币 {self.coins}" + (f": fewer than {LOW_COINS}, the fleets only sit in mines (no fog is opened, no ship fought, nothing bought)"
                                            if self.coins < LOW_COINS else ""))
        if not self.on_zone(self.look()[1]):
            self.tap_to(SM["bag_blank"], "点击空白处关闭 (星际背包)", self.on_zone, frm=page, taps=2)
        return self.coins

    def low(self):
        """Fewer 幻想币 than LOW_COINS, as far as they are known: the fleets only sit in mines."""
        return self.coins is not None and self.coins < LOW_COINS

    def no_actions(self, what):
        """The game's prompt for 星际指令 is on the page and none are bought (few 幻想币, or the
        purchase failed): its 取消, and the visit ends here (self.short): the next one waits for
        one to grow back."""
        if self.buy_ask(self.look()[1]):
            self.click(*SM["buy_cancel"], 1.5, f"取消 (the prompt to buy 星际指令: {what})", force=True)
        self.short = True

    # ------------------------------------------------------------------ the mines (with few 幻想币 the fleets sit in them)
    def mine_marks(self, gs):
        """Where the mines stand on this capture of the plain map: the crossed swords at their
        top-left cell, in the part of the page that shows only map. (A mine that a player
        called up has that player's face there, and is none: it gives no points.) A mine half
        under fog shows its mark as long as that cell is open, and takes a tap there."""
        return [(p.x, p.y) for p in self.all_at("ZZsMineMark", gs, MINE_TH) if self.in_clear(p.x, p.y)]

    def note_mines(self, gs):
        """The mines on this capture of the plain map are noted by the cell of their mark (a view
        whose origin is not known notes none); one that is known is seen again."""
        if self.mines is None:
            self.mines = {}
        if self.origin is None or self.cols is None:
            return
        now = time.time()
        for x, y in self.mine_marks(gs):
            cell = (int((x - self.origin[0]) // CELL), int((y - self.origin[1]) // CELL))
            if not (0 <= cell[0] < self.cols and 0 <= cell[1] < self.rows):
                continue
            known = next((c for c in self.mines if abs(c[0] - cell[0]) <= 1 and abs(c[1] - cell[1]) <= 1), None)
            if known is None:
                self.mines[cell] = {"seen": now}
                log(f"A mine stands at about {(self.x0 + cell[0], self.y0 + cell[1])}")
            else:
                self.mines[known]["seen"] = now

    def walk(self, look):
        """The zone's whole map, view by view (drags and looks only): `look((color, gray))` at
        each; a look that returns True ends the walk. The view's origin is as the drags left
        it: not borne out. True when the walk was made to its end or ended by `look`; False
        when it was cut short (the corner not reached, a page that is not the map's, a stop)."""
        if self.origin is None and not self.anchor_view():
            return False
        rows = list(range(12, self.rows, 18))
        for i, r in enumerate(rows):
            cols = list(range(5, self.cols, 16))
            for c in (cols if i % 2 == 0 else cols[::-1]):
                if self.stop_requested:
                    return False
                self.bring(c, r, exact=True)
                seen = self.plain_map()
                if seen is None:
                    return False
                self.frame_view(seen)
                if look(seen):
                    return True
        return True

    def scan_mines(self):
        """The zone's whole map is walked (walk) and the mines in sight are noted. True when the
        walk was made to its end."""
        if self.mines is None:
            self.mines = {}
        # (a walk that is cut short, by a page that is not the map's or a stop, is made again soon: not counted as made)
        self.mine_scan = time.time() - MINE_SCAN + MINE_RETRY
        before, drags = len(self.mines), self.drags
        if not self.walk(lambda seen: self.note_mines(seen[1])):
            return False
        self.mine_scan = time.time()
        log(f"The map of {self.name} was walked for mines ({self.drags - drags} drags): {len(self.mines) - before} new, {len(self.mines)} known")
        return True

    def find_base(self):
        """Our own base's cell on the zone's map, by its marker (the green pin in its cell): looked
        for where the plan remembers it, then by a walk of the whole map. None when it is not
        on this map: it stands in another zone, or it is on its way here (a base that moves
        lands after a while). False when the map could not be gone through, or when the banner
        of a tracked task lay over the map's first rows on the walk and the base was not seen:
        it may stand under it (said in the log). The cell is kept in the zone's plan; it comes
        from a view that is not borne out, and may be a cell off: it only says which blocks
        are near. A generic run that has just read the base's zone from the galaxy's page goes
        by the cell the plan remembers when the marker was seen there less than BASE_TRUST ago
        and is out of sight now (base_guess: looked for again on every visit until it is seen)."""
        found, hidden = [], [False]
        def look(seen):
            for p in self.all_at("ZZsOwnBase", seen[1], BASE_TH):
                cell = (int((p.x - self.origin[0]) // CELL), int((p.y - self.origin[1]) // CELL))
                # (a match off the grid is none: the walk goes on for the base)
                if self.in_clear(p.x, p.y) and 0 <= cell[0] < self.cols and 0 <= cell[1] < self.rows:
                    found.append(cell)
            if self.banner and self.origin[1] > ORIGIN_TL[1] - 2 * CELL:
                hidden[0] = True            # (the map's first rows are on the page, and the banner lies over their middle)
            self.note_mines(seen[1])        # (the walk's views are looked at for the mines as well)
            return bool(found)
        known, whole = self.plan.get("base"), True
        # (the galaxy's page has just said that our base stands in this zone, and its marker was seen at the cell the
        # plan remembers not long ago: a marker out of sight there is hidden, not gone. jx, 2027-01-01 14:41: three
        # fleets on their way home, whose lines all end on the base, and the visit opened nothing for want of it. A
        # base that left the zone has its cell dropped when the galaxy's page says so: find_zone)
        trusted = bool(known) and self.auto and self.zone_sure and time.time() - self.plan.get("base_seen", 0) < BASE_TRUST
        if known and self.origin is not None and self.bring(*known) is not None:
            seen = self.plain_map()
            if seen is not None:
                look(seen)
        if not found and not trusted:
            whole = self.walk(look)
        self.base_guess = not found and trusted
        if not found:
            if trusted:
                log(f"Our base's marker is not seen where it stood on the map of {self.name} (the lines of fleets on their way home end on it); it "
                    f"stands in this zone by the galaxy's page, and that cell is gone by until the marker is seen again")
                return tuple(known)
            if whole and hidden[0]:
                log(f"The first rows of {self.name}'s map lie under the banner of the task that is tracked (任务榜) and were not read: if our base "
                    f"stands there it is not seen; with the task done, or another one tracked, it is")
                return False
            if whole:
                self.plan.pop("base", None)
                self.plan.pop("base_seen", None)
            return None if whole else False
        cell = found[0]
        self.plan["base"], self.plan["base_seen"] = list(cell), time.time()
        save_state(self.state)
        return cell

    def mine_popup(self, gs):
        """Where 前往 of a mine's popup is: 前往 as the top thing of the page, with 河矿脉- of the
        mine's name (基础星河矿脉-星域币, 中型星河矿脉-..., 超大星河矿脉-原石) left of it and above
        (popup_name). None for another thing's popup, or none."""
        go = self.at("ZZsShipGo", gs, LABEL_TH)
        if go is None or self.brightness("ZZsShipGo", gs, go) < BRIGHT:
            return None
        return go if self.popup_name(gs, go) is not None else None

    def popup_name(self, gs, go):
        """Where 河矿脉- of the mine's name stands in the popup whose 前往 is at `go`, or None."""
        x1, x2, y1, y2 = SM["mine_name"]
        # (the name is drawn over the map, which shows through: a lower score will do at its own place)
        return next((n for n in self.all_at("ZZsMineName", gs, 0.8) if x1 <= n.x - go.x <= x2 and y1 <= n.y - go.y <= y2), None)

    def mine_left(self, color, name):
        """Seconds the mine of the open popup is still there (its 存在时间, hours:minutes:seconds),
        by 河矿脉- of the popup's name at `name` (popup_name); None when the line is not read."""
        if name is None:
            return None
        dx1, dx2, dy1, dy2 = SM["mine_clock"]
        k = self.sft
        x1, y1, x2, y2 = (max(int(v * k), 0) for v in (name.x + dx1, name.y + dy1, name.x + dx2, name.y + dy2))
        part = np.ascontiguousarray(color[y1:y2, x1:x2, :3])
        if part.size == 0:
            return None
        part = cv2.resize(part, None, fx=CLOCK_SCALE, fy=CLOCK_SCALE, interpolation=cv2.INTER_LINEAR)
        m = re.fullmatch(r"(\d\d)\?(\d\d)\?(\d\d)", read_glyphs(box_glyphs(part, (0, 0, part.shape[1], part.shape[0]), 1), self.sheet))
        return None if m is None else int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3))

    def mine_page(self, gs):
        """A mine's page as the top thing: 星河矿脉 of its title at its place."""
        return self.zs_top("ZZsMineTitle", gs, SM["mine_title"])

    def mine_kind(self, gs):
        """What the mine of the open page gives: "core" (星核), "xyb" (星域币), or None when the
        picture after 每开采N点可获得 is neither (骰子 and the rest: no picture of them yet). The
        number has four digits on the pages that were seen; the picture is looked for by where
        the line's 点可获得 stands."""
        c = self.at_place("ZZsMineGain", gs, SM["mine_gain"], slack=30.0)
        if c is None:
            return None
        at = (c.x + SM["mine_icon_dx"], c.y)
        return next((kind for kind, key in (("core", "ZZsResCore"), ("xyb", "ZZsResXyb")) if self.at_place(key, gs, at, th=0.9, slack=4.0) is not None), None)

    def back_rows(self, seats, dy=0.0):
        """The seats of a mine's page in the order they are gone to: row by row from the grid's
        second row on, those of its first row last. The user, 2027-01-02: "一般如果是大矿那种5x5的，
        去第二排以后得" (no reason given, and the sentence may be cut off: taken as "the second row
        and the later ones", with the first row the last choice, not a forbidden one, until the
        user says). Only a mine of twenty-five has seats in the first row: a 大型 one of fifteen
        has its first and fifth rows barred, one of six or nine sits in the grid's middle.
        `dy`: how far under its seat's middle each point stands."""
        row = lambda s: self.seat_row(s, dy)
        return sorted(seats, key=lambda s: (row(s) <= 1, row(s), s[0]))

    def seat_row(self, seat, dy=0.0):
        """The row of the mine page's grid that `seat` stands in: 1, the top one, to 5. `dy`: how
        far under its seat's middle the point stands."""
        return int(round((seat[1] - dy - SM["seat_first"][1]) / SM["seat_step"])) + 1

    def barred(self, gs, col, row):
        """The place at column `col`, row `row` (1 to 5 each) of the open mine page's grid is no
        seat: the crossed circle stands there."""
        (fx, fy), step = SM["seat_first"], SM["seat_step"]
        return self.at_place("ZZsSeatBarred", gs, (fx + (col - 1) * step, fy + (row - 1) * step + SM["seat_barred"]), th=BARRED_TH, slack=6.0) is not None

    def seat_col(self, seat):
        """The column of the mine page's grid that `seat` stands in: 1, the left one, to 5."""
        return int(round((seat[0] - SM["seat_first"][0]) / SM["seat_step"])) + 1

    def big_mine(self, gs, free=(), held=()):
        """The open page is a big mine's: it has seats in the outer ring of its grid. A 大型 one
        has fifteen (rows two to four, all five columns), a 超大 twenty-five; a 基础 (six) and a
        中型 (nine) have theirs in the three middle columns. Told by what is seen, not by what
        is missing: a seat that is known (`free`: where mine_seats has them tapped; `held`:
        mine_holders) in an outer column or row is one (no 超大 page was seen from inside: a
        place of it may be barred for all that is known). Without one (those seats may all be
        our own army's, which neither list has): a crossed circle at an end of the second row
        says a small mine; none at either end, and the circle seen in the first or the fifth
        row, a 大型 one. A page that shows no circle anywhere tells nothing (the capture may
        not be one the circle is read on): not taken for a big mine, so that every holder is
        fought as before."""
        ring = lambda s, dy=0.0: self.seat_col(s) in (1, 5) or self.seat_row(s, dy) in (1, 5)
        if any(ring(s, SM["mine_free_dy"] + SM["mine_seat_dy"]) for s in free) or any(ring(s) for s in held):
            return True
        if self.barred(gs, 1, 2) or self.barred(gs, 5, 2):
            return False
        return any(self.barred(gs, col, row) for row in (1, 5) for col in range(1, 6))

    def fought_for(self, gs, held, free=()):
        """Of the seats of the open mine page that another holds (mine_holders), those a fleet
        fights for. The user, 2027-01-02: "大矿抢的打是按3排以后": in a big mine (big_mine) only the
        ones from the grid's third row on (FIGHT_ROW), row by row; the holders of its first two
        rows are left alone. The rows are the page's own five, the barred ones counted (a 大型
        mine's seats are its rows two to four: its third and fourth are fought for). No reason
        was given, and "only" is my reading of 按: a holder up there is not the last choice, it
        is none. In a mine of six or nine every holder is one, as before. `free`: the page's
        free seats (mine_seats), for telling a big mine."""
        return [s for s in held if self.seat_row(s) >= FIGHT_ROW] if held and self.big_mine(gs, free, held) else list(held)

    def mine_seats(self, gs):
        """Where the free seats of the open mine page are tapped: on the plus over each 可派舰队,
        row by row, the grid's first row last (back_rows). A seat with a guard (军团哨舰, 联盟哨舰)
        or a fleet is none (mine_holders)."""
        x1, y1, x2, y2 = SM["mine_seats"]
        free = [(p.x, p.y + SM["mine_seat_dy"]) for p in self.all_at("ZZsMineFree", gs, 0.9) if x1 <= p.x <= x2 and y1 <= p.y <= y2]
        return self.back_rows(free, SM["mine_free_dy"] + SM["mine_seat_dy"])

    def mine_holders(self, gs, color=None):
        """The seats of the open mine page that another holds. A guard (军团哨舰, 联盟哨舰): by
        战力: of the label under it. A player of another army (with `color`, the page's capture):
        by the red of the name under the seat (enemy_seats): its label names the army, 铸星
        297.76万, not 战力:. A fleet of our own shows what it mines a minute, a player of our own
        army a green name and 本军: neither is one. Where each is tapped, row by row, the grid's
        first row last (back_rows). Which of them a fleet fights for: fought_for."""
        x1, y1, x2, y2 = SM["seat_grid"]
        dx, dy = SM["seat_held"]
        held = [(p.x + dx, p.y + dy) for p in self.all_at("ZZsSeatPower", gs, 0.85)]
        held = [(x, y) for x, y in held if x1 <= x <= x2 and y1 <= y <= y2]
        for x, y in (self.enemy_seats(color) if color is not None else ()):
            if not any(abs(x - a) < 20 and abs(y - b) < 20 for a, b in held):
                held.append((x, y))
        return self.back_rows(held)

    def enemy_seats(self, color):
        """The seats of the open mine page that a player of another army holds (the user,
        2027-01-01: "如果有人抢，比我船小的直接打"; jx the same night: a mine whose six seats were all
        held by players of 铸星, each smaller than any fleet of ours, passed for one with nobody
        to fight): the name under such a seat is red (ENEMY_NAME, ENEMY_RED), at the seat's fixed
        place in the grid of five by five."""
        k, seats = self.sft, []
        (fx, fy), step, (down, wide, high) = SM["seat_first"], SM["seat_step"], SM["seat_name"]
        (g1, g2), (b1, b2) = ENEMY_RED
        for j in range(5):
            for i in range(5):
                x, y = fx + i * step, fy + j * step
                band = color[int((y + down - high) * k):int((y + down + high) * k), int((x - wide) * k):int((x + wide) * k), :3].astype(float)
                r, g, b = band[..., 0], band[..., 1], band[..., 2]
                red = (r >= 140) & (g >= g1 * r) & (g <= g2 * r) & (b >= b1 * r) & (b <= b2 * r)
                if int(red.sum()) >= ENEMY_NAME * (k / 2.0) ** 2:
                    seats.append((x, y))
        return seats

    def seat_button(self, color, seat):
        """袭击 stands under the seat at `seat` (the tap on a held seat brought it): by its teal."""
        dx1, dy1, dx2, dy2 = SM["seat_teal"]
        k, x, y = self.sft, seat[0], seat[1] + SM["seat_attack"]
        part = color[int((y + dy1) * k):int((y + dy2) * k), int((x + dx1) * k):int((x + dx2) * k), :3]
        if part.size == 0:
            return False
        r, g, b = (float(v) for v in part.reshape(-1, 3).mean(0))
        return g > 100 and r < 70 and g - r > 60

    def take_seat(self, fleet, seat, x, y):
        """With a mine's page open: `fleet` fights the holder of the seat at `seat` for it (the
        user, 2027-01-01: "如果有人抢，比我船小的直接打"): the seat, 袭击 under it, and from the
        holder's page (抢夺采集点) on as a ship is fought (strike): only where 战斗预估 says 大胜,
        which is the game's own word for a holder smaller than the fleet. True when the fleet
        is under way; "weak" when the forecast is no 大胜; "none" when the seat shows no 袭击 (a
        fleet of our own army is not fought) or its holder's page did not come; "again",
        "fleet" and False as strike. (x, y): the mine's place on the map, for the way back."""
        shown = lambda g: self.mine_page(g) and self.seat_button(self.shot()[0], seat)
        page = lambda g: self.zs_top("ZZsShipAttack", g, SM["ship_attack"])
        if not self.tap_to(seat, "a held seat (for its 袭击)", shown, frm=self.mine_page):
            log("No 袭击 came under the held seat: its holder is not fought")
            return "none"
        if not self.tap_to((seat[0], seat[1] + SM["seat_attack"]), "袭击 (under the held seat)", page, frm=shown, wait=PAGE_WAIT):
            log("The holder's page (抢夺采集点) did not open after 袭击")
            self.save_debug("zs_odd")
            return "none"
        return self.strike(fleet, x, y, "a seat's holder", landed=self.mine_page)

    def seat_fight(self, cell, fleet):
        """With the page of the mine noted by `cell` open and no seat free: `fleet` fights for a
        seat that another holds (take_seat). What was found of a holder is kept with the mine,
        each with its time: one whose forecast was no 大胜 is not tried again by this fleet or a
        smaller one (a fleet's number is its rank: fleet 1 is the strongest) for MINE_FULL, one
        that showed no 袭击 by none for as long, and one a fleet of ours set out for by none for
        SEAT_HOLD. True: the fleet is under way. "next": that holder was none to fight, or
        星际指令 were bought meanwhile, and a holder is left to try (the map is plain again: the
        mine is opened anew). "fleet": it is this fleet that cannot go. None: no holder is left
        for this fleet, or SEAT_TRIES of them were no 大胜: the mine rests. False: the fight did
        not come about, and nothing is known of the holder."""
        mine, now = self.mines[cell], time.time()
        keep = {"weak": MINE_FULL, "none": MINE_FULL, "ours": SEAT_HOLD}
        found = mine["found"] = [e for e in mine.get("found", ()) if now - e["at"] < keep[e["what"]]]
        bars = lambda e: e["what"] != "weak" or e["fleet"] <= fleet
        near = lambda s, e: abs(s[0] - e["seat"][0]) < 20 and abs(s[1] - e["seat"][1]) < 20
        left = lambda: [s for s in mine.get("held", ()) if not any(bars(e) and near(s, e) for e in found)]
        lost = lambda: sum(1 for e in found if e["what"] == "weak" and e["fleet"] <= fleet)
        seats = left()
        if not seats or lost() >= SEAT_TRIES:
            return None
        took = self.take_seat(fleet, seats[0], *mine.get("at", PREFER))
        if took is True or took in ("weak", "none"):
            found.append({"seat": seats[0], "fleet": fleet, "what": "ours" if took is True else took, "at": time.time()})
        if took in ("weak", "none"):
            return "next" if left() and lost() < SEAT_TRIES else None
        return "next" if took == "again" else took

    def find_mine(self, cell):
        """Where the mark of the mine noted by `cell` stands on the plain map as it is now: the
        one nearest to the cell's place, within MINE_NEAR. None when there is none; False when
        the page is not the plain map."""
        page = self.plain_map()
        if page is None:
            return False
        x0, y0 = self.spot(*cell)
        here = [p for p in self.mine_marks(page[1]) if abs(p[0] - x0) <= MINE_NEAR and abs(p[1] - y0) <= MINE_NEAR]
        return min(here, key=lambda p: abs(p[0] - x0) + abs(p[1] - y0)) if here else None

    def open_mine(self, cell):
        """The page of the mine noted by `cell` is opened: the mine found by sight, its mark
        tapped, 前往 of its popup (only a mine's: mine_popup). The mark is tapped as it stands
        only in the part of the page where the popup fits (MINE_TAP); from elsewhere, or with no
        mark in sight near the cell's place, the cell is brought to the page's middle first.
        With the page open: (what it gives, the free seats' places, the seconds it is still
        there or None), all noted with the mine. None when the mine is gone: no mark near its
        cell once that was brought in (forgotten), or a thing whose popup shows no mine's name
        (left alone for MINE_OTHER); False when a page did not come (the map is plain again as
        far as leave_ship gets). After it the view counts as not borne out."""
        mine = self.mines[cell]
        fits = lambda p: MINE_TAP[0] <= p[0] <= MINE_TAP[2] and MINE_TAP[1] <= p[1] <= MINE_TAP[3]
        if self.origin is None and not self.anchor_view():
            return False
        at = self.find_mine(cell)
        if at is False:
            return False
        brought = False
        if not at or not fits(at):
            if self.bring(*cell, exact=True) is None:
                return False                # (its cell did not come into view: not forgotten for that)
            brought = True
            at = self.find_mine(cell)
            if not at:
                if at is None:
                    log(f"The mine noted at about {(self.x0 + cell[0], self.y0 + cell[1])} is not there any more")
                    self.mines.pop(cell, None)
                return at
        x, y = at
        self.verified = False
        for again in (False, True):
            self.click(x, y, 1.0, "a mine", force=True)
            color, gs = self.wait_plain(lambda g: self.mine_popup(g) is not None, 3.0)
            go = self.mine_popup(gs)
            if go is not None or again or brought or not self.all_at("ZZsMineName", gs, 0.8):
                break
            # (a mine's name and no 前往 with it: MINE_TAP is a small mine's measure, and a big one's popup reaches
            # some 85 px farther right, under the page's right side or beyond it. From the page's middle it fits:
            # jx, 2027-01-01, a 超大's mark at x 185 to 193, 前往 at 397 to 403)
            log("The mine's popup shows its name and no 前往 (a big mine's reaches farther right): brought to the page's middle and tapped again")
            self.leave_ship(x, y)
            at = self.find_mine(cell) if self.bring(*cell, exact=True) is not None else False
            if not at:
                return False
            x, y = at
        if go is None:
            popup = self.at_place("ZZsBarShop", gs, DT["zs_bar_shop"]) is not None and not self.on_zone(gs) and not self.offer(gs)
            other = popup and not self.all_at("ZZsMineName", gs, 0.8)
            log(f"The thing with the crossed swords shows no mine's name in its popup (星河矿脉): left alone for {MINE_OTHER // 60} min" if other else
                "The mine's popup is not seen after the tap")
            if not self.on_zone(gs):
                # (a thing with the mines' mark that is no mine may be the 船坞工坊 nobody has seen yet: kept under a
                # name of its own, so that the pictures of other oddities do not push it out)
                if other:
                    self.save_debug("zs_not_mine")
                else:
                    self.save_debug("zs_odd")
            self.leave_ship(x, y)
            if other:
                # (not forgotten: its mark would have it noted anew on the next view, and tapped again)
                mine["full"] = time.time() + MINE_OTHER
                return None
            return False
        left = self.mine_left(color, self.popup_name(gs, go))
        if left is not None:
            mine["gone"] = time.time() + left
        if not self.tap_to((go.x, go.y), "前往 (a mine)", self.mine_page, frm=lambda g: self.mine_popup(g) is not None, wait=PAGE_WAIT):
            log("The mine's page did not open after 前往")
            self.save_debug("zs_odd")
            self.leave_ship(x, y)
            return False
        color, gs = self.look()
        kind, seats = self.mine_kind(gs), self.mine_seats(gs)
        held = self.mine_holders(gs, color)
        mine["held"] = self.fought_for(gs, held, seats)
        if not seats and len(mine["held"]) < len(held):
            log(f"A big mine without a free seat: the {len(held) - len(mine['held'])} held of its first {FIGHT_ROW - 1} rows are not fought for "
                f"(a seat is fought for from row {FIGHT_ROW} on), {len(mine['held'])} are left to try")
        if kind is None and not self.kind_kept:
            self.kind_kept = True           # (a resource without a picture: kept for one to be made of it)
            log("This mine's resource is not one that is known by its picture (see the kept picture zs_mine_kind)")
            self.save_debug("zs_mine_kind")
        mine["kind"], mine["at"] = kind, (x, y)
        if not seats:
            if not mine["held"]:
                mine["full"] = time.time() + MINE_FULL
            self.save_debug("zs_mine_full")     # (kept: the seats are looked for where a mine of six or nine has them, and a
                                                # 超大, 人数 3/25 on jx, was never seen from inside)
        return kind, seats, left

    def seat_orders(self):
        """The game's prompt for 星际指令 is on the page, in a seat's way. With few 幻想币 none are
        bought (the fleets sit in mines because the coins are few): 取消, and the visit ends
        (self.short); False. With coins enough (a 船坞工坊 is gone to before the fog:
        workshop_first) five are bought as for an exploration: "again", the seat is the
        caller's to go to anew, from the map (what the purchase leaves on the page is the
        caller's to leave). A purchase that fails is taken for no coins left, as in send; a
        prompt that does not name the known price is not answered, and ends the run. A dry run
        buys nothing either: 取消, as with few coins."""
        if self.low() or self.dry_run:
            self.no_actions("a dry run buys nothing" if self.dry_run else "none are bought for a mine")
            return False
        if not self.buy_ask(self.look()[1], exact=True):
            log("The prompt to buy 星际指令 (for a seat) does not name 150 幻想币 for five: nothing is bought")
            self.save_debug("zs_odd")
            self.blocked = "the price of 星际指令 is not the one that is known (see the kept picture zs_odd)"
            return False
        if self.buy_actions():
            return "again"
        self.coins = 0                      # (as in send: a purchase that fails says that the coins are gone)
        self.no_actions("the purchase failed: taken for no 幻想币 left")
        return False

    def sit(self, fleet, seat):
        """With a mine's page open: `fleet` is sent into the free seat at `seat`: the seat, the
        fleet's card in 派遣舰队. True when the fleet is under way on the plain map (one 星际指令;
        the page closes by itself). With none left the game asks whether to buy (seat_orders):
        with few 幻想币 none are bought, 取消, and the visit ends (self.short); with coins enough
        five are bought, and the seat is the caller's to go to anew ("again"). False when
        nothing was bought, and when a page did not come; "fleet" when it is this fleet that
        could not be sent (no 能量 line on its card, or it is not seen under way after the
        card's tap): another one may be."""
        listed = lambda g: self.zs_top("ZZsListTitle", g, SM["list_title"])
        card_y = SM["card_energy"][1] + fleet * SM["card_dy"]
        ready = lambda g: listed(g) and self.at_place("ZZsCardEnergy", g, (SM["card_energy"][0], card_y)) is not None
        gone = lambda g: self.on_zone(g) and fleet not in self.idle_fleets(g)
        if not self.tap_to(seat, "a free seat (可派舰队)", lambda g: listed(g) or self.buy_ask(g), frm=self.mine_page):
            log("派遣舰队 did not open after the free seat")
            return False
        gs = self.look()[1]
        if self.buy_ask(gs):
            return self.seat_orders()
        if not ready(gs):
            log(f"Fleet {fleet + 1} is not idle in 派遣舰队: it is not sent to the mine")
            return "fleet"
        if self.dry_run:
            log(f"[DRY] fleet {fleet + 1} would be sent into the mine's free seat")
            return False
        self.tap_to((SM["card"][0], card_y), f"fleet {fleet + 1} (to the mine)", lambda g: gone(g) or self.buy_ask(g) or self.offer(g), frm=ready, taps=1,
                    wait=PAGE_WAIT)
        gs = self.look()[1]
        if self.offer(gs):
            self.close_offer(gs)
            gs = self.wait_plain(gone, 4.0)[1]
        if self.buy_ask(gs):
            return self.seat_orders()
        if not gone(gs):
            log(f"Fleet {fleet + 1} is not seen under way after its card was tapped")
            self.save_debug("zs_odd")
            return "fleet"
        return True

    def mine_zone(self, idle, least=None, sure=False, only=None):
        """The idle fleets are sent to sit in the mines of the zone whose map is open, as far as
        those have seats: (how many went, the zone has no more to give). The second is True
        only when the map could be gone through (its corner reached, a walk that was due made
        to its end) and no mine is left that could still be opened: a fleet that stays idle for
        another reason is no reason to look elsewhere. `sure`: a mine whose time left is not
        read is not sat in (for a mine a long way off). The mines are those noted on the views the run has
        passed, and the whole map is walked for them when none of them has a seat (scan_mines,
        MINE_SCAN apart). A mine whose resource is not known yet is looked at first (and sat in
        at once when no other mine can be better); then the fleets go to the best one that has
        a free seat and `least` seconds left (MINE_LEFT unless given; MINE_RANK: 星核, 骰子, any
        other), seat by seat:
        the page is opened anew for each fleet, it closes with the dispatch. A mine that could
        not be opened twice rests MINE_FULL. `only`: nothing but the things of that kind are
        sat in (a 船坞工坊, in a round that has the coins for fog: workshop_first): the map is not
        walked, a thing that was not looked at yet is looked at for what it is, and one that
        is of another kind is left with its page closed."""
        now, least = time.time(), MINE_LEFT if least is None else least
        # (a 船坞工坊 is not forgotten for not being seen: the run goes on for it with every block open, when no view is
        # passed any more. It is forgotten when its mark is not where it stood: open_mine)
        self.mines = {c: m for c, m in (self.mines or {}).items()
                      if (now - m["seen"] < MINE_KEEP or m.get("kind") == WORKSHOP) and m.get("gone", now + 1) > now}
        open_ = lambda m: m.get("full", 0) <= time.time() and m.get("gone", float("inf")) - time.time() >= least
        if self.origin is None and not self.anchor_view():
            log("The map could not be dragged to its top-left corner: no mine is gone to on this round")
            return 0, False
        walked = True
        if only is None and not any(open_(m) for m in self.mines.values()) and now - self.mine_scan >= MINE_SCAN:
            walked = self.scan_mines()
        rank = lambda c: MINE_RANK.get(self.mines[c].get("kind"), len(MINE_RANK))
        short = lambda c: self.mines[c].get("gone", float("inf")) - time.time() < MINE_SHORT
        far = lambda c: 0 if self.base is None else (c[0] - self.base[0]) ** 2 + (c[1] - self.base[1]) ** 2
        sent, fresh = 0, set()
        for phase in ("look", "sit"):
            cells = [c for c in self.mines if open_(self.mines[c]) and ("kind" not in self.mines[c]) == (phase == "look")
                     and (only is None or self.mines[c].get("kind", only) == only)]
            for cell in sorted(cells, key=lambda c: (short(c), rank(c), far(c))):
                while idle and cell in self.mines and open_(self.mines[cell]) and not (self.short or self.stop_requested or self.blocked):
                    got = self.open_mine(cell)
                    if not got:
                        mine = self.mines.get(cell)
                        if got is False and mine is not None:
                            mine["miss"] = mine.get("miss", 0) + 1
                            if mine["miss"] >= 2:   # (its cell cannot be brought in, or its page does not come: not on every round)
                                mine["miss"], mine["full"] = 0, time.time() + MINE_FULL
                        break
                    kind, seats, left = got
                    name = (self.x0 + cell[0], self.y0 + cell[1])
                    took = False
                    # (another mine that may be better: one that is not looked at yet, or one known to give more, or to
                    # last where this one is gone soon)
                    better = only is None and any(c != cell and open_(m) and ("kind" not in m or (short(c), rank(c)) < (short(cell), rank(cell)))
                                                  for c, m in self.mines.items())
                    thing = "船坞工坊" if kind == WORKSHOP else "mine"
                    if only is not None and kind != only:
                        pass                # (looked at for what it is, and it is no such thing: nobody sits there on this call)
                    elif left is not None and left < least:
                        log(f"The mine at about {name} is gone in {left // 60} min: not worth a 星际指令" + (" and the way from another zone" if sure else ""))
                    elif left is None and sure:
                        log(f"The mine at about {name}: its time left is not read; no fleet is sent that far for it (looked at again in {MINE_FULL // 60} min)")
                        self.mines[cell]["full"] = time.time() + MINE_FULL
                    elif not seats and not self.mines[cell].get("held"):
                        log(f"The mine at about {name} has no free seat: looked at again in {MINE_FULL // 60} min")
                    elif phase == "look" and better:
                        pass                # (decided once all are known: the fleets go to the best one first)
                    elif not seats:
                        # (every seat is held: the user, 2027-01-01, "如果有人抢，比我船小的直接打". A holder the fleet
                        # clearly beats is fought for its seat; the strongest idle fleet goes first)
                        fleet = idle[0]
                        took = False if self.dry_run else self.seat_fight(cell, fleet)
                        if took is True:
                            idle.pop(0)
                            sent += 1
                            log(f"Fleet {fleet + 1} is under way to fight for a seat of the {thing} at about {name} of {self.name} "
                                f"({kind or 'a resource not known by its picture'}" + ("" if left is None else f", {left // 60} min left") + ")")
                        elif took == "fleet":
                            idle.pop(0)     # (as at a free seat: the next fleet is tried at the same mine)
                            self.skip_fleets.add(fleet)
                        elif took is None and cell in self.mines:
                            log(f"The mine at about {name} has no free seat and no holder that fleet {fleet + 1} fights: looked at again in "
                                f"{MINE_FULL // 60} min")
                            self.mines[cell]["full"] = time.time() + MINE_FULL
                    else:
                        fleet = idle[0]
                        took = self.sit(fleet, seats[0])
                        if took is True:
                            idle.pop(0)
                            sent += 1
                            log(f"Fleet {fleet + 1} is under way to sit in the {thing} at about {name} of {self.name} ({kind or 'a resource not known by its picture'}"
                                + ("" if left is None else f", {left // 60} min left") + ")")
                        elif took == "fleet":
                            idle.pop(0)     # (this fleet cannot be sent: the next one is tried at the same mine, and
                            self.skip_fleets.add(fleet)     # this one not again on this visit)
                    if took is not True:
                        self.leave_ship(*self.mines.get(cell, {}).get("at", PREFER))
                        if took == "again" and cell not in fresh:
                            fresh.add(cell)     # (星际指令 were bought for this seat: the thing is opened anew, once)
                            continue
                        if took not in ("fleet", "next"):
                            break
        return sent, bool(walked) and not any(open_(m) for m in self.mines.values())

    def workshops(self):
        """The 船坞工坊 that are known on the zone's map (not gone by their time)."""
        now = time.time()
        return [c for c, m in (self.mines or {}).items() if m.get("kind") == WORKSHOP and m.get("gone", now + 1) > now]

    def workshop_first(self, idle):
        """The user, 2027-01-01: "如果有工厂，提前排船坐". A 船坞工坊 on the zone's map is not left for
        the day the coins are few: in a round that has the coins for fog it comes before the
        fog and before the big yellow ships. Every idle fleet but the two that stay on fog
        (FOG_FLEETS: the user's measure for a round with few coins, "只留最小的两条船") goes to
        sit in it, the strongest first, as into a mine (mine_zone: a free seat, else a holder
        the fleet clearly beats), 星际指令 bought when none are left. A thing with the mines'
        mark that was not looked at yet is looked at for what it is, once, with its page closed
        again when it is a mine: the mines are the round with few coins's. How many fleets
        went, None when there was nothing to do (no page was touched); `idle` is left without
        those that went and those that could not be sent."""
        now = time.time()
        due = lambda m: (m.get("kind", WORKSHOP) == WORKSHOP and (now - m["seen"] < MINE_KEEP or "kind" in m) and m.get("full", 0) <= now
                         and m.get("gone", float("inf")) - now >= MINE_LEFT)
        crew = [f for f in idle if f not in FOG_FLEETS]
        if not crew or not any(due(m) for m in (self.mines or {}).values()):
            return None
        before = list(crew)
        sent = self.mine_zone(crew, only=WORKSHOP)[0]
        idle[:] = [f for f in idle if f not in before or f in crew]
        return sent

    def other_zones(self):
        """The other zones a mine may be looked for in: those whose map this script knows (the
        battlefield's, and a numbered zone's that an earlier run measured), the battlefield
        first. A zone that was never opened is fog all over, and shows no mine."""
        known = lambda z: "cols" in ZONES[z] or bool(self.state.get("zones", {}).get(z, {}).get("grid"))
        return [z for z in sorted(ZONES, key=lambda z: (z != "battle", z)) if z != self.zone and known(z)]

    def far_mines(self, idle):
        """The zone has no mine with a seat for the fleets that are still idle: the other zones
        are looked at, one after the other, and the fleets sent to sit there (the user,
        2027-01-01: "找矿要先本图，如果没有，看别的图"). Each such zone's map is opened from the
        galaxy's page, put to 50% as the own one is, and gone through as the own one (mine_zone),
        with more asked of a mine: the way from zone to zone is long, so an hour left
        (MINE_FAR_LEFT), read for sure. Not more often than MINE_FAR_AGAIN (MINE_RETRY after a
        look that did not get into any zone). The own zone's map is opened again in the end,
        its view not known. (how many fleets went, the own zone's map is on the page again)."""
        if time.time() - self.far_looked < MINE_FAR_AGAIN:
            return 0, True
        zones = self.other_zones()
        if not zones:
            return 0, True
        self.far_looked = time.time() - MINE_FAR_AGAIN + MINE_RETRY     # (until a zone was gone through: tried again soon)
        if self.far is None:
            self.far = {}
        home = (self.zone, self.base, self.mines, self.mine_scan)
        sent, away, back = 0, False, True
        try:
            for zone in zones:
                if not idle or self.short or self.stop_requested or self.blocked:
                    break
                self.set_zone(zone)
                self.origin, self.verified = None, False
                self.mines, self.mine_scan = self.far.get(zone, ({}, 0.0))
                log(f"No mine with a free seat in {ZONES[home[0]]['name']}: {self.name} is looked at")
                away = True
                if self.open_zone():
                    self.zs_zoom50()        # (the cells' places are those of a map at 50%, as on the own zone's)
                    sent += self.mine_zone(idle, MINE_FAR_LEFT, sure=True)[0]
                    self.far_looked = time.time()
                    if not self.on_zone(self.look()[1]):
                        self.leave_ship(*PREFER)    # (a page of that zone's that stayed open: left while the zone is the one in hand)
                self.far[zone] = (self.mines, self.mine_scan)
        finally:
            self.set_zone(home[0])
            self.base, self.mines, self.mine_scan = home[1:]
            self.origin, self.verified = None, False
            if away and not self.stop_requested:
                back = bool(self.open_zone()) and bool(self.zs_zoom50())
                if not back:
                    log(f"The map of {self.name} did not come back after the look at the other zones: this visit ends here")
            elif away:
                back = False                # (a stop: the way home is the run's)
        return sent, back

    def low_plan(self, idle, color):
        """A round with few 幻想币, in which nothing is bought: who does what with the 星际指令 that
        are there (read from the count at the page's top left on `color`, the capture of the
        plain map this round began with). The mines first: every idle fleet but the two kept
        for fog (FOG_FLEETS) goes to sit in one, a 星际指令 each. Of what is left then, FOG_TWO
        or more keep both fog fleets for fog; less keeps the weaker one alone, the last of the
        list, and only that one: with it away, wherever, the other does not open fog in its
        place (two would be out on fog then); none keeps none. A fog fleet that is not kept
        goes to a mine as well, as long as a 星际指令 stays for the one that is. A count that is
        not read keeps the one: the game's prompt says when there are none. Nobody is sent to
        a mine once the own zone's map is not on the page (the way back from another zone
        failed), nor on a stop. (the fleets kept for fog, how many went to mines); `idle` is
        left with the fleets that went nowhere."""
        got = read_actions(color, self.sft)
        have = None if got is None else got[0]
        small, big = [f for f in idle if f in FOG_FLEETS], [f for f in idle if f not in FOG_FLEETS]
        log(f"星际指令 {'not read' if have is None else have}; with few 幻想币 none are bought: fleets "
            f"{', '.join(str(f + 1) for f in big) or 'none'} to the mines, of {', '.join(str(f + 1) for f in small) or 'none'} as many for fog as they allow")
        mined = 0
        def to_mines(fleets):
            nonlocal mined, have
            if not fleets or self.short or have == 0 or self.astray or self.stop_requested or self.blocked:
                return
            self.mine_round(fleets)         # (it takes those it sent out of the list)
            mined += self.mined
            if have is not None:
                have = max(have - self.mined, 0)
        self.astray = False
        to_mines(big)
        keep = 0 if have == 0 or self.short or self.astray else 1 if have is None or have < FOG_TWO else 2
        fog = sorted(small, reverse=True) if keep == 2 else [f for f in small if keep and f == FOG_FLEETS[-1]]
        rest = [f for f in small if f not in fog]
        if rest and (have is None or have >= len(fog) + 1):
            to_mines(rest)
        idle[:] = [f for f in idle if f in big or f in rest]
        if have == 0 and idle and not self.short:
            # (fleets at home and not a 星际指令 for them: nothing can be sent before one has grown back)
            log("No 星际指令 is left and none are bought: the next visit comes when one has grown back")
            self.short = True
        return fog, mined

    def mine_round(self, idle, away=False):
        """A round with few 幻想币 (low): the idle fleets go to sit in mines, and nothing else is
        done with them: the mines of the zone first (mine_zone), and when that zone has no more
        to give and fleets are still idle, those of the other zones this script knows
        (far_mines; not in a dry run, which sends nobody and would walk them all). `away`: our
        base does not stand in this zone, so its mines are a long way off as well: an hour
        left, its time read for sure. "sent" or "none" as round(); "none" with the fleets
        counted as idle when the own zone's map did not come back, so that the visit ends by
        the way home."""
        sent, done = self.mine_zone(idle, MINE_FAR_LEFT, sure=True) if away else self.mine_zone(idle)
        back = True
        if done and idle and not (self.dry_run or self.short or self.stop_requested or self.blocked):
            more, back = self.far_mines(idle)
            sent += more
        self.mined, self.astray = sent, not back    # (for the one who shares the 星际指令 out: low_plan)
        if idle and not sent and not self.short:
            log(f"Fleets idle: {', '.join(str(k + 1) for k in idle)}; no mine with a free seat is known ({len(self.mines or {})} mine(s) noted in {self.name})")
        self.round_idle = len(idle) if back else max(len(idle), 1)
        return "sent" if sent and back else "none"

    # ------------------------------------------------------------------ energy and repair; the big yellow ships
    def fleet_energy(self, color, fleet, green=True):
        """The energy of `fleet` (0 to 4) in %, by the fill of its bar on top of the map page: how
        far its green reaches (the bar's digits lie over it: the last green of the row counts).
        A bar without that green (the fill of a fleet low on energy may be of another colour:
        none was seen yet; `green` False reads every bar so) is read by any strong colour
        inside the bar's frame that begins at its left end and ends alike on both rows. None
        when neither is there (a fleet under repair shows 维修中 and a countdown in the bar's
        place)."""
        x, k, ends, runs = SM["fleets_x"][fleet], self.sft, [], []
        for y in ENERGY_ROWS:
            row = color[int(y * k), int((x - 24) * k):int((x + 24) * k), :3].astype(int)
            cols = np.nonzero((row[:, 1] > 190) & (row[:, 0] < 110))[0]
            if len(cols) and green:
                ends.append(x - 24 + (cols.max() + 1) / k)
            a, b = int(round((24 + ENERGY_FROM) * k)), int(round((24 + ENERGY_FROM + ENERGY_LONG + 1.0) * k))
            strong = np.nonzero((row[a:b].max(1) > 150) & (row[a:b].max(1) - row[a:b].min(1) > 80))[0]
            if len(strong) and strong.min() <= 3 * k:
                runs.append(x + ENERGY_FROM + (strong.max() + 1) / k)
        if not ends and (len(runs) < len(ENERGY_ROWS) or max(runs) - min(runs) > 2.0):
            return None
        end = max(ends or runs)
        return float(max(0.0, min(100.0, (end - (x + ENERGY_FROM)) / ENERGY_LONG * 100.0)))

    def tab_chosen(self, color, fleet):
        """The tab of `fleet` on 我的舰队 is the chosen one: its rim is orange (249, 210, 124; the
        others: the panel's dark blue)."""
        y, half = SM["fleet_tab_mark"]
        x, k = SM["fleet_tabs"][fleet], self.sft
        r, g, b = color[int((y - 1.5) * k):int((y + 1.5) * k), int((x - half) * k):int((x + half) * k), :3].astype(float).reshape(-1, 3).mean(0)
        return r > 180 and r - b > 80

    def repair(self, fleet):
        """修理舰队 of `fleet`: 队伍 in the map page's bar, the fleet's tab on 我的舰队 (seen chosen),
        修理舰队 at the page's foot, 确认 of its prompt; 舰队修理中 stands there then, and the page
        is closed. It costs time only; the fleet cannot be sent meanwhile (维修中 in the bar on
        top). 立即修理, which takes 修理舰队's neighbour's place, is never tapped, nor 一键配队. True
        when the repair is on (by this, or already)."""
        page = lambda gs: self.zs_top("ZZsFleetsTitle", gs, SM["fleets_title"])
        if not self.tap_to(SM["fleets"], "队伍 (星际探险)", page, frm=self.on_zone, wait=PAGE_WAIT):
            log("我的舰队 did not open (队伍 of the map page's bar)")
            self.save_debug("zs_odd")
            return False
        chosen = lambda gs: page(gs) and self.tab_chosen(self.shot()[0], fleet)
        going = lambda gs: chosen(gs) and self.at_place("ZZsRepairing", gs, SM["repairing"]) is not None
        can = lambda gs: chosen(gs) and self.zs_top("ZZsRepair", gs, SM["repair"])
        ask = lambda gs: self.zs_top("ZZsRepairAsk", gs, SM["repair_ask"])
        on = False
        if not self.tap_to((SM["fleet_tabs"][fleet], SM["fleet_tab_y"]), f"舰队{fleet + 1} (我的舰队)", chosen, frm=page):
            log(f"我的舰队: the tab of fleet {fleet + 1} is not seen chosen; nothing is tapped on it")
        elif going(self.look()[1]):
            on = True
        elif self.dry_run:
            log(f"[DRY] 修理舰队 would be tapped for fleet {fleet + 1}")
        elif self.tap_to(SM["repair"], f"修理舰队 (fleet {fleet + 1})", ask, frm=can):
            on = self.tap_to(SM["repair_ok"], "确认 (是否确认修理舰队?)", going, frm=ask, wait=PAGE_WAIT)
            if not on:
                log(f"Fleet {fleet + 1}: 舰队修理中 is not seen after 确认")
                self.save_debug("zs_odd")
        else:
            log(f"Fleet {fleet + 1}: 修理舰队 brought no prompt (it is under way, or as it should be)")
        gs = self.look()[1]
        if ask(gs):                         # (a prompt that stayed: left by its 取消, never by a tap that would repair or not)
            self.click(*SM["repair_cancel"], 1.0, "取消 (是否确认修理舰队?)", force=True)
        self.tap_to(SM["fleets_blank"], "点击空白处关闭 (我的舰队)", self.on_zone, frm=page, taps=1)
        return bool(on)

    def mend(self, color, idle):
        """Every idle fleet with less energy than REPAIR_BELOW is sent to repair (the user:
        "血掉到60%以下自动修"). The fleets of `idle` that are left to send: one whose repair did
        not come about still opens blocks (that costs no energy), it only fights no ship."""
        left = []
        for fleet in idle:
            energy = self.fleet_energy(color, fleet)
            if energy is None and not self.energy_unread:
                # (an idle fleet has a bar: one that is not read is kept for a look, once a run)
                self.energy_unread = True
                log(f"Fleet {fleet + 1} is idle and its energy bar is not read: it is not repaired by this run (see the kept picture zs_odd)")
                self.save_debug("zs_odd")
            if energy is not None and energy < REPAIR_BELOW and not self.stop_requested:
                log(f"Fleet {fleet + 1} has {energy:.0f}% of its energy: under {REPAIR_BELOW:.0f}%, it is repaired")
                if self.repair(fleet) or self.dry_run:
                    continue                # (under repair: not sent on this visit)
            left.append(fleet)
        return left

    def yellow_ships(self, color):
        """Where the big yellow ships stand in the clear part of the page: the middles of the
        clusters of strong yellow that are a ship's size (SHIP_SIZE), not under the banner. A
        cluster that reaches the edge of that part is not measured whole (a mine's crystals,
        twice as wide, half outside it): none."""
        k = self.sft
        x1, y1, x2, y2 = (int(v * k) for v in CLEAR)
        part = color[y1:y2, x1:x2, :3].astype(int)
        r, b = part[..., 0], part[..., 2]
        mask = ((r > 200) & (part[..., 1] > 170) & (b < 90) & (r - b > 140)).astype(np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
        n, _, stats, _ = cv2.connectedComponentsWithStats(mask)
        out = []
        for i in range(1, n):
            px, py, pw, ph = (int(v) for v in stats[i][:4])
            if px <= 1 or py <= 1 or px + pw >= mask.shape[1] - 1 or py + ph >= mask.shape[0] - 1:
                continue
            x, y, w, h = px / k, py / k, pw / k, ph / k
            at = (CLEAR[0] + x + w / 2, CLEAR[1] + y + h / 2)
            if SHIP_SIZE[0] <= w <= SHIP_SIZE[1] and SHIP_SIZE[0] <= h <= SHIP_SIZE[1] and not self.under_banner(*at):
                out.append(at)
        return out

    def note_ships(self, color):
        """The big yellow ships on this capture of the plain map are noted by the cell under their
        middle (a view whose origin is not known notes none). Those in sight, as yellow_ships."""
        seen = self.yellow_ships(color)
        if self.ships is None:
            self.ships, self.ships_off = {}, {}
        if self.origin is not None and self.cols is not None:
            now = time.time()
            self.ships_off = {cell: t for cell, t in (self.ships_off or {}).items() if t > now}
            for x, y in seen:
                cell = (int((x - self.origin[0]) // CELL), int((y - self.origin[1]) // CELL))
                known = any(abs(cell[0] - c) <= 1 and abs(cell[1] - r) <= 1 for c, r in list(self.ships) + list(self.ships_off))
                if 0 <= cell[0] < self.cols and 0 <= cell[1] < self.rows and not known:
                    self.ships[cell] = 0
                    log(f"A big yellow ship stands at about {(self.x0 + cell[0], self.y0 + cell[1])}: noted for fleet {HUNT_FLEET + 1}")
        return seen

    def ship_popup(self, gs):
        """Where 前往 of the popup of a 远航哨舰 is: 前往 as the top thing of the page, with the
        end of the ship's name (…远航哨舰) in the popup's first line, left of it and above. None
        for another thing's popup (a mine, a chest, another kind of ship: not fought here), or
        none."""
        go = self.at("ZZsShipGo", gs, LABEL_TH)
        if go is None or self.brightness("ZZsShipGo", gs, go) < BRIGHT:
            return None
        name = self.at("ZZsShipFar", gs, LABEL_TH)
        x1, x2, y1, y2 = SM["ship_name"]
        return go if name is not None and x1 <= name.x - go.x <= x2 and y1 <= name.y - go.y <= y2 else None

    def leave_ship(self, x, y):
        """Back to the plain map from what an attack left open: 战斗预估 by its 取消, the list of
        fleets by the tap above it, the game's prompt for 星际指令 by its 取消, the ship's page by
        its 点击空白处关闭, a popup on the map by a tap on the map away from it. True on the map."""
        for _ in range(6):
            gs = self.look()[1]
            if self.on_zone(gs):
                return True
            if self.offer(gs):
                self.close_offer(gs)
            elif self.buy_ask(gs):
                self.click(*SM["buy_cancel"], 1.5, "取消 (the prompt to buy 星际指令: nothing is bought here)", force=True)
            elif self.zs_top("ZZsForecastGo", gs, SM["forecast_go"]):
                self.click(*SM["forecast_cancel"], 1.5, "取消 (战斗预估: no fight)", force=True)
            elif self.zs_top("ZZsListTitle", gs, SM["list_title"]):
                self.click(*SM["list_close"], 1.5, "above 派遣舰队 (closes it; no fleet is sent)", force=True)
            elif self.zs_top("ZZsShipAttack", gs, SM["ship_attack"]):
                self.click(*SM["ship_blank"], 1.5, "点击空白处关闭 (the ship's page)", force=True)
            elif self.mine_page(gs):
                self.click(*SM["mine_blank"], 1.5, "点击空白处关闭 (the mine's page)", force=True)
            elif self.at_place("ZZsBarShop", gs, DT["zs_bar_shop"]) is not None:
                self.click(*self.away_spot(x, y, clear=THING_CLEAR), 1.0, "the map (closes a thing's popup)", force=True)
            else:
                break
        return self.on_zone(self.look()[1])

    def fight_ship(self, x, y):
        """The big yellow ship whose middle is at (x, y) on the plain map is fought by the hunting
        fleet (not named attack: that is the dice button's place in WorldBoss, set on every way
        to the main page, and a method of that name is hidden by it: jx 2027-01-01, the first
        hunt on the phone ended in "'Point' object is not callable"): the ship, 前往 of its popup
        (only a 远航哨舰's: ship_popup), 袭击 at the foot of its
        page, the fleet's card in the list, and 袭击 of 战斗预估 where that says 大胜 (else 取消:
        no fight that is not a clear win). With no 星际指令 left the game asks whether to buy
        five: bought as for an exploration; the attack is the caller's to make anew then, with
        the ship found again by sight ("again": the map may have moved for the popup). True
        when the fleet is under way; "other" when a popup opened that is not such a ship's,
        "weak" when the forecast is no 大胜 (neither is gone to again for a while); False when
        the attack did not come about (a tap that opened nothing, a thing for sale or a page
        that is not known in the popup's place, a page that did not come). The map is plain
        again in each case, as far as leave_ship gets."""
        fleet = HUNT_FLEET
        self.click(x, y, 1.0, "a big yellow ship", force=True)
        gs = self.wait_plain(lambda g: self.ship_popup(g) is not None, 3.0)[1]
        go = self.ship_popup(gs)
        if go is None:
            if self.on_zone(gs):
                log("The tap on the big yellow ship opened nothing")
                return False
            # (another thing's popup: the map page under it, its bar's 商店 at its place, no thing for sale, no
            # prompt, and nowhere the ship's name. Anything else, a popup that is still coming, an offer that came
            # up over the tap, is a try that did not come about: a real ship is not put off for hours by it)
            popup = self.at_place("ZZsBarShop", gs, DT["zs_bar_shop"]) is not None and not self.offer(gs) and not self.buy_ask(gs)
            other = popup and self.at("ZZsShipFar", gs, LABEL_TH) is None
            log("The big yellow thing is no 远航哨舰 (its popup does not say so): left alone" if other else
                "The ship's popup is not seen after the tap (something else is on the page)")
            self.save_debug("zs_odd")
            self.leave_ship(x, y)
            return "other" if other else False
        page = lambda g: self.zs_top("ZZsShipAttack", g, SM["ship_attack"])
        if not self.tap_to((go.x, go.y), "前往 (远航哨舰)", page, frm=lambda g: self.ship_popup(g) is not None, wait=PAGE_WAIT):
            log("The ship's page did not open after 前往")
            self.leave_ship(x, y)
            return False
        return self.strike(fleet, x, y, "远航哨舰")

    def strike(self, fleet, x, y, what, landed=None):
        """From the page of a thing that is fought, 袭击 at its foot (a 远航哨舰's page, 抢夺采集点 of
        a seat's holder): that 袭击, `fleet`'s card in the list, and 袭击 of 战斗预估 where that
        says 大胜 (else 取消: no fight that is not a clear win). With no 星际指令 left the game
        asks whether to buy five: bought as for an exploration unless the coins are few; the
        attack is the caller's to make anew then ("again"). True when the fleet is under way;
        "weak" when the forecast is no 大胜; False when the attack did not come about (with
        `landed`: "fleet" when it is this fleet that is not idle in the list). The map
        is plain again in each case, as far as leave_ship gets ((x, y): the thing's place on
        it). `landed`: a page the game may show again in the map's place with the fleet under
        way (a mine's): it is left, and the bar on top says whether the fleet went."""
        page = lambda g: self.zs_top("ZZsShipAttack", g, SM["ship_attack"])
        listed = lambda g: self.zs_top("ZZsListTitle", g, SM["list_title"])
        card_y = SM["card_energy"][1] + fleet * SM["card_dy"]
        ready = lambda g: listed(g) and self.at_place("ZZsCardEnergy", g, (SM["card_energy"][0], card_y)) is not None
        forecast = lambda g: self.zs_top("ZZsForecastGo", g, SM["forecast_go"])
        won = lambda g: forecast(g) and self.at_place("ZZsForecastWin", g, SM["forecast_win"]) is not None
        gone = lambda g: self.on_zone(g) and fleet not in self.idle_fleets(g)
        arrived = lambda g: gone(g) or (landed is not None and not forecast(g) and bool(landed(g)))

        def after_prompt():
            # (the game's prompt for 星际指令, wherever in the attack it comes: five are bought as for an exploration,
            # and the caller makes the attack anew; a prompt that is not the known one is left)
            fresh = self.buy_ask(self.look()[1], exact=True) and not self.low() and self.buy_actions()
            if not fresh and self.buy_ask(self.look()[1], exact=True):
                if not self.low():
                    self.coins = 0          # (the purchase failed: as in send)
                self.no_actions("no 幻想币 for a fight")
            self.leave_ship(x, y)
            return "again" if fresh else False

        came = False
        if not self.tap_to(SM["ship_attack"], f"袭击 ({what})", lambda g: listed(g) or self.buy_ask(g), frm=page):
            log("派遣舰队 did not open after 袭击")
        elif self.buy_ask(self.look()[1]):
            return after_prompt()
        elif not ready(self.look()[1]):
            log(f"Fleet {fleet + 1} is not idle in 派遣舰队: no attack")
            if landed is not None:          # (this fleet cannot go: another one may, to the same holder)
                self.leave_ship(x, y)
                return "fleet"
        elif self.dry_run:
            log(f"[DRY] fleet {fleet + 1} would attack the {what}")
        elif not self.tap_to((SM["card"][0], card_y), f"fleet {fleet + 1} (to the {what})", lambda g: forecast(g) or self.buy_ask(g), frm=ready):
            log("战斗预估 did not come after the fleet's card")
        elif self.buy_ask(self.look()[1]):
            return after_prompt()
        elif not won(self.look()[1]):
            log(f"战斗预估 does not say 大胜 for fleet {fleet + 1}: 取消, the {what} is not fought")
            self.save_debug("zs_odd")
            self.leave_ship(x, y)
            return "weak"
        else:
            self.tap_to(SM["forecast_go"], "袭击 (战斗预估: 大胜)", lambda g: arrived(g) or self.buy_ask(g) or self.offer(g), frm=won, taps=1, wait=PAGE_WAIT)
            gs = self.look()[1]
            if self.offer(gs):
                self.close_offer(gs)
                gs = self.wait_plain(arrived, 4.0)[1]
            if self.buy_ask(gs):
                return after_prompt()
            came = arrived(gs)
            if came and not gone(gs):
                # (the page the fight was begun from is back, with the fleet under way: left, and the map's bar asked.
                # On another page no fleet shows 空闲中: only the plain map says that the fleet went)
                self.leave_ship(x, y)
                came = gone(self.look()[1])
            if not came:
                log(f"Fleet {fleet + 1} is not seen under way after 袭击")
                self.save_debug("zs_odd")
        if not came:
            self.leave_ship(x, y)
        return came

    def ship_cell(self, x, y, known=None):
        """The noted ship that the one seen at (x, y) is: its cell, within a cell; else None.
        `known`: the cells to look among (the noted ones)."""
        at = (int((x - self.origin[0]) // CELL), int((y - self.origin[1]) // CELL))
        cells = (self.ships if known is None else known) or {}
        return next((cell for cell in cells if abs(cell[0] - at[0]) <= 1 and abs(cell[1] - at[1]) <= 1), None)

    def find_ship(self, cell):
        """Where the ship noted by `cell` stands on the plain map as it is now: the big yellow
        ship nearest to the cell's place, within SHIP_NEAR of it, that is not one of those left
        alone (another ship on the same view, put off, is not fought in its place). None when
        there is none; False when the page is not the plain map."""
        page = self.plain_map()
        if page is None:
            return False
        x0, y0 = self.spot(*cell)
        here = [p for p in self.yellow_ships(page[0]) if abs(p[0] - x0) <= SHIP_NEAR and abs(p[1] - y0) <= SHIP_NEAR
                and self.ship_cell(*p, known=self.ships_off) is None]
        return min(here, key=lambda p: abs(p[0] - x0) + abs(p[1] - y0)) if here else None

    def hunt(self, color):
        """With the hunting fleet idle and its energy read and not low: a big yellow ship is
        fought (fight_ship). One in sight on this capture of the plain map, in the part of the
        page where its popup fits (SHIP_TAP), is taken as it stands; else the one that is noted
        nearest to the page's middle is brought into view and looked for by sight near its
        cell's place (find_ship). True when the fleet went: the ship then rests SHIP_FLIGHT,
        it stands on the map until the fleet has fought. A ship that is not seen where it was
        noted is forgotten at once (somebody sank it); one that could not be gone to or fought
        in SHIP_TRIES tries is left alone for SHIP_OFF, one whose forecast is no 大胜 at once, a
        thing that is no such ship for OTHER_OFF. After a try the view counts as not borne out:
        a popup may have moved the map."""
        seen = self.note_ships(color)
        if not self.ships or self.origin is None:
            return False
        energy = self.fleet_energy(color, HUNT_FLEET)
        if energy is None or energy < REPAIR_BELOW:
            return False                    # (not read, or its repair did not come about: no fight as it is)
        rest = lambda cell, seconds: (self.ships.pop(cell, None), self.ships_off.update({cell: time.time() + seconds}))
        tappable = lambda p: SHIP_TAP[0] <= p[0] <= SHIP_TAP[2] and SHIP_TAP[1] <= p[1] <= SHIP_TAP[3]
        at = next((p for p in seen if tappable(p) and self.ship_cell(*p) is not None), None)
        if at is not None:
            cell = self.ship_cell(*at)
        else:
            near = lambda c: abs(self.origin[0] + (c[0] + 0.5) * CELL - PREFER[0]) + abs(self.origin[1] + (c[1] + 0.5) * CELL - PREFER[1])
            cell = min(self.ships, key=near)
            if self.bring(*cell) is None:
                self.ships[cell] += 1
                if self.ships[cell] >= SHIP_TRIES:
                    log(f"The big yellow ship noted at about {(self.x0 + cell[0], self.y0 + cell[1])} could not be gone to: "
                        f"left alone for {SHIP_OFF // 60} min")
                    rest(cell, SHIP_OFF)
                return False
            at = self.find_ship(cell)
        name = (self.x0 + cell[0], self.y0 + cell[1])
        went = False
        for _ in range(2):                  # (a second time after 星际指令 were bought for it: found again by sight first)
            if not at:
                if at is None:
                    log(f"The big yellow ship noted at about {name} is not there any more")
                    self.ships.pop(cell, None)
                return False
            went = self.fight_ship(*at)
            self.verified = False
            if went != "again":
                break
            at = self.find_ship(cell)
        if went is True:
            log(f"Fleet {HUNT_FLEET + 1} is under way to the 远航哨舰 at about {name}")
            rest(cell, SHIP_FLIGHT)
            return True
        if went == "again":
            return False                    # (bought twice in a row: not a third time on this look)
        self.ships[cell] += 1
        if went == "other":
            rest(cell, OTHER_OFF)
        elif went == "weak" or self.ships[cell] >= SHIP_TRIES:
            log(f"The big yellow ship at about {name} is left alone for {SHIP_OFF // 60} min")
            rest(cell, SHIP_OFF)
        return False

    # ------------------------------------------------------------------ our army's base, once a day
    def day_state(self):
        """The day's state of the routine (daily_tasks.json): this script's own self.state is its
        plan of the map."""
        return daily_tasks.load_state()

    def day_save(self, state):
        return daily_tasks.save_state(state)

    def base_turn(self):
        """On the zone's plain map page, between two dispatches: the day's visit to our army's
        base as far as it goes without a wait (DailyTasks.step_starbase waits; from 彼岸06区 a
        fleet is forty minutes on its way there, in which the other fleets go on opening the
        map). The fleet this script noted is inside by the bar on top (据点中), or any fleet is
        on a day whose 报到 is still to make: the base's page, the 报到, and the noted fleet
        sent home (zs_base_visit; another one, the user's, stays). Else, on such a day, with no
        fleet noted as on its way and one idle: it is sent in (zs_base_send). The base's page
        has the last word on whether a fleet is inside. True when the map page was left for it:
        the battlefield's map is open then, and the zone's own is opened anew by the run.

        Not in a dry run. Not while the game still shows the day before (it runs since before
        0:00: its 今日已报到 would be taken for today's, and today's lost). Not again for
        BASE_AGAIN after a turn that brought nothing; no fleet is sent on a day whose 报到 was
        tried with a fleet inside and could not be made (each try is a fleet's way there and
        back and a 星际指令)."""
        if self.dry_run or time.monotonic() < self.base_after:
            return False
        if before_today(current_device()):
            return False
        gs = self.look()[1]
        note, done = self.base_noted(), self.base_done()
        inside = self.zs_fleets("ZZsInBase", gs)
        ours = bool(note) and int(note[1]) in inside
        on_way = bool(note) and not ours and time.time() - note[0] < BASE_WAY
        send = not done and not on_way and not self.base_tried() and bool(self.zs_fleets("ZZsIdle", gs))
        if not (ours or (inside and not done) or send):
            return False
        log("Our army's base: " + ("a fleet is inside" if inside else "the day's 报到 is still to make")
            + (", the one this script sent" if ours else ""))
        came = self.zs_base_send(send=send)
        if came == "inside":
            came = self.zs_base_visit(game_day(), opened=True, home=ours)
        elif came == "empty":
            if ours:                        # (the noted fleet shows 据点中 and is not in our army's base: its note is stale)
                log("... the base's page shows 派遣舰队: the fleet that was noted is not inside; its note is dropped")
                self.base_note(None)
            came = None
        if not came:
            self.base_after = time.monotonic() + BASE_AGAIN
        self.origin = None                  # (the battlefield's map was opened, with the base in its middle)
        return True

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
        gs = self.look()[1]
        if self.find_attack_button(gs) is None or self.as_refused(gs):
            return False                    # (as_refused: the same dice at the same multiplier as when 更多骰子 came)
        log("The dice run is off: its button is pressed first, and the map waits for the run when it starts")
        self.owe_dice()
        on = self.resume_dice()
        self.refused = None
        if not on and getattr(self, "dice_short", False):
            gs = self.look()[1]
            if self.plain_main(gs):
                self.refused = self.dice_sign(gs)
        return bool(on)

    def dice_sign(self, gs):
        """The main page's parts that show how many dice there are and the multiplier that is set."""
        out = []
        for key in ("dice_count", "dice_mult"):
            x1, y1, x2, y2 = (int(round(v * self.sft)) for v in SM[key])
            out.append(gs[y1:y2, x1:x2].copy())
        return out

    def as_refused(self, gs):
        """The count of dice and the multiplier are what they were when a press of the dice button
        was last answered by 更多骰子: a press now would only open that popup again. Pixel by
        pixel: one changed digit is some hundred pixels, the same page none."""
        if self.refused is None:
            return False
        for old, now in zip(self.refused, self.dice_sign(gs)):
            if old.shape != now.shape or int((np.abs(old.astype(int) - now.astype(int)) > DICE_OFF).sum()) >= DICE_PIXELS:
                return False
        return True

    # ------------------------------------------------------------------ the page
    def zone_title(self, gs):
        """The title over the map is the zone's: the battlefield's name, or 彼岸0 of the others
        (which of them: same_title)."""
        if self.zone == "battle":
            return self.at_place("ZZsZoneBattle", gs, SM["zone"]) is not None
        return self.at_place("ZZsZoneSub", gs, SM["zone_sub"]) is not None

    def cut_title(self, gs):
        """The zone's number in the title over the map, as the capture shows it."""
        x1, y1, x2, y2 = (int(round(v * self.sft)) for v in SM["zone_digit"])
        return gs[y1:y2, x1:x2].copy()

    def same_title(self, gs):
        """The number in the title is the one cut when the zone was opened from the galaxy's page."""
        if self.title is None:
            return False
        x1, y1, x2, y2 = (int(round(v * self.sft)) for v in SM["zone_digit"])
        pad = int(3 * self.sft)
        box = gs[max(y1 - pad, 0):y2 + pad, max(x1 - pad, 0):x2 + pad]
        return float(cv2.matchTemplate(box, self.title, cv2.TM_CCOEFF_NORMED).max()) >= TITLE_TH

    def on_zone(self, gs):
        """The plain map page of the zone that is being opened."""
        return self.zs_map(gs) and self.zone_title(gs) and (self.zone == "battle" or self.same_title(gs))

    def galaxy(self, gs):
        """The galaxy's page (彼岸星河) with the zone's label at its place: the label's picture,
        and for a numbered zone the number's second digit, which is all that tells the six apart."""
        z = ZONES[self.zone]
        if self.at_place("ZZsGalaxyTitle", gs, SM["galaxy_title"]) is None or self.at_place(z["label"], gs, z["label_at"]) is None:
            return False
        if self.zone == "battle":
            return True
        label = fixed_picture(z["label"])
        digit = label[:, LABEL_DIGIT[0]:LABEL_DIGIT[1]]
        x1 = int(round(z["label_at"][0] * self.sft - label.shape[1] / 2)) + LABEL_DIGIT[0]
        y1 = int(round(z["label_at"][1] * self.sft - label.shape[0] / 2))
        pad = int(3 * self.sft)
        box = gs[max(y1 - pad, 0):y1 + digit.shape[0] + pad, max(x1 - pad, 0):x1 + digit.shape[1] + pad]
        return float(cv2.matchTemplate(box, digit, cv2.TM_CCOEFF_NORMED).max()) >= GALAXY_TH

    def base_zone(self, color):
        """The zone our base stands in, by the galaxy's page (`color`: its capture): the player's
        own face is drawn over that zone (HERE). None when no zone has it clearly (the page is
        dimmed, or another one)."""
        (dx, dy), (bx, by), half = HERE
        k, share, cut = self.sft, {}, set()
        for zone, z in ZONES.items():
            x, y = z["label_at"][0] + (bx if zone == "battle" else dx), z["label_at"][1] + (by if zone == "battle" else dy)
            whole = range(max(int((y - half) * k), 0), int((y + half) * k))
            rows = [r for r in whole if not HERE_CHAT[0] * k <= r < HERE_CHAT[1] * k]
            if len(rows) < len(whole):
                cut.add(zone)
            box = color[rows, max(int((x - half) * k), 0):int((x + half) * k), :3] if rows else color[:0]
            share[zone] = float((box.min(2) > HERE_WHITE).mean()) if box.size else 0.0
        best = max(share, key=share.get)
        rest = max(v for zone, v in share.items() if zone != best)
        return best if share[best] >= (HERE_SHARE / 2 if best in cut else HERE_SHARE) and share[best] >= 3 * rest else None

    def find_zone(self):
        """(--zone auto) From a zone's plain map page: the galaxy's page by the round button, and
        the zone our base stands in as that page says (base_zone); this run's zone is set to
        it, with what was known of another zone's map dropped. The galaxy's page stays open:
        open_zone goes on from it. True when the zone is known."""
        title = lambda gs: self.at_place("ZZsGalaxyTitle", gs, SM["galaxy_title"]) is not None
        a_map = lambda gs: self.zs_map(gs) and not title(gs)
        if not self.tap_to(SM["overview"], "the galaxy's zones (星际探险)", title, frm=a_map, wait=PAGE_WAIT):
            log("The galaxy's page did not open: where our base is is not known")
            self.save_debug("zs_odd")
            return False
        zone = None
        for _ in range(4):                  # (the page comes in; a fleet's popup over it is closed by open_zone's own way)
            color, gs = self.look()
            if title(gs) and not self.zs_galaxy_dim(gs):
                zone = self.base_zone(color)
            if zone is not None:
                break
            pause(1.0)
        if zone is None:
            log("The galaxy's page does not show over which zone our base stands")
            self.save_debug("zs_odd")
            # (a fleet drawn over the face's place, a popup: it may last. The zone it was last read in is gone on
            # with; whether our base stands there is the map's to say, before anything is sent: round)
            last = self.state.get("here")
            if last not in ZONES:
                return False
            log(f"... {ZONES[last]['name']}, where it last stood, is gone on with; the page is read again on the next visit")
            zone, sure = last, False
        else:
            sure = True
            # (our base stands in one zone: what another zone's plan remembers of it is of a stay that is over)
            left = [p for z, p in self.state.get("zones", {}).items() if z != zone and ("base" in p or "base_seen" in p)]
            for p in left:
                p.pop("base", None)
                p.pop("base_seen", None)
            if left or self.state.get("here") != zone:
                self.state["here"] = zone
                save_state(self.state)
        if zone != self.zone:
            self.set_zone(zone)
            self.origin, self.verified, self.base = None, False, None
            self.ships = self.ships_off = self.mines = None
            self.mine_scan = 0.0
        if sure:
            log(f"Our base stands in {self.name}: that is the map this run opens")
        self.zone_sure, self.zone_read = sure, time.time()
        return True

    def open_zone(self):
        """The zone's map from another zone's (or the zone was not opened by this run yet): the
        galaxy's page, where the zone's label is seen at its place, then the zone's island under
        it. True on the zone's plain map page."""
        z = ZONES[self.zone]
        # (the round button is on the galaxy's page too, and leads back from there: it is tapped on a zone's map only)
        a_map = lambda gs: self.zs_map(gs) and self.at_place("ZZsGalaxyTitle", gs, SM["galaxy_title"]) is None
        if not self.tap_to(SM["overview"], "the galaxy's zones (星际探险)", self.galaxy, frm=a_map, wait=PAGE_WAIT):
            log(f"The galaxy's page with {self.name} at its place did not open")
            self.save_debug("zs_odd")
            return False
        opened = lambda gs: self.zs_map(gs) and self.zone_title(gs)
        if not self.zs_island(self.island_spots(), self.name, opened, self.galaxy):
            log(f"{self.name} did not open")
            self.save_debug("zs_odd")
            return False
        if self.zone != "battle":
            gs = self.wait_plain(opened, 3.0)[1]    # (the number is cut from a capture that shows the zone's plain map)
            if not opened(gs):
                log(f"{self.name}: its map page did not stay")
                self.save_debug("zs_odd")
                return False
            self.title = self.cut_title(gs)
        return True

    def island_spots(self):
        """Where the zone's island on the galaxy's page is tapped, one place after the other
        (DailyTasks.zs_island). A fleet of ours on its way between two zones is drawn on that
        page, on the islands it leaves and comes to, and a tap on it opens its popup (加速, 返航)
        in place of the zone: jx, 2026-12-31, the fleet sent from 彼岸06区 to our army's base lay
        on 06's island, "彼岸06区 did not open", no way home knew the popup, and the run ended
        twice over it. The ways between the zones lead over the battlefield in the page's
        middle: a numbered zone's island is tapped on its side away from that first, then beside
        its middle; the battlefield's at the routine's places."""
        if self.zone == "battle":
            return DT["zs_battle_spots"]
        (x, y), (bx, by) = ZONES[self.zone]["island"], ZONES["battle"]["island"]
        d = math.hypot(x - bx, y - by)
        ux, uy = (x - bx) / d, (y - by) / d
        return ((x + 22.0 * ux, y + 22.0 * uy), (x - 16.0 * uy, y + 16.0 * ux), (x + 16.0 * uy, y - 16.0 * ux))

    def offer(self, gs):
        """A thing for sale that the game put over the map by itself (jx, 2026-12-30: 启明探索礼's
        里程5千万礼包, when the fleets' way reached that mark, in the middle of a drag): known by
        the 点券 mark on its price, whatever it is (the user: "以后会有不同的，让脚本看到有点卷标识
        的就点空白处"; WorldBoss.sale_blank). Only on a page of 星际探险 (the bar's 商店 at its place,
        dimmed: over the main page such things have other blank parts, and 特惠礼包 has a price
        where this one had none; those are board_event's), and only one that says itself where
        its blank part is, by 点击空白处关闭: a prompt of the game's that does not is left alone."""
        return (self.at_place("ZZsBarShop", gs, DT["zs_bar_shop"]) is not None and not self.zs_map(gs)
                and self.at_place("ZZsBookTitle", gs, SM["book_title"]) is None    # (not 探索手册, whose 补给礼包 has such prices: close_book)
                and self.sale_blank(gs, None) is not None)

    def close_offer(self, gs):
        """... left by a tap on its 点击空白处关闭; its price is never tapped."""
        at = self.sale_blank(gs, None)
        if at is not None:
            self.click(at.x, at.y, 1.5, SALE_WHAT, force=True)

    def step_home(self, gs):
        """(the way home) 派遣舰队 is closed by a tap above it, a cell's popup by a tap on the map,
        the game's offer by a tap under it; then the routine's own way (the map's <)."""
        if self.book_open(gs):             # (before anything that might take its 补给礼包 for a thing for sale)
            self.close_book()
            return True
        if self.offer(gs):
            self.close_offer(gs)
            return True
        if self.at_place("ZZsListTitle", gs, SM["list_title"]) is not None:
            self.click(*SM["list_close"], 1.5, "above 派遣舰队 (closes it; no fleet is sent)", force=True)
            return True
        if self.buy_ask(gs):
            self.click(*SM["buy_cancel"], 1.5, "取消 (the prompt to buy 星际指令: nothing is bought on the way home)", force=True)
            return True
        # (我的舰队, the prompt of 修理舰队, 战斗预估 and a ship's page are left by the routine's way: DailyTasks.zs_base_way,
        # which every script has, also one that finds them after this one was cut off)
        if self.at_place("ZZsBarShop", gs, DT["zs_bar_shop"]) is not None:
            # (a cell's popup, known by its 探索, or a 远航哨舰's, known by its name and 前往; another thing over
            # the map, a prompt of the game's, gets no tap)
            at = self.popup_cell(gs)
            if at is not None:
                self.close_cell_popup(*at)
                return True
            go = self.ship_popup(gs) or self.mine_popup(gs)
            if go is not None:
                self.click(*self.away_spot(go.x - 110.0, go.y), 1.0, "the map (closes a ship's or a mine's popup)", force=True)
                return True
        return super().step_home(gs)

    def main_for_icon(self, gs):
        """The main page as far as the tap on 星际探险 needs it: the daily tasks' plain main page,
        or the fights' (星际玩法 at its picture's brightness, no dice run, no popup) without the
        list button's menu."""
        return self.on_main(gs) or (WorldBoss.plain_main(self, gs) and not self.visible("ZDtMenuFriend", gs, LABEL_TH))

    def enter(self):
        """Main page -> 星际探险 -> the zone's map at 50%; True on its plain map page."""
        self.no_icon = False
        if not self.home():
            log("Not on the game's main page (星际玩法 and 星球活动 are not both seen)")
            return False
        opened = lambda gs: self.zs_map(gs) or self.offer(gs)
        # (the page to tap on: the main page; a gift banner that crosses the labels at its top left takes nothing
        # from 星际探险 at its bottom right, so the fights' notion of the plain main page will do as well, as long as
        # the list button's menu, which lies on the right column and dims nothing, is not open)
        if not self.tap_to(DT["zs_icon"], "星际探险", opened, frm=self.main_for_icon, wait=PAGE_WAIT, from_wait=BANNER_WAIT):
            log("星际探险 did not open from the main page")
            self.save_debug("zs_odd")
            self.no_icon = True             # (this failure is tried again by the run; the others end it)
            return False
        for _ in range(3):                  # (a thing for sale may lie over the map as it opens)
            gs = self.look()[1]
            if not self.offer(gs):
                break
            self.close_offer(gs)
        # (the view's origin: the map comes back as it was left, so what was known of it is kept, not borne out: the
        # first cell that is read says whether it holds, without the way to the top-left corner on every visit. Not
        # when the zone's map had to be opened anew)
        self.verified = False
        if self.auto and time.time() - self.zone_read >= ZONE_AGAIN:
            self.zone_sure = False          # (the base may have moved while the run went on)
        if self.auto and not self.zone_sure and not self.find_zone():
            self.no_icon = True             # (tried again by the run, as a map that did not open)
            return False
        if not self.on_zone(self.look()[1]):
            self.origin = None
            if not self.open_zone():
                return False                # (another zone's map was on the page, and the zone's own did not come)
        # (the chosen zoom is told by its colour: the picture of its words is the same on the one that is not
        # chosen, 1.00 on both. A game that was started anew shows 100%: jx 12-31, after the night's restart the
        # zoom was taken for 50% and never tapped, and every visit ended with "the map could not be dragged to
        # its top-left corner", 6 hours without a block opened)
        # It is judged on the zone's plain map page only: under a cell's popup or the game's offer the purple is
        # dimmed (36 and 20 against 89), and a map at 50% would pass for one at another zoom
        plain = None
        for _ in range(6):
            color, gs = self.look()
            if self.on_zone(gs):
                plain = color
                break
            if self.offer(gs):
                self.close_offer(gs)        # (it came over the map meanwhile)
            else:
                pause(1.0)
        if plain is None:
            log("The zone's map page is not plain: its zoom is not judged in this visit")
            self.save_debug("zs_odd")
            self.no_icon = True             # (tried again by the run, as a map that did not open)
            return False
        if self.zoom50_chosen(plain):
            return True
        self.origin = None                  # (another zoom: the view that was known is not this one)
        zoomed = lambda gs: self.on_zone(gs) and self.zoom50_chosen(self.shot()[0])
        if not self.tap_to(SM["zoom50"], "50% (the map's zoom)", zoomed, frm=self.on_zone):
            log("The map's zoom is not seen at 50%")
            self.save_debug("zs_odd")
            return False
        return True

    # ------------------------------------------------------------------ the view
    def map_part(self, gs):
        """The capture's part that shows only map, whatever the view (between the page's buttons)."""
        return gs[int(350 * self.sft / 2):int(1300 * self.sft / 2), int(180 * self.sft / 2):int(820 * self.sft / 2)]

    def at_corner(self, color, br=False):
        """The frame's lines around the map stand where they do with the view dragged all the way
        to the top-left corner (`br`: the bottom-right one): the upright line at the corner's x
        and the level one at its y, purple, each looked for along a stretch of the page that
        shows only map."""
        def line(strip):
            return bool(((strip[:, 0] >= LINE_RED) & (strip[:, 0] - strip[:, 1] >= LINE_OVER_GREEN)).any())
        cx, cy = EDGE_BR if br else ORIGIN_TL
        x, y, k = int(round(cx * self.sft)), int(round(cy * self.sft)), self.sft
        upright = color[int(200 * k):int(650 * k), max(x - 3, 0):x + 4, :3].astype(float).mean(0)
        level = lambda along: color[max(y - 4, 0):y + 4, int(along[0] * k):int(along[1] * k), :3].astype(float).mean(1)
        # (the upper line along either of its stretches: a new zone's hint covers the right one)
        return line(upright) and any(line(level(along)) for along in (((150, 350),) if br else ((350, 420),) + TOP_LINE[1:]))

    def to_corner(self, br=False):
        """The view is dragged to the map's top-left corner (`br`: to its bottom-right one), until
        two drags in a row move nothing (one may be a drag the game did not take) and the
        frame's lines stand at the corner's place. The capture then, or None."""
        dx, dy = CORNER_DRAG
        a, b = ((150 + dx, 330 + dy), (150, 330)) if br else ((150, 330), (150 + dx, 330 + dy))
        prev, still = None, 0
        for _ in range(40):
            if self.stop_requested:
                return None
            seen = self.plain_map()         # (what came up over the map meanwhile, a popup, the game's offer, is closed)
            if seen is None:
                return None
            color, gs = seen
            part = self.map_part(gs).astype(int)
            still = still + 1 if prev is not None and float(np.abs(part - prev).mean()) < 0.5 else 0
            if still >= 2 and self.at_corner(color, br):
                return gs
            prev = part
            drag(*self.to_real(*a), *self.to_real(*b))
            pause(1.0)
        log(f"The map did not come to rest at its {'bottom-right' if br else 'top-left'} corner")
        return None

    def anchor_view(self):
        """The view at the map's top-left corner: the origin is ORIGIN_TL then. True when that
        came about."""
        if self.to_corner() is None:
            return False
        self.origin, self.verified = ORIGIN_TL, False
        return True

    def frame_origin(self, color):
        """The view's origin on each axis as the frame's lines around the map say it: (x, y), None
        for an axis that shows no line. The game lets a line in no further than its place at the
        map's end (ORIGIN_TL, EDGE_BR), so a line in sight says which end it is and where the
        map stands, to a pixel or two: the upright ones are looked for between the buttons at the
        page's sides, the level ones at their places (the lower one a little under it too). A
        line is thin and purple all along its stretch. The right and the lower line say the
        origin by the map's size: only where that is given (the battlefield), not where a visit
        measured it."""
        k = self.sft
        purple = lambda a: (a[..., 0] >= LINE_RED) & (a[..., 0] - a[..., 1] >= LINE_OVER_GREEN)
        def middle(part, axis, lo):
            part = part.astype(float)
            hit = np.nonzero(purple(part.mean(axis)))[0]
            if not len(hit) or hit[-1] - hit[0] >= FRAME_WIDE:
                return None
            band = part[:, hit[0]:hit[-1] + 1] if axis == 0 else part[hit[0]:hit[-1] + 1].transpose(1, 0, 2)
            if float(purple(band).any(1).mean()) < FRAME_WHOLE:
                return None
            return (int(lo * k) + (hit[0] + hit[-1]) / 2 + 0.5) / k
        def upright(a, b):
            return middle(color[int(200 * k):int(650 * k), int(a * k):int(b * k), :3], 0, a)
        def level(a, b, along):
            return middle(color[int(a * k):int(b * k), int(along[0] * k):int(along[1] * k), :3], 1, a)
        given = "cols" in ZONES[self.zone]
        x = upright(CLEAR[0] + 2, ORIGIN_TL[0] + 3)
        y = next((v for v in (level(ORIGIN_TL[1] - 3, ORIGIN_TL[1] + 3, along) for along in TOP_LINE) if v is not None), None)
        if x is None and given:
            right = upright(EDGE_BR[0] - 3, SIDE_X - 4)
            x = None if right is None else right - self.cols * CELL
        if y is None and given:
            bottom = level(EDGE_BR[1] - 3, EDGE_BR[1] + FRAME_BELOW, (150, 350))
            y = None if bottom is None else bottom - self.rows * CELL
        return x, y

    def frame_view(self, seen):
        """The view is put right by the frame's lines in sight, on the axes that show one (the
        grid's lines say it to the pixel), where it was believed half a cell or more from that;
        True then. A view at the map's end shows no cell under fog once all is open there, and
        nothing else could say that a drag the end cut short, measured by the grid's lines, left
        the view whole cells from where it is believed (jx, 2026-12-31: five cells, in the
        bottom-right corner; every block there "could not be reached", visit after visit). With
        both lines in sight, on a map whose size is given, the view is known as well as by a
        cell's coordinates. A view that a cell's coordinates bore out since the last drag is not
        given up for a line: the page is kept instead."""
        if self.origin is None:
            return False
        by = self.frame_origin(seen[0])
        if by[0] is None and by[1] is None:
            return False
        fit = self.measure(seen[1], tuple(self.origin[i] if by[i] is None else by[i] for i in (0, 1)))
        new = tuple(self.origin[i] if by[i] is None else fit[i] for i in (0, 1))
        both = by[0] is not None and by[1] is not None and "cols" in ZONES[self.zone]
        if max(abs(a - b) for a, b in zip(new, self.origin)) < CELL / 2:
            self.verified = self.verified or both
            return False
        which = "both lines" if by[0] is not None and by[1] is not None else "the upright line" if by[0] is not None else "the level line"
        if self.verified:
            log(f"The map's frame ({which}) would have the view's origin at ({new[0]:.1f}, {new[1]:.1f}); a cell's coordinates bore out "
                f"({self.origin[0]:.1f}, {self.origin[1]:.1f}), which is kept")
            self.save_debug("zs_odd")
            return False
        log(f"The map's frame is in sight ({which}): the view's origin is ({new[0]:.1f}, {new[1]:.1f}), not ({self.origin[0]:.1f}, "
            f"{self.origin[1]:.1f}) as believed")
        self.origin, self.verified, self.framed = new, both, self.framed + 1
        return True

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

    def near_enough(self, x, y):
        """A cell at (x, y) can be tapped there, though it is not where cells are brought to (a
        block at the map's edge cannot come further in)."""
        return CLEAR[0] <= x <= SAFE[2] + 60 and CLEAR[1] - 15 <= y <= CLEAR[3] and not self.under_banner(x, y)

    def banner_there(self, color):
        """The banner of the task that is tracked lies over the map's top on this capture of the
        plain map: the two lines of its outline are where they stand."""
        k = self.sft
        a, b = int(BANNER_ALONG[0] * k), int(BANNER_ALONG[1] * k)
        def line(y):                        # (a row or two around its place: the page's own things do not move)
            rows = color[int((y - 1) * k):int((y + 1.5) * k), a:b, :3].astype(float)
            return rows.size > 0 and float(np.median(rows[..., 0] - rows[..., 1], axis=1).max()) >= BANNER_RED
        return all(line(y) for y in BANNER_LINES)

    def under_banner(self, x, y):
        """A cell whose middle is at (x, y) lies under that banner: no tap reaches it there, and
        its colour is the banner's."""
        return self.banner and BANNER[0] <= x <= BANNER[2] and BANNER[1] <= y <= BANNER[3]

    def aim(self, col, row):
        """Where the view's origin belongs for the block around (col, row): its middle cell at
        PREFER, as far as the map's ends let it come. Where the cell would lie under the banner
        of a tracked task then (the map's first rows, which cannot come lower than the page's
        top), left of the banner instead, at BANNER_SIDE or as near to it as the map's right end
        lets it come. None when the cell is under the banner on every view."""
        low = (EDGE_BR[0] - self.cols * CELL, EDGE_BR[1] - self.rows * CELL)
        at = lambda px, i: min(max(px - ((col, row)[i] + 0.5) * CELL, low[i]), ORIGIN_TL[i])
        want = [at(PREFER[0], 0), at(PREFER[1], 1)]
        spot = lambda: (want[0] + (col + 0.5) * CELL, want[1] + (row + 0.5) * CELL)
        if self.under_banner(*spot()):
            want[0] = at(BANNER_SIDE, 0)
            if self.under_banner(*spot()):
                return None
        return want

    def all_read(self, col, row):
        """Every cell of the block around (col, row) lies in the part of the page whose colours
        are read (block_fog leaves the others out)."""
        half = self.reveal // 2
        return all(self.in_clear(*self.spot(c, r)) for r in range(max(row - half, 0), min(row + half, self.rows - 1) + 1)
                   for c in range(max(col - half, 0), min(col + half, self.cols - 1) + 1))

    def drag_ends(self, color, axis, move, used=()):
        """Where a drag of `move` px along `axis` begins and ends. It begins in the middle of a
        cell with nothing in it (fog, or an open cell without a thing: the colours of a box
        inside the cell vary less than PLAIN_STD), the nearest such cell to the page's middle
        that has room for the whole drag in the part of the page that shows only map and is not
        within three cells of a spot that was `used` (the spots of drags that were not taken: a
        building covers several cells). A finger put down on a thing, a chest, a ship, a
        building, does not move the map, and six fixed spots are few where most open cells hold
        one. With the view not known, or without such a cell: one of DRAG_STARTS."""
        def room(a):
            b = (a[0] + move, a[1]) if axis == 0 else (a[0], a[1] + move)
            return b if CLEAR[0] + 6 <= b[0] <= CLEAR[2] - 6 and CLEAR[1] + 6 <= b[1] <= CLEAR[3] - 20 else None
        def plain(a, half=7.0):
            h = int(half * self.sft)
            x, y = int(a[0] * self.sft), int(a[1] * self.sft)
            box = color[max(y - h, 0):y + h, max(x - h, 0):x + h, :3]
            return box.size > 0 and float(box.reshape(-1, 3).astype(float).std(0).max()) < PLAIN_STD
        fresh = lambda a, far=1.5: all(abs(a[0] - u[0]) > CELL * far or abs(a[1] - u[1]) > CELL * far for u in used)
        if self.origin is not None:
            cells = []
            c0, r0 = int((CLEAR[0] - self.origin[0]) // CELL) + 1, int((CLEAR[1] - self.origin[1]) // CELL) + 1
            for r in range(max(r0, 0), min(r0 + 27, self.rows)):        # (cells of the map only: beyond its frame is no map)
                for c in range(max(c0, 0), min(c0 + 17, self.cols)):
                    a = self.spot(c, r)
                    if self.in_clear(*a) and a[1] <= CLEAR[3] - 20 and room(a) is not None and fresh(a, 3.5) and plain(a):
                        cells.append((abs(a[0] - 245.0) + abs(a[1] - 420.0), a))
            if cells:
                a = min(cells)[1]
                return a, room(a)
        fits = [a for a in DRAG_STARTS if room(a) is not None]
        if not fits:                        # (a move longer than any start has room for: from the far side of the page)
            a = (CLEAR[2] - 20 if move < 0 else CLEAR[0] + 20, 420.0) if axis == 0 else (245.0, CLEAR[3] - 30 if move < 0 else CLEAR[1] + 15)
            return a, ((a[0] + move, a[1]) if axis == 0 else (a[0], a[1] + move))
        left = [a for a in fits if fresh(a)] or fits
        a = next((a for a in left if plain(a, 12.0)), left[0])
        return a, room(a)

    def settled(self):
        """(color, gray) of the plain map once it has come to rest after a drag: two looks in a
        row with the grid's lines at the same place and the same picture, but for what flies
        over the map (the lines alone would not tell a move of a whole cell); the last look when
        it does not rest in SETTLE_LOOKS. None when the page is another one."""
        seen = self.plain_map()
        for _ in range(SETTLE_LOOKS - 1):
            if seen is None:
                return None
            lines, part = self.grid_phase(seen[1]), self.map_part(seen[1]).astype(int)
            pause(SETTLE_GAP)
            again = self.plain_map()
            if again is None:
                return None
            now = self.grid_phase(again[1])
            step = CELL * self.sft
            if (all(abs(((a - b + step / 2) % step) - step / 2) < 1.0 for a, b in zip(lines, now))
                    and float(np.abs(self.map_part(again[1]).astype(int) - part).mean()) < REST_DIFF):
                return again
            seen = again
        return seen

    def all_tappable(self, col, row):
        """Every cell of the block around (col, row) lies where pick takes cells from (read, and
        with room for its 探索)."""
        half = self.reveal // 2
        return all(self.in_clear(*self.spot(c, r), button=True) and self.pan_free(*self.spot(c, r))
                   for r in range(max(row - half, 0), min(row + half, self.rows - 1) + 1)
                   for c in range(max(col - half, 0), min(col + half, self.cols - 1) + 1))

    def bring(self, col, row, exact=False):
        """The cell (col, row) is brought into the part of the page where it can be tapped; its
        place there, or None. The map is dragged along one axis at a time (next_move: no drag
        too short to be one, none a whole number of cells long), and measured after each.
        `exact`: as far as the map's edge lets it, also when the cell could be tapped before
        that (the block's outer cells may lie outside what is read until then)."""
        self.bring_why = "page"             # (why None came back: the page was another one, or a stop; "view": the view could
        seen = self.plain_map()             # not be borne out; "reach": the map did not go there; "banner": the cell is
                                            # under the banner of a tracked task wherever the map can go)
        if seen is None:
            return None
        before, unmoved, nudged, lost, asked = self.map_part(seen[1]).astype(int), 0, False, set(), False
        for _ in range(24):
            if self.stop_requested:
                return None
            self.frame_view(seen)           # (at the map's end the frame says where the view is, whatever the drags came to)
            x, y = self.spot(col, row)
            if not exact and SAFE[0] <= x <= SAFE[2] and SAFE[1] <= y <= SAFE[3] and self.all_tappable(col, row):
                # (... and every cell of the block where the game leaves the map alone for its popup: a block whose
                # left column stands left of PAN_LEFT is taken further, to where it is aimed)
                return x, y
            if self.verified and not exact and self.near_enough(x, y) and self.all_tappable(col, row):
                # (the view is borne out and the whole block can be read and tapped where it is: no drag for the
                # sake of the usual place. Above our base drags go wrong often, and each one has to be borne out anew)
                return x, y
            want = self.aim(col, row)
            if want is None:
                self.bring_why = "banner"
                return None
            delta = [want[i] - self.origin[i] for i in (0, 1)]
            axis = 0 if abs(delta[0]) >= abs(delta[1]) else 1
            calm = all(self.pan_free(*self.spot(c, r)) for c in range(col - self.reveal // 2, col + self.reveal // 2 + 1)
                       for r in range(row - self.reveal // 2, row + self.reveal // 2 + 1))
            move, nudged = next_move(delta[axis], not exact and calm and self.near_enough(x, y), nudged)
            if move is None:
                break                       # (as near as the map's edge lets it come)
            a, b = self.drag_ends(seen[0], axis, move, lost)
            lines = self.grid_phase(seen[1])[axis]
            self.drags += 1
            drag(*self.to_real(*a), *self.to_real(*b))
            pause(0.8)
            seen = self.settled()           # (a cell's popup that the drag brought, taken for a tap, is closed)
            if seen is None:
                return None
            gs = seen[1]
            part = self.map_part(gs).astype(int)
            self.verified = False
            # (not taken: the picture is the same; or, with things moving on the map, the grid's lines stand where
            # they did, which no drag of this script leaves them at: its moves are never a whole number of cells)
            step = CELL * self.sft
            shift = abs(((self.grid_phase(gs)[axis] - lines + step / 2) % step) - step / 2)
            same = float(np.abs(part - before).mean()) < 0.5
            if not same and shift < UNMOVED_PHASE * step:
                # (the picture is another one, and the grid's lines stand where they did: things flew over a map
                # that did not move, or the map sprang back and rests a whole number of cells from where it was.
                # A cell's coordinates say which)
                was = self.origin
                if not self.bear_out(seen[0]):
                    self.bring_why = "view"
                    return None
                seen = self.plain_map()
                if seen is None:
                    return None
                same = max(abs(a - b) for a, b in zip(self.origin, was)) < CELL / 2
                asked = True                # (the view has just been asked: not again for the drags that are lost)
                if not same:
                    before, unmoved, lost = self.map_part(seen[1]).astype(int), 0, set()
                    continue
            if same:
                unmoved += 1                # (the game did not take the drag: the view is where it was)
                lost.add(a)                 # (... and the next one begins elsewhere)
                if unmoved >= 4:
                    log(f"The map does not move under four drags in a row ({'across' if axis == 0 else 'down'} by {move:+.0f} px, begun at "
                        f"{', '.join(f'({u[0]:.0f}, {u[1]:.0f})' for u in sorted(lost))}; the view's origin is believed at "
                        f"({self.origin[0]:.1f}, {self.origin[1]:.1f}))")
                    self.save_debug("zs_odd")
                    self.bring_why = "reach"
                    return None
                if unmoved == 2 and not asked:
                    # (two in a row. The map may stand at its end where the script believes it has room: a view that is
                    # off, by what the game moved for a popup or by a drag the map's end cut short, asks for drags
                    # the map cannot make, block after block. A cell's coordinates say, once in a bring)
                    asked, was = True, self.origin
                    held = self.bear_out(seen[0])
                    seen = self.plain_map()
                    if seen is None:
                        # (the tap that asked, made by a view that is in doubt, brought a page that is not closed
                        # here: no fault of the block, and the view is not known)
                        self.bring_why = "view"
                        return None
                    before = self.map_part(seen[1]).astype(int)
                    if held == "moved" or max(abs(a - b) for a, b in zip(self.origin, was)) >= CELL / 2:
                        # (also when the cell's line was not read and the game moved the map for its popup: the
                        # view is another one, and the spots of the lost drags show other cells now)
                        log(f"Two drags were not taken, and the view was not the one believed: put right by "
                            f"({self.origin[0] - was[0]:+.1f}, {self.origin[1] - was[1]:+.1f}) px")
                        unmoved, lost = 0, set()
                continue
            before, unmoved, lost = part, 0, set()
            guess = (self.origin[0] + move, self.origin[1]) if axis == 0 else (self.origin[0], self.origin[1] + move)
            self.origin = self.measure(gs, guess)
        x, y = self.spot(col, row)
        self.bring_why = "reach"
        return (x, y) if self.near_enough(x, y) else None

    # ------------------------------------------------------------------ a cell
    def fog(self, color, x, y):
        """The cell whose middle is at (x, y) is under fog: its colour."""
        h = int(4 * self.sft)
        cx, cy = int(x * self.sft), int(y * self.sft)
        box = color[max(cy - h, 0):cy + h, max(cx - h, 0):cx + h, :3].reshape(-1, 3)
        if not len(box):
            return False
        return all(abs(float(box[:, i].mean()) - FOG_RGB[i]) <= FOG_SLACK[i] for i in range(3))

    def popup_cell(self, gs):
        """Where the cell is whose popup is open (by its 探索, 83.5 px right of it), or None. A
        探索 under the buttons at the page's right side is known by its left half. Only a popup
        that is the top thing on the page: under a prompt of the game's its 探索 is dimmed, and
        a tap meant to close the popup would go into the prompt."""
        c = self.at("ZZsExplore", gs, LABEL_TH)
        if c is not None:
            return (c.x - SM["explore"][0], c.y - SM["explore"][1]) if self.brightness("ZZsExplore", gs, c) >= BRIGHT else None
        picture = fixed_picture("ZZsExplore")
        # (a 探索 that lies over a bright thing scores under a label's: looked for in the part of the page a cell's
        # 探索 can stand in, from EXPLORE_TH on. Everything that asks for a cell's popup knows such a one by this: the
        # tap that reads a cell, a 探索 that was not taken, the way back to the plain map)
        h, w = picture.shape
        x0, y0 = int(EXPLORE_FROM[0] * self.sft - w / 2), int(EXPLORE_FROM[1] * self.sft)
        if gs.shape[0] - y0 >= h and gs.shape[1] - x0 >= w:
            _, score, _, loc = cv2.minMaxLoc(cv2.matchTemplate(gs[y0:, x0:], picture, cv2.TM_CCOEFF_NORMED))
            patch = gs[y0 + loc[1]:y0 + loc[1] + h, x0 + loc[0]:x0 + loc[0] + w]
            if score >= EXPLORE_TH:
                if float(patch.mean()) / max(1.0, float(picture.mean())) < BRIGHT:
                    return None
                return (x0 + loc[0] + w / 2) / self.sft - SM["explore"][0], (y0 + loc[1] + h / 2) / self.sft - SM["explore"][1]
        half = picture[:, :picture.shape[1] // 2]
        x1 = int((SIDE_X - 40) * self.sft)
        res = cv2.matchTemplate(gs[:, x1:], half, cv2.TM_CCOEFF_NORMED)
        _, score, _, loc = cv2.minMaxLoc(res)
        patch = gs[loc[1]:loc[1] + half.shape[0], x1 + loc[0]:x1 + loc[0] + half.shape[1]]
        if score < HALF_TH or float(patch.mean()) / max(1.0, float(half.mean())) < BRIGHT:
            return None
        return ((x1 + loc[0] + picture.shape[1] / 2) / self.sft - SM["explore"][0], (loc[1] + picture.shape[0] / 2) / self.sft - SM["explore"][1])

    def explore_shown(self, gs, x, y):
        """探索 of the popup of the cell at (x, y) is at its place: the whole of it, or, where the
        buttons at the page's right side lie over its right part, its left half."""
        button = (x + SM["explore"][0], y + SM["explore"][1])
        if self.at_place("ZZsExplore", gs, button, th=EXPLORE_TH, slack=8.0) is not None:   # (at its own place: see EXPLORE_TH)
            return True
        picture = fixed_picture("ZZsExplore")
        if button[0] + picture.shape[1] / 2 / self.sft < SIDE_X:
            return False
        half = picture[:, :picture.shape[1] // 2]
        pad = int(8 * self.sft)
        x1 = int(round(button[0] * self.sft - picture.shape[1] / 2))
        y1 = int(round(button[1] * self.sft - picture.shape[0] / 2))
        box = gs[max(y1 - pad, 0):y1 + half.shape[0] + pad, max(x1 - pad, 0):x1 + half.shape[1] + pad]
        return (box.shape[0] >= half.shape[0] and box.shape[1] >= half.shape[1]
                and float(cv2.matchTemplate(box, half, cv2.TM_CCOEFF_NORMED).max()) >= HALF_TH)

    def explore_spot(self, x, y):
        """Where the 探索 of the cell at (x, y) is tapped: its middle, or its left part where the
        buttons at the page's right side lie over the rest."""
        bx = x + SM["explore"][0]
        return (bx if bx + fixed_picture("ZZsExplore").shape[1] / 2 / self.sft < SIDE_X else bx - 14.0), y + SM["explore"][1]

    def away_spot(self, x, y, clear=4):
        """Where a tap closes the popup of the cell at (x, y). A tap on that cell itself keeps the
        popup open (jx, 2026-12-30: thirty taps), one on a thing in an open cell would open
        that thing: the middle of a cell under fog with fog all around it, well above or below
        the popup (`clear` cells or more; for a thing, whose picture covers cells of its own
        under the mark that was tapped, THING_CLEAR), by the last capture of the plain map when
        the view is still the one it showed; without such a cell a spot 190 px above or below."""
        aim = (SM["drag_from"][0] + 40, y + 190 if y < 430 else y - 190)
        color = self.plain_color
        if color is None or self.origin is None or self.plain_origin is None or max(abs(a - b) for a, b in zip(self.origin, self.plain_origin)) > 0.01:
            return aim
        best = None
        c0, r0 = int((CLEAR[0] - self.origin[0]) // CELL), int((CLEAR[1] - self.origin[1]) // CELL)
        for r in range(r0, r0 + 28):
            for c in range(c0, c0 + 18):
                sx, sy = self.spot(c, r)
                if abs(sy - y) < clear * CELL or not all(self.in_clear(sx + dx * CELL, sy + dy * CELL) and self.fog(color, sx + dx * CELL, sy + dy * CELL)
                                                     for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))):
                    continue
                d = abs(sx - aim[0]) + abs(sy - aim[1])
                if best is None or d < best[0]:
                    best = (d, sx, sy)
        return aim if best is None else (best[1], best[2])

    def close_cell_popup(self, x, y):
        """The popup of the cell at (x, y) is closed by a tap on the map away from it (away_spot).
        Not with a thing for sale over the page: that is closed instead, and no tap goes to
        where its things are."""
        gs = self.look()[1]
        if self.offer(gs):
            self.close_offer(gs)
            return
        self.click(*self.away_spot(x, y), 1.0, "the map (closes the cell's popup)", force=True)

    def in_clear(self, x, y, button=False):
        """(x, y) lies where the page shows only map (`button`: and a cell there has room for its
        探索 at its right, clear of the page's buttons)."""
        return CLEAR[0] <= x <= (SAFE[2] + 60 if button else CLEAR[2]) and CLEAR[1] <= y <= CLEAR[3] and not self.under_banner(x, y)

    def cut_off(self, x):
        """The coordinate line of a cell at x begins left of the screen's edge."""
        return x - LINE_LEFT < 0

    def block_fog(self, color, col, row):
        """The cells of the block around (col, row) that are still under fog, the nearest to the
        middle first. Only cells in the clear part of the page are read; the middle cell is
        among them when it is fog. Another player's exploration opens its cells around any cell,
        so a block may be open in part: it is done only when none of its cells is fog."""
        cells, half = [], self.reveal // 2
        for r in range(max(row - half, 0), min(row + half, self.rows - 1) + 1):      # (the map's own cells: a block at its edge
            for c in range(max(col - half, 0), min(col + half, self.cols - 1) + 1):  # may reach beyond)
                x, y = self.spot(c, r)
                if self.in_clear(x, y) and self.fog(color, x, y):
                    cells.append((abs(c - col) + abs(r - row), c, r))
        return [(c, r) for _, c, r in sorted(cells)]

    def read_cell(self, c, r, again=False):
        """The cell (c, r), believed at its spot, is tapped and its popup read: (x, y) of its
        place with the popup open when 探索 is on it and its coordinates are the ones meant
        (the view is borne out then); "moved" when the coordinates were another cell's (the
        view is put right by them, the popup closed); "blank" when no 探索 came; None when the
        line was not read (the popup closed). A cell so near the screen's left edge that its line is cut off
        there is taken on a view that another cell's coordinates bore out since the last drag,
        when what is left of its line says its row and the end of its column. A gift page of
        the game's that answers the tap, or lies over what the tap brought, is closed with the
        popup under it, and the cell is asked once more (`again`: it was; None then)."""
        want = (self.x0 + c, self.y0 + r)
        x, y = self.spot(c, r)
        self.click(x, y, 1.0, f"the cell {want}", force=True)
        shown = lambda g: self.explore_shown(g, x, y) or self.near_popup(g, x, y) is not None or self.gift_over_map(g)
        color, gs = self.wait_plain(shown, 3.0)
        if self.gift_over_map(gs):
            # (jx, 2027-01-02 10:34, 彼岸03区: the tap on a block's middle cell was answered by 恭喜获得 幻想币×140. It
            # counted as "no 探索": the cell was not asked again, the page stayed, and the visit ended with the fleet
            # idle. Nothing says that the cell is no fog. Looked for before the popup: a popup's 探索 and its line are
            # found through the dimming of a gift over it, and a tap that is meant to close the popup would only
            # close the gift. The map is read once (plain_map closes the popup that was under the gift), and the
            # cell asked once more: whoever asked, a pick or a view to be borne out, gets its answer)
            if not self.take_gift() or self.plain_map() is None or again:
                return None
            return self.read_cell(c, r, again=True)
        # (where the popup's own cell is: by its 探索. The tap may have fallen off the cell's middle, by up to half a
        # cell after the view was put right by a cell's coordinates alone, and 探索 stands off its place by as much)
        at = (x, y) if self.explore_shown(gs, x, y) else self.near_popup(gs, x, y)
        if at is None:
            log(f"The cell {want}: no 探索 came (not a cell under fog, or the tap fell beside it)")
            self.save_debug("zs_odd")       # (kept: what the tap brought instead)
            if not self.on_zone(gs):
                self.close_cell_popup(x, y)
            return "blank"
        cx, cy = at
        chars = read_chars(color, cx, cy, self.sheet, self.sft)
        m = re.fullmatch(r"x(\d{3,5}),y(\d{3,5}),z\d{3,5}", chars)
        got = (int(m.group(1)), int(m.group(2))) if m else None
        if got == want:
            self.settle_origin(cx - x, cy - y)
            self.verified = True
            return cx, cy
        if got is None and self.cut_off(cx) and self.verified and abs(cx - x) < CELL / 2 and abs(cy - y) < CELL / 2:
            # (what is left of the line has to say the row, and the column's last digits as far as they show; the
            # popup has to be the tapped cell's own, not its neighbour's: the line would not tell them apart)
            rest = re.search(r"(\d*),y(\d+),z\d+$", chars)
            if rest is not None and int(rest.group(2)) == want[1] and str(want[0]).endswith(rest.group(1)):
                self.settle_origin(cx - x, cy - y)
                return cx, cy
        if got is None:
            if abs(cx - x) >= CELL / 2 or abs(cy - y) >= CELL / 2:
                self.settle_origin(cx - x, cy - y)      # (the game moved the map for the popup: by this much, if the
                self.verified = False                   # popup is the tapped cell's; nothing bears that out)
            self.close_cell_popup(cx, cy)
            log(f"The cell {want}: its coordinates are not read")
            return None
        # (the view is a cell or more off: the cell under the tap says where the map really is)
        log(f"The cell at the tap is {got}, not {want} (the view's origin was believed at ({self.origin[0]:.1f}, {self.origin[1]:.1f})): "
            f"the view is taken from that")
        self.save_debug("zs_odd")           # (kept: what the page showed when the view was found off)
        self.close_cell_popup(cx, cy)
        self.origin = (cx - (got[0] - self.x0 + 0.5) * CELL, cy - (got[1] - self.y0 + 0.5) * CELL)
        self.verified = True
        return "moved"

    def settle_origin(self, dx, dy):
        """The view's origin is put right by (dx, dy), the part of a cell it was off by; the last
        capture of the plain map shows the same view still."""
        same = self.plain_origin is not None and self.plain_origin == self.origin
        self.origin = (self.origin[0] + dx, self.origin[1] + dy)
        if same:                            # (after a move of the map the capture shows another view: not gone by any more)
            self.plain_origin = self.origin if abs(dx) < CELL / 2 and abs(dy) < CELL / 2 else None

    def near_popup(self, gs, x, y):
        """The middle of the cell whose popup is open after a tap at (x, y), wherever it stands
        (popup_cell: by its 探索): the tap may have fallen off the cell's middle, and the game
        moves the map for a popup that would not fit (PAN_TOP, PAN_RIGHT, PAN_LEFT). None without
        one."""
        c = self.popup_cell(gs)
        if c is None:
            return None
        dx, dy = c[0] - x, c[1] - y
        moved_down = dy > 0 and abs(c[1] - PAN_TOP) < CELL / 2 + 2      # (the game put the cell on its line)
        moved_left = dx < 0 and abs(c[0] - PAN_RIGHT) < CELL / 2 + 2
        moved_right = dx > 0 and abs(dx - self.left_move(x)) < CELL / 2 + 2
        return c if (abs(dx) < CELL or moved_left or moved_right) and (abs(dy) < CELL or moved_down) else None

    def left_move(self, x):
        """How far to the right the game moves the map for the popup of a cell tapped at x: up to
        PAN_LEFT, as far as the map has room before its left end; 0 for a cell right of that
        line, or at that end."""
        if self.origin is None:
            return 0.0
        return max(0.0, min(PAN_LEFT - x, ORIGIN_TL[0] - self.origin[0]))

    def own_popup(self, c, x, y):
        """The popup whose cell stands at `c` is that of the cell tapped at (x, y), not of the one
        beside it: on each axis within half a cell of the tap, or moved there by the game."""
        dx, dy = c[0] - x, c[1] - y
        # (to the right: by the move the game makes for a cell tapped there, which is none at the map's left end
        # and for a cell right of PAN_LEFT: a neighbour's popup that happens to stand at that line is not it)
        return ((abs(dx) < CELL / 2 or (dx < 0 and abs(c[0] - PAN_RIGHT) < CELL / 2 + 2) or (dx > 0 and abs(dx - self.left_move(x)) < CELL / 2))
                and (abs(dy) < CELL / 2 or (dy > 0 and abs(c[1] - PAN_TOP) < CELL / 2 + 2)))

    def pan_free(self, x, y):
        """A cell at (x, y) can be tapped without the game moving the map for its popup: inside
        PAN_TOP, PAN_RIGHT and PAN_LEFT, or at the map's end on that side, where it cannot move."""
        top = y >= PAN_TOP + 3 or self.origin[1] >= ORIGIN_TL[1] - 2
        right = x <= PAN_RIGHT - 2 or self.origin[0] <= EDGE_BR[0] - (self.cols or SIDE) * CELL + 2
        left = x >= PAN_LEFT + 3 or self.origin[0] >= ORIGIN_TL[0] - 2
        return top and right and left

    def bear_out(self, color, skip=()):
        """The view is borne out by the coordinates of a cell under fog in sight whose line fits
        on the screen (its popup is closed again). True when the view is as it was believed,
        "moved" when it was put right by them; False when no such cell gave its coordinates.
        `skip`: cells that are not asked."""
        other = (self.fog_in_sight(color, line=True, skip=lambda c, r: (c, r) in skip)
                 or self.fog_in_sight(color, line=True, skip=lambda c, r: (c, r) in skip, anywhere=True))
        if other is None:
            return False
        at = self.read_cell(*other)
        if at is None or at == "blank":
            return False
        if at == "moved":
            return "moved"                  # (true as well: the view is known now, but it was not the one believed)
        self.close_cell_popup(*at)
        return True

    def in_place(self, col, row):
        """The view is where bring() takes it for the block around (col, row), to a part of a
        cell: as far as the map's edges let it come. What is not read of the block then (the top
        row under the page's bar) cannot be."""
        want = self.aim(col, row)
        return want is not None and all(abs(want[i] - self.origin[i]) < REST * CELL for i in (0, 1))

    def pick(self, col, row):
        """A cell of the block around (col, row) that is still fog (the middle one when it is),
        with its popup open, 探索 on it and its coordinates read back: (x, y, the cell). "open"
        when no cell of the block is fog, the view is borne out by coordinates read since the
        last drag (a view that slipped shows other cells there: a block is not called open on
        its colour alone) and all of the block is read, or the view is as far as the map's edges
        let it come (in_place); "unsure" when nothing in sight could bear the view out, or the
        view could not be taken there; "page" when the page was not the plain map; "stuck" when
        cells of the block look like fog but gave no 探索, on a view that is borne out (another
        cell of the block is tried after one that gave none, STUCK_CELLS in all); "covered" when
        its middle cell lies under the banner of a tracked task wherever the map can go; None
        when no cell could be picked (said in the log)."""
        exact, tried, half, edges, stay = False, set(), self.reveal // 2, 0, False
        block = {(c, r) for r in range(row - half, row + half + 1) for c in range(col - half, col + half + 1)}
        name = (self.x0 + col, self.y0 + row)
        for attempt in range(10):
            # (a view that a cell has just borne out, with the block where it can be tapped, is not dragged again:
            # jx, 2026-12-30 21:41, ten tries in a row each bore the view out and each next one dragged it anew)
            framed = self.framed
            if stay and self.verified and self.near_enough(*self.spot(col, row)):
                went = self.spot(col, row)
            else:
                went = self.bring(col, row, exact)
            exact, stay = False, False      # (each for one try)
            if self.framed != framed:
                tried = set()               # (the frame put the view right: what was tapped before were other cells)
            if went is None:
                if self.bring_why == "banner":
                    return "covered"
                if self.bring_why != "reach":
                    return "page" if self.bring_why == "page" else "unsure"     # (no fault of the block)
                log(f"The block around {name} could not be brought into view")
                return None
            seen = self.plain_map()
            if seen is None:
                return "page"
            seen_at = self.origin
            cells = [(c, r) for c, r in self.block_fog(seen[0], col, row) if self.in_clear(*self.spot(c, r), button=True) and (c, r) not in tried]
            cells.sort(key=lambda cr: not self.pan_free(*self.spot(*cr)))      # (stable: first those the game does not move the map for)
            whole = self.all_read(col, row) or self.in_place(col, row)          # (nothing more of the block can be read)
            if not cells and not whole and self.verified and edges < 2:
                # (cells of the block lie outside the part of the page that is read, and the view can come nearer
                # to where it belongs: taken there, twice at the most in a pick, and the block looked at again)
                log(f"The block around {name}: not all of it is read; the view is taken as far as the map lets it (try {attempt + 1})")
                edges, exact = edges + 1, True
                continue
            if tried and (not cells or len(tried) >= STUCK_CELLS):
                # (taps on cells that look like fog brought no 探索: with the view where it is believed, something
                # stands on them; else the taps fell beside the cells, and they are tried again on the view put
                # right. The view is borne out by a cell outside the block: its own cells are the doubtful ones)
                if self.verified:
                    return "stuck"
                held = self.bear_out(seen[0], tried | block)
                if not held:
                    return "unsure"
                if held is True and max(abs(a - b) for a, b in zip(self.origin, seen_at)) < CELL / 2:
                    return "stuck"          # (the cells were the ones meant: the view was as believed, and did not move)
                log(f"The block around {name}: the view was put right by another cell; its cells are tried again (try {attempt + 1})")
                tried = set()
                continue
            if not cells or (self.cut_off(self.spot(*cells[0])[0]) and not self.verified):
                if not cells and self.verified:
                    if whole:
                        return "open"
                    log(f"The block around {name}: not all of it could be read; left for a later round")
                    return "unsure"
                # (no fog where the block is believed, or a cell whose own coordinates are cut off by the screen's
                # edge: a cell under fog elsewhere in sight says whether the view is where it is believed to be)
                held = self.bear_out(seen[0], tried)
                if not held:
                    return "unsure"
                off = max(abs(a - b) for a, b in zip(self.origin, seen_at))
                if held == "moved" or off >= CELL / 2:
                    # (the view was another one, or the game moved the map for the asked cell's popup: what was
                    # tapped before was another cell, and the block is brought into place again)
                    tried = set()
                    log(f"The block around {name}: the view was put right by another cell, by ({self.origin[0] - seen_at[0]:+.1f}, "
                        f"{self.origin[1] - seen_at[1]:+.1f}) px (try {attempt + 1})")
                else:
                    # (borne out, to a part of a cell: the block is looked at as the view stands, with no drag
                    # between; a correction of a pixel is no new view)
                    log(f"The block around {name}: the view was borne out by another cell (try {attempt + 1})")
                    stay = True
                continue
            c, r = cells[0]
            at = self.read_cell(c, r)       # (what came of it is in the log: no 探索, not read, the view put right)
            if at == "blank":
                tried.add((c, r))           # (not this cell again: another one of the block)
                continue
            if at == "moved":
                tried = set()
                continue
            if at is None:
                continue                    # (探索 came, its line was not read: the same cell once more)
            return at[0], at[1], (c, r)
        log(f"The block around {name}: no cell was picked; left for a later round")
        return None

    def fog_in_sight(self, color, line=False, skip=None, anywhere=False):
        """A cell under fog in the clear part of the page (with room for its 探索), the nearest to
        the page's middle; None when none is in sight. Only one that the game does not move the
        map for (pan_free), unless `anywhere`. `line`: only one whose coordinate line fits on the
        screen; `skip(c, r)`: cells to leave out."""
        best = None
        c0, r0 = int((CLEAR[0] - self.origin[0]) // CELL), int((CLEAR[1] - self.origin[1]) // CELL)
        for r in range(max(r0, 0), min(r0 + 28, self.rows or 10 ** 6)):
            for c in range(max(c0, 0), min(c0 + 18, self.cols or 10 ** 6)):
                x, y = self.spot(c, r)
                if (self.in_clear(x, y, button=True) and x <= SAFE[2] and (anywhere or self.pan_free(x, y)) and not (line and self.cut_off(x))
                        and not (skip and skip(c, r)) and self.fog(color, x, y)):
                    d = abs(x - PREFER[0]) + abs(y - PREFER[1])
                    if best is None or d < best[0]:
                        best = (d, c, r)
        return None if best is None else (best[1], best[2])

    def idle_fleets(self, gs):
        """The fleets (0 to 4) with 空闲中 under them in the bar on top."""
        return [k for k, x in enumerate(SM["fleets_x"]) if self.at_place("ZZsIdle", gs, (x, SM["fleet_y"])) is not None]

    def free_fleets(self, gs):
        """... those of them that can be sent: not the ones whose dispatch failed on this visit of
        the map (a fleet that shows 空闲中 but has no 能量 line in 派遣舰队)."""
        return [k for k in self.idle_fleets(gs) if k not in self.skip_fleets]

    def buy_ask(self, gs, exact=False):
        """提示: 是否花费150幻想币购买星际指令×5? The game's answer to a dispatch with no 星际指令
        (action) left; its words at their place. `exact` (asked before 确定 is tapped): its
        price and its number are the picture's own, each compared by itself: in the whole line
        another digit would change the score too little to tell."""
        c = self.at_place("ZZsBuyAsk", gs, SM["buy_ask"])
        if c is None or not exact:
            return c is not None
        picture = fixed_picture("ZZsBuyAsk")
        x0 = int(round(c.x * self.sft - picture.shape[1] / 2))
        y0 = int(round(c.y * self.sft - picture.shape[0] / 2))
        pad = int(2 * self.sft)
        for a, b in ASK_PARTS:
            box = gs[max(y0 - pad, 0):y0 + picture.shape[0] + pad, max(x0 + a - pad, 0):x0 + b + pad]
            part = picture[:, a:b]
            if box.shape[0] < part.shape[0] or box.shape[1] < part.shape[1] or float(cv2.matchTemplate(box, part, cv2.TM_CCOEFF_NORMED).max()) < ASK_EXACT:
                return False
        return True

    def buy_actions(self):
        """确定 of that prompt: five 星际指令 for 150 幻想币 (the user's rule from the start: "用幻想币
        买", and "先开完主图"). The gift page that follows (恭喜获得 星际指令×5, 点击任意处继续) is
        closed. True when they came."""
        self.click(*SM["buy_ok"], 1.5, "确定 (150 幻想币 for five 星际指令)", force=True)
        gs = self.wait_plain(self.zs_gift, 10.0)[1]
        if not self.zs_gift(gs):
            log("星际指令 were not bought: no gift page came after 确定 (not enough 幻想币?)")
            self.save_debug("zs_odd")
            return False
        self.buys += 1
        if self.coins is not None:
            self.coins = max(self.coins - ACTION_COINS, 0)
        log(f"Five 星际指令 bought for 150 幻想币 ({self.buys} time(s) in this run)" + ("" if self.coins is None else f"; {self.coins} are left"))
        if not self.zs_close_gift():
            log("... the gift page of that purchase is still there")
        return True

    def send(self, x, y, fleet, what, bought=False, again=False):
        """探索 of the cell whose popup is open at (x, y), and the card of `fleet` in 派遣舰队.
        True when the fleet is under way. A dry run closes the list instead. With no 星际指令
        left the game asks whether to buy five: they are bought (buy_actions), and the fleet is
        sent again from the cell's popup, which stays open under all that. A 探索 that was not
        taken (the popup still shows it, no list came) is tapped once more (`again`: how often it
        was; after a gift page that took the tap up to GIFT_AGAIN times); with the list never
        seen and the fleet under way on the plain map the fleet counts as sent. A gift page of
        the game's in the way is closed (take_gift); one that does not go ends the dispatch,
        not the run."""
        self.click(*self.explore_spot(x, y), 1.0, f"探索 ({what})", force=True)
        listed = lambda g: self.at_place("ZZsListTitle", g, SM["list_title"]) is not None
        gs = self.wait_plain(lambda g: listed(g) or self.gift_over_map(g), 5.0)[1]
        gift = False
        if not listed(gs) and not self.stop_requested:
            gs = self.look()[1]             # (a fresh look: a list that came late is no popup to tap again)
            if self.gift_over_map(gs):
                # (a gift of the game's took the tap, or came over what the tap brought: under it lies the cell's
                # popup as it was, or the list. A run used to end here, on "派遣舰队 did not open". One that does not
                # go is no sign of 星际指令 used up either: the fleet is left out for this visit, the run goes on)
                if not self.take_gift():
                    log(f"{what}: the gift page over the map does not go; fleet {fleet + 1} is not sent on this visit")
                    return False
                gift, gs = True, self.look()[1]
        if not listed(gs) and (not again or (gift and again < GIFT_AGAIN)) and not self.stop_requested:
            # (探索 once more only on the cell's own popup as the top thing of the page: under a prompt of the game's,
            # or a thing for sale, its 探索 is found through the dimming, and the tap would fall into that)
            c = None if listed(gs) or self.offer(gs) or self.buy_ask(gs) or self.zs_gift(gs) else self.popup_cell(gs)
            if c is not None and abs(c[0] - x) < CELL / 2 and abs(c[1] - y) < CELL / 2:
                log(f"{what}: 探索 was not taken (its popup is as it was); once more")
                return self.send(x, y, fleet, what, bought, again=again + 1)
        if not listed(gs):
            # (the game may answer 探索 itself when the actions are used up: what it shows is kept)
            log(f"{what}: 派遣舰队 did not open after 探索")
            self.save_debug("zs_odd")
            # (jx, 2026-12-31 16:35: the list was never seen, the plain map was back with the fleet under way on its
            # line to the cell, and the run ended on "派遣舰队 did not open" with four fleets idle after it. Two looks
            # a second apart have to show the plain map with the fleet not idle: one look may miss 空闲中 under a
            # thing that crosses the bar)
            away = lambda g: self.on_zone(g) and fleet not in self.idle_fleets(g)
            if away(self.look()[1]) and (self.nap(1) or True) and away(self.look()[1]):
                log(f"... the plain map is back and fleet {fleet + 1} is under way: taken as sent")
                self.card_misses = 0
                return True
            if gift:
                return False                # (a gift was in the way: not the game's answer to 探索, and no end of the run)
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
        gone = lambda g: self.on_zone(g) and fleet not in self.idle_fleets(g)
        waiting = lambda g: listed(g) and self.at_place("ZZsCardEnergy", g, (SM["card_energy"][0], card_y)) is not None
        came = lambda g: gone(g) or self.offer(g) or self.buy_ask(g) or self.gift_over_map(g)
        for n in range(CARD_TAPS):
            # (a tap that the game did not take leaves the list as it was, the fleet's card with its 能量 line: tapped
            # again. jx, 2026-12-30 21:53: one such tap ended the whole run as "a dispatch did not go through".
            # Not with the game's prompt or a thing for sale over the list, not on a stop, and only on a fresh look
            # that still shows the list as it was: a tap that was taken late must not be followed by one on the map)
            self.click(SM["card"][0], card_y, 1.5, f"fleet {fleet + 1} ({what})", force=True)
            gs = self.wait_plain(lambda g: came(g) or not waiting(g), 6.0)[1]
            if self.stop_requested or came(gs):
                break
            gs = self.look()[1]
            if not waiting(gs):
                gs = self.wait_plain(came, 4.0)[1]      # (the list changed: the tap was taken; what comes of it)
                break
            log(f"{what}: the tap on fleet {fleet + 1}'s card was not taken" + ("; once more" if n + 1 < CARD_TAPS else ""))
        for _ in range(OVER_MAP):
            # (what the game puts over the map as the fleet leaves, a thing for sale, a gift, one over the other: each
            # is closed, and what is under it looked at, before the fleet is looked for)
            if self.offer(gs):
                self.save_debug("zs_odd")   # (kept as it was before the tap)
                self.close_offer(gs)
            elif not (self.gift_over_map(gs) and self.take_gift()):
                break
            gs = self.wait_plain(came, 4.0)[1]
        if gone(gs):
            self.card_misses = 0
            return True
        if self.buy_ask(gs) and not bought:
            if not self.buy_ask(gs, exact=True):
                log(f"{what}: the prompt to buy 星际指令 does not name 150 幻想币 for five: nothing is bought")
                self.save_debug("zs_odd")
                self.blocked = "the price of 星际指令 is not the one that is known (see the kept picture zs_odd)"
                return False
            if self.low():
                # (not met as long as the round looks at the coins first; they may have gone by another hand)
                self.no_actions(f"fewer than {LOW_COINS} 幻想币, nothing is bought")
                return False
            if not self.buy_actions():
                # (the run used to end here, and nothing went on for hours: jx 2026-12-31 20:24. A purchase that
                # fails says that the coins are gone, whatever was read: the fleets go to the mines from here on)
                self.coins = 0
                self.no_actions("the purchase failed: taken for no 幻想币 left")
                return False
            if self.explore_shown(self.wait_plain(lambda g: self.explore_shown(g, x, y), 3.0)[1], x, y):
                return self.send(x, y, fleet, what, bought=True)
            log(f"{what}: the cell's popup is not there any more after the purchase; the cell is picked once more")
            return "again"
        if self.gift_over_map(gs):
            # (a gift page that does not go: nothing that this script does not know, and the fleet may well be under
            # way beneath it. No end of the run: the fleet is left out for this visit, and the next one sees)
            log(f"{what}: the gift page over the map does not go after fleet {fleet + 1}'s card was tapped; whether it is under way is seen on the next visit")
            return False
        log(f"{what}: fleet {fleet + 1} is not seen under way after its card was tapped")
        self.save_debug("zs_odd")
        if waiting(gs) and not self.stop_requested:
            # (the list is still there with the fleet's card as it was: the taps were not taken. Nothing of the game's
            # that the script does not know: the list is closed, and the fleet is left out for the rest of this visit.
            # CARD_MISSES fleets in a row with no dispatch between them: the cards take no tap, and the run ends)
            self.leave_list(x, y)
            self.card_misses += 1
            if self.card_misses >= CARD_MISSES:
                self.blocked = f"the fleets' cards in 派遣舰队 take no tap ({self.card_misses} in a row; see the kept picture zs_odd)"
            return False
        if self.stop_requested:
            self.leave_list(x, y)
            return False
        self.blocked = "a dispatch did not go through (see the kept picture zs_odd)"
        return False

    def leave_list(self, x, y):
        """派遣舰队 is closed without a fleet sent (a tap above it), and the cell's popup, which
        stays open under it, by a tap on the map: the map is plain again for the next cell."""
        self.click(*SM["list_close"], 1.5, "above 派遣舰队 (closes it; no fleet is sent)", force=True)
        if not self.on_zone(self.look()[1]):
            self.close_cell_popup(x, y)

    def plain_map(self):
        """(color, gray) of the zone's plain map page; a cell's popup that was left open is closed
        first. None when the page is another one."""
        for _ in range(4):
            color, gs = self.look()
            if self.on_zone(gs):
                self.plain_color, self.plain_origin = color, self.origin
                self.banner = self.banner_there(color)
                return color, gs
            if self.book_open(gs):
                self.close_book()
                continue
            if self.offer(gs):
                self.close_offer(gs)
                continue
            if self.buy_ask(gs):
                self.click(*SM["buy_cancel"], 1.5, "取消 (the prompt to buy 星际指令 was left open: nothing is bought here)", force=True)
                continue
            c = self.at_place("ZZsBarShop", gs, DT["zs_bar_shop"])
            if c is None or self.at_place("ZZsListTitle", gs, SM["list_title"]) is not None:
                break
            if self.gift_over_map(gs):
                # (a gift that the game hands out by itself, over the map: take_gift. Before the cell's popup is
                # looked for: one that lies under the gift is found through the dimming, and is closed after it)
                if not self.take_gift():
                    break
                continue
            at = self.popup_cell(gs)
            if at is None:
                break                       # (not a cell's popup: a thing of the game's that gets no tap from here)
            self.close_cell_popup(*at)
        return None

    def gift_over_map(self, gs):
        """A gift page lies over a page of 星际探险 whose bar is in sight under it (the map, a
        cell's popup): 恭喜获得, or its 点击任意处继续 alone, with the bar's 商店 at its place, as
        dark as a gift page leaves it (GIFT_DIM: the plain map and a cell's popup are not
        searched for a gift, look after look). Not the one over 派遣舰队, which no way of this
        script closes from under it."""
        c = self.at_place("ZZsBarShop", gs, DT["zs_bar_shop"])
        return (c is not None and self.brightness("ZZsBarShop", gs, c) <= GIFT_DIM and self.at_place("ZZsListTitle", gs, SM["list_title"]) is None
                and self.zs_gift(gs))

    def take_gift(self):
        """A gift page that the game put over the map by itself is closed by a tap under its
        hint (zs_close_gift), and its picture kept (zs_gift: what was given, and on what page);
        True when it is gone. jx, 2027-01-02, 彼岸03区: four visits of the map in an hour ended
        with fleets idle and none sent, and the script waited five minutes on the main page after
        each. The one that left a picture shows 恭喜获得 幻想币×140 over the map: no page that
        plain_map knew, so the map counted as gone. The purchases' and the handbook's gifts are
        waited for and closed where they are asked for, before the map is read again."""
        self.gifts += 1
        log(f"恭喜获得 came up over the map by itself (a gift of the game's, {self.gifts} in this run): its picture is kept, and it is closed")
        self.save_debug("zs_gift")
        return self.zs_close_gift()

    # ------------------------------------------------------------------ the zone's grid
    def ask(self, skip=None):
        """A cell under fog in sight whose coordinate line fits on the screen is tapped and asked
        for its coordinates: (c, r, (x, y, z)), its column and row as the view's origin has them
        and the game's coordinates. Another cell is asked when one is not read, ASK_TRIES in
        all; None when none is read or none is in sight. Each popup is closed again; no 探索 is
        tapped."""
        tried = set()
        for _ in range(ASK_TRIES):
            seen = self.plain_map()
            if seen is None:
                return None
            at = self.fog_in_sight(seen[0], line=True, skip=lambda c, r: (c, r) in tried or bool(skip and skip(c, r)))
            if at is None:
                return None
            tried.add(at)
            x, y = self.spot(*at)
            self.click(x, y, 1.0, "a cell under fog (asked for its coordinates)", force=True)
            shown = lambda g: self.explore_shown(g, x, y) or self.near_popup(g, x, y) is not None
            color, gs = self.wait_plain(shown, 3.0)
            c = (x, y) if self.explore_shown(gs, x, y) else self.near_popup(gs, x, y)
            got = read_place(color, c[0], c[1], self.sheet, self.sft) if c is not None else None
            if c is not None and c != (x, y):
                if self.own_popup(c, x, y):
                    self.settle_origin(c[0] - x, c[1] - y)  # (the game may have moved the map for the popup)
                else:
                    got = None              # (maybe the popup of the cell beside the one that was meant: not gone by)
                if got is None:
                    self.verified = False
            if not self.on_zone(gs):
                self.close_cell_popup(*(c or (x, y)))
            if got is not None:
                return at[0], at[1], got
        return None

    def survey(self):
        """The zone's grid, measured on the spot: {"x0", "y0", "cols", "rows", "z"}, the game's
        coordinates of its top-left cell and its numbers of columns and rows, or None (said in
        the log). Two cells near the top-left corner, where the view's origin is ORIGIN_TL (the
        frame's lines stand there: at_corner), give the first; they have to agree. One near the
        bottom-right corner, whose own place in the grid its coordinates give, says how far that
        corner is from the first. Nothing is sent."""
        def told(what):
            log(f"{self.name}: its grid is not measured: {what}")
            self.save_debug("zs_odd")
            self.origin = None              # (where the view is now is not known)
            return None
        kept, self.cols, self.rows = (self.cols, self.rows), None, None     # (no cell is left out for a grid known before)
        try:
            if not self.anchor_view():
                return told("the map could not be dragged to its top-left corner")
            first = self.ask()
            second = first and self.ask(skip=lambda c, r: c == first[0] or r == first[1])
            if not second:
                return told("no two cells under fog near the top-left corner gave their coordinates")
            (c1, r1, p1), (c2, r2, p2) = first, second
            x0, y0 = p1[0] - c1, p1[1] - r1
            if (p2[0] - c2, p2[1] - r2) != (x0, y0):
                return told(f"two cells do not agree on the top-left cell (column {c1}, row {r1}: {p1}; column {c2}, row {r2}: {p2})")
            gs = self.to_corner(br=True)
            if gs is None:
                return told("the map could not be dragged to its bottom-right corner")
            # (where the cells' lines are is measured; which cell is which, the cell's coordinates say)
            self.origin, self.verified = self.measure(gs, (EDGE_BR[0] - SIDE * CELL, EDGE_BR[1] - SIDE * CELL)), False
            third = self.ask()
            if not third:
                return told("no cell under fog near the bottom-right corner gave its coordinates")
            c3, r3, p3 = third
            x, y = self.spot(c3, r3)
            self.origin = None              # (the round goes to the top-left corner again)
            size = [(EDGE_BR[0] - x) / CELL + 0.5 + p3[0] - x0, (EDGE_BR[1] - y) / CELL + 0.5 + p3[1] - y0]
            cols, rows = int(round(size[0])), int(round(size[1]))
            if abs(size[0] - cols) > 0.3 or abs(size[1] - rows) > 0.3 or not (8 <= cols <= 400 and 8 <= rows <= 400):
                return told(f"the bottom-right corner is not where it was expected ({size[0]:.2f} columns, {size[1]:.2f} rows)")
            return {"x0": x0, "y0": y0, "cols": cols, "rows": rows, "z": p1[2]}
        finally:
            self.cols, self.rows = kept

    def learn_grid(self):
        """The zone's grid is measured and kept (the battlefield's is known: measured, with
        --survey, it is only compared and said). True when the grid is known, also when it
        could not be measured and one is known from before; False when it is not, with
        self.blocked set once that happened in SURVEY_TRIES rounds."""
        grid = self.survey()
        if grid is None:
            if self.cols is not None:
                log(f"{self.name}: the grid that is known stays in use")
                return True
            self.misses += 1
            if self.misses >= SURVEY_TRIES:
                self.blocked = f"the grid of {self.name} could not be measured in {self.misses} rounds (see the kept picture zs_odd)"
            return False
        log(f"{self.name}: {grid['cols']} x {grid['rows']} cells from ({grid['x0']}, {grid['y0']}), z {grid['z']}")
        if "cols" in ZONES[self.zone]:
            known = {k: ZONES[self.zone][k] for k in ("x0", "y0", "cols", "rows")}
            if any(grid[k] != v for k, v in known.items()):
                log(f"... which is not what is known of it ({known}): what is known stays")
            return True
        self.plan["grid"] = grid
        save_state(self.state)
        self.x0, self.y0, self.cols, self.rows = (grid[k] for k in ("x0", "y0", "cols", "rows"))
        return True

    # ------------------------------------------------------------------ the plan
    def middle(self, a, b):
        """The cell a fleet is sent to for the block (a, b): the block's middle; for a last block
        that reaches beyond the map (span), the map's last cell."""
        col, row = self.reveal // 2 + self.step * a, self.reveal // 2 + self.step * b
        if self.cols is not None and self.rows is not None:
            col, row = min(col, self.cols - 1), min(row, self.rows - 1)
        return col, row

    def span(self, cells):
        """How many blocks lie along an axis of `cells` cells: one for every middle cell that lies
        on the map. A kind that leaves no fog (block beside block) has one more where cells are
        left past the last of them: the map's last cell is its middle."""
        n = (cells - self.reveal // 2 - 1) // self.step + 1
        return n + (self.step == self.reveal and n * self.step < cells)

    def layout(self):
        """Every block of the zone by the run's kind: (a, b), row by row from the top-left."""
        return [(a, b) for b in range(self.span(self.rows)) for a in range(self.span(self.cols))]

    def opened_less(self, color, col, row):
        """The block around (col, row) on the capture `color` of the plain map shows what an
        exploration leaves that opens less than the run's kind says: every cell but the block's
        outer ones is open, and the outer ones are fog (RING_FOG of those that are read, which
        have to be RING_READ of them). Where an exploration opens the whole block no other
        player's leaves this: one that opens all the inner cells opens seven of a 5 x 5 block's
        sixteen outer ones at the least."""
        half = self.reveal // 2
        fog = set(self.block_fog(color, col, row))
        cells = [(c, r) for r in range(max(row - half, 0), min(row + half, self.rows - 1) + 1)
                 for c in range(max(col - half, 0), min(col + half, self.cols - 1) + 1)]
        ring = [cr for cr in cells if max(abs(cr[0] - col), abs(cr[1] - row)) == half]
        read = [cr for cr in ring if self.in_clear(*self.spot(*cr))]
        inner = [cr for cr in cells if cr not in ring]
        return bool(ring and inner and len(read) >= len(ring) * RING_READ and sum(cr in fog for cr in read) >= len(read) * RING_FOG
                    and all(self.in_clear(*self.spot(*cr)) and cr not in fog for cr in inner))

    def plan_key(self, a, b):
        """The block (a, b)'s name in the plan (block_key)."""
        return block_key(self.reveal, *self.middle(a, b))

    def blocks(self):
        """The blocks that are still to be looked at: (a, b), see middle. The blocks themselves are
        laid out from the top-left corner by the run's kind of 开图 (PATTERNS; on 60 x 60 cells
        5x5: 12 x 12 blocks around the cells 2, 7, 12, ... of every axis; 3x3-1: 15 x 15 around
        1, 5, 9, ...; 3x3-2: 12 x 12 around 1, 6, 11, ...). Their
        order: those no fleet was ever sent to first, then the others; among each the nearest
        to our base first, where the base is known (a fleet is back sooner from there), else row
        by row from the top-left. Not those seen open less than
        OPEN_TRUST ago, nor those a fleet was sent to less than RESEND ago."""
        now = time.time()
        order = self.layout()
        if self.base is not None:
            far = lambda ab: (self.middle(*ab)[0] - self.base[0]) ** 2 + (self.middle(*ab)[1] - self.base[1]) ** 2
            order.sort(key=far)
        # (a block no fleet was ever sent to is fog for sure; one that was is most likely open by now and only has
        # to be looked at, which takes drags and a view that is borne out: jx, 2026-12-31, the last ten blocks under
        # fog were never come to, behind forty-six that had been sent to. A block that was put off and never sent
        # to is fog as well: it keeps its place among the first once its time is up)
        order.sort(key=lambda ab: self.plan_key(*ab) in self.plan["sent"])
        for a, b in order:
            key = self.plan_key(a, b)
            if now - self.plan["open"].get(key, 0) < OPEN_TRUST or now - self.plan["sent"].get(key, 0) < RESEND:
                continue
            if now - self.plan.get("stuck", {}).get(key, 0) < STUCK_TRUST:
                continue
            yield a, b

    def put_off(self, keys):
        """The blocks `keys`, which could not be reached while one after them could, are left
        alone for STUCK_TRUST. An empty list for the next ones."""
        for key in keys:
            log(f"The block {key} could not be reached; left alone for {STUCK_TRUST // 60} min")
            self.plan.setdefault("stuck", {})[key] = time.time()
        if keys:
            save_state(self.state)
        return []

    def round(self):
        """One visit of the map: every idle fleet is sent to the next block; with few 幻想币 (low)
        the fleets go to the mines first and only those that low_plan keeps for fog open
        blocks, with nothing bought and nothing fought. A 船坞工坊 that is known takes its fleets
        before the blocks also with coins enough (workshop_first), and the run does not end on
        a map that is open while one stands on it. What came of it: "done" (no block is
        left), "sent" or "none" (fleets sent, or none idle or none could be sent this time),
        "blocked" (self.blocked says why)."""
        if self.cols is None or self.resurvey:
            self.resurvey = False
            if not self.learn_grid():
                return "blocked" if self.blocked else "none"    # ("none": tried again in the next round)
        self.round_idle = 0
        if self.need_base and (self.base is None or self.base_guess):
            # (the user, 2027-01-01: "搬家好了以后开图，我搬到04". Fleets sent before the base has landed would fly from
            # another zone, forty minutes for a block: the zone's map is opened only once our base stands on it. Its
            # cell also says which blocks are near: those come first)
            seen = self.plain_map()
            cell = self.find_base() if seen is not None else False
            if not cell:
                log(f"Our base is not on the map of {self.name}" + (" (it stands in another zone, or has not landed yet)" if cell is None else
                                                                  ": the map could not be gone through") + ": no block is opened; looked for again on the next visit")
                self.base = None            # (also one that was gone by unseen, and is not borne out any more)
                if self.auto and cell is None:
                    self.zone_sure = False  # (it has moved: the galaxy's page says where to, on the next visit)
                seen = self.plain_map()
                idle = [] if seen is None else self.free_fleets(seen[1])
                if self.low() and idle:
                    # (few 幻想币: the fleets sit in mines whatever the map's state. With the base not here every mine
                    # is a long way off: this zone's as the other zones', an hour left and its time read for sure)
                    came = self.mine_round(idle, away=True)
                    self.round_idle = max(self.round_idle, 1)
                    return came
                self.round_idle = 1
                return "none"
            if self.base != cell:
                log(f"Our base in {self.name} stands at about {(self.x0 + cell[0], self.y0 + cell[1])}: the blocks nearest to it come first")
            self.base = cell
        seen = self.plain_map()
        color, gs = seen if seen is not None else self.look()
        idle = self.free_fleets(gs)
        if seen is not None and idle:
            idle = self.mend(color, idle)   # (a fleet low on energy goes to repair, not out)
        if seen is not None:
            self.note_mines(seen[1])
        posted = None
        if seen is not None and idle and not self.low():
            posted = self.workshop_first(idle)
        if posted is not None:
            # (pages were opened for it: the map is looked at anew, and a visit that ended in there ends here)
            seen = self.plain_map()
            if self.blocked:
                return "blocked"
            if seen is None or self.short or self.stop_requested:
                self.round_idle = max(len(idle), 1)
                return "sent" if posted else "none"
            color, gs = seen
        posted = posted or 0
        left = list(self.blocks())
        own = {self.plan_key(a, b) for a, b in self.layout()}   # (a plan may hold the marks of another kind's blocks: not this run's)
        if not left and self.low():
            # (with few coins the fleets sit in mines whatever the map's state: the run does not end on a map that is
            # open, it says so once, in the words the end of a run has, and goes on for the mines)
            now = time.time()
            if not self.done_said and not any(key in own and now - t < STUCK_TRUST and now - self.plan["open"].get(key, 0) >= OPEN_TRUST
                                              for key, t in self.plan.get("stuck", {}).items()):
                self.done_said = True
                log(f"开图: every block of {self.name} is open or has a fleet under way: nothing is left to send (with few 幻想币 the run goes on, for the mines)")
            if not idle or seen is None:
                return "none"
            return self.mine_round(idle)
        if not left:
            now = time.time()
            off = [key for key, t in self.plan.get("stuck", {}).items()
                   if key in own and now - t < STUCK_TRUST and now - self.plan["open"].get(key, 0) >= OPEN_TRUST]
            if off:
                # (blocks are only put off: looked at again later, from the main page. The run does not end on them:
                # what keeps them, a thing that stands on their cells, the banner of a tracked task, may go)
                log(f"Nothing is left to send but to {len(off)} block(s) that are put off: looked at again when their time is up")
                self.round_idle = max(len(idle), 1)
                return "none"
            if self.workshops():
                # ("如果有工厂，提前排船坐": the run does not end on a map that is open while a 船坞工坊 stands on it, as it
                # does not with few coins: it says once that the map is open, and goes on for the 船坞工坊. The fleets
                # that were kept for fog go there as well: no fog is left for them)
                if not self.done_said:
                    self.done_said = True
                    log(f"开图: every block of {self.name} is open or has a fleet under way: nothing is left to send (a 船坞工坊 stands on the map: "
                        f"the run goes on, for it)")
                more = self.mine_zone(idle, only=WORKSHOP)[0] if idle and seen is not None else 0
                if self.blocked:
                    return "blocked"
                self.round_idle = len(idle)
                return "sent" if posted + more else "none"
            return "done"
        self.round_idle = len(idle)
        log(f"Fleets idle: {', '.join(str(k + 1) for k in idle) or 'none'}; blocks not known open: "
            f"{len(left) + sum(1 for key, t in self.plan['sent'].items() if key in own and time.time() - t < RESEND)}")
        if not idle:
            return "sent" if posted else "none"
        sent, few = posted, self.low()
        if few:
            # (the user, 2027-01-01: "如果币少于300，就专门去坐矿，不应该在开图或者打怪这种耗币的"; and, of the 星际指令
            # that grow back: "可以但是只留最小的两条船，你要算个动态平衡，太多船留着开图也很浪费". Nothing is bought,
            # nothing fought: the mines first, then fog by the fleets that low_plan keeps for it)
            if seen is None:
                return "none"
            home = list(idle)
            idle, mined = self.low_plan(home, color)
            sent += mined
            log(f"For fog with what has grown back: {', '.join(f'fleet {f + 1}' for f in idle) or 'no fleet'}")
            if not idle or self.short or self.astray or not self.on_zone(self.look()[1]):
                # (no fleet is kept for fog, or the own map is not on the page: those that went nowhere count as idle)
                self.round_idle = len(home) if not sent or self.astray or not self.on_zone(self.look()[1]) else 0
                return "sent" if sent else "none"
            # (the fleets that found no seat are not asked again on this visit: a fleet that shows 空闲中 with nothing
            # it may do would end the visit at once, with the fog fleets under way and back in eight minutes)
            self.skip_fleets.update(home)
        if self.origin is None and not self.anchor_view():
            self.blocked = "the map could not be dragged to its top-left corner"
            return "blocked"
        failed = []                         # (the blocks that could not be reached, one after the other)
        doubts, held = 0, False             # (picks that could not bear the view out; one that could)
        for a, b in left:
            if not idle or self.stop_requested or self.blocked or self.short or (self.low() and not few):
                break                       # (also when the coins ran low in this round: the next one is the mines')
            if HUNT_FLEET in idle and not self.dry_run and not few:
                # (the user, 2026-12-31: "开图过程本图有那种黄色的大船就打，是高分的，划算", "只拿最大的船打": the
                # ships in sight are noted with every view the round passes, and the strongest fleet goes to one
                # that is known before it opens a block)
                seen = self.plain_map()
                if seen is not None and self.hunt(seen[0]):
                    idle.remove(HUNT_FLEET)
                    sent += 1
                    if not idle:
                        break
                if self.short or (self.low() and not few):
                    break                   # (the hunt asked for 星际指令 and none were bought: no block either)
                if not self.on_zone(self.look()[1]):
                    self.say_covered("a big ship was looked for")
                    break
            key, (col, row) = self.plan_key(a, b), self.middle(a, b)
            began, drags = time.monotonic(), self.drags
            at = self.pick(col, row)
            if self.plain_color is not None and self.plain_origin is not None and self.plain_origin == self.origin:
                self.note_ships(self.plain_color)   # (the ships on the view the block was picked on: for this round or a later one)
                self.note_mines(cv2.cvtColor(self.plain_color[..., :3], cv2.COLOR_RGB2GRAY))    # (and the mines, for a round with few coins)
            if time.monotonic() - began >= SLOW_PICK:
                log(f"(block {a + 1},{b + 1}: {at if isinstance(at, str) or at is None else 'a cell picked'} after {time.monotonic() - began:.0f} s "
                    f"and {self.drags - drags} drags)")
            doubts, held = doubts + (at == "unsure"), held or isinstance(at, tuple) or at in ("open", "stuck", "covered")
            if at == "open":
                failed = self.put_off(failed)
                self.plan["open"][key] = time.time()
                self.plan["sent"].pop(key, None)
                self.plan.get("stuck", {}).pop(key, None)
                save_state(self.state)
                continue
            if at == "covered":
                # (the banner goes when its task is done, or another one is tracked: looked at again later)
                failed = self.put_off(failed)
                log(f"The block around {(self.x0 + col, self.y0 + row)} lies under the banner of the task that is tracked (任务榜), where no tap "
                    f"reaches its cells; left alone for {STUCK_TRUST // 60} min")
                self.plan.setdefault("stuck", {})[key] = time.time()
                save_state(self.state)
                continue
            if at == "stuck":
                failed = self.put_off(failed)
                log(f"The block around {(self.x0 + col, self.y0 + row)}: its cells look like fog but give no 探索; left alone for {STUCK_TRUST // 60} min")
                self.plan.setdefault("stuck", {})[key] = time.time()
                save_state(self.state)
                continue
            if at in (None, "unsure", "page"):
                if not self.on_zone(self.look()[1]):
                    self.say_covered(f"block {a + 1},{b + 1} was looked for")
                    break
                if at is None and not self.stop_requested:
                    # (the block could not be brought into view, or no cell of it could be picked in all the tries.
                    # It is put off, so that it is not the first one tried on the next visit, once a block after it
                    # was reached: three in a row are no fault of theirs, the visit ends and none of them is put off)
                    failed.append(key)
                    if len(failed) >= 3:
                        log("Three blocks in a row could not be reached: this visit ends here")
                        failed = []
                        self.origin = None  # (what the three have in common is the view: from the corner on the next visit)
                        break
                else:
                    failed = self.put_off(failed)
                continue
            failed = self.put_off(failed)
            x, y, (c, r) = at
            if (key in self.plan["sent"] and self.plain_color is not None and self.plain_origin == self.origin
                    and self.opened_less(self.plain_color, col, row)):
                # (a fleet of ours was sent to this block's middle, and only the cells next to it are open: on this map
                # an exploration opens less than the run's kind takes it to. The user's kinds are picks, "开图只有那种
                # 5x5, 3x3隔一个，3x3隔两格这种": 5x5 on a map that opens 3x3, by a wrong tap or because the base moved
                # there with the run on, would fill every block cell by cell, several 星际指令 a block. One such block
                # may be an oddity of its own: it is put off, and opened as any other when it is still the only one
                # after that; the second ends the run, with nothing sent to either)
                first = self.misfits.setdefault(key, time.time())
                if len(self.misfits) >= MISFIT_BLOCKS:
                    self.close_cell_popup(x, y)
                    self.blocked = (f"开图 {self.pattern} does not fit {self.name}: an exploration opens fewer cells here than {self.reveal} x {self.reveal} "
                                    f"(the blocks around {', '.join(sorted(self.misfits))} were sent to, and only their inner cells are open). Nothing more "
                                    f"is sent: the entry of a kind that fits the map is to be started")
                    break
                if time.time() - first < STUCK_TRUST:
                    log(f"The block around {(self.x0 + col, self.y0 + row)} was sent to, and only its inner cells are open, as if an exploration opened "
                        f"less than {self.reveal} x {self.reveal} here: left alone for {STUCK_TRUST // 60} min (a second such block ends the run)")
                    self.close_cell_popup(x, y)
                    self.plan.setdefault("stuck", {})[key] = time.time()
                    save_state(self.state)
                    continue
            what = f"block {a + 1},{b + 1} (cell {self.x0 + c},{self.y0 + r})"
            fleet = idle.pop(0)             # (a fleet whose dispatch failed is not tried on the blocks that follow)
            went = self.send(x, y, fleet, what)
            if went == "again":             # (星际指令 were bought, and the cell's popup went with the gift page)
                at = self.pick(col, row)
                went = isinstance(at, tuple) and self.send(at[0], at[1], fleet, what, bought=True) is True
            if went is True:
                log(f"Fleet {fleet + 1} is under way to {what}")
                sent += 1
                self.plan["sent"][key] = time.time()
                self.plan.get("stuck", {}).pop(key, None)
                save_state(self.state)
            elif not self.dry_run and not self.blocked and not self.short:
                self.skip_fleets.add(fleet) # (not asked again on this visit: the others are not held up by it)
        if doubts and not held:
            self.origin = None              # (the view that was kept could not be borne out: from the corner next time)
            log(f"The view could not be borne out for any of the {doubts} block(s) looked for on this visit: the next one begins at the map's corner")
        if self.blocked:
            return "blocked"
        return "sent" if sent else "none"

    def say_covered(self, when):
        """Said once a visit, with the page kept (zs_odd): the page is not the zone's plain map
        any more, and the visit ends with fleets that may be idle. A visit that ended so used to
        say nothing: jx, 2027-01-02, three of them in an hour, each followed by five minutes on
        the main page, and nothing to tell what had been on the page."""
        if self.covered_said or self.stop_requested:
            return
        self.covered_said = True
        log(f"The page is not the zone's plain map any more ({when}): this visit ends here, its picture is kept (zs_odd)")
        self.save_debug("zs_odd")

    def unknown_page(self, gs):
        """Something of the game's that this script does not know lies over the map: not the
        plain map, not a cell's popup as the top thing (popup_cell: under a prompt its 探索 is
        dimmed), not 派遣舰队, not a thing for sale it closes, not the prompt it answers."""
        return not (self.on_zone(gs) or self.popup_cell(gs) is not None or self.at_place("ZZsListTitle", gs, SM["list_title"]) is not None
                    or self.offer(gs) or self.buy_ask(gs) or self.zs_gift(gs))

    # ------------------------------------------------------------------ 探索手册
    def book_dot(self, color):
        """The red dot on 探索手册's button: something can be claimed there."""
        x1, y1, x2, y2 = (int(round(v * self.sft)) for v in SM["book_dot"])
        box = color[y1:y2, x1:x2, :3].astype(int)
        return int(((box[:, :, 0] > 200) & (box[:, :, 1] < 90) & (box[:, :, 2] < 110)).sum()) >= DOT_PIXELS

    def book_open(self, gs):
        """探索手册 as the top thing on the page: its title at its place, as bright as its picture."""
        c = self.at_place("ZZsBookTitle", gs, SM["book_title"])
        return c is not None and self.brightness("ZZsBookTitle", gs, c) >= BRIGHT

    def close_book(self):
        """探索手册, seen open as the top thing on the page, is closed by one tap on its
        点击空白处关闭, and the map page is waited for: no second tap while it fades. With the
        handbook gone the same spot is 商店 of the map page's bar (jx, 2026-12-30 20:55: a second
        tap, a second and a half after the first, opened the shop). True when the map page is
        back. Every way that meets an open handbook closes it by this."""
        self.click(*SM["book_hint"], 0.5, "点击空白处关闭 (探索手册)", force=True)
        return self.zs_map(self.wait_plain(self.zs_map, 4.0)[1])

    def book_tab(self, color, x):
        """The handbook's tab at x is the chosen one: its button is orange (the others are the
        panel's dark blue)."""
        y, k = SM["book_tab_y"], self.sft
        r, g, b = color[int((y + 9) * k):int((y + 12) * k), int((x - 28) * k):int((x + 28) * k), :3].astype(float).reshape(-1, 3).mean(0)
        return r > 200 and g > 80 and b < 60

    def claim_book(self):
        """探索手册's rewards that can be claimed are claimed (the user, 2026-12-30: "探索手册如果有可以
        领取的奖励及时领取"): on 手册任务 every task that is reached (领取 where 未达成 was; such
        rows come first, and a task goes on to its next mark and may be claimed again), on 补给礼包
        纪元卡's daily gift when it shows 领取. A 领取 counts when its gift page came (恭喜获得),
        which is closed again; one that brings none ends the tab. Only a 领取 at its picture's
        brightness is tapped, on a tab that is seen chosen: the packs for 点券 on 补给礼包 never.
        集结啦星友圈 is left alone (点击充能 spends 充能电池: not asked for). The handbook is closed
        by its 点击空白处关闭. How many were claimed."""
        if not self.tap_to(SM["book"], "探索手册", self.book_open, frm=self.on_zone, wait=PAGE_WAIT):
            log("探索手册 did not open")
            return 0
        x1, y1, x2, y2 = SM["book_list"]
        taken = 0
        for x, name in SM["book_tabs"]:
            color, gs = self.look()
            if self.zs_gift(gs):
                self.zs_close_gift()
                color, gs = self.look()
            if not self.book_open(gs):
                break
            if not self.book_tab(color, x):
                self.click(x, SM["book_tab_y"], 1.0, f"{name} (探索手册)", force=True)
                color, gs = self.look()
                if not (self.book_open(gs) and self.book_tab(color, x)):
                    log(f"探索手册: {name} is not seen chosen; nothing is tapped on it")
                    continue
            while taken < BOOK_CLAIMS and not self.stop_requested:
                spots = [c for c in self.lit("ZZsBookClaim", gs, LABEL_TH) if x1 <= c.x <= x2 and y1 <= c.y <= y2]
                if not spots:
                    break
                self.click(spots[0].x, spots[0].y, 1.0, f"领取 ({name}, 探索手册)", force=True)
                gs = self.wait_plain(self.zs_gift, 5.0)[1]
                if not self.zs_gift(gs):
                    log(f"探索手册: a 领取 on {name} brought no gift; the tab is left")
                    break
                taken += 1
                if not self.zs_close_gift():
                    break
                color, gs = self.look()
                if not (self.book_open(gs) and self.book_tab(color, x)):
                    break
        for _ in range(6):
            gs = self.look()[1]
            if self.on_zone(gs):
                break
            if self.zs_gift(gs):
                self.zs_close_gift()
            elif self.book_open(gs):
                self.close_book()
            else:
                pause(1.0)
        if not self.on_zone(self.look()[1]):
            log("探索手册 is not seen closed")
            self.save_debug("zs_odd")
        log(f"探索手册: {taken} reward(s) claimed" if taken else "探索手册: nothing to claim")
        return taken

    def maybe_book(self):
        """A look into 探索手册 when its button shows the red dot, or none was taken for BOOK_EVERY;
        from the plain map, between two dispatches. Not in a dry run."""
        now = time.monotonic()
        if self.dry_run or now < self.book_after:
            return
        seen = self.plain_map()
        if seen is None or not (self.book_dot(seen[0]) or now >= self.book_due):
            return
        taken = self.claim_book()
        now = time.monotonic()
        self.book_after, self.book_due = now + (BOOK_SOON if taken else BOOK_EVERY), now + BOOK_EVERY

    def wait_fleet(self, until):
        """On the map page with the fleets under way: a look every FLEET_POLL seconds until one
        that can be sent is idle again ("idle"). "time" when the time is up (`until`,
        time.monotonic()), "stop" on a stop, "gone" when the map page is not there any more."""
        while time.monotonic() < until:
            if self.stop_requested or not self.nap(FLEET_POLL):
                return "stop"
            seen = self.plain_map()         # (what came up over the map meanwhile, the game's offer, is closed)
            if seen is None:
                return "gone"
            if self.free_fleets(seen[1]):
                return "idle"
        return "time"

    def run(self):
        signal.signal(signal.SIGTERM, self.on_term)
        status, made, misses = 0, 0, 0
        try:
            while not self.stop_requested:
                if not self.dry_run:
                    if not self.wait_dice():
                        break
                    if self.dice_left():
                        continue            # (the dice run is on again: waited for as any other)
                self.visit_end = None       # (the time a run has for visits: for each visit of the map anew)
                if not self.enter():
                    misses += 1
                    home = self.inside and not self.stop_requested and self.go_home()
                    if home:
                        self.resume_dice()  # (a dice run that was stopped for it is not left off)
                    if home and self.no_icon and misses < ENTER_TRIES and self.nap(ENTER_NAP):
                        continue            # (the main page is there: what kept 星际探险 from opening may have passed)
                    status = 1
                    break
                misses = 0
                if self.base_turn():
                    # (our army's base was visited, or a fleet sent there: the map shows the battlefield now. Home,
                    # and the zone's own map is opened anew by the next pass; the dice are looked at on the way)
                    if not self.go_home():
                        status = 1
                        break
                    continue
                stay, empty = time.monotonic() + MAP_STAY, False
                self.skip_fleets = set()
                self.short = self.covered_said = False
                self.count_coins()          # (幻想币, once a visit: with few of them the fleets only sit in mines)
                while True:
                    came = self.round()
                    made += 1
                    if came in ("sent", "none", "done") and not self.stop_requested:
                        self.maybe_book()   # (between two dispatches, on the plain map: the handbook's rewards)
                    if came not in ("sent", "none") or self.dry_run or made == self.rounds or self.stop_requested:
                        break
                    if self.short or (came == "none" and self.round_idle):
                        empty = True        # (the round had idle fleets and could send none: not tried over and over)
                        break
                    why = self.wait_fleet(stay)
                    if why != "idle":       # ("time": the dice are looked at again; a stop; the map page is gone)
                        empty = why == "gone"
                        if empty:
                            self.say_covered("the fleets were waited for")
                        break
                if came == "blocked" and self.unknown_page(self.look()[1]):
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
                    log(f"开图: every block of {self.name} is open or has a fleet under way: nothing is left to send")
                    break
                if came == "blocked" or self.dry_run or made == self.rounds:
                    log("开图 ends here: " + (self.blocked or ("a dry run makes one round" if self.dry_run else f"{made} of {self.rounds} rounds made")))
                    break
                # (out of 星际指令 with none to buy: one grows back in about half an hour, and nothing can be sent before)
                if empty and not self.nap(ACTION_NAP if self.short else POLL):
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
    task = StarMap(dry_run=args.dry, rounds=args.rounds, zone=args.zone, resurvey=args.survey, base=args.base, pattern=args.pattern)
    log(f"开图 {args.pattern}: an exploration opens {task.reveal} x {task.reveal} cells, the cells that fleets are sent to are {task.step} apart")
    try:
        status = task.run()
    finally:
        device.show_overlay()
    return 143 if task.stop_requested else status


def cell_arg(text):
    """--base: "COL,ROW", a cell of the zone counted from its top-left one."""
    m = re.fullmatch(r"(\d{1,3}),(\d{1,3})", text.strip())
    if not m:
        raise argparse.ArgumentTypeError(f"a cell is COL,ROW (two numbers from 0 on), not {text!r}")
    return int(m.group(1)), int(m.group(2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="开图: a zone's fog is opened block by block, from the top-left corner")
    parser.add_argument("--adb", metavar="SERIAL", help="the Android device, e.g. 127.0.0.1:5555 inside the cloud phone")
    parser.add_argument("--delay", type=int, default=0, help="seconds to wait before starting")
    parser.add_argument("--dry", action="store_true", help="one round: cells are picked and read, 派遣舰队 is opened, no fleet is sent")
    parser.add_argument("--rounds", type=int, default=0, metavar="N",
                        help="end after N visits of the map (each sends every idle fleet once); 0, the default: go on until the map is open")
    parser.add_argument("--pattern", required=True, choices=sorted(PATTERNS),
                        help="the kind of 开图: 5x5 (an exploration opens 5 x 5 cells: block beside block, no fog left), 3x3-1 (it "
                             "opens 3 x 3: a row and a column of cells stay under fog between two explorations) or 3x3-2 (3 x 3 "
                             "too: two rows and two columns stay)")
    parser.add_argument("--zone", default="battle", metavar="N",
                        help="the zone: auto (the one our base stands in, read from the galaxy's page: the panel's entries), battle, "
                             "the default (彼岸争夺战场), or 1 to 6 (彼岸0N区)")
    parser.add_argument("--base", type=cell_arg, metavar="COL,ROW",
                        help="our base's cell in the zone, counted from the zone's top-left cell (0,0): the blocks nearest to it are "
                             "opened first (a fleet is back sooner from there). The battlefield's is known; another zone without it "
                             "is opened row by row from the top-left")
    parser.add_argument("--survey", action="store_true",
                        help="measure the zone's grid anew in the first round (two cells near the top-left corner and one near the "
                             "bottom-right one are asked for their coordinates; nothing is sent for it)")
    parser.add_argument("--debug-shots", action="store_true", help="save pages to pics/<platform>/zone/debug/")
    args = parser.parse_args()
    if not args.adb:
        parser.error("--adb SERIAL is needed (the script runs on a device)")
    args.zone = args.zone if args.zone in ZONES else f"{int(args.zone):02d}" if args.zone.isdigit() else args.zone
    if args.zone not in ZONES and args.zone != "auto":
        parser.error(f"--zone: auto, battle or 1 to 6, not {args.zone}")
    sys.exit(main(args))
