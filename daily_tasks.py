"""每日任务: the day's routine on an Android device over adb, `daily_tasks.py --adb SERIAL`, the
script behind the 日常 entries of the cloud phone's panel (cloudphone/).

On the zone scripts' helpers, world_boss.py's way to the main page and back and arena_fight.py's
fights, with pictures at the Mac reference scale (pics/mac/zone/dt_*.png, cut on the phone; the
pages themselves are in pics/mac/zone/pages/daily/). The steps, in this order (--only picks some):

    star    超级幸运星 (main page, right): 跳过动画 ticked, then 免费次数 on the tabs 普通幸运星
            and 荣耀幸运星, ten free spins a day each; the gift of a spin closes by a tap beside
            its 炫耀. The two buttons beside 免费次数 spin for 点券: never tapped.
            The draws come first, the user's order: these two wheels, then 抽奖's two
            machines (the next two steps), then the rest.
    box     抽奖 (main page, left) -> 盲盒机: 普通盲盒, 抽十次 once -> the ten gifts (炫耀 shares
            them: closed by a tap beside it).
    gacha   抽奖's tab 扭蛋机: 扭50次 once -> the gifts on the dimmed page (a tap closes them).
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
    welfare 超值福利 (main page, right): on 推荐商品 the first pack's 免费; on 至尊卡 the card's
            领取; the strip of tabs scrolls: on 星际特权 每日福利's 领取, then 权益+ -> 特权+: its
            领取, closed by a tap beside it; on 充值, down the list at 购买钻石, the first tile's
            免费 (钻石×10, 每日一次). The rest of that tab sells for money.
    circle  星友圈 (main page, left) -> 圈子建设 -> 建设星友圈: the day's ten builds, the first 免费建设,
            the others 建设 for diamonds (30, 50, 120, 200, 200, 300 x4), each behind the prompt
            "是否花费N钻石进行一次星友圈建设?" (确定). With ten made the button is grey: 今日建设:10/10.
    factory 梦幻星域 (main page, right) -> 生产管理: a list of factories that scrolls. Every 木材厂,
            采石厂 and 水滴工厂 (three of each): 领取 when its product is ready, then 生产.
    cat     梦幻星域 -> the purple cat's bubble over the statue -> 猫神圈: the gift box (领取礼盒;
            明天再来 afterwards), 送礼物 once, 杂货铺 (梦幻商店: on 猫猫 the six kittens for 200 星域币
            each; on 商品 the first tile's 免费 and the second, 星域币 for 150 diamonds, 最大) and
            培育室 (带我走 for a cat that is grown; the "+" of an empty floor -> 确定 puts a kitten
            there).
    tree    梦幻星域, the tree: the coin bubble on it (the day's 星域币), then its "!!" -> 生命树:
            every 领取 of a task that is done, then the order row: fifteen orders a day (今日提交:
            N次). Up to the eighth an order carries a multiple and is submitted (提交) when it
            pays more than 500 星域币, else refreshed (the arrows: 免费 once, then 5 diamonds more
            each time up to 50); from the eighth on they are submitted as they come.
    visit   梦幻星域 -> 排行榜 -> 双人榜 (the board opens on 单人榜 each time): 参观 of the first five
            pairs, one after the other, each map's 点赞 (bottom right), then 回家.
    produce 梦幻星域 -> 生产管理 -> 一键生产 -> 一键领取并生产. A 限时礼包 banner comes up on the map
            now and then: closed by a tap beside it. 返回领地 leads back to the main page.
    friend  the list button (main page, top right) -> 好友 -> 朋友圈: the third friend's avatar
            -> 送礼 -> 互动礼物: 派飞警 (1 diamond) and 防护罩 (3), each: its tile, 赠送, 赠送确认's
            赠送. One of each a day: 今日限兑 under a gift reads 0/10 until then.
    chat    the chat line (main page, under 人口) -> the chat. The red packets that are not taken
            yet stand as tiles on a strip at its right: a tile -> the packet's 领取 -> 恭喜获得 ->
            its list -> ←. Then 谢谢 into the chat (one diamond), typed on the phone's keyboard.
            The day's first visit shows 社区规范: 我已知晓 (ten diamonds).
    fuel    星球活动's last tab, 燃料补给 (the strip of tabs is dragged for it): 燃料补给站's two
            cards, fifty dice each, to be taken from 11:30 to 14:30 and from 18:30 to 20:30 by
            Beijing's clock. A card's button, at a fixed place: 未解锁 outside its hours, 领取 on
            yellow in them (tapped), 已领取 afterwards. A run outside the hours finds nothing to
            take; the list has this step as an entry of its own, for a timed slot in the hours.
            The list has 星域收骰子 as an entry of its own (--only produce --any-game --start-dice):
            the factories' products are dice and take 13 h 29 min, so the entry repeats by an
            interval ("every": 810 minutes in the list; the supervisor times it anew from each
            run's end), and after the step the dice run is started, was it on before or not.
    stone   猫神符石 (main page, top row). Its buttons never move: each is tapped at its fixed
            place and the capture only tells which page is open (the user's rule). 一键合成 ->
            the level list -> 9级及以下 -> 确定, again and again: the dialog closes when stones were
            merged and stays as it is when none are left to merge, then its X. Then 切50次 is
            ticked and 切石头 tapped once: fifty new stones, for the next day's merging; 返回.
    starshop 星际探险 (main page, bottom right; the map of the game's 8.0.0) -> 商店: 星际商店's first
            two rows are bought out (the user's rule, 2026-12-30: "每天商店里最上面两排买光"). Six
            tiles at fixed places: one that is not stamped 已兑换 -> 购买确认 -> 最大 -> 购买 ->
            恭喜获得 (the first tile is 免费: no dialog). 2260 diamonds on a day that begins with
            nothing bought (幻想币 x50 three times, x100 twice; the three 舰队加速器 10, 10 and 5 times).

What a page shows decides what is done: a gift that reads 已领取, a day without 签到, a row that
is not in turn, a board without thumbs are left alone, so a second run on the same day does
nothing twice. The two draws and the stones' cut leave no trace on their pages: that they were made is kept for the
day in daily_tasks.json, beside this script (so is the count of the arena's fights, for when the
ticket counter is not read). The day is the game's: it turns at 0:00 Beijing time, and a game
that was open then shows the new day only after its next start (restart_game.py, 重启游戏: a task
of its own, run ahead of this one by a timed slot or by hand). This script does not restart the
game, and it does not run on one that was not started since 0:00 (run; --any-game to run anyway,
as the list's 燃料补给 entry does: the user wants no restart for it).

The game's own dice run (自动投掷中) is the user's. One that is on is ended on the way to the main
page (a tap does that) and started again once the steps are done, by a long press on the dice
button. While it visits another planet nothing is tapped, a visit is never ended early: it is
waited for, 30 minutes a run at most, and the main page comes back by itself (WorldBoss's
reach_main, wait_visit and resume_dice: the boss fights do the same).

Nothing is bought but the two rows of 星际礼遇 (20 and 100 diamonds; a prompt that does not read
exactly its price is cancelled), the challenges' tickets (最大 of a day's limit, once a tab), the
arena's refreshes, the shop's tiles of SHOP (6100 diamonds and 600 medals a day), 星友圈's builds
(1800), 梦幻商店's 星域币 (3000; its kittens cost 星域币) and the refreshes of 生命树's order (1025 on
jx's first day). 购买确认 has
the title and the 购买 of the dialog that sells dice in a fight (the same pictures match both):
its 购买 is tapped only with 每日限购 on it and, under it, the challenge page's own tabs or a
shop's (the arena's, 梦幻商店), there with the tile's own price on the button. Dice are not bought anywhere else: the
shop's 随机骰子 (200 diamonds, once a day) is the one purchase of dice the user asked for.
"""
import argparse
import functools
import json
import os
import re
import signal
import sys
import time

import cv2
import numpy as np

from adb_device import AdbLost
import arena_fight
from restart_game import before_today
from arena_fight import ArenaFight, targets_floor
from click import current_device
from click import drag as device_drag
from common import single_find_map
import fixed_places
from fixed_places import find_all_with_path, get_center_with_path
from log_helper import log
from world_boss import PAGE_WAIT, SALE_WHAT
from zone_explore import Point, pause, MATCH_TH, CONTINUE_TAP_DY, _code_version, PlayedElsewhere, read_bag_count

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
    "item_x": (162.0, -4.0),            # the X of 道具详情, from the middle of its title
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
    "build_blank": (248.0, 720.0),      # beside 建设星友圈: closes it
    "realm_blank": (248.0, 730.0),      # beside the 梦幻星域 map's 限时礼包 banner (under it): closes it
    "manage_dx": -5.0, "manage_dy": -27.0,      # the map's 生产管理 button, from the middle of its label
    "rank_icon_dy": -23.0,              # ... its 排行榜 button, from the label
    "rank_icon": (48.0, 180.0),         # ... and the button's own place on our map, for when its label is covered
    "rank_icon_visit": (48.5, 187.0),   # ... and on a map that is visited (7 px lower)
    "fac_band": (35.0, 145.0),          # a factory's 生产 (58) and 领取 (123) lie this far under the middle of its name
    "fac_min_x": 115.0,                 # ... and right of its picture,
    "fac_window": 795.0,                # in sight above this height (the bar with 一键生产 lies below)
    "fac_grip_x": 60.0, "fac_grip_dy": 85.0,    # where a drag of the list begins: on a factory's picture, this far
                                                # under its title's 前往
    "cat_box_dy": -40.0,                # 猫神圈's gift box, from the middle of 领取礼盒
    "cat_send_dx": 6.0, "cat_send_dy": -35.0,   # ... its 送礼物 button, from the label
    "cat_shop_dy": -22.0,               # ... its 杂货铺 button, from the label
    "ms_tile_dy": -10.0,                # a tile of 梦幻商店, from the middle of its price
    "ms_kitten_min_y": 480.0,           # the kittens' rows of its tab 猫猫 lie below this (the last two)
    "room_blank": (248.0, 740.0),       # beside the 恭喜获得 of a grown cat (培育室): closes it
    "tree_count": (-144.0, -58.0, -94.0, -36.0),    # the strip that holds "N次）" of 今日提交, from the middle of 提交
    "tree_coin": (-268.0, 14.0, -219.0, 27.5),      # ... the count under the order's 星域币
    "tree_refresh": (42.0, -48.0),      # ... the order's refresh arrows
    "rb_podium_dy": 330.0,              # the podium's 参观 lie less than this under the board's title, the list's more
    "rb_visit_dy": -16.0,               # a 参观 button, from the middle of its word
    "like_dy": -25.0,                   # the thumb, from the middle of 点赞
    # 星际探险 of the game's 8.0.0 and its shop: fixed places
    "zs_icon": (460.0, 715.0),          # the main page's 星际探险 (bottom right)
    "zs_bar_shop": (231.5, 820.0),      # the map page's bottom bar: 商店 (where its picture is, and where it is tapped)
    "zs_back": (33.0, 821.0),           # ... and its "<"
    "zs_shop_title": (248.0, 143.0),    # 星际商店 (where its picture is)
    "zs_shop_blank": (248.0, 855.0),    # under the shop's frame: closes it (点击空白处关闭)
    "zs_tiles_x": (118.5, 249.5, 381.0),        # the shop's three columns ...
    "zs_tiles_y": (242.5, 407.0),       # ... and its first two rows: where a tile's 已兑换 stamp is
    "zs_tile_buy_dy": 73.5,             # a tile's price bar, under its stamp
    "zs_item_dy": 28.0,                 # a tile's name, under its stamp (where its picture is)
    "zs_bar": (44.0, 73.5, 4.0, 5.0),   # the price bar's own colour, beside the price: from the stamp's place, and half the box
    "zs_gift_blank": (248.0, 620.0),    # under a gift's 点击任意处继续 (for a gift page whose hint is not found)
    "zs_buy_title": (248.0, 309.5),     # 购买确认 (where its picture is)
    "zs_max": (372.0, 468.5),           # its 最大 ...
    "zs_max_half": (18.0, 9.0),         # ... and half the size of the box its colour is read in
    "zs_buy": (248.5, 514.0),           # its 购买 (the button's middle)
    # ... the bar on top, the list of fleets and the game's prompt for 星际指令 (star_map.py's too)
    "zs_fleets_x": (143.0, 201.0, 259.0, 317.0, 375.0), "zs_fleet_y": 69.5,     # 空闲中 under each fleet of the bar on top
    "zs_in_base_dx": -3.5,              # 据点中.. there: its picture (cut without the dots) lies this far left of 空闲中's
    "zs_list_title": (245.0, 122.5),    # 派遣舰队 (where its picture is)
    "zs_list_close": (440.0, 100.0),    # above the list: closes it, no fleet is sent
    "zs_card_dy": 124.2,                # the distance of two fleets' cards in it
    "zs_buy_ask": (244.0, 410.0),       # 是否花费150幻想币购买星际指令×5? (where its picture is) ...
    "zs_buy_cancel": (143.0, 551.0),    # ... and that prompt's 取消
    # ... the battlefield's map from another zone's: our army's base stands there, and 前往据点 is offered only there
    "zs_zone": (85.0, 106.0),           # 彼岸争夺战场 over the map (where its picture is)
    "zs_overview": (460.0, 733.0),      # the round button at the map page's bottom right: the galaxy's zones
    "zs_galaxy_title": (210.25, 106.5), # 彼岸星河, the title of the galaxy's page (where its picture is)
    "zs_galaxy_battle": (247.25, 531.5),        # the battlefield's label on that page (where its picture is) ...
    "zs_battle_island": (248.0, 480.0), # ... and its island over it: its middle; tapped at ...
    "zs_battle_spots": ((248.0, 464.0), (264.0, 490.0), (232.0, 490.0)),    # ... these places, one after the other (a fleet
                                        # of ours on its way between two zones is drawn on the islands, and takes the tap)
    "zs_galaxy_blank": ((330.0, 590.0), (165.0, 590.0), (410.0, 245.0)),   # empty parts of the galaxy's page, between the
                                        # islands: a tap on one closes the popup of such a fleet (the one furthest from
                                        # that popup's buttons is taken)
    "zs_fleet_back": (0.0, 46.0),       # 返航 of that popup, from its 加速
    # ... our army's base (据点): the day's 报到. All fixed: 前往据点 brings the base to the map's middle
    "zs_army": (38.0, 205.0),           # our army at the map page's left side (归帆远征军 on jx; where it is tapped)
    "zs_army_go": (407.0, 298.0),       # 前往据点 on its page (where its picture is, and where it is tapped)
    "zs_army_blank": (248.0, 818.0),    # that page's 点击空白处关闭
    "zs_base": (248.0, 436.0),          # the base on the map after 前往据点 (the map's middle; where it is tapped)
    "zs_zoom50": (170.0, 740.0),        # the zoom's 50% at the map page's foot (where it is tapped; the places on the map are
                                        # those of a map at 50%)
    # (pages that 开图 opens, star_map.py; here for the way home of every script: a run cut off on one leaves it open)
    "zs_fleets_title": (248.75, 116.25), "zs_fleets_blank": (248.0, 868.0),     # 我的舰队 (队伍): its title, its 点击空白处关闭
    "zs_repair_ask": (180.0, 417.25), "zs_repair_cancel": (157.0, 529.0),       # 是否确认修理舰队 ...: its words, its 取消
    "zs_forecast_go": (335.5, 604.25), "zs_forecast_cancel": (160.0, 604.0),    # 战斗预估: its 袭击 (never tapped here), its 取消
    "zs_ship_attack": (247.0, 708.5), "zs_ship_blank": (248.0, 785.0),          # a ship's page: 袭击 at its foot, its 点击空白处关闭
    "zs_bag_title": (248.25, 143.25), "zs_bag_blank": (248.0, 796.5),           # 星际背包: its title, its 点击空白处关闭
    "zs_mine_title": (276.25, 85.0), "zs_mine_blank": (248.0, 830.0),           # a mine's page: 星河矿脉 of its title, its 点击空白处关闭
    "zs_base_view": (424.5, 426.25),    # 查看 of the base's popup (where its picture is, and where it is tapped) ...
    "zs_base_name": (-313.5, -13.75),   # ... and 据点, the end of the popup's first line, from 查看
    "zs_base_title": (270.75, 67.25),   # 据点, the end of the title of the base's page (where its picture is)
    "zs_base_button": (248.75, 847.25), # the button at that page's foot: 派遣舰队, or 返航 with a fleet of ours inside
    "zs_base_left": (35.0, 845.0),      # its "<"
    "zs_base_post": (263.5, 518.0),     # 指挥所, the label of the building in the page's middle (where its picture is) ...
    "zs_post_tap": (265.0, 492.0),      # ... and the building over it (where it is tapped)
    "zs_base_energy": (76.0, 249.4),    # 能量 of the first fleet's card in the list the base's page opens (a line under
                                        # the title, 前往归帆据点: its cards are 13.9 px lower than those of the map's list) ...
    "zs_base_card_x": 230.0,            # ... and where a card is tapped
    "zs_post_title": (248.5, 106.5),    # 指挥所, the title of the building's page (where its picture is)
    "zs_post_report": (351.75, 241.5),  # 报到 of 每日报到 (where its picture is, and where it is tapped)
    "zs_post_done": (350.75, 235.25),   # 今日已报到, which stands there once the day's is made
    "zs_post_blank": (248.0, 857.0),    # that page's 点击空白处关闭
    # ... what the base gives for the day, with a fleet inside: 星港合金 for 星港券 at 资源库, 幻想币 for those in its shop
    "zs_store_tap": (133.0, 578.0),     # 资源库 on the base's page as it opens: the building at its lower left, whose upper part
                                        # shows above 停机区 (where it is tapped)
    "zs_store_title": (251.5, 155.25),  # 资源库 (where its picture is)
    "zs_store_blank": (248.0, 812.0),   # its 点击空白处关闭
    "zs_store_alloy": (158.0, 337.5),   # 星港合金, the name of its first tile (where its picture is) ...
    "zs_store_submit": (158.5, 446.25), # ... and that tile's 提交 (where its picture is, and where it is tapped)
    "zs_submit_title": (248.25, 289.5), # 提交物资 (where its picture is)
    "zs_submit_max": (374.5, 426.5),    # its 最大 ...
    "zs_submit_count": (160.0, 415.0, 305.0, 438.0),    # ... the number it sets (the box: x1, y1, x2, y2) ...
    "zs_submit_go": (248.5, 594.5),     # ... its 提交 ...
    "zs_submit_blank": (248.0, 653.0),  # ... and its 点击空白处关闭
    "zs_bshop_tap": (133.0, 322.0),     # 商店 on the base's page as it opens (upper left; where it is tapped)
    "zs_bshop_title": (248.5, 148.25),  # 据点商店 (where its picture is)
    "zs_bshop_blank": (248.0, 822.0),   # its 点击空白处关闭
    "zs_bshop_bar_dy": 38.25,           # a tile's price bar, under its name (where it is tapped; 个人已购满 stands there)
    "zs_bbuy_title": (247.25, 334.25),  # 购买确认 of that shop (where its picture is)
    "zs_bbuy_max": (374.5, 471.5),      # its 最大 ...
    "zs_bbuy_count": (160.0, 459.0, 305.0, 482.0),      # ... the number it sets ...
    "zs_bbuy_less": (139.0, 470.0),     # ... its "-" ...
    "zs_bbuy_go": (248.0, 521.0),       # ... its button with the price (the purchase) ...
    "zs_bbuy_blank": (248.0, 593.0),    # ... and its 点击空白处关闭
    "zs_return_ask": (243.75, 427.0),   # 是否确认返航? (where its picture is) ...
    "zs_return_ok": (339.0, 529.0), "zs_return_cancel": (157.0, 529.0),     # ... and that prompt's 确认 and 取消
    # 猫神符石: fixed places, all of them (the user's rule: nothing there moves)
    "stone_icon": (154.0, 142.0),       # the main page's top row: 猫神符石 ...
    "stone_label": (154.0, 168.5),      # ... and its label (where its picture is: a gift banner over the row hides it)
    "stone_cut": (250.0, 821.0),        # the page's 切石头, the word (where its picture is) ...
    "stone_cut_tap": (248.0, 838.0),    # ... and the middle of its button
    "stone_back": (72.0, 843.0),        # 返回
    "stone_merge": (431.0, 254.0),      # 一键合成
    "stone_title": (245.5, 320.0),      # its dialog's title (where its picture is)
    "stone_levels": (232.0, 381.0),     # the dialog's level list, its head ...
    "stone_level9": (232.0, 518.0),     # ... its last line, 9级及以下 (5级 to 9级, 27 px a line) ...
    "stone_opt9": (233.0, 518.0),       # the open list's last line (where its picture is)
    "stone_note": (238.0, 429.5),       # the middle of the note under the head: in sight only with the list closed
    "stone_ok": (248.0, 566.0),         # the dialog's 确定
    "stone_x": (420.0, 305.0),          # the dialog's X
    "stone_tick": (276.0, 784.5),       # the box of 切50次 ...
    "stone_tick_half": (12.0, 11.5),    # ... and half its size
    "stone_list": (15.0, 300.0, 482.0, 765.0),  # the stones' list (left, top, right, bottom)
    "stone_next": (461.0, 786.0),       # the list's ▶ under it (at the last page a tap changes nothing: it does not go round)
    "menu_friend_dy": -25.0,            # the side menu's 好友 button, from the middle of its label
    "menu_blank": (300.0, 880.0),       # beside that menu, at the main page's bottom edge (nothing there): closes it
    "fr_third": (-160.0, 245.0),        # the third friend's avatar, from the middle of 朋友圈 (the user's rule: this
                                        # place, whoever stands there)
    "fr_row_dy": 88.0,                  # ... and a row of that list: the next friend's avatar stands this far under it
    "fg_tile_dy": -30.0,                # a gift of the panel, from the middle of its name
    "fg_none": (19.0, 38.0, 8.0),       # 今日限兑's "兑 0/10" under a gift: this far from its name, within this
    "fg_limit": (-13.5, 38.0, 8.0),     # ... and the line's first words, 今日限: the counter is in sight
    "fg_gem": (-31.0, 19.0, 6.0),       # the currency on 赠送确认's button, from the middle of its 赠送 (and half the
                                        # patch): green for diamonds (74, 217, 124)
    "fg_x": (154.0, -5.0),              # that dialog's X, from the middle of its title
    "fg_blank": (248.0, 50.0),          # above the gift panel, and above a friend's page: closes them
    "chat_line_dx": 93.0,               # the main page's chat line, from the bubble at its left
    "chat_from_activity": (206.0, 13.5),    # ... and from the 星球活动 label, for a line without the bubble
    "chat_tile": (11.0, 130.0),         # the first red packet tile on the chat's right, from the middle of 社区规范
    "chat_tile_sides": (-17.5, 18.0, 2.0, 3.0),     # ... its side margins (from its middle; half the patch),
    "chat_tile_rows": (14.0, 18.0),                 # read at these heights of the tile: its lower part only. The
                                                    # sender's frame (cat's ears, hearts) lies on its top and comes
                                                    # down to its middle: blue 166 at -16 and 223 at 0 under one
                                                    # frame, 243 and more down here on every tile seen,
    "chat_tile_strip": ((-23.0, 0.0), (0.0, -32.0)),    # and the strip it stands on, beside and above it
    "chat_know_x": (178.0, -506.0),     # the X of the 社区规范 dialog, from the middle of its 我已知晓
    "chat_rules_x": 414.0,              # ... across the page: the dialog stands in its middle
    "act_strip_drag": (430.0, 825.0, 180.0, 825.0),     # one drag of the activity page's tabs: the last ones come in
    "fuel_spots": ((-103.0, 262.0), (98.0, 262.0)),     # the two cards' buttons of 燃料补给站, from the middle of
    "fuel_slack": 8.0,                                  # its title; a word within this of one is that button's
    "fuel_face": (38.0, 13.0),          # a button's face around its words, for its colour (half the patch)
    "red_blank": (248.0, 800.0),        # under a red packet: closes it, nothing taken
    "ime_keys": ((356.0, 773.0), (141.0, 701.0), (356.0, 629.0)),   # 9 (WXYZ), 4 (GHI), 3 (DEF) of the phone's
                                        # nine-key keyboard (搜狗), which is the system's and lies where it lies
    "ime_bar": (535.0, 585.0),          # ... and the heights its candidates lie between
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
MEDAL_ROUNDS = 3            # taps on a medal's place at most in one run (one takes all that are earned; a tap
                            # may be lost)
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
BUILD_TAPS = 14             # taps on 建设 at most in one run (ten builds a day)
FAC_KINDS = (("Wood", "木材厂"), ("Stone", "采石厂"), ("Water", "水滴工厂"))   # the factories started one by one
FAC_DRAGS = 10              # drags down the list of factories at most
FAC_STEP = 280.0            # ... each this long (a row and a half)
FAC_MOVED = 2.0             # the list moved when two looks differ by this much on average (a timer's seconds: less)
FAC_TRIES = 2               # taps a 生产 or a 领取 gets before it is left (no material, a full store: it stays)
MS_KITTENS = 8              # kittens bought at most in one run (six a day)
ROOM_TAPS = 10              # taps on 带我走, on an empty floor or on 确定 at most in one run (three floors)
TREE_GETS = 30              # 领取 of 生命树's tasks at most in one run
TREE_SUBMITS = 15           # orders submitted a day (the user's number)
TREE_PLAIN = 8              # ... from this many on they carry no multiple and are submitted as they come
TREE_COINS = 500            # before that, an order is submitted when it pays more 星域币 than this
TREE_REFRESHES = 60         # refreshes of the order at most in one run (26 on jx's first day: one free, then 5
                            # diamonds more each time up to 50)
TREE_ROW = (-340.0, -30.0, -60.0, 35.0)     # the order's cells and what it asks for, from the middle of 提交: what
TREE_ROW_MOVED = 2.0        # changes with a new order (two looks at it differ by this much on average),
TREE_ROW_WAIT = 6           # waited for this many seconds after a 提交 or a refresh before the row is read again
TREE_COIN_SCALES = (1.2, 1.25, 1.3, 1.35)   # the order's count is read_bag_count's "×N" at four fifths of the size:
TREE_COIN_AGREE = 3                     # read on the strip enlarged, and taken when this many of the sizes read a
                                        # number and all of those the same one. (One size that reads nothing does
                                        # not speak against the others: "×514" read nothing at 1.2 and 514 from
                                        # 1.25 on, and with all of three sizes asked for, jx's run of 2026-12-28
                                        # gave the day's orders up at the first one, unread seven looks in a row.
                                        # Two neighbouring sizes alone are not enough: they see nearly the same
                                        # pixels and would misread together. The saved orders read 4, 4 and 3.)
TREE_COUNT = {"cell": (44, 100), "digits": (27, 49), "rest": 0.75, "score": 0.9, "margin": 0.08}
# (read_tree_count: a row of the sheet is "N次）" 100 x 44 px; its digits take the first 27 px, 49 for two;
# the rest has to lie where the row's does; the digits' overlap decides: 0.97 at the least on 46 pages of jx
# with the right row, 0.86 at the most with another)
VISITS = 5                  # pairs of 双人榜 visited and liked (the user's number)
FRIEND_GIFTS = (("Police", "派飞警"), ("Shield", "防护罩"))  # the gifts a friend gets, one of each a day
FRIEND_ROWS = (2, 3, 4, 0, 1)   # the friends of 朋友圈's list that are asked, by their row: the third first (the user's rule:
                            # that place, whoever stands there); when the game says that one has no use for a gift now
                            # (该玩家暂时不需要这件礼物) the others whose row is whole on the page, one after the other. The
                            # user, 2027-01-02: "可能满了，如果满了，没送出去，应该换个好友重试"
FG_NO_TH = 0.8              # that line of the game's counts from this score on: its bar is see-through and comes and goes
                            # within two seconds (at 0.4 of its strength over another page: 0.83; the best of the other
                            # saved pages: 0.44)
FG_REFUSED_WAIT = 3         # seconds the line is looked for after 赠送确认's 赠送 (before the dialog it comes in under one)
FG_LINE_GONE = (0.6, 4)     # the line of one gift is not read as the next gift's answer: no 赠送 is tapped while it scores
                            # this or more, waited for this many seconds (it floats up and fades: 0.98 half a second
                            # after the tap, 0.91 a second after, gone within two and a half)
CHAT_PACKS = 12             # red packets taken at most in one run
CHAT_LINE_WAIT = 12         # seconds in a row the plain main page shows the chat line without its bubble before
                            # the line is tapped at its place (a notice on the line has another picture at its
                            # left, a gift box; a gift banner that crosses the line is gone within BANNER_WAIT)
CHAT_SETTLE = 2.0           # seconds the chat is given after it opened before its strip of packets is read,
CHAT_QUIET = 3              # and looks without a tile, 1.5 s apart, that say there is none (left)
KEY_BACK, KEY_DEL = 4, 67   # Android's back and delete keys (AdbDevice.key): they do not depend on the keyboard
FG_CONFIRM_WAIT = 10        # seconds 赠送确认 is given to come after 赠送 (jx 12-30 00:28: it came later than 4 s, three
                            # times; the next try then closed it as "left open", and nothing was given)
FG_WAIT = 8                 # seconds a gift's counter is given to be read on the plain panel, and to leave 0/10
                            # after the one 赠送 a run may send for it
LIKE_FACE = (20.0, 18.0)    # the like button around its thumb: orange there (251, 197, 123 on average), grey once
                            # the like is given (193, 192, 189); the thumb itself is white in both
FUEL_HOURS = ("11:30 - 14:30", "18:30 - 20:30")     # when 燃料补给站's two gifts can be taken (Beijing's clock;
                                                    # as its cards say: the page decides, not this)
BOARD_WAIT = 12             # seconds 双人榜's rows are given to stand still after the board or its tab opened
FIXED_SLACK = 6.0           # px a picture may lie from its fixed place and still be the one that is checked there
ZS_MAX_PURPLE = 40          # 最大 of the shop's 购买确认 can still be raised: its blue is this much over its green (purple: 124;
                            # grey once the number is the most: 0)
ZS_BAR_OPEN = 200           # the blue of a tile's price bar while the tile can be bought (255; 125 once it is bought out)
ZS_TILES = ("ZZsItemFree", "ZZsItemCoin50", "ZZsItemCoin100", "ZZsItemSmall", "ZZsItemMedium", "ZZsItemLarge")  # row by row
ZS_WAIT = 6.0               # seconds 购买确认, or the gift of a purchase, is given to come
BASE_VIEW_SLACK = 14.0      # px 查看 of the base's popup may lie from its place (the popup is drawn from the base, which
                            # 前往据点 brings to the map's middle to a few px)
BASE_SETTLE = 1.5           # seconds the map is given to come to rest with the base in its middle
BASE_IDLE_WAIT = 15 * 60    # seconds the step waits on the map page for a fleet to come home when none is idle
BASE_FLIGHT = 50 * 60       # seconds after it was sent that a fleet is waited for to get into the base: three to four
                            # minutes from a base of ours in the battlefield (预计3分钟后到达), forty from a zone
                            # (跨区域前往中). Twenty until 2027-01-02, half a zone's flight: the fleet then stayed in the
                            # base for a later run to go on from, and on a day without 开图 there was none
BASE_POLL = 10              # seconds between two looks at the fleets while the step waits for one
BASE_AHEAD = "gacha"        # the routine sends the day's fleet to the base after this step, long before its last one makes
                            # the visit (step_basego): from a zone the flight takes forty minutes, which the routine's
                            # other steps use up for the most part. After the three steps whose order is the user's
BASE_AHEAD_AGAIN = 5 * 60   # ... with no fleet idle then (a timed slot has just stopped the script that sent them) it is
                            # tried again after a later step, no sooner than this
BASE_NOTE_AGE = 2 * 86400   # seconds the note of a fleet sent into the base is kept (it is gone with the fleet's 返航)
ZOOM_HALF = (28.0, 10.0)    # half the box, around the middle of the zoom's 50%, whose colour says whether it is the chosen one
ZOOM_CHOSEN = 40.0          # ... its red is this much over its green then (the purple of the chosen one: 86; the others: 0)
BASE_WAY = 2 * 3600         # a fleet that was sent to the base this long ago and is not seen inside is not waited for any
                            # longer (forty minutes from 彼岸06区): until then no second one is sent
COUNT_SAME = 0.5            # a dialog's number is the one it was: its box differs by less than this on average (最大 was not
                            # taken, or one piece is the most)
GIFT_COMES = 2.5            # seconds the gift page of a purchase is given to come in once its dialog is gone
FLEET_POPUP_TH = 0.85       # 加速 of a flying fleet's popup counts from this score on (1.0 on its page, 0.74 at the most on others)
FLEET_POPUP_CLEAR = 110.0   # px an empty part of the galaxy's page has to lie from that popup's buttons to be tapped
BASE_AWAY = ((190.0, 600.0), (300.0, 600.0), (190.0, 280.0), (300.0, 280.0))    # where the map is tapped, one after the
                            # other, to close the popup of a thing that is not our base: away from the map's middle
STONE_GONE_LOOKS = 2        # looks in a row that show the level list closed after the tap on its line (the user: "判断2-3次")
STONE_LIST_SETTLE = 0.5     # seconds an open list is left alone before its line is tapped (it comes in with a move)
STONE_LIST_WAIT = 3.0       # seconds the level list is given to open after a tap on its head, and to close on a choice
STONE_ROUNDS = 12           # 一键合成 at most (the user's "多点几次": four did it after a cut of fifty)
STONE_MERGE_WAIT = 3.0      # seconds a 确定 of 一键合成 is given to close the dialog (it closes when stones were merged)
STONE_CUT_WAIT = 8          # seconds the new stones are given to show in the list after 切石头
STONE_TICK_GREEN = 0.08     # share of green in the box of 切50次 from which it is ticked (0.24 ticked, 0 not)
STONE_NEW = 4.0             # grey levels the list differs by, on average, once a cut put its stones there (16 measured)
STONE_PAGES = 8             # pages of the stones' list that ▶ is tapped through at most (49 stones a page; jx has two)
STONE_NEW_STAYS = 1.5       # seconds the list has to stay changed (a toast over it passes)
FROM_WAIT = 4.0             # seconds the page a fixed place is tapped on is given to be seen plain (a fade, a toast)
RANK_LABEL_WAIT = 4.0       # seconds 排行榜's label is looked for on a plain map before its button's fixed place is used
BOARD_SAME = 3.0            # px two looks' buttons may lie apart and still be the same
VISIT_TH = 0.85             # a 参观 of the board: 0.92 on the podium's three (0.97 and more on the list's), and
                            # nothing else on the board from 0.85 on
MAP_WAIT = 14               # seconds a bubble of the 梦幻星域 map is looked for (a cloud drifts over it)
REALM_SETTLE = 2.0          # seconds the map is given after it opened: the first tap on 生产管理 right after
                            # was not taken four times out of four on jx (the one 12 s later was)
COIN_WAIT = 8               # ... the tree's coins, which are gone for the day once taken
HOME_WAIT = 60              # seconds spent on getting back to the main page
ELSEWHERE_MAX = 3           # times a run logs in again after 账号在其他设备登录 before it gives up
# (the draws first, the user's order, "两种抽奖转盘先做": 超级幸运星's two wheels, then 抽奖's two machines,
# then the rest as it was)
STEPS = ("star", "box", "gacha", "tv", "sign", "gift", "rank", "challenge", "mine", "zone", "arena", "medal", "shop",
         "welfare", "circle", "factory", "cat", "tree", "visit", "produce", "friend", "chat", "fuel", "stone", "starshop",
         "starbase")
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
        "mine_odd", "zone_jump", "zone_odd", "medal_odd", "shop_odd", "star_odd", "wf_odd", "circle_odd",
        "realm_odd", "fac_odd", "cat_odd", "tree_odd", "visit_odd", "friend_odd", "chat_odd", "fuel_odd", "stone_odd", "zs_odd",
        "zs_mine_kind", "zs_mine_full", "zs_not_mine",  # (a mine's page whose resource has no picture yet, one without a free
                                            # seat, and the popup of a thing with the mines' mark that is no mine:
                                            # star_map.open_mine)
        "zs_gift")                          # (a gift page that came up over the map by itself: star_map.take_gift)
DEBUG_DIR = None            # --debug-shots: the page at every step, to pics/<platform>/zone/debug/


def game_day():
    """The game's day (it turns at 0:00 Beijing time), whatever the clock's zone."""
    return time.strftime("%Y-%m-%d", time.gmtime(time.time() + 8 * 3600))


def drag(*places):
    """click.drag; what was not on the page before it may be there after it (fixed_places)."""
    fixed_places.acted()
    return device_drag(*places)


@functools.lru_cache(maxsize=None)
def fixed_picture(key):
    """The picture `key`, read once (the checks at fixed places are made on every look)."""
    picture = cv2.imread(single_find_map[key], 0)
    if picture is None:
        raise FileNotFoundError(single_find_map[key])
    return picture


def load_state(path=STATE_FILE):
    """{"day", "done": {step: True}, "arena_fights": n} of today; an empty one for a new day or
    a file that cannot be read. "base_sent", [when, fleet], is kept over the day's turn: a fleet
    that step_starbase sent into our army's base and has not sent home yet."""
    fresh = {"day": game_day(), "done": {}, "arena_fights": 0}
    try:
        with open(path, encoding="utf-8") as f:
            state = json.load(f)
        note = state.get("base_sent") if isinstance(state, dict) else None
        if (isinstance(note, list) and len(note) == 2 and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in note)
                and 0 <= time.time() - note[0] < BASE_NOTE_AGE):
            fresh["base_sent"] = note
        if isinstance(state, dict) and state.get("day") == fresh["day"] and isinstance(state.get("done"), dict):
            if state.get("base_tried") == fresh["day"]:
                fresh["base_tried"] = fresh["day"]
            return dict(fresh, done=state["done"], arena_fights=int(state.get("arena_fights", 0)))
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


_tree_count_masks = None


def tree_count_masks():
    """["N次）" as a mask, for N = 0..15], cut from the sheet ZDtTreeCounts (sixteen rows)."""
    global _tree_count_masks
    if _tree_count_masks is None:
        sheet = cv2.imread(single_find_map["ZDtTreeCounts"], cv2.IMREAD_GRAYSCALE)
        h, w = TREE_COUNT["cell"]
        if sheet is None or sheet.shape != (16 * h, w):
            raise RuntimeError(f"the sheet {single_find_map['ZDtTreeCounts']} is missing or not {w} x {16 * h}")
        _tree_count_masks = [sheet[n * h:(n + 1) * h] > 127 for n in range(16)]
    return _tree_count_masks


def read_tree_count(patch):
    """The N of 生命树's "今日提交: N次" in `patch`, the strip after the colon (RGB, the cell's
    size at the reference scale): 0..15, or None when no row of the sheet fits it clearly. The
    words are white on a header whose colour changes with the order: the strip is cut in two by
    a threshold of its own (Otsu), as the sheet's rows were."""
    h, w = TREE_COUNT["cell"]
    if patch is None or patch.shape[:2] != (h, w):
        return None
    mine = cv2.threshold(np.ascontiguousarray(patch.min(axis=2)), 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1] > 127
    overlap = lambda a, b: np.logical_and(a, b).sum() / max(1, np.logical_or(a, b).sum())
    scores = []
    for n, mask in enumerate(tree_count_masks()):
        d = TREE_COUNT["digits"][n >= 10]
        best = 0.0
        for dy in (-2, -1, 0, 1, 2):
            for dx in (-3, -2, -1, 0, 1, 2, 3):
                s = np.roll(np.roll(mine, dy, 0), dx, 1)
                if overlap(s[:, d:], mask[:, d:]) >= TREE_COUNT["rest"]:
                    best = max(best, overlap(s[:, :d], mask[:, :d]))
        scores.append((best, n))
    scores.sort(reverse=True)
    if scores[0][0] < TREE_COUNT["score"] or scores[0][0] - scores[1][0] < TREE_COUNT["margin"]:
        return None
    return scores[0][1]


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
    resumes = True                  # (ArenaFight's own runs do not start a dice run again; these do)
    start_dice = False              # (--start-dice: see steps_run)

    def __init__(self, dry_run=False, steps=STEPS, arena_refreshes=ARENA_REFRESHES, arena_lead=ARENA_LEAD,
                 any_game=False, start_dice=False):
        self.steps = tuple(steps)
        self.any_game = any_game        # --any-game: also on a game that runs since before 0:00 (see run)
        self.start_dice = start_dice    # --start-dice: the dice run is started after the steps, was it on or not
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

    def day_state(self):
        """The day's state for what a script that keeps something else in self.state has to share
        with the routine (开图, whose self.state is its plan, reads the file instead)."""
        return self.today()

    def day_save(self, state):
        return save_state(state)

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

    def at_place(self, key, gs, place, th=LABEL_TH, slack=FIXED_SLACK):
        """Where the picture `key` is when it lies at its fixed place `place` (its middle, within
        `slack` px), else None. For what never moves the capture is not searched: it is only
        asked whether the page is the one that has the picture there (the user's rule,
        2026-12-29: "截图为验证，而不是去判断位置"). On the phone this takes under a millisecond,
        a search of the whole capture 50."""
        picture = fixed_picture(key)
        h, w = picture.shape
        pad = int(round(slack * self.sft))
        x0 = max(int(round(place[0] * self.sft - w / 2)) - pad, 0)
        y0 = max(int(round(place[1] * self.sft - h / 2)) - pad, 0)
        box = gs[y0:y0 + h + 2 * pad, x0:x0 + w + 2 * pad]
        if box.shape[0] < h or box.shape[1] < w:
            return None
        _, score, _, loc = cv2.minMaxLoc(cv2.matchTemplate(box, picture, cv2.TM_CCOEFF_NORMED))
        if score < th:
            return None
        return Point((x0 + loc[0] + w / 2) / self.sft, (y0 + loc[1] + h / 2) / self.sft)

    def tap_to(self, place, what, shown, frm=None, taps=3, wait=6.0, from_wait=FROM_WAIT):
        """A button that never moves: tapped at its fixed place `place`. The capture only tells
        whether the page is the one to tap on (`frm(gs)`, when given: looked for up to
        `from_wait` seconds, a page fades in and a banner passes) and whether the tap did what
        it is for (`shown(gs)`, looked for up to `wait` seconds after it); tapped again when it
        did not, `taps` times at most. No tap goes out on a page that is not seen to be the one
        to tap on. True once `shown` holds (also before any tap)."""
        for n in range(taps + 1):
            end = time.monotonic() + (wait if n else 0.0)
            while True:
                gs = self.look()[1]
                if shown(gs):
                    return True
                if time.monotonic() >= end or self.stop_requested:
                    break
                pause(0.5)
            if n == taps or self.stop_requested:
                break
            end = time.monotonic() + from_wait
            while frm is not None and not frm(gs) and time.monotonic() < end and not self.stop_requested:
                pause(0.5)
                gs = self.look()[1]
                if shown(gs):
                    return True
            if self.stop_requested or (frm is not None and not frm(gs)):
                break
            self.click(place[0], place[1], 1.0, what, force=True)
        return False

    def wait_plain(self, check, seconds=FROM_WAIT):
        """(color, gray) of the first look on which `check(gs)` holds, within `seconds`; else of the last look."""
        end = time.monotonic() + seconds
        while True:
            color, gs = self.look()
            if check(gs) or time.monotonic() >= end or self.stop_requested:
                return color, gs
            pause(0.5)

    def all_at(self, key, gs, th=LABEL_TH):
        """Every place of the picture `key` on the capture, top to bottom, left to right."""
        pts = [Point(cx / self.sft, cy / self.sft) for cx, cy, _ in find_all_with_path(single_find_map[key], gs, th)]
        return sorted(pts, key=lambda p: (round(p.y / 10), p.x))

    def brightness(self, key, gs, c):
        """How bright the picture `key` found at `c` is on the capture, as a share of the
        picture's own brightness (1.0: as it was cut; 0.5: a row that is not in turn, a page
        under a popup)."""
        picture = fixed_places.picture(single_find_map[key])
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
                and not self.visible("ZWbTitle", gs) and not self.visible("ZAutoThrowing", gs)
                and not self.visible("ZDtMenuFriend", gs, LABEL_TH))     # (the list button's menu lies on the right column)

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
        if self.zs_buying(gs) or self.zs_shop(gs):
            self.click(*DT["zs_shop_blank"], 1.5, "below 星际商店 (closes what is open there; nothing is bought)", force=True)
            return True
        if self.zs_base_way(gs):
            return True
        if self.zs_map(gs):
            self.click(*DT["zs_back"], 2.0, "< (星际探险)", force=True)
            return True
        if self.stone_dialog(gs):
            self.click(*DT["stone_x"], 1.5, "X (一键合成, left open)", force=True)
            return True
        if self.stone_page(gs):
            self.click(*DT["stone_back"], 2.0, "返回 (猫神符石)", force=True)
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
        # 星友圈's 建设: its prompt by 取消, its dialog by a tap beside it (the page itself: its ←, further down)
        if self.visible("ZDtBuildPrompt", gs, LABEL_TH):
            c = self.at("ZArBuyCancel", gs, MATCH_TH)
            if c is not None:
                self.click(c.x, c.y, 1.5, "取消 (建设's prompt)", force=True)
                return True
        c = self.at("ZDtBuildTitle", gs)
        if c is not None and self.brightness("ZDtBuildTitle", gs, c) >= BRIGHT:
            self.click(*DT["build_blank"], 1.5, "close 建设星友圈 (a tap beside it)", force=True)
            return True
        if self.item_close(gs):             # (道具详情 on the arena page)
            return True
        # the chat: its keyboard by the phone's back key, a red packet by a tap under it (its list by
        # the boards' ←, further down), 社区规范 by its X, the chat itself by its ←
        if self.visible("ZDtImeDone", gs, MATCH_TH) and self.visible("ZDtChatRules", gs, LABEL_TH):
            self.key(KEY_BACK, "back (puts the keyboard away, nothing is sent)")
            pause(1.0)
            return True
        if self.visible("ZDtRedTake", gs, LABEL_TH) and self.visible("ZDtChatRules", gs, LABEL_TH):
            # (领取 of a red packet, with the chat under it: other pages have a 领取 of their own)
            self.click(*DT["red_blank"], 1.5, "close the red packet (a tap under it)", force=True)
            return True
        c = self.at("ZDtChatKnow", gs)
        if c is not None:
            self.click(*self.rules_x(gs, c), 1.5, "X (社区规范)", force=True)
            return True
        if self.chat_plain(gs):
            c = self.at("ZDtChatBack", gs)
            if c is not None:
                self.click(c.x, c.y, 2.0, "← (the chat)", force=True)
                return True
        # 好友's 送礼: 赠送确认 by its X, the gift panel and the friend's page by a tap above them (the list of
        # friends: by the X the boss scripts know, further down); the list button's menu by a tap beside it
        if self.visible("ZDtFgConfirm", gs, LABEL_TH):
            self.fg_cancel(gs)
            return True
        if self.fg_plain(gs):
            self.click(*DT["fg_blank"], 1.5, "close the gift panel (a tap above it)", force=True)
            return True
        if self.visible("ZDtFgGive", gs, LABEL_TH):         # (something lies on the panel: a prompt's 取消)
            c = self.at("ZArBuyCancel", gs, MATCH_TH)
            if c is not None:
                self.click(c.x, c.y, 1.5, "取消 (a prompt on the gift panel)", force=True)
                return True
        if self.visible("ZDtMenuFriend", gs, LABEL_TH):     # (the list button does not close it: a tap beside it does)
            self.click(*DT["menu_blank"], 1.5, "close the list button's menu (a tap beside it)", force=True)
            return True
        c = self.at("ZDtFrSend", gs)
        if c is not None and self.brightness("ZDtFrSend", gs, c) >= BRIGHT:
            self.click(*DT["fg_blank"], 1.5, "close the friend's page (a tap above it)", force=True)
            return True
        # 梦幻星域 and what opens from its map
        if self.visible("ZDtRealmOffer", gs, LABEL_TH):
            self.click(*DT["realm_blank"], 1.5, "close the 限时礼包 banner (a tap beside it)", force=True)
            return True
        if self.visible("ZDtFacAllTitle", gs, LABEL_TH):
            c = self.at("ZDtFacAllClose", gs)
            if c is not None:
                self.click(c.x, c.y, 1.5, "X (一键生产)", force=True)
                return True
        if self.ms_open(gs):
            if self.visible("ZDtChLimit", gs, LABEL_TH):
                self.click(*DT["shop_blank"], 1.5, "close the dialog (梦幻商店)", force=True)
                return True
            c = self.at("ZDtShopClose", gs)
            if c is not None and self.ms_plain(gs):
                self.click(c.x, c.y, 2.0, "X (梦幻商店)", force=True)
                return True
            c = self.at("ZArBuyCancel", gs, MATCH_TH)
            if c is not None:
                self.click(c.x, c.y, 1.5, "取消 (a prompt on 梦幻商店)", force=True)
                return True
        if self.visible("ZDtRoomOk", gs, LABEL_TH):         # (the kitten dialog: by its X, nothing placed)
            c = self.at("ZDtTreeClose", gs)
            if c is not None:
                self.click(c.x, c.y, 1.5, "X (the kitten dialog)", force=True)
                return True
        c = self.at("ZDtRoomBack", gs)
        if c is not None:
            if self.brightness("ZDtRoomBack", gs, c) < BRIGHT:      # (a grown cat's 恭喜获得 lies on 培育室)
                self.click(*DT["room_blank"], 1.5, "close the grown cat's 恭喜获得", force=True)
            else:
                self.click(c.x, c.y, 2.0, "返回猫神圈", force=True)
            return True
        if self.tree_plain(gs):
            c = self.at("ZDtTreeClose", gs)
            if c is not None:
                self.click(c.x, c.y, 1.5, "X (生命树)", force=True)
                return True
        if self.visible("ZDtRbTitle", gs, LABEL_TH):
            c = self.at("ZDtShopClose", gs)
            if c is not None:
                self.click(c.x, c.y, 1.5, "X (排行榜 of 梦幻星域)", force=True)
                return True
        c = self.at("ZDtVisitHome", gs)
        if c is not None and self.visible("ZDtVisitLike", gs, LABEL_TH):
            self.click(c.x, c.y + DT["icon_dy"], 3.0, "回家 (from a map that is visited)", force=True)
            return True
        if self.cat_plain(gs):
            c = self.at("ZDtCatExit", gs)
            self.click(c.x, c.y - 20.0, 2.5, "退出 (猫神圈)", force=True)
            return True
        if self.realm_plain(gs):
            c = self.at("ZDtRealmHome", gs)
            self.click(c.x, c.y - 20.0, 3.0, "返回领地", force=True)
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
        """The main page with nothing on it and the dice at rest (WorldBoss.reach_main ends a
        dice run, leaves the pages the other scripts know and waits for a visit of the dice run
        to be over), or False."""
        for _ in range(3):
            if not self.reach_main():
                if self.down:
                    log("服务器维护中: the step cannot be done (the game's server is under maintenance)")
                return False
            self.inside = True              # (from here on pages of ours may be open)
            if self.on_main(self.look()[1]):
                return True
            if not self.go_home():          # (a popup lies on the main page)
                return False
        return False

    def plain_main(self, gs):
        return self.on_main(gs)

    def way_home(self, gs):
        """(resume_dice) From a page of this script's that is still open: its way home; else a
        step on the dice board's little game or on another thing a throw left open, when the
        capture shows one."""
        if self.inside:
            return self.go_home()
        return True if self.play_game(gs, events=True) in ("wait", "tap") else None

    def open_from_main(self, label, what, *shown, right=False):
        """Main page -> the page behind the left column's icon `label` (`right`: the right
        column's); True when one of the pictures `shown` is seen. The gift banners that cross
        the top of the main page lie on its labels for seconds: the plain page is waited for."""
        taps = 0
        end = time.monotonic() + BANNER_WAIT + 4
        while taps < 3 and not self.stop_requested:
            gs = self.look()[1]
            if any(self.visible(k, gs, LABEL_TH) for k in shown):
                return True
            c = self.main_label(label, gs, right)
            if c is None or not self.on_main(gs):
                if time.monotonic() >= end:
                    break
                pause(1.0)
                continue
            self.click(c.x, c.y + DT["icon_dy"], 1.5, what, force=True)
            taps += 1
            shown_by = time.monotonic() + PAGE_WAIT
            while time.monotonic() < shown_by:
                gs = self.look()[1]
                if any(self.visible(k, gs, LABEL_TH) for k in shown):
                    return True
                pause(0.5)
            log(f"{what}: its page is not seen (tap {taps})")
            end = time.monotonic() + BANNER_WAIT + 4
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
        self.mark("box", "tapped", day)     # (before the tap, which may go out and still be reported lost: a second one would be a second ten)
        if not self.click(c.x, c.y, 1.0, "抽十次 (普通盲盒)", force=True):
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
        self.mark("gacha", "tapped", day)   # (before the tap, which may go out and still be reported lost: a second one would be a second fifty)
        if not self.click(c.x, c.y, 1.0, "扭50次", force=True):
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

    def item_close(self, gs):
        """道具详情 (what a tap on a medal that is taken already opens) is on the capture: closed
        by its X. True when it was there."""
        title = self.at("ZDtItemTitle", gs)
        if title is None:
            return False
        self.click(title.x + DT["item_x"][0], title.y + DT["item_x"][1], 1.5, "X (道具详情)", force=True)
        return True

    def step_medal(self):
        """每日挑战 on the arena page: a medal for every two of the day's fights, five in all, at
        fixed places beside the label (the user's rule: tap the places, done when all five read
        已领取). One tap takes every medal that is earned (jx, 2026-12-26: the first tap took all
        five), and a tap on one that is taken opens 道具详情: so one place is tapped a look, the
        first that does not read 已领取, MEDAL_ROUNDS times at the most, and the places are read
        anew after each."""
        if not self.arena_page("每日挑战"):
            return False
        taps = 0
        spots = left = None
        end = time.monotonic() + MEDAL_WAIT
        while not self.stop_requested and time.monotonic() < end:
            gs = self.look()[1]
            if self.visible("ZWbReward", gs):
                self.close_reward()
                continue
            if self.item_close(gs):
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
                log(f"[DRY] 每日挑战: {len(left)} of the five medals do not read 已领取; the first of them would be tapped")
                return True
            if taps >= MEDAL_ROUNDS:
                break
            if self.click(left[0].x, left[0].y, 1.0, "a medal of 每日挑战", force=True):
                taps += 1
                if self.wait_seen(("ZWbReward",), 3) is not None:
                    self.close_reward()
                pause(0.8)                  # (the stamps come a moment after the gift)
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

    def shop_clear(self, plain=None, opened=None):
        """Whatever lies on the shop is closed without taking it: 购买确认 by a tap beside it, a
        恭喜获得 by its own tap, a prompt by its 取消. True when the shop is plain again. `plain`
        and `opened`: the same for another shop with this dialog (梦幻商店: ms_plain, ms_open)."""
        plain, opened = plain or self.shop_plain, opened or self.shop_open
        for _ in range(4):
            gs = self.look()[1]
            if plain(gs):
                return True
            if self.visible("ZWbReward", gs):
                self.close_reward()
            elif opened(gs) and self.visible("ZDtChLimit", gs, LABEL_TH):
                self.click(*DT["shop_blank"], 1.5, "close the dialog (购买确认)", force=True)
            else:
                c = self.at("ZArBuyCancel", gs, MATCH_TH) if opened(gs) else None
                if c is not None:           # (a prompt: 取消, never its other button)
                    self.click(c.x, c.y, 1.5, "取消 (a prompt on the shop)", force=True)
                else:
                    pause(1.0)              # (a gift banner passing)
        return plain(self.look()[1])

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

    def pay_shown(self, gs, pay, under=None):
        """购买 of the shop's 购买确认 on the capture, when the dialog is one that may be bought
        from: 每日限购 on it, the shop under it (`under`: another shop's page, as ms_open), and
        the picture `pay` (the price for one piece) at its place on the button. None for any
        other."""
        buy = self.at("ZDtChBuy", gs)
        if buy is None or not (under or self.shop_open)(gs) or not self.visible("ZDtChLimit", gs, LABEL_TH):
            return None
        if any(abs(p.x - buy.x - DT["pay_dx"]) <= DT["pay_slack"] and abs(p.y - buy.y - DT["pay_dy"]) <= DT["pay_slack"]
               for p in self.all_at(pay, gs, PAY_TH)):
            return buy
        return None

    def shop_buy(self, c, what, pay, most, under=None, where="商城"):
        """The tile whose bar is at `c`: its 购买确认, bought when the dialog shows `pay`, the
        price for one piece, on its 购买, with the shop under it (`under`, `where`: another
        shop's page and name); `most`: 最大 first. True when the gift came. The dialog is left
        open on a False (shop_clear closes it)."""
        if not self.click(c.x, c.y, 1.0, f"{what}: its tile", force=True):
            return False
        if self.wait_seen(("ZDtChLimit",), CH_DIALOG_WAIT) is None:
            log(f"{where}: {what}: 购买确认 did not open")
            return False
        pause(CH_SETTLE)                    # (it slides in)
        buy = None
        for look in range(3):               # (a gift banner may cross it)
            buy = self.pay_shown(self.look()[1], pay, under)
            if buy is not None:
                break
            pause(0.6)
        if buy is None:
            log(f"{where}: {what}: 购买确认 does not show that price for one piece, 每日限购 and the shop under it: "
                f"closed, nothing is bought")
            return False
        if most:
            gs = self.most("ZDtChLimit")
            buy = self.at("ZDtChBuy", gs) if gs is not None else None
            if buy is None:
                log(f"{where}: {what}: 最大 did not become the number: closed, nothing is bought")
                return False
        self.click(buy.x, buy.y, 1.0, f"购买 ({what})", force=True)
        return self.take_reward(f"{where}: {what}")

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
        return [c for c in self.all_at("ZDtWfGet", gs, GET_TH)
                if self.yellow(color, c) and self.brightness("ZDtWfGet", gs, c) >= BRIGHT]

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

    # ------------------------------------------------------------------ 星友圈: 圈子建设
    def yellow(self, color, c, half=(35.0, 14.0)):
        """The button whose words are at `c` is yellow: not the grey of one that is used up, nor
        the blue of another kind. Its face around the words, in the capture's colours."""
        x, y = int(c.x * self.sft), int(c.y * self.sft)
        w, h = int(half[0] * self.sft), int(half[1] * self.sft)
        patch = color[max(0, y - h):y + h, max(0, x - w):x + w, :3]
        if patch.size == 0:
            return False
        r, g, b = patch.reshape(-1, 3).mean(0)
        return r - b > 80 and g - b > 50

    def step_circle(self):
        """星友圈 (main page, left) -> 圈子建设 -> 建设星友圈: the day's ten builds (the user's rule: all
        of them). The first is 免费建设; the others cost diamonds (30, 50, 120, 200, 200, then
        300 four times: 1800 a day), each behind a prompt, which is confirmed only when it reads
        "...钻石进行一次星友圈建设?". With the ten made the button is grey and 今日建设 reads 10/10."""
        if not self.home():
            log("Not on the game's main page (星际玩法 and 星球活动 are not both seen)")
            return False
        if not self.open_from_main("ZCbCircle", "星友圈", "ZDtCircleBuild"):
            log("星友圈 did not open")
            self.save_debug("circle_odd")
            return False
        builds = paid = taps = odd = 0
        for _ in range(BUILD_TAPS * 4):
            if self.stop_requested or taps >= BUILD_TAPS or odd > BANNER_WAIT:
                break
            color, gs = self.look()
            if self.visible("ZWbReward", gs):
                self.close_reward()
                continue
            if self.at("ZArBuyOk", gs, MATCH_TH) is not None:       # a prompt
                if self.dry_run or not self.prompt_exact("ZDtBuildPrompt"):
                    if not self.dry_run:
                        log("圈子建设: the prompt does not read ...钻石进行一次星友圈建设?: cancelled, nothing is bought")
                        self.save_debug("circle_odd")
                    self.press("ZArBuyCancel", "取消 (建设's prompt)", gone="ZArBuyCancel")
                    if not self.dry_run:
                        return False
                    continue
                if not self.press("ZArBuyOk", "确定 (a build for diamonds)", gone="ZArBuyOk"):
                    log("圈子建设: 确定 did not close the prompt (no diamonds left?): cancelled")
                    self.press("ZArBuyCancel", "取消 (建设's prompt)", gone="ZArBuyCancel")
                    return False
                if not self.take_reward("圈子建设 (for diamonds)"):
                    self.save_debug("circle_odd")
                    return False
                builds, paid = builds + 1, paid + 1
                continue
            title = self.at("ZDtBuildTitle", gs)
            if title is None:
                c = self.at("ZDtCircleBuild", gs)
                if c is not None and self.brightness("ZDtCircleBuild", gs, c) >= BRIGHT:
                    self.click(c.x, c.y + DT["icon_dy"], 1.5, "圈子建设", force=True)
                else:
                    odd += 1
                    pause(1.0)
                continue
            if self.brightness("ZDtBuildTitle", gs, title) < BRIGHT:
                odd += 1
                pause(1.0)
                continue
            free = self.lit("ZDtBuildFree", gs)
            pay = self.at("ZDtBuildPay", gs)
            if not free and (pay is None or not self.yellow(color, pay)):
                full = self.visible("ZDtBuildFull", gs, LABEL_TH)
                if pay is None and not full:                # (the dialog is still coming in)
                    odd += 1
                    pause(0.7)
                    continue
                log(f"圈子建设: the day's builds are made ({'今日建设 10/10' if full else 'the button is grey'}); "
                    f"{builds} in this run, {paid} of them for diamonds")
                self.click(*DT["build_blank"], 1.5, "close 建设星友圈 (a tap beside it)", force=True)
                return True
            if self.dry_run:
                log("[DRY] 圈子建设: " + ("免费建设 would be tapped" if free else "建设 for diamonds would be tapped")
                    + ", and so on up to the day's ten")
                self.click(*DT["build_blank"], 1.5, "close 建设星友圈 (a tap beside it)", force=True)
                return True
            taps += 1
            if free:
                if self.click(free[0].x, free[0].y, 1.0, "免费建设", force=True) and self.take_reward("免费建设"):
                    builds += 1
                continue
            self.click(pay.x, pay.y, 1.0, "建设 (for diamonds)", force=True)
            if self.wait_seen(("ZArBuyOk", "ZWbReward"), 4) is None:
                odd += 1
        log(f"圈子建设: left before the day's ten were seen made; {builds} builds in this run, {paid} for diamonds")
        self.save_debug("circle_odd")
        return False

    # ------------------------------------------------------------------ 梦幻星域: the map
    def realm_plain(self, gs):
        """The 梦幻星域 map (our own) with nothing on it: 生产管理 and 返回领地, as bright as their
        pictures."""
        c = self.at("ZDtRealmManage", gs)
        return (c is not None and self.brightness("ZDtRealmManage", gs, c) >= BRIGHT
                and self.visible("ZDtRealmHome", gs, LABEL_TH))

    def realm_clear(self):
        """What comes up on the map by itself is closed: the 限时礼包 banner (it sells for 点券:
        a tap beside it, the user's rule), a 恭喜获得. True on the plain map."""
        for _ in range(6):
            gs = self.look()[1]
            if self.realm_plain(gs):
                return True
            if self.visible("ZContinueHint", gs):
                self.close_reward()
            elif self.visible("ZDtRealmOffer", gs, LABEL_TH):
                self.click(*DT["realm_blank"], 1.5, "close the 限时礼包 banner (a tap beside it)", force=True)
            else:
                pause(1.0)
        return self.realm_plain(self.look()[1])

    def open_realm(self, what):
        """Main page -> 梦幻星域 (right column), for `what`: the map opens at the tree, the cat
        statue and the left column's buttons, wherever it was left."""
        if not self.home():
            log("Not on the game's main page (星际玩法 and 星球活动 are not both seen)")
            return False
        if not self.open_from_main("ZDtMainRealm", "梦幻星域", "ZDtRealmManage", right=True) or not self.realm_clear():
            log(f"{what}: the 梦幻星域 map did not open")
            self.save_debug("realm_odd")
            return False
        pause(REALM_SETTLE)                 # (its buttons are drawn before they take a tap)
        return True

    def map_spot(self, key, wait=MAP_WAIT):
        """The map's picture `key` on the plain map, looked for up to `wait` seconds: the bubbles
        over the tree and the statue bob, and the clouds that drift over the map hide one for a
        while. None when it did not show."""
        end = time.monotonic() + wait
        while not self.stop_requested:
            gs = self.look()[1]
            c = self.at(key, gs)
            if c is not None and self.realm_plain(gs):
                return c
            if time.monotonic() >= end:
                return None
            if not self.realm_plain(gs):
                self.realm_clear()
            else:
                pause(0.8)
        return None

    def from_map(self, key, what, shown, dx=0.0, dy=0.0):
        """A tap on the map's picture `key` (moved by dx, dy) that opens the page known by the
        picture `shown`; True when that is seen."""
        for attempt in range(3):
            if self.visible(shown, self.look()[1], LABEL_TH):
                return True
            c = self.map_spot(key)
            if c is None:
                break
            self.click(c.x + dx, c.y + dy, 1.5, what, force=True)
            if self.wait_seen((shown,), PAGE_WAIT) is not None:
                return True
            log(f"{what}: its page is not seen (tap {attempt + 1})")
        log(f"{what}: not opened from the 梦幻星域 map")
        self.save_debug("realm_odd")
        return False

    # ------------------------------------------------------------------ 生产管理
    def fac_plain(self, gs):
        """生产管理 with nothing on it: its 一键生产, as bright as its picture."""
        c = self.at("ZDtFacAll", gs)
        return c is not None and self.brightness("ZDtFacAll", gs, c) >= BRIGHT

    def fac_buttons(self, color, gs):
        """[(name, kind, where)] of what the factories of FAC_KINDS in sight offer: kind "take"
        (领取: a product is ready) or "make" (生产: the factory stands idle), under the factory's
        title, on its row of tiles. A factory that is producing offers neither."""
        found = []
        lo, hi = DT["fac_band"]
        for key, name in FAC_KINDS:
            for t in self.all_at(f"ZDtFac{key}", gs):
                for kind, pic in (("take", "ZDtFacTake"), ("make", "ZDtFacMake")):
                    for c in self.all_at(pic, gs):
                        if (t.y + lo <= c.y <= t.y + hi and c.x >= DT["fac_min_x"] and c.y <= DT["fac_window"]
                                and self.yellow(color, c, (22.0, 9.0))):
                            found.append((name, kind, c))
        return sorted(found, key=lambda f: (f[2].y, f[1] != "take"))

    def fac_drag(self, gs):
        """One step down the list of factories; True when the list moved. The drag begins on a
        factory's picture (a tile would be picked by a drag that comes out as a tap, 前往 would
        leave the page), under a title that is in sight."""
        titles = [t.y for t in self.all_at("ZDtFacGoto", gs) if 250.0 <= t.y + DT["fac_grip_dy"] <= 720.0]
        y = (max(titles) + DT["fac_grip_dy"]) if titles else 520.0
        drag(*self.to_real(DT["fac_grip_x"], y), *self.to_real(DT["fac_grip_x"], y - FAC_STEP))
        self.wait_still()
        return self.frame_diff(gs, self.look()[1]) >= FAC_MOVED

    def step_factory(self):
        """梦幻星域 -> 生产管理: every 木材厂, 采石厂 and 水滴工厂 (three of each, down the list) gets
        its 领取 when a product is ready and then its 生产 (the user's rule). The other factories
        are left to 一键生产 (step_produce); a factory that is producing is left alone, and so
        are the red X (it ends a production) and the arrows on a timer (they hurry it for
        diamonds)."""
        if not self.open_realm("生产管理") or not self.from_map("ZDtRealmManage", "生产管理", "ZDtFacAll",
                                                             DT["manage_dx"], DT["manage_dy"]):
            return False
        made, taken, would, stuck = [], [], [], []
        drags = away = 0
        kinds_seen = set()
        tried = {}                          # taps on a button of the screen in sight, by its place
        for _ in range(80):
            if self.stop_requested or away > BANNER_WAIT:
                break
            color, gs = self.look()
            if self.visible("ZWbReward", gs):
                self.close_reward()
                continue
            if not self.fac_plain(gs):
                away += 1
                pause(1.0)
                continue
            away = 0
            here = {name for key, name in FAC_KINDS if self.at(f"ZDtFac{key}", gs) is not None}
            kinds_seen |= here
            offers = self.fac_buttons(color, gs)
            place = lambda kind, c: (kind, round(c.x / 10), round(c.y / 10))
            fresh = [o for o in offers if tried.get(place(o[1], o[2]), 0) < FAC_TRIES]
            if fresh and not self.dry_run:
                name, kind, c = fresh[0]
                tried[place(kind, c)] = tried.get(place(kind, c), 0) + 1
                if kind == "take":
                    if self.click(c.x, c.y, 1.0, f"领取 ({name})", force=True) and self.take_reward(f"{name}: 领取"):
                        taken.append(name)
                elif self.click(c.x, c.y, 1.5, f"生产 ({name})", force=True):
                    made.append(name)       # (counted again below when the button is still there)
                continue
            if self.dry_run:
                would += [f"{name} {'领取' if kind == 'take' else '生产'}" for name, kind, c in offers]
            else:                           # (what is still offered after FAC_TRIES taps did not take them)
                stuck += [f"{name} {'领取' if kind == 'take' else '生产'}" for name, kind, c in offers]
                for name, kind, c in offers:
                    if kind == "make" and name in made:
                        made.remove(name)
            # nothing (more) to do on this screen: on down the list, to its end or past the last kind
            if drags >= FAC_DRAGS or (len(kinds_seen) == len(FAC_KINDS) and not here) or not self.fac_drag(gs):
                break
            drags += 1
            tried = {}
        if self.dry_run:
            log(f"[DRY] 生产管理: in sight on the way down the list (a factory may be seen twice): "
                + (", ".join(would) or "nothing to take or to start"))
        else:
            log(f"生产管理: {len(made)} factories started ({', '.join(made) or 'none'}), {len(taken)} products taken"
                + (f"; still offered after {FAC_TRIES} taps each: {', '.join(stuck)}" if stuck else ""))
        if stuck:
            self.save_debug("fac_odd")
            return False
        if len(kinds_seen) < len(FAC_KINDS):
            log("生产管理: not all of 木材厂, 采石厂 and 水滴工厂 were found on the list: " + (", ".join(sorted(kinds_seen)) or "none"))
            self.save_debug("fac_odd")
            return False
        return away <= BANNER_WAIT and not self.stop_requested

    def step_produce(self):
        """梦幻星域 -> 生产管理 -> 一键生产 -> 一键领取并生产 (the user's rule: the routine's last
        step in the realm): every product that is ready is taken and the factories that are
        ticked start again."""
        if not self.open_realm("一键生产") or not self.from_map("ZDtRealmManage", "生产管理", "ZDtFacAll",
                                                             DT["manage_dx"], DT["manage_dy"]):
            return False
        done = False
        for attempt in range(4):
            if self.stop_requested:
                break
            gs = self.look()[1]
            if self.visible("ZWbReward", gs):
                self.close_reward()
                continue
            go = self.at("ZDtFacAllGo", gs)
            if go is not None and self.visible("ZDtFacAllTitle", gs, LABEL_TH):
                if self.dry_run:
                    log("[DRY] 一键生产: 一键领取并生产 would be tapped")
                    done = True
                    break
                self.click(go.x, go.y, 1.0, "一键领取并生产", force=True)
                if self.wait_seen(("ZWbReward",), 5) is not None:
                    self.close_reward()
                done = True
                log("一键生产: 一键领取并生产 tapped")
                break
            c = self.at("ZDtFacAll", gs)
            if c is None or not self.fac_plain(gs):
                pause(1.0)
                continue
            self.click(c.x, c.y, 1.0, "一键生产", force=True)
            self.wait_seen(("ZDtFacAllTitle",), 4)
        if not done:
            log("一键生产: its dialog did not open")
            self.save_debug("fac_odd")
        return done

    # ------------------------------------------------------------------ 猫神圈
    def cat_plain(self, gs):
        """猫神圈 with nothing on it: its 退出, as bright as its picture."""
        c = self.at("ZDtCatExit", gs)
        return c is not None and self.brightness("ZDtCatExit", gs, c) >= BRIGHT

    def cat_box(self):
        """The day's gift box under the cat's throne: 领取礼盒 -> 恭喜获得; it reads 明天再来 afterwards."""
        for look in range(4):
            gs = self.look()[1]
            if self.visible("ZWbReward", gs):
                self.close_reward()
                continue
            if not self.cat_plain(gs):
                pause(1.0)
                continue
            if self.visible("ZDtCatBoxDone", gs, LABEL_TH):
                log("猫神圈: the day's gift box is taken (明天再来)" + (", in this run" if look else ", before this run"))
                return True
            c = self.at("ZDtCatBox", gs)
            if c is None:
                pause(1.0)
                continue
            if self.dry_run:
                log("[DRY] 猫神圈: 领取礼盒 would be tapped")
                return True
            self.click(c.x, c.y + DT["cat_box_dy"], 1.0, "领取礼盒", force=True)
            if not self.take_reward("领取礼盒"):
                break
        log("猫神圈: the gift box was not taken (neither 领取礼盒 nor 明天再来 is read, or its gifts did not come)")
        self.save_debug("cat_odd")
        return False

    def cat_send(self):
        """送礼物: one tap a run. It leaves no trace on the page and may be tapped again without
        harm (the user's words), so nothing is kept about it."""
        for look in range(3):
            gs = self.look()[1]
            c = self.at("ZDtCatSend", gs)
            if c is None or not self.cat_plain(gs):
                pause(1.0)
                continue
            if self.dry_run:
                log("[DRY] 猫神圈: 送礼物 would be tapped once")
                return True
            self.click(c.x + DT["cat_send_dx"], c.y + DT["cat_send_dy"], 2.5, "送礼物", force=True)
            log("猫神圈: 送礼物 tapped")
            return True
        log("猫神圈: 送礼物 is not seen")
        self.save_debug("cat_odd")
        return False

    def ms_open(self, gs):
        """梦幻商店 (杂货铺) is on the capture, with or without a dialog on it."""
        return self.visible("ZDtMsTitle", gs, LABEL_TH)

    def ms_plain(self, gs):
        c = self.at("ZDtMsTitle", gs)
        return c is not None and self.brightness("ZDtMsTitle", gs, c) >= BRIGHT

    def ms_buy(self, pick, what, pay, most, limit):
        """The tiles `pick(gs)` finds on the open tab of 梦幻商店 (their bars, lit), bought one a
        look through 购买确认 (shop_buy) until none is left or `limit` are bought. (bought, ok)."""
        bought = fails = 0
        for _ in range(limit * 2 + 4):
            if self.stop_requested or bought >= limit or fails >= 2:
                break
            if not self.shop_clear(self.ms_plain, self.ms_open):
                fails += 1
                continue
            found = pick(self.look()[1])
            if not found:
                return bought, True
            if self.dry_run:
                log(f"[DRY] 梦幻商店: {len(found)} x {what} would be bought")
                return 0, True
            c = found[0]
            if self.shop_buy(Point(c.x, c.y + DT["ms_tile_dy"]), what, pay, most, self.ms_open, "梦幻商店"):
                bought += 1
            else:
                fails += 1
                self.save_debug("cat_odd")
        self.shop_clear(self.ms_plain, self.ms_open)
        return bought, fails < 2 and not pick(self.look()[1])

    def cat_shop(self):
        """杂货铺 (梦幻商店). Its tab 猫猫, the one it opens on: the kittens for 200 星域币 each (six
        a day, the last two rows; the user's rule: all). Its tab 商品: the first tile's 免费 (星域币
        x20) and the second tile (星域币 x100 for 150 diamonds a piece, 最大: twenty a day, 3000
        diamonds). A tile that was bought reads 已兑换 and has no price."""
        opened = False
        for attempt in range(3):
            gs = self.look()[1]
            if self.ms_open(gs):
                opened = True
                break
            c = self.at("ZDtCatShop", gs)
            if c is None or not self.cat_plain(gs):
                pause(1.0)
                continue
            self.click(c.x, c.y + DT["cat_shop_dy"], 1.5, "杂货铺", force=True)
            if self.wait_seen(("ZDtMsTitle",), PAGE_WAIT) is not None:
                opened = True
                break
        if not opened:
            log("猫神圈: 杂货铺 did not open")
            self.save_debug("cat_odd")
            return False
        ok = True
        if self.open_tab("ZDtMsTabCat", "ZDtMsOnCat", "猫猫 (梦幻商店's tab)"):
            kittens = lambda gs: [c for c in self.lit("ZDtMsP200", gs) if c.y >= DT["ms_kitten_min_y"]]
            n, fine = self.ms_buy(kittens, "幼喵 (200 星域币)", "ZDtShopPay200", False, MS_KITTENS)
            ok &= fine
            if not self.dry_run:
                log(f"梦幻商店 猫猫: {n} kittens bought in this run" + ("" if fine else "; a 200 星域币 tile is still offered"))
        else:
            ok = False
        if self.open_tab("ZDtMsTabGoods", "ZDtMsOnGoods", "商品 (梦幻商店's tab)"):
            free = self.lit("ZDtMsFree", self.look()[1])
            if free and self.dry_run:
                log("[DRY] 梦幻商店 商品: 免费 (星域币) would be taken")
            elif free:
                took = self.click(free[0].x, free[0].y, 1.0, "免费 (星域币)", force=True) and self.take_reward("梦幻商店: 免费")
                ok &= bool(took)
                log("梦幻商店 商品: 免费 " + ("taken" if took else "did not hand out its gift"))
            else:
                log("梦幻商店 商品: no 免费 is offered (taken today already)")
            n, fine = self.ms_buy(lambda gs: self.lit("ZDtMsP150", gs), "星域币 (150 diamonds a piece, 最大)",
                                  "ZDtMsPay150", True, 1)
            ok &= fine
            if not self.dry_run:
                log("梦幻商店 商品: 星域币 for diamonds " + ("bought (最大)" if n else "not offered (bought today already)"
                                                         if fine else "was not bought"))
        else:
            ok = False
        for _ in range(3):                  # back to 猫神圈 by the shop's X
            gs = self.look()[1]
            if not self.ms_open(gs):
                break
            c = self.at("ZDtShopClose", gs)
            if c is not None and self.shop_clear(self.ms_plain, self.ms_open):
                self.click(c.x, c.y, 1.5, "X (梦幻商店)", force=True)
            else:
                pause(1.0)
        return ok

    def cat_room(self):
        """培育室: a cat that is grown is taken (带我走 -> its 恭喜获得, closed by a tap beside it),
        and an empty floor (the "+" on a cat's shape) gets a kitten: the dialog that comes offers
        one, 确定 puts it there (the user's rule). 投喂 feeds a cat for 猫条: never tapped."""
        if not self.from_cat("ZDtCatRoom", "培育室", "ZDtRoomTitle"):
            return False
        taken = placed = taps = stuck = 0
        done = False
        for _ in range(ROOM_TAPS * 4):
            if self.stop_requested or taps >= ROOM_TAPS or stuck >= 3:
                break
            gs = self.look()[1]
            if self.visible("ZWbReward", gs):
                if self.visible("ZContinueHint", gs):
                    self.close_reward()
                else:
                    self.click(*DT["room_blank"], 1.5, "close the grown cat's 恭喜获得 (a tap beside it)", force=True)
                continue
            ok_button = self.at("ZDtRoomOk", gs)
            if ok_button is not None and not self.visible("ZDtRoomNeed", gs, LABEL_TH):
                # a 确定 that is not the kitten dialog's (需要成长值 over it): nothing is confirmed
                log("培育室: a dialog with 确定 that is not the kitten's is open: closed, nothing is confirmed")
                self.save_debug("cat_odd")
                c = self.at("ZArBuyCancel", gs, MATCH_TH) or self.at("ZDtTreeClose", gs)
                if c is not None:
                    self.click(c.x, c.y, 1.5, "取消 / X (a dialog on 培育室)", force=True)
                stuck = 3
                continue
            if ok_button is not None:
                if self.dry_run:
                    stuck = 3
                    continue
                taps += 1
                self.click(ok_button.x, ok_button.y, 1.5, "确定 (a kitten for the floor)", force=True)
                if self.visible("ZDtRoomOk", self.look()[1], LABEL_TH):
                    stuck += 1              # (no kitten to place?)
                else:
                    placed += 1
                continue
            title = self.at("ZDtRoomTitle", gs)
            if title is None or self.brightness("ZDtRoomTitle", gs, title) < BRIGHT:
                stuck += 1
                pause(1.0)
                continue
            take, plus = self.lit("ZDtRoomTake", gs), self.lit("ZDtRoomPlus", gs)
            if not take and not plus:
                done = True
                break
            if self.dry_run:
                log(f"[DRY] 培育室: {len(take)} 带我走 and {len(plus)} empty floors in sight; they would be tapped")
                done = True
                break
            taps += 1
            if take:
                if self.click(take[0].x, take[0].y, 1.5, "带我走", force=True):
                    taken += 1
                continue
            self.click(plus[0].x, plus[0].y, 1.0, "+ (an empty floor)", force=True)
            if self.wait_seen(("ZDtRoomOk",), 4) is None:
                stuck += 1
        gs = self.look()[1]
        if self.visible("ZDtRoomOk", gs, LABEL_TH) and self.visible("ZDtRoomNeed", gs, LABEL_TH):
            c = self.at("ZDtTreeClose", gs)     # (the kitten dialog left open: by its X, nothing placed)
            if c is not None:
                self.click(c.x, c.y, 1.5, "X (the kitten dialog)", force=True)
        if not self.dry_run:
            log(f"培育室: {taken} cats taken and {placed} kittens placed in this run"
                + ("" if done else "; a 带我走 or an empty floor is still there"))
        if not done:
            self.save_debug("cat_odd")
        self.press("ZDtRoomBack", "返回猫神圈", gone="ZDtRoomBack")
        return done

    def from_cat(self, key, what, shown, dy=0.0):
        """A tap on 猫神圈's picture `key` that opens the page known by `shown`."""
        for attempt in range(3):
            gs = self.look()[1]
            if self.visible(shown, gs, LABEL_TH):
                return True
            c = self.at(key, gs)
            if c is None or not self.cat_plain(gs):
                pause(1.0)
                continue
            self.click(c.x, c.y + dy, 1.5, what, force=True)
            if self.wait_seen((shown,), PAGE_WAIT) is not None:
                return True
        log(f"猫神圈: {what} did not open")
        self.save_debug("cat_odd")
        return False

    def step_cat(self):
        """梦幻星域 -> the purple cat over the statue -> 猫神圈: the day's gift box, 送礼物 once, 杂货铺
        (the kittens, the free 星域币, the 星域币 for diamonds) and 培育室 (the user's list)."""
        if not self.open_realm("猫神圈") or not self.from_map("ZDtRealmCat", "猫神圈 (the purple cat)", "ZDtCatExit"):
            return False
        ok = True
        for part in (self.cat_box, self.cat_send, self.cat_shop, self.cat_room):
            if self.stop_requested:
                break
            for _ in range(BANNER_WAIT):    # (each part starts from the plain page)
                if self.cat_plain(self.look()[1]):
                    break
                pause(1.0)
            ok &= bool(part())
        return ok and not self.stop_requested

    # ------------------------------------------------------------------ 生命树
    def tree_plain(self, gs):
        c = self.at("ZDtTreeTitle", gs)
        return c is not None and self.brightness("ZDtTreeTitle", gs, c) >= BRIGHT

    def tree_order(self, color, gs):
        """(the order's 提交, today's count of submissions, the 星域币 the order pays, its refresh
        arrows) as far as they are read; (None, None, None, None) without a 提交 in sight."""
        subs = [c for c in self.lit("ZDtTreeSubmit", gs) if self.yellow(color, c, (25.0, 12.0))]
        if not subs:
            return None, None, None, None
        sub = min(subs, key=lambda c: c.y)
        cut = lambda box: color[max(0, int((sub.y + box[1]) * self.sft)):max(0, int((sub.y + box[3]) * self.sft)),
                                max(0, int((sub.x + box[0]) * self.sft)):max(0, int((sub.x + box[2]) * self.sft)), :3]
        count = read_tree_count(cut(DT["tree_count"]))
        strip = cut(DT["tree_coin"])
        coins = None
        if strip.size:
            reads = [read_bag_count(cv2.resize(strip, None, fx=f, fy=f, interpolation=cv2.INTER_CUBIC))
                     for f in TREE_COIN_SCALES]
            read = [n for n in reads if n is not None]
            coins = read[0] if len(read) >= TREE_COIN_AGREE and len(set(read)) == 1 else None
        dx, dy = DT["tree_refresh"]
        arrows = next((c for c in self.all_at("ZDtTreeRefresh", gs)
                       if abs(c.x - sub.x - dx) <= 8 and abs(c.y - sub.y - dy) <= 8), None)
        return sub, count, coins, arrows

    def tree_row(self, gs, sub):
        """The order's own part of the row (its gifts, what it asks for), as pixels."""
        x1, y1, x2, y2 = (int((v + (sub.x, sub.y)[i % 2]) * self.sft) for i, v in enumerate(TREE_ROW))
        return gs[max(0, y1):max(0, y2), max(0, x1):max(0, x2)].copy()

    def tree_next(self, sub, before):
        """After a 提交 or a refresh: True once the row shows another order than `before`
        (tree_row), looked for TREE_ROW_WAIT seconds. The next order is read only then: one that
        is still drawn would be judged, and paid for, in the new one's place."""
        end = time.monotonic() + TREE_ROW_WAIT
        while not self.stop_requested:
            gs = self.look()[1]
            if self.visible("ZWbReward", gs):
                self.close_reward()
                continue
            now = self.tree_row(gs, sub)
            if self.tree_plain(gs) and now.shape == before.shape and self.frame_diff(before, now) >= TREE_ROW_MOVED:
                return True
            if time.monotonic() >= end:
                return False
            pause(0.5)
        return False

    def tree_orders(self):
        """The order row of 生命树, by the user's rule: fifteen orders a day. The first
        TREE_PLAIN carry a multiple (6倍, 7倍, 8倍): such an order is submitted when it pays
        more than TREE_COINS 星域币, else another one is asked for (the arrows: free once, then
        5 diamonds more each time up to 50). From the eighth submission on the orders are plain
        and are submitted as they come, no refresh. 今日提交 on the row says where the day stands,
        so a run goes on where the last one, or the user, left off."""
        submits = refreshes = misses = fails = stale = 0
        last = None
        for _ in range(TREE_SUBMITS + TREE_REFRESHES + 30):
            if self.stop_requested or misses > 6:
                break
            color, gs = self.look()
            if self.visible("ZWbReward", gs):
                self.close_reward()
                continue
            if not self.tree_plain(gs):
                misses += 1
                pause(1.0)
                continue
            sub, count, coins, arrows = self.tree_order(color, gs)
            choose = count is not None and count < TREE_PLAIN
            if sub is None or count is None or (choose and coins is None):
                misses += 1                 # (the row is drawing itself anew, or a banner crosses it)
                pause(1.0)
                continue
            misses = 0
            last = count
            if count >= TREE_SUBMITS:
                log(f"生命树: the day's {TREE_SUBMITS} orders are submitted ({submits} in this run, {refreshes} refreshes)")
                return True
            take = not choose or coins > TREE_COINS
            if fails >= 2:                  # (提交 brought nothing twice: what the order asks for is not there?)
                if not choose:
                    log(f"生命树: 提交 brought nothing twice at 今日提交 {count}; an order without a multiple is "
                        f"not refreshed (the user's rule): the rest of the day's orders is left")
                    break
                log(f"生命树: 提交 brought nothing twice: the order ({coins} 星域币) is refreshed instead")
                take, fails = False, 0
            if self.dry_run:
                log(f"[DRY] 生命树: 今日提交 {count}; the order pays {coins} 星域币: it would be "
                    + ("submitted" if take else "refreshed"))
                return True
            row = self.tree_row(gs, sub)
            if take:
                self.click(sub.x, sub.y, 1.0, f"提交 (order {count + 1}, {coins} 星域币)", force=True)
                if self.wait_seen(("ZWbReward",), REWARD_WAIT) is None:
                    fails += 1
                    continue
                self.close_reward()
                submits, fails, stale = submits + 1, 0, 0   # (an order that was submitted: the refresh before it did bring one)
                self.tree_next(sub, row)
                continue
            if arrows is None or refreshes >= TREE_REFRESHES:
                log("生命树: " + ("the order's refresh is not seen" if arrows is None
                                else f"the run's {TREE_REFRESHES} refreshes are made") + f"; 今日提交 {count}")
                break
            self.click(arrows.x, arrows.y, 1.0, f"refresh (the order pays {coins} 星域币)", force=True)
            refreshes += 1
            if self.tree_next(sub, row):
                stale = 0
            else:
                # (the same order still: the tap was lost, the page is slow, or the next order looks like this
                # one. Three in a row are a refresh that does nothing. Counted over the whole run until
                # 2026-12-31: that day three of jx's 36 refreshes ended the orders at four of fifteen)
                stale += 1
                log(f"生命树: the order looks the same after a refresh ({stale} in a row)")
                if stale >= 3:
                    log("生命树: the order did not change after a refresh three times in a row; left as it is")
                    break
        log(f"生命树: the orders were left at 今日提交 {last if last is not None else 'not read'} "
            f"({submits} submitted in this run, {refreshes} refreshes)")
        self.save_debug("tree_odd")
        return False

    def step_tree(self):
        """梦幻星域, the tree: the day's coins (the bubble on it), then its "!!" -> 生命树: every
        领取 of a task that is done, then the orders (tree_orders)."""
        if not self.open_realm("生命树"):
            return False
        coin = self.map_spot("ZDtRealmCoin", COIN_WAIT)
        if coin is None:
            log("生命树: no coins on the tree (taken today already)")
        elif self.dry_run:
            log("[DRY] 生命树: the coins on the tree would be taken")
        else:
            self.click(coin.x, coin.y, 1.0, "the coins on the tree", force=True)
            log("生命树: the day's coins " + ("taken" if self.take_reward("the tree's coins") else "did not come"))
            self.realm_clear()
        if not self.from_map("ZDtRealmBang", "!! (生命树)", "ZDtTreeTitle"):
            return False
        gets = quiet = 0
        for _ in range(TREE_GETS * 2):
            if self.stop_requested or gets >= TREE_GETS or quiet >= 2:
                break
            color, gs = self.look()
            if self.visible("ZWbReward", gs):
                self.close_reward()
                continue
            if not self.tree_plain(gs):
                pause(1.0)
                continue
            ready = [c for c in self.lit("ZDtTreeGet", gs) if self.yellow(color, c, (25.0, 12.0))]
            if not ready:
                quiet += 1
                pause(0.8)
                continue
            quiet = 0
            if self.dry_run:
                log(f"[DRY] 生命树: {len(ready)} 领取 in sight would be tapped (more follow as the list moves up)")
                break
            if self.click(ready[0].x, ready[0].y, 1.0, "领取 (生命树)", force=True) and self.take_reward("生命树: 领取"):
                gets += 1
        if not self.dry_run:
            log(f"生命树: {gets} tasks' 领取 taken in this run")
        ok = self.tree_orders()
        c = self.at("ZDtTreeClose", self.look()[1])
        if c is not None:
            self.click(c.x, c.y, 1.5, "X (生命树)", force=True)
        return ok and not self.stop_requested

    # ------------------------------------------------------------------ 排行榜: 参观 and 点赞
    def board_visits(self, gs):
        """The board's 参观 buttons in the order of the ranks: the podium's (the first in the
        middle, the second left, the third right), then the list's from the top."""
        title = self.at("ZDtRbTitle", gs)
        if title is None:
            return []
        found = self.all_at("ZDtRbVisit", gs, VISIT_TH)
        split = title.y + DT["rb_podium_dy"]
        podium = sorted((c for c in found if c.y < split), key=lambda c: (abs(c.x - title.x) > 40, c.x))
        return podium[:3] + sorted((c for c in found if c.y >= split), key=lambda c: c.y)

    def board_spot(self, k):
        """The 参观 of the pair ranked k + 1 on 双人榜, or None. The board opens on 单人榜 and draws
        its rows a moment after a tab is opened: the button is taken when two looks in a row show
        双人榜 open with the buttons up to that rank at the same places (within BOARD_SAME px),
        waited for up to BOARD_WAIT seconds from the tab's opening, and one look more when the
        last one showed the button for the first time (2026-12-27: one look right after the tab
        found 双人榜 open without a row, and the step ended there; the page a second later was
        单人榜 with its rows)."""
        end = before = None
        last = False
        while not self.stop_requested:
            if not self.open_tab("ZDtRbTabPair", "ZDtRbOnPair", "双人榜"):
                return None
            if end is None:
                end = time.monotonic() + BOARD_WAIT
            gs = self.look()[1]
            now = self.board_visits(gs)[:k + 1] if self.visible("ZDtRbOnPair", gs, LABEL_TH) else []
            if len(now) <= k:
                now = None
            if now and before and all(abs(a.x - b.x) <= BOARD_SAME and abs(a.y - b.y) <= BOARD_SAME
                                      for a, b in zip(now, before)):
                return now[k]
            if time.monotonic() >= end:
                if last or not now:
                    return None
                last = True                 # (seen for the first time at the deadline: one look more)
            before = now
            pause(0.7)
        return None

    def visited_plain(self, gs):
        """A map that is being visited, with nothing on it: its 回家, as bright as its picture."""
        c = self.at("ZDtVisitHome", gs)
        return c is not None and self.brightness("ZDtVisitHome", gs, c) >= BRIGHT

    def open_board(self):
        """The 排行榜 board, opened by the left column's button of the map in sight (our own or a
        visited pair's); True when its title is seen. The button never moves: with its label
        covered (a cloud drifts over it) for RANK_LABEL_WAIT seconds on a map that is seen plain
        all that time, it is tapped at its fixed place; a page that is neither is looked at for up to MAP_WAIT seconds (something comes
        up on the map first), and a tap is always followed by a look at what it opened: the
        looks without a tap are not the tries. (2026-12-27 and 12-29, both right after midnight: of three tries the first
        two went by without the label, the third tapped it, the board opened on 单人榜 and the
        step ended there without a look at it, "the 参观 of the pair ranked 1 is not found".)"""
        end = time.monotonic() + MAP_WAIT
        taps, told, unseen = 0, False, None
        while not self.stop_requested:
            gs = self.look()[1]
            if self.visible("ZDtRbTitle", gs, LABEL_TH):
                return True
            c = self.at("ZDtRealmRank", gs)
            ours = c is None and self.realm_plain(gs)
            plain = ours or (c is None and self.visited_plain(gs))
            if not plain:
                unseen = None
            elif unseen is None:
                unseen = time.monotonic()   # (the label's time on the plain map begins: a cloud drifts on)
            if c is not None:
                spot = (c.x, c.y + DT["rank_icon_dy"])
            elif plain and time.monotonic() - unseen >= RANK_LABEL_WAIT:
                spot = DT["rank_icon"] if ours else DT["rank_icon_visit"]   # (the button never moves)
            elif plain:
                pause(0.5)
                continue
            else:
                if time.monotonic() >= end:
                    break
                if not told:
                    log("排行榜: neither its button nor a plain map is in sight yet; looked for")
                    told = True
                self.realm_clear()
                pause(1.0)
                continue
            if taps >= 3:
                break
            if c is None:
                log("排行榜: its label is not in sight on the plain map; the button is tapped at its fixed place")
            self.click(spot[0], spot[1], 1.5, "排行榜 (梦幻星域)", force=True)
            taps += 1
            if self.wait_seen(("ZDtRbTitle",), PAGE_WAIT) is None:
                log(f"排行榜: the board is not seen (tap {taps})")
            end = time.monotonic() + MAP_WAIT   # (the board counts by the look above, as sharp as its other readers')
        return False

    def step_visit(self):
        """梦幻星域 -> 排行榜 -> 双人榜: the first VISITS pairs are visited (参观) and liked (点赞,
        bottom right of their map: orange until it is given, grey afterwards), the board opened
        anew from each map; then 回家 (the user's rule). Our own pair is among them: its map takes
        a like too."""
        if not self.open_realm("排行榜"):
            return False
        liked = already = pending = 0
        for k in range(VISITS):
            if self.stop_requested:
                break
            if not self.open_board():
                log(f"排行榜: the board did not open for the pair ranked {k + 1}")
                self.save_debug("visit_odd")
                break
            target = self.board_spot(k)
            if target is None:
                log(f"排行榜: the 参观 of the pair ranked {k + 1} is not found on 双人榜")
                self.save_debug("visit_odd")
                break
            self.click(target.x, target.y + DT["rb_visit_dy"], 2.0, f"参观 (the pair ranked {k + 1})", force=True)
            if self.wait_seen(("ZDtVisitHome",), PAGE_WAIT + 6) is None:
                log(f"排行榜: the map of the pair ranked {k + 1} did not open")
                self.save_debug("visit_odd")
                break
            pause(1.0)
            tapped, given = False, None     # given: True (by this run), False (before it), None (not seen grey)
            for look in range(6):
                color, gs = self.look()
                c = self.at("ZDtVisitLike", gs)
                if c is None:               # (the map is still coming in)
                    pause(1.0)
                    continue
                thumb = Point(c.x, c.y + DT["like_dy"])
                if not self.yellow(color, thumb, LIKE_FACE):
                    given = tapped
                    break
                if self.dry_run:
                    log(f"[DRY] 排行榜: the pair ranked {k + 1} is not liked yet; 点赞 would be tapped")
                    pending += 1
                    break
                self.click(thumb.x, thumb.y, 1.5, f"点赞 (the pair ranked {k + 1})", force=True)
                tapped = True
            if given is None and not self.dry_run:
                log(f"排行榜: the like for the pair ranked {k + 1} was not seen given")
                self.save_debug("visit_odd")
            liked += given is True
            already += given is False
        else:
            k = VISITS
        home = False
        for _ in range(4):                  # back to our own map: 回家 from a visited one, the board's X
            gs = self.look()[1]
            if self.realm_plain(gs):
                home = True
                break
            c = self.at("ZDtVisitHome", gs)
            if self.visible("ZDtRbTitle", gs, LABEL_TH):
                x = self.at("ZDtShopClose", gs)
                if x is not None:
                    self.click(x.x, x.y, 1.5, "X (排行榜)", force=True)
            elif c is not None:
                self.click(c.x, c.y + DT["icon_dy"], 3.0, "回家", force=True)
                self.wait_seen(("ZDtRealmManage",), PAGE_WAIT)
            else:
                self.realm_clear()
        if not self.dry_run:
            log(f"排行榜: {liked} pairs liked in this run, {already} were liked already")
        return k >= VISITS and liked + already + pending >= VISITS and home

    # ------------------------------------------------------------------ 好友: 送礼
    def fg_plain(self, gs):
        """The gift panel of a friend's page with nothing on it: its 赠送, as bright as its picture."""
        c = self.at("ZDtFgGive", gs)
        return c is not None and self.brightness("ZDtFgGive", gs, c) >= BRIGHT

    def fg_gift(self, gs, key):
        """(the name of the gift `key` on the panel's row for diamonds, what 今日限兑 under it
        says): "fresh" for 0/10 (none given today), "given" for a counter that is in sight and is
        not 0/10, None when the counter is not read (a banner on it): no reading is no "given".
        (None, None) when the name is not in sight. The row for 点券 under it carries the same
        names: the upper one counts."""
        names = self.all_at(f"ZDtFg{key}", gs)
        if not names:
            return None, None
        c = min(names, key=lambda p: p.y)
        under = lambda pic, at: any(abs(n.x - c.x - at[0]) <= at[2] and abs(n.y - c.y - at[1]) <= at[2]
                                    for n in self.all_at(pic, gs))
        if under("ZDtFgNone", DT["fg_none"]):
            return c, "fresh"
        return c, "given" if under("ZDtFgLimit", DT["fg_limit"]) else None

    def fg_read(self, key, want=None):
        """fg_gift on the plain panel, looked for up to FG_WAIT seconds: until the counter is
        read (`want`: until it reads that). (None, None) when a prompt came instead (its 取消 is
        tapped: no diamonds left?), or the time ran out without a reading."""
        end = time.monotonic() + FG_WAIT
        c = state = None
        while not self.stop_requested:
            gs = self.look()[1]
            if self.visible("ZWbReward", gs):
                self.close_reward()
                continue
            if self.fg_plain(gs):
                c, state = self.fg_gift(gs, key)
                if state is not None and want in (None, state):
                    return c, state
            elif not self.visible("ZDtFgConfirm", gs, LABEL_TH):
                cancel = self.at("ZArBuyCancel", gs, MATCH_TH)
                if cancel is not None:
                    log("送礼: a prompt came (no diamonds left?): 取消")
                    self.click(cancel.x, cancel.y, 1.5, "取消 (a prompt on the gift panel)", force=True)
                    return None, None
            if time.monotonic() >= end:
                break
            pause(0.7)
        return (c, state) if want is None else (None, None)

    def fg_confirmed(self, color, gs, key):
        """赠送 of 赠送确认 on the capture, when the dialog is the one for the gift `key` and asks
        for diamonds (the same gift costs 点券 in the row below); None for any other."""
        ok = self.at("ZDtFgOk", gs)
        if ok is None or not self.visible("ZDtFgConfirm", gs, LABEL_TH) or not self.visible(f"ZDtFgAsk{key}", gs, LABEL_TH):
            return None
        dx, dy, half = DT["fg_gem"]
        x, y, h = int((ok.x + dx) * self.sft), int((ok.y + dy) * self.sft), int(half * self.sft)
        r, g, b = color[max(0, y - h):y + h, max(0, x - h):x + h, :3].reshape(-1, 3).mean(0)
        return ok if g - r > 60 and g - b > 40 else None

    def fg_answer(self, wait, dialog=True):
        """What the game answers a 赠送 with, looked for up to `wait` seconds: "full" for its line
        该玩家暂时不需要这件礼物 (the friend has no use for that gift now: nothing is given and no
        dialog comes; the line floats up and fades within two seconds or so. jx, 2027-01-02:
        what the log of three nights called a 赠送确认 that did not come), "confirm" for 赠送确认
        (`dialog`; without it only the line is looked for), None for neither. A dialog that did
        not come is looked for once more with the panel app's bubble aside, and not under
        账号在其他设备登录 (PlayedElsewhere), as wait_seen does."""
        end = time.monotonic() + wait
        while not self.stop_requested:
            gs = self.look()[1]
            if self.visible("ZDtFgNoNeed", gs, FG_NO_TH):
                return "full"
            if dialog and self.visible("ZDtFgConfirm", gs, LABEL_TH):
                return "confirm"
            if time.monotonic() >= end:
                break
            pause(0.2)
        if dialog and not self.stop_requested:
            device = current_device()
            if device is not None and hasattr(device, "clear_view") and device.clear_view():
                if self.visible("ZDtFgConfirm", self.look()[1], LABEL_TH):
                    log("赠送确认 was under the panel app's bubble")
                    return "confirm"
            self.not_elsewhere()            # (what was waited for cannot come under that dialog)
        return None

    def fg_settled(self):
        """The game's line of an earlier 赠送 is gone from the page (FG_LINE_GONE): what the next
        赠送 is answered with is not read off it. True when it is gone."""
        th, wait = FG_LINE_GONE
        end = time.monotonic() + wait
        while self.visible("ZDtFgNoNeed", self.look()[1], th):
            if self.stop_requested or time.monotonic() >= end:
                return False
            pause(0.3)
        return True

    def fg_cancel(self, gs):
        """赠送确认 is open: closed by its X, nothing given."""
        title = self.at("ZDtFgConfirm", gs)
        if title is not None:
            self.click(title.x + DT["fg_x"][0], title.y + DT["fg_x"][1], 1.5, "X (赠送确认)", force=True)

    def fg_give(self, key, name):
        """One of the gift `key` for the friend whose panel is open: its tile, 赠送, then 赠送确认's
        赠送 when that dialog names the gift and its price is in diamonds. That last tap goes out
        once a call at the most, whatever the counter shows afterwards: a second one would be a
        second gift. True when the gift was given (今日限兑 under it left 0/10), now or before;
        "full" when nothing was given and another friend may be asked: the game said that this
        friend has no use for the gift now (fg_answer; after the dialog's own 赠送 only with the
        counter still at 0/10), or 赠送 brought neither the dialog nor that line in all three
        tries (the line was missed: without the dialog nothing goes out); False for anything
        else."""
        sent, silent, refused = False, 0, False
        for attempt in range(3):
            if self.stop_requested:
                return False
            gs = self.look()[1]
            if self.visible("ZDtFgConfirm", gs, LABEL_TH):      # (left open: not this try's)
                self.fg_cancel(gs)
                continue
            c, state = self.fg_read(key)
            if state is None:
                continue
            if state == "given":
                log(f"送礼: {name} was given today already (今日限兑 is not 0/10)")
                return True
            if self.dry_run:
                log(f"[DRY] 送礼: {name} would be given once")
                return True
            self.click(c.x, c.y + DT["fg_tile_dy"], 0.8, f"{name} (its gift)", force=True)
            give = self.at("ZDtFgGive", self.look()[1])
            if give is None or not self.fg_settled():       # (the line of the gift before this one: not this one's answer)
                continue
            self.click(give.x, give.y, 0.3, "赠送", force=True)
            answer = self.fg_answer(FG_CONFIRM_WAIT)
            if answer == "full":
                return "full"               # (the game's own answer: another 赠送 would bring the same line)
            if answer is None:
                silent += 1
                continue
            pause(0.5)
            color, gs = self.look()
            ok = self.fg_confirmed(color, gs, key)
            if ok is None:
                log(f"送礼: 赠送确认 is not the one for {name} at a price in diamonds: closed, nothing is given")
                self.save_debug("friend_odd")
                self.fg_cancel(gs)
                continue
            self.click(ok.x, ok.y, 0.3, f"赠送 ({name})", force=True)
            sent = True
            refused = self.fg_answer(FG_REFUSED_WAIT, dialog=False) == "full"
            break
        # (the counter, twice its time: on 12-30 the gift was given and 今日限兑 still read 0/10 after FG_WAIT)
        if sent and (self.fg_read(key, "given")[1] == "given" or self.fg_read(key, "given")[1] == "given"):
            log(f"送礼: {name} given")
            return True
        if sent and refused and self.fg_read(key)[1] == "fresh":
            # (the game's line came after the dialog's 赠送, and the counter bears it out: nothing was given. The line
            # alone is not taken for that: its 赠送 went out, and a gift that was given must not be given again)
            return "full"
        if not sent and silent == 3:
            log(f"送礼: {name}: 赠送 brought neither 赠送确认 nor the game's line, three times: nothing went out; taken for a friend who "
                f"has no use for it")
            self.save_debug("friend_odd")
            return "full"
        log(f"送礼: {name}: " + ("赠送 was tapped once and 今日限兑 was not seen to leave 0/10; it is not tapped again"
                               if sent else "not given (its counter was not read, or 赠送确认 did not come as it should)"))
        self.save_debug("friend_odd")
        return False

    def fr_back(self):
        """From a friend's gift panel back to the list of friends (朋友圈): 赠送确认 by its X, a
        prompt on the panel by its 取消, the panel and the friend's page each by a tap above
        them. True with the list plain again: its title bright and no 送礼 of a friend's page
        on it, on two looks in a row (a page that is still closing shows its 送礼 dimmed for a
        moment, and would pass for the next friend's)."""
        plain = 0
        for _ in range(10):
            if self.stop_requested:
                return False
            gs = self.look()[1]
            send, title = self.at("ZDtFrSend", gs), self.at("ZDtFrTitle", gs)
            if send is None and title is not None and self.brightness("ZDtFrTitle", gs, title) >= BRIGHT and not self.visible("ZDtFgGive", gs, LABEL_TH):
                plain += 1
                if plain == 2:
                    return True
                pause(0.5)
                continue
            plain = 0
            cancel = self.at("ZArBuyCancel", gs, MATCH_TH) if self.visible("ZDtFgGive", gs, LABEL_TH) and not self.fg_plain(gs) else None
            if self.visible("ZDtFgConfirm", gs, LABEL_TH):
                self.fg_cancel(gs)
            elif self.fg_plain(gs):
                self.click(*DT["fg_blank"], 1.5, "close the gift panel (a tap above it)", force=True)
            elif cancel is not None:        # (something lies on the panel: a prompt's 取消)
                self.click(cancel.x, cancel.y, 1.5, "取消 (a prompt on the gift panel)", force=True)
            elif send is not None and self.brightness("ZDtFrSend", gs, send) >= BRIGHT:
                self.click(*DT["fg_blank"], 1.5, "close the friend's page (a tap above it)", force=True)
            else:
                pause(1.0)                  # (the game's line, a page that is still closing)
        return False

    def step_friend(self):
        """The main page's list button (top right) -> 好友 -> 朋友圈: the third friend's avatar (a
        fixed place: the user's rule) -> 送礼 -> 互动礼物: one 派飞警 and one 防护罩 a day, from the
        row for diamonds (1 and 3). A gift whose 今日限兑 is not 0/10 any more was given today.
        A gift that friend has no use for now (the game's line 该玩家暂时不需要这件礼物) goes to
        another friend of the list instead, one after the other (FRIEND_ROWS; the user,
        2027-01-02: "如果满了，没送出去，应该换个好友重试"); the other gift stays with the friend
        who took it."""
        if not self.home():
            log("Not on the game's main page (星际玩法 and 星球活动 are not both seen)")
            return False
        if not self.fr_stages((("ZDtMainList", "the list button", 0.0, 0.0, "ZDtMenuFriend"),
                               ("ZDtMenuFriend", "好友", 0.0, DT["menu_friend_dy"], "ZDtFrTitle")), "the list button, 好友"):
            return False
        left, ok, asked = list(FRIEND_GIFTS), True, {name: 0 for _, name in FRIEND_GIFTS}
        for n, row in enumerate(FRIEND_ROWS):
            if not left or self.stop_requested:
                break
            who = "the third friend" if row == 2 else f"friend {row + 1} of the list"
            place = (DT["fr_third"][0], DT["fr_third"][1] + (row - 2) * DT["fr_row_dy"])
            more = n + 1 < len(FRIEND_ROWS)
            if not self.fr_stages((("ZDtFrTitle", who, place[0], place[1], "ZDtFrSend"), ("ZDtFrSend", "送礼", 0.0, 0.0, "ZDtFgGive")),
                                  f"朋友圈, {who}, 送礼"):
                # (a row without a friend, a page that did not come: no reason to leave the others unasked, as long
                # as the list is there to ask them from)
                if more and not self.fr_back():
                    log("送礼: 朋友圈 is not on the page: no other friend is asked")
                    break
                continue
            if not self.visible("ZDtFgTab", self.look()[1], LABEL_TH):
                log("送礼: the gift panel is not on its tab 互动礼物: nothing is given")
                self.save_debug("friend_odd")
                ok = False
                break
            full = []
            for key, name in left:
                asked[name] += 1
                got = self.fg_give(key, name)
                if got == "full":
                    full.append((key, name))
                else:
                    ok &= bool(got)
            left = full
            if left:
                log(f"送礼: {who} has no use for {' and '.join(name for _, name in left)} now (该玩家暂时不需要这件礼物)"
                    + (": another friend is asked" if more else ""))
                if more and not self.fr_back():
                    log("送礼: the way back to 朋友圈 was not found: no other friend is asked")
                    self.save_debug("friend_odd")
                    break
        for _, name in left:
            log(f"送礼: {name} is not given today: " + (f"none of the {asked[name]} friend(s) asked had use for it" if asked[name] else "no friend could be asked"))
        return ok and not left and not self.stop_requested

    def fr_stages(self, stages, way):
        """Each of `stages` (the picture that is tapped, what it is, the tap's place from it, the
        picture that shows the page after it) is gone through, a tap tried three times. True
        with the last page there; else said with `way`, the page kept."""
        for key, what, dx, dy, shown in stages:
            opened = False
            for attempt in range(3):
                gs = self.look()[1]
                there = self.at(shown, gs, LABEL_TH)
                if there is not None and self.brightness(shown, gs, there) >= BRIGHT:   # (as the top thing: not one that is closing)
                    opened = True
                    break
                c = self.at(key, gs)
                if c is None or self.brightness(key, gs, c) < BRIGHT:
                    pause(1.0)
                    continue
                self.click(c.x + dx, c.y + dy, 1.5, what, force=True)
                if self.wait_seen((shown,), 6) is not None:
                    opened = True
                    break
            if not opened:
                log(f"送礼: {what} did not lead on (the way: {way})")
                self.save_debug("friend_odd")
                return False
        return True

    # ------------------------------------------------------------------ the chat's red packets
    def chat_open(self, gs):
        """The chat is on the capture: its 社区规范 button, or the 社区规范 dialog of the day's first
        visit, which covers that button (after a game started at midnight the dialog is there
        with the page, and the chat passed for not opened: 2026-12-27). The dialog counts with
        the chat's own input line or ← under it: 我已知晓 on another page is not the chat."""
        if self.visible("ZDtChatRules", gs, LABEL_TH):
            return True
        return bool(self.visible("ZDtChatKnow", gs, LABEL_TH)
                    and (self.visible("ZDtChatInput", gs, LABEL_TH) or self.visible("ZDtChatBack", gs, LABEL_TH)))

    def rules_x(self, gs, know):
        """The X of the 社区规范 dialog whose 我已知晓 is at `know`: at the dialog's own place across
        the page, which is the same whatever the button reads (the words stand 24 px further
        right while the button counts down), and as far above the button as ever."""
        return DT["chat_rules_x"], know.y + DT["chat_know_x"][1]

    def chat_plain(self, gs):
        """The chat page with nothing on it: its 社区规范 button, as bright as its picture."""
        c = self.at("ZDtChatRules", gs)
        return c is not None and self.brightness("ZDtChatRules", gs, c) >= BRIGHT

    def red_tile(self, color, gs):
        """The first tile of the strip at the chat's right, where the red packets that are not
        taken yet stand (the sender's face on a purple tile; the strip is gone with the last),
        or None. The face differs with the sender and the picture with the kind of packet, so
        a tile is told by colour: its two sides purple (about 205, 84, 246 left and 215, 143,
        248 right) in its lower part, and the strip it stands on (65, 36, 122) beside and above
        it; the chat without a strip is (30, 23, 70) there, and a message or a face that scrolls
        through has no strip around. The tile's top and middle are not asked: a sender's frame
        reaches over them (2026-12-27: four packets of one sender stood on the strip, a heart
        of her frame on the first tile's upper left, and two runs took the strip for empty)."""
        rules = self.at("ZDtChatRules", gs)
        if rules is None:
            return None
        x, y = rules.x + DT["chat_tile"][0], rules.y + DT["chat_tile"][1]

        def mean(cx, cy, hw, hh):
            patch = color[max(0, int((cy - hh) * self.sft)):max(0, int((cy + hh) * self.sft)),
                          max(0, int((cx - hw) * self.sft)):max(0, int((cx + hw) * self.sft)), :3]
            return patch.reshape(-1, 3).mean(0) if patch.size else None

        left, right, hw, hh = DT["chat_tile_sides"]
        for dx in (left, right):
            for dy in DT["chat_tile_rows"]:
                c = mean(x + dx, y + dy, hw, hh)
                if c is None or not (c[0] > 130 and c[2] > 200 and c[1] < 170):
                    return None
        for dx, dy in DT["chat_tile_strip"]:
            c = mean(x + dx, y + dy, 1.5, 4.0)
            if c is None or not (45 <= c[0] <= 110 and c[1] <= 70 and 95 <= c[2] <= 160):
                return None
        return Point(x, y)

    def take_packet(self, tile):
        """The red packet behind `tile`: its 领取, the 恭喜获得, then back from its list by the ←.
        "taken" when its gift came; "spent" when its list was seen without one (all handed out
        before, or the day's share is full: nothing more comes of it); None when neither the
        packet nor its list was seen (the tap was lost). The chat page is on screen again
        afterwards, or the way home sees to it."""
        self.click(tile.x, tile.y, 1.5, "a red packet (the chat's side strip)", force=True)
        took = listed = False
        if self.wait_seen(("ZDtRedTake", "ZDtRedFrom"), 6) == "ZDtRedTake":
            pause(0.6)                      # (the packet slides in: its 领取 is looked for at rest)
            c = None
            for _ in range(4):
                c = self.at("ZDtRedTake", self.look()[1], MATCH_TH)
                if c is not None:
                    break
                pause(0.5)
            if c is not None:
                self.click(c.x, c.y, 1.0, "领取 (a red packet)", force=True)
                if self.wait_seen(("ZWbReward",), 6) is not None:
                    took = self.close_reward()
        for _ in range(6):                  # back to the chat: the list by its ←, a packet still open by a tap under it
            gs = self.look()[1]
            if self.visible("ZWbReward", gs):
                took = self.close_reward() or took
            elif self.chat_plain(gs):
                break
            elif self.visible("ZDtRedTake", gs, MATCH_TH) and self.visible("ZDtChatRules", gs, LABEL_TH):
                self.click(*DT["red_blank"], 1.5, "close the red packet (a tap under it)", force=True)
            else:
                listed = listed or self.visible("ZDtRedFrom", gs, LABEL_TH)
                back = self.at("ZDtRankBack", gs)
                if back is not None and self.brightness("ZDtRankBack", gs, back) >= BRIGHT:
                    self.click(back.x, back.y, 2.0, "← (the red packet's list)", force=True)
                else:
                    pause(1.0)
        return "taken" if took else "spent" if listed else None

    def key(self, code, what):
        """One of the phone's own keys (KEY_BACK, KEY_DEL); False when it may not have gone out."""
        def send():
            current_device().key(code)
            self.invalidate_shot()
            pause(0.3)
        return self.touch(send, 0.3, what)

    def keyboard_away(self):
        """The phone's keyboard, open over the chat with a line that is not to be sent: the
        line emptied and the keyboard closed with the phone's own keys, which lie nowhere on
        the screen (the keyboard may not be the one whose key places this script knows). True
        when the chat is plain again."""
        for _ in range(12):
            self.key(KEY_DEL, "delete (the input line)")
        for _ in range(3):
            gs = self.look()[1]
            if self.chat_plain(gs) and not self.visible("ZDtImeDone", gs, MATCH_TH):
                return True
            self.key(KEY_BACK, "back (puts the keyboard away)")
            pause(1.0)
        gs = self.look()[1]
        return self.chat_plain(gs) and not self.visible("ZDtImeDone", gs, MATCH_TH)

    def say_thanks(self):
        """谢谢 into the chat (one diamond; the user's rule: after the red packets), typed on the
        phone's own keyboard: `input text` writes Latin letters only. The input line opens the
        keyboard; 9-4-3-9-4-3 is xie-xie on its nine keys, 谢谢 is then among the candidates;
        完成 sends the line at once. Without that candidate, or with another text in the line,
        nothing is sent: the line is emptied and the keyboard put away."""
        c = self.at("ZDtChatInput", self.look()[1])
        if c is None:
            return False
        self.click(c.x, c.y, 1.5, "the chat's input line", force=True)
        if self.wait_seen(("ZDtImeDone",), 5) is None:
            log("聊天: the keyboard did not open; no 谢谢 is sent")
            return False
        for i in range(2):
            for x, y in DT["ime_keys"]:
                self.click(x, y, 0.35, "a key (xie)", force=True)
        pause(0.8)
        top, bottom = DT["ime_bar"]
        cand = next((p for p in self.all_at("ZDtImeXiexie", self.look()[1]) if top <= p.y <= bottom), None)
        sent = False
        if cand is not None:
            self.click(cand.x, cand.y, 0.8, "谢谢 (the keyboard's candidate)", force=True)
            gs = self.look()[1]
            done = self.at("ZDtImeDone", gs, MATCH_TH)
            if done is not None and self.visible("ZDtImeTyped", gs, LABEL_TH):
                self.click(done.x, done.y, 2.0, "完成 (sends 谢谢)", force=True)
                sent = True
        if not sent:
            log("聊天: 谢谢 was not among the keyboard's candidates (another keyboard, or another mode of it?): nothing is sent")
            self.save_debug("chat_odd")
            self.keyboard_away()
        return sent

    def chat_line(self, gs, anyway=False):
        """Where to tap the main page's chat line on the capture `gs`: beside its bubble, or
        (`anyway`) at the line's place from the 星球活动 label when no bubble is on it; None
        when the page is not the plain main page, or neither is found."""
        if not self.on_main(gs):
            return None
        c = self.at("ZDtMainChat", gs)
        if c is not None:
            return Point(c.x + DT["chat_line_dx"], c.y)
        label = self.main_label("ZDtActivity", gs) if anyway else None
        if label is None:
            return None
        dx, dy = DT["chat_from_activity"]
        return Point(label.x + dx, label.y + dy)

    def step_chat(self):
        """The main page's chat line (under 人口) -> the chat: the red packets on the strip at its
        right, each: its tile, 领取, the gift, back from its list (the user's rule); then 谢谢,
        once, when a packet was taken. The day's first visit shows 社区规范 first: 我已知晓 hands
        out ten diamonds."""
        if not self.home():
            log("Not on the game's main page (星际玩法 and 星球活动 are not both seen)")
            return False
        # The line shows the chat's last words with a bubble at its left, and now and then a notice
        # with another picture there (a gift box: "…刚刚发了阵营红包"; three looks in three seconds saw
        # only that, jx 2026-12-28, and the chat was given up). The bubble is waited for; when the
        # plain main page has shown the line without it for CHAT_LINE_WAIT in a row, the line is
        # tapped at its place on the main page, which is fixed, from the 星球活动 label. What a tap
        # on a notice opens was not seen yet: when it is not the chat, the way home is gone from
        # whatever it is (its picture kept), and the step ends there.
        opened, taps, bare, blind = False, 0, None, False
        end = time.monotonic() + 2 * CHAT_LINE_WAIT + 3 * (PAGE_WAIT + 3)
        while taps < 3 and time.monotonic() < end and not self.stop_requested:
            gs = self.look()[1]
            if self.chat_open(gs):
                opened = True
                break
            if not self.on_main(gs) or self.at("ZDtMainChat", gs) is not None:
                bare = None                 # (not the plain main page, or the bubble is there: no wait is running)
            elif bare is None:
                bare = time.monotonic()
            blind = bare is not None and time.monotonic() - bare >= CHAT_LINE_WAIT
            place = self.chat_line(gs, blind)
            if place is None:
                pause(1.0)
                continue
            taps += 1
            self.click(place.x, place.y, 1.5, "the chat line" + (" (at its place: no bubble on it)" if blind else ""),
                       force=True)
            if (self.wait_seen(("ZDtChatRules", "ZDtChatKnow"), PAGE_WAIT) is not None
                    and self.chat_open(self.look()[1])):
                opened = True
                break
            if blind and not self.on_main(self.look()[1]):
                log("聊天: the tap on the line without its bubble opened another page than the chat")
                self.save_debug("chat_odd")
                self.go_home()
                return False
            bare = None
        if not opened:
            log("聊天: the chat did not open")
            self.save_debug("chat_odd")
            return False
        pause(CHAT_SETTLE)                  # (the strip of packets comes a moment after the page)
        taken = spent = lost = quiet = away = 0
        for _ in range(CHAT_PACKS * 5):
            if (self.stop_requested or taken + spent >= CHAT_PACKS or quiet >= CHAT_QUIET or away > BANNER_WAIT
                    or spent >= 2 or lost >= 3):
                break
            color, gs = self.look()
            if self.visible("ZWbReward", gs):
                self.close_reward()
                continue
            know = self.at("ZDtChatKnow", gs)
            if know is not None:            # 社区规范, the day's first visit (its button counts a second down first)
                if self.dry_run:
                    self.click(*self.rules_x(gs, know), 1.5, "X (社区规范)", force=True)
                else:
                    self.click(know.x, know.y, 1.5, "我已知晓 (社区规范)", force=True)
                continue
            if not self.chat_plain(gs):
                away += 1
                pause(1.0)
                continue
            away = 0
            tile = self.red_tile(color, gs)
            if tile is None:
                quiet += 1
                pause(1.5)
                continue
            quiet = 0
            if self.dry_run:
                log("[DRY] 聊天: a red packet stands on the strip; it and those after it would be taken, then 谢谢 sent")
                break
            came = self.take_packet(tile)
            taken += came == "taken"
            spent = spent + 1 if came == "spent" else 0     # (in a row: the same packet again and again)
            lost += came is None
            pause(1.0)                      # (the strip drops the tile a moment after the chat is back)
        # done: no tile is left, or what is left hands out nothing more (two in a row opened their list at
        # once: spent, or the day's share is full); not done: a tile that could not be opened, a page away
        ok = quiet >= CHAT_QUIET or spent >= 2 or self.dry_run
        if not self.dry_run:
            log(f"聊天: {taken} red packets taken"
                + ("; what is left on the strip hands out nothing more" if spent >= 2 else "")
                + ("" if ok else "; a packet on the strip could not be opened"))
            if taken and self.chat_plain(self.look()[1]):
                log("聊天: 谢谢 " + ("sent (1 diamond)" if self.say_thanks() else "not sent"))
        if not ok:
            self.save_debug("chat_odd")
        return ok and not self.stop_requested

    # ------------------------------------------------------------------ 燃料补给
    def fuel_tab(self):
        """Main page -> the activity page -> its last tab, 燃料补给: the strip of tabs is dragged
        until that tab is in sight (on the page as it opens only its first two characters are)."""
        if not self.home():
            log("Not on the game's main page (星际玩法 and 星球活动 are not both seen)")
            return False
        if not self.open_from_main("ZDtActivity", "星球活动", "ZDtBack"):
            log("The activity page did not open")
            return False
        taps = drags = 0
        end = time.monotonic() + PAGE_WAIT
        while taps < 3 and not self.stop_requested:
            gs = self.look()[1]
            if self.visible("ZDtFuelTitle", gs, LABEL_TH):
                return True
            back = self.at("ZDtBack", gs)
            if back is None or self.brightness("ZDtBack", gs, back) < BRIGHT:
                if time.monotonic() >= end:     # (not the activity page, or something lies on it)
                    break
                pause(0.7)
                continue
            c = self.at("ZDtTabFuel", gs)
            if c is None:
                if drags >= 3:
                    break
                x1, y1, x2, y2 = DT["act_strip_drag"]
                drag(*self.to_real(x1, y1), *self.to_real(x2, y2))
                drags += 1
                self.wait_still()
                continue
            self.click(c.x, c.y, 1.5, "燃料补给 (tab)", force=True)
            taps += 1
            shown = time.monotonic() + 6
            while time.monotonic() < shown:
                if self.visible("ZDtFuelTitle", self.look()[1], LABEL_TH):
                    return True
                pause(0.5)
            end = time.monotonic() + PAGE_WAIT
        log("燃料补给: its tab did not open")
        self.save_debug("fuel_odd")
        return False

    def fuel_cards(self, color, gs):
        """What the two cards' buttons of 燃料补给站 read, left to right: [(state, where)]; None
        when the page's title is not seen. The buttons stand at fixed places under the title
        (the user's words). A button's state: "open" (领取 on a yellow face: the card's hours),
        "taken" (已领取), "locked" (未解锁: not in its hours), "other" (anything else: a yellow
        button with other words, which is not tapped, or a grey one that is not known, as a
        card whose hours passed untaken may show). The colour is asked first: 已领取 holds the
        two characters of 领取, and a yellow face is never a gift that was taken."""
        title = self.at("ZDtFuelTitle", gs)
        if title is None:
            return None
        cards = []
        for dx, dy in DT["fuel_spots"]:
            spot = Point(title.x + dx, title.y + dy)
            near = lambda key, th=LABEL_TH: any(
                abs(c.x - spot.x) <= DT["fuel_slack"] and abs(c.y - spot.y) <= DT["fuel_slack"]
                for c in self.all_at(key, gs, th))
            if self.yellow(color, spot, DT["fuel_face"]):
                state = "open" if near("ZDtFuelGet", GET_TH) else "other"
            else:
                state = "taken" if near("ZDtFuelGot") else "locked" if near("ZDtFuelLocked") else "other"
            cards.append((state, spot))
        return cards

    def fuel_strip_back(self):
        """The activity page's strip of tabs dragged back to its first tabs, as the steps before
        this one find it (they look for their tab and do not drag)."""
        for _ in range(3):
            gs = self.look()[1]
            back = self.at("ZDtBack", gs)
            if back is None or self.brightness("ZDtBack", gs, back) < BRIGHT or self.at("ZDtTabTv", gs) is not None \
                    or self.visible("ZDtTvTitle", gs, LABEL_TH):
                return
            x1, y1, x2, y2 = DT["act_strip_drag"]
            drag(*self.to_real(x2, y2), *self.to_real(x1, y1))
            self.wait_still()

    def step_fuel(self):
        """星球活动's last tab, 燃料补给 (燃料补给站): two gifts of fifty dice a day, each to be taken
        in its own hours by Beijing's clock (FUEL_HOURS: the cards say them). A card's button
        reads 未解锁 outside its hours, 领取 on yellow in them and 已领取 once it is taken; it
        stands at a fixed place, and the yellow 领取 is tapped (the user's rule). A gift counts
        as taken when its button reads 已领取 afterwards, with or without a 恭喜获得 in between.
        Outside the hours there is nothing to do, and the step is done: a run at midnight takes
        nothing here, one in a card's hours takes that card's gift (the list's 燃料补给 entry,
        for a timed slot of its own)."""
        if not self.fuel_tab():
            return False
        names = [f"{side} ({hours})" for side, hours in zip(("left", "right"), FUEL_HOURS)]
        taken, tapped, cards = [], [], None
        for _ in range(10):
            if self.stop_requested:
                break
            color, gs = self.look()
            if self.visible("ZWbReward", gs):
                self.close_reward()
                continue
            cards = self.fuel_cards(color, gs)
            if cards is None:
                pause(1.0)
                continue
            taken = [i for i in tapped if cards[i][0] == "taken"]
            ready = [i for i, (state, _) in enumerate(cards) if state == "open" and i not in tapped]
            if not ready:
                if len(taken) == len(tapped):
                    break
                pause(1.0)                  # (a button that was tapped does not read 已领取 yet)
                continue
            if self.dry_run:
                log(f"[DRY] 燃料补给: 领取 of the {' and the '.join(names[i] for i in ready)} card would be tapped")
                break
            i = ready[0]
            tapped.append(i)                # (once a run: a button that stays yellow is not tapped on and on)
            self.click(cards[i][1].x, cards[i][1].y, 1.5, f"领取 (燃料补给, the {names[i]} card)", force=True)
            if self.wait_seen(("ZWbReward",), 3) is not None:
                self.close_reward()
        if cards is None:
            log("燃料补给: its page is not read")
            self.save_debug("fuel_odd")
            self.fuel_strip_back()
            return False
        words = {"taken": "已领取", "locked": "未解锁 (not in its hours)", "open": "领取",
                 "other": "a button that is not known (not tapped)"}
        log("燃料补给: " + "; ".join(f"the {names[i]} card: {words[state]}" for i, (state, _) in enumerate(cards))
            + ("" if self.dry_run else f"; {len(taken)} taken in this run"))
        failed = [i for i in tapped if i not in taken]
        if failed:
            log(f"燃料补给: 领取 of the {' and the '.join(names[i] for i in failed)} card was tapped and the card "
                f"does not read 已领取")
        if failed or any(state == "other" for state, _ in cards):
            self.save_debug("fuel_odd")     # (a button that is not known: its picture is kept, the step goes on)
        self.fuel_strip_back()
        return not failed and not self.stop_requested

    # ------------------------------------------------------------------ the run
    # ------------------------------------------------------------------ 猫神符石
    def stone_page(self, gs):
        """猫神符石 with nothing on it: 切石头 at its place, as bright as its picture."""
        c = self.at_place("ZDtStoneCut", gs, DT["stone_cut"])
        return c is not None and self.brightness("ZDtStoneCut", gs, c) >= BRIGHT

    def stone_dialog_there(self, gs):
        """一键合成's title is at its place, however dim (a dialog that closed shows none)."""
        return self.at_place("ZDtStoneMerge", gs, DT["stone_title"])

    def stone_dialog(self, gs):
        """一键合成's dialog is open with nothing on it: its title at its place, as bright as its picture."""
        c = self.stone_dialog_there(gs)
        return c is not None and self.brightness("ZDtStoneMerge", gs, c) >= BRIGHT

    def stone_list_open(self, gs):
        """The dialog's level list is open: its last line, 9级及以下, at its place."""
        return self.at_place("ZDtStoneOpt9", gs, DT["stone_opt9"]) is not None

    def stone_list_closed(self, gs):
        """The level list is closed: the middle of the dialog's note, which an open list covers,
        is in sight. (A list that is neither seen open nor seen closed is on its way: its head is
        not tapped then, the tap would close a list that is opening.)"""
        return self.at_place("ZDtStoneNote", gs, DT["stone_note"]) is not None

    def stone_ready(self, gs):
        """一键合成's dialog, plain, with its level list closed: the note the list would cover is in
        sight, the list's last line is not."""
        return self.stone_dialog(gs) and self.stone_list_closed(gs) and not self.stone_list_open(gs)

    def stone_list_gone(self):
        """After a tap on a line of the level list: the list is seen closed on the plain dialog
        in STONE_GONE_LOOKS looks in a row, within STONE_LIST_WAIT."""
        end, seen = time.monotonic() + STONE_LIST_WAIT, 0
        while not self.stop_requested:
            seen = seen + 1 if self.stone_ready(self.look()[1]) else 0
            if seen >= STONE_GONE_LOOKS:
                return True
            if time.monotonic() >= end and not seen:
                return False
            pause(0.4)
        return False

    def stone_choose9(self):
        """9级及以下 in the dialog's level list, by its place, whatever its head reads (the
        user, 2026-12-31: "点开5-9级合成的列表，然后按照坐标点击9级，如果点击完列表消失了（判断2-3次），
        就算成功了，不然5-9数字太小，点击完验证太难，用大的，容易验证的state去验证"). The list's head is
        tapped on a list that is seen closed; its last line, which is that level, on a list that
        is seen open and has stood for STONE_LIST_SETTLE (the list comes in with a move: a tap
        sent at once goes into the dialog and chooses nothing); and the choice is made when the
        list is seen closed again, in STONE_GONE_LOOKS looks in a row. The level's digit in the
        head is not read: it is small, and an 8 scores 0.85 where a 9 scores 1.00. A line whose
        tap was lost leaves the list open: it is tapped again, three times in all.
        True when the list closed on the tap."""
        for _ in range(3):
            gs = self.wait_plain(lambda g: self.stone_dialog(g) and (self.stone_list_open(g) or self.stone_list_closed(g)),
                                 STONE_LIST_WAIT)[1]
            if self.stone_dialog_there(gs) is None:
                return False                # (no dialog)
            if not self.stone_dialog(gs):
                continue                    # (something lies on it for the moment)
            if not self.stone_list_open(gs):
                if not self.stone_list_closed(gs):
                    continue                # (on its way: a tap on its head would close a list that is opening)
                self.click(*DT["stone_levels"], 0.5, "the level list (一键合成)", force=True)
                gs = self.wait_plain(self.stone_list_open, STONE_LIST_WAIT)[1]
            if not self.stone_list_open(gs):
                continue                    # (not seen open: the next look says whether it is closed or on its way)
            time.sleep(STONE_LIST_SETTLE)
            if not self.stone_list_open(self.look()[1]):
                continue
            self.click(*DT["stone_level9"], 0.5, "9级及以下", force=True)
            if self.stone_list_gone():
                return True
        return False

    def stone_from_main(self, gs):
        """The plain main page with 猫神符石's label at its place (a gift banner that crosses the
        top row hides it: no tap goes through one)."""
        return self.on_main(gs) and self.at_place("ZDtMainStone", gs, DT["stone_label"]) is not None

    def stone_ticked(self, color):
        """切50次 is ticked: the green tick in its box (the box is plain beige without it)."""
        (x, y), (hx, hy) = DT["stone_tick"], DT["stone_tick_half"]
        box = color[int((y - hy) * self.sft):int((y + hy) * self.sft),
                    int((x - hx) * self.sft):int((x + hx) * self.sft)].astype(int)
        if not box.size:
            return False
        r, g = box[..., 0], box[..., 1]
        return float(((g > 150) & (r < 130) & (g - r > 60)).mean()) >= STONE_TICK_GREEN

    def stone_list(self, gs):
        x1, y1, x2, y2 = (int(v * self.sft) for v in DT["stone_list"])
        return gs[y1:y2, x1:x2]

    def stone_last_page(self):
        """The stones' list is taken to its last page by ▶, which changes nothing there (jx,
        2026-12-31: two pages, the second tap left the list as it was). New stones show at the
        list's end, not on a first page that is full of level-10 stones: that day's cut was
        "not seen made" by the first page. (the number of the page that is shown, from 1), or
        None when the page is not 猫神符石 any more."""
        gs = self.look()[1]
        if not self.stone_page(gs):
            return None
        now, page = self.stone_list(gs).copy(), 1
        for _ in range(STONE_PAGES):
            self.click(*DT["stone_next"], 1.0, "▶ (the stones' list)", force=True)
            gs = self.wait_plain(self.stone_page, 3.0)[1]
            if not self.stone_page(gs):
                return None
            after = self.stone_list(gs).copy()
            if self.frame_diff(now, after) < STONE_NEW:
                break                       # (the list stayed: this is its last page)
            now, page = after, page + 1
        return page

    def stone_merges(self):
        """一键合成 -> the level list -> 9级及以下 -> 确定, again and again (the user's way): the
        dialog closes by itself when stones were merged, and stays as it is when none are left
        to merge, which is the end; then its X. (rounds that merged, whether the end was seen.)
        The level is picked from the list in the first dialog of a run (stone_choose9: the list
        that closes on the tap says it was), and a 确定 is tapped only on the plain dialog with
        that list closed. A 确定 that changed nothing is tapped once more before it counts
        as the end (a tap is lost now and then)."""
        merged, ended, chosen = 0, False, False
        while merged < STONE_ROUNDS and not self.stop_requested:
            if not self.tap_to(DT["stone_merge"], "一键合成", self.stone_dialog, frm=self.stone_page):
                log("猫神符石: 一键合成's dialog did not open")
                break
            # (the level is chosen in the run's first dialog; the game keeps it for the dialogs that follow, as it
            # kept one over days until it was started anew. A list that is slow in the tenth round ends nothing)
            if not chosen and not self.stone_choose9():
                log("猫神符石: the level list of 一键合成 did not close on a tap on its 9级及以下: no 确定")
                break
            if not chosen:
                log("猫神符石: 9级及以下's line was tapped on the open list, and the list closed (the level in the list's head is not read)")
            chosen = True
            if self.dry_run:
                log("[DRY] 一键合成: 9级及以下 is chosen; 确定 would be tapped, again and again until it changes nothing")
                ended = True
                break
            closed = odd = False
            for _ in range(2):
                # (a fresh look before each 确定: under a dialog that closed lie the stones; one look that does
                # not show the plain dialog, a banner passing, is given a moment)
                gs = self.wait_plain(lambda g: self.stone_dialog_there(g) is None or self.stone_ready(g), 2.0)[1]
                closed = self.stone_dialog_there(gs) is None
                if closed:
                    break
                if not self.stone_ready(gs):
                    odd = True
                    break
                self.click(*DT["stone_ok"], 1.0, "确定 (一键合成)", force=True)
                end = time.monotonic() + STONE_MERGE_WAIT
                while not closed and time.monotonic() < end:
                    closed = self.stone_dialog_there(self.look()[1]) is None
                    if not closed:
                        pause(0.5)
                if closed:
                    break
            if odd:
                log("猫神符石: something lies on 一键合成's dialog: no 确定")
                break
            if not closed:
                ended = True                # (确定 changes nothing: no stones are left to merge)
                break
            merged += 1
        else:
            ended = merged >= STONE_ROUNDS  # (as many rounds as a run makes: the rest waits for the next day)
        if not self.tap_to(DT["stone_x"], "X (一键合成)", lambda gs: self.stone_dialog_there(gs) is None, frm=self.stone_dialog):
            log("猫神符石: 一键合成's dialog did not close by its X")
            ended = False
        return merged, ended

    def step_stone(self):
        """猫神符石 (the main page's top row): the stones are merged (stone_merges), then 切50次 is
        ticked and 切石头 tapped once. Every button is tapped at its fixed place; the captures
        tell which page is open, whether the box is ticked and whether the cut put new stones
        into the list. The cut is one a day (3550 of the raw stones): that it was made is kept
        for the day, and a tap whose stones were not seen is not sent a second time."""
        made = self.draw_made("stone", "猫神符石: 切石头 (切50次)")
        if made is not None:
            return made
        if not self.home():
            log("Not on the game's main page (星际玩法 and 星球活动 are not both seen)")
            return False
        if not self.tap_to(DT["stone_icon"], "猫神符石", self.stone_page, frm=self.stone_from_main, wait=PAGE_WAIT,
                           from_wait=BANNER_WAIT + 4):
            log("猫神符石: its page did not open from the main page")
            self.save_debug("stone_odd")
            return False
        merged, ended = self.stone_merges()
        color, gs = self.wait_plain(self.stone_page)
        if not ended or not self.stone_page(gs):
            log(f"猫神符石: the merging did not come to its end ({merged} rounds merged): no stone is cut")
            self.save_debug("stone_odd")
            return False
        if not self.dry_run:
            log(f"猫神符石: 一键合成 merged in {merged} rounds; nothing is left to merge")
        pages = self.stone_last_page()      # (where the new stones will show: before the box is ticked and looked at)
        if pages is None:
            log("猫神符石: its page is not seen after ▶ of the stones' list: no stone is cut")
            self.save_debug("stone_odd")
            return False
        color, gs = self.look()
        for _ in range(3):
            if self.stone_ticked(color):
                break
            self.click(*DT["stone_tick"], 1.0, "切50次 (its box)", force=True)
            color, gs = self.look()
        if not self.stone_ticked(color) or not self.stone_page(gs):
            log("猫神符石: 切50次 is not seen ticked: no stone is cut")
            self.save_debug("stone_odd")
            return False
        if self.dry_run:
            log("[DRY] 猫神符石: 切50次 is ticked; 切石头 would be tapped once")
            return True
        before = self.stone_list(gs).copy()
        day = self.today()["day"]
        self.mark("stone", "tapped", day)   # (before the tap, which may go out and still be reported lost: a second one would be a second fifty)
        if not self.click(*DT["stone_cut_tap"], 1.5, "切石头 (切50次)", force=True):
            return False
        changed = lambda gs: self.stone_page(gs) and self.frame_diff(before, self.stone_list(gs)) >= STONE_NEW
        end = time.monotonic() + STONE_CUT_WAIT
        new = False
        while not new and time.monotonic() < end:
            new = changed(self.look()[1])
            if new:                         # (new stones stay in the list; a toast over it passes)
                time.sleep(STONE_NEW_STAYS)
                new = changed(self.look()[1])
            else:
                pause(0.5)
        if not new:
            # (a last page that was full: the new stones made a page after it, and ▶ moves the list now)
            self.save_debug("stone_odd")    # (kept: what the page showed after a cut that did not change the list)
            self.click(*DT["stone_next"], 1.0, "▶ (the stones' list, after the cut)", force=True)
            new = changed(self.look()[1])
            if new:
                time.sleep(STONE_NEW_STAYS)
                new = changed(self.look()[1])
        if not new:
            log(f"猫神符石: the stones' list, on its last page ({pages}), did not change after 切石头 and no page came after it: the cut is "
                f"not seen made (a bag that is full takes no new stones: {pages} pages of 49), and is not tapped again today")
            return False
        self.mark("stone", True, day)
        log("猫神符石: 切石头 made, fifty at once")
        return True

    # ------------------------------------------------------------------ 星际探险 (8.0.0): the shop
    def zs_map(self, gs):
        """The 星际探险 map page with nothing on it: 商店 of its bottom bar at its place, as bright
        as its picture (a popup over the map dims the bar)."""
        c = self.at_place("ZZsBarShop", gs, DT["zs_bar_shop"])
        return c is not None and self.brightness("ZZsBarShop", gs, c) >= BRIGHT

    def zs_shop(self, gs):
        """星际商店 with nothing on it: its title at its place, as bright as its picture."""
        c = self.at_place("ZZsShopTitle", gs, DT["zs_shop_title"])
        return c is not None and self.brightness("ZZsShopTitle", gs, c) >= BRIGHT

    def zs_buying(self, gs):
        """星际商店's 购买确认 is open: its title at its place, over the shop's own title (dimmed:
        the arena's shop has the same dialog at the same place, with another way out)."""
        return (self.at_place("ZZsBuyTitle", gs, DT["zs_buy_title"]) is not None
                and self.at_place("ZZsShopTitle", gs, DT["zs_shop_title"]) is not None)

    def zs_sold(self, gs, x, y):
        """The tile whose stamp would be at (x, y) is stamped 已兑换."""
        return self.at_place("ZZsSold", gs, (x, y)) is not None

    def zs_tile(self, color, gs, i):
        """The shop's tile `i` (0 to 5, row by row): "sold" (bought out for the day: stamped
        已兑换, or its price bar dark), "open" (its price bar bright and no stamp on it), None
        when the tile's own name is not at its place: the shop sells something else there, or
        something lies on the tile. Only a tile that this step knows by name is ever bought
        (the shop is new: what stands in its rows may change)."""
        x, y = DT["zs_tiles_x"][i % 3], DT["zs_tiles_y"][i // 3]
        if self.at_place(ZS_TILES[i], gs, (x, y + DT["zs_item_dy"])) is None:
            return None
        dx, dy, hx, hy = DT["zs_bar"]
        box = color[int((y + dy - hy) * self.sft):int((y + dy + hy) * self.sft),
                    int((x + dx - hx) * self.sft):int((x + dx + hx) * self.sft)].astype(int)
        bright = bool(box.size) and float(box[..., 2].mean()) >= ZS_BAR_OPEN
        return "open" if bright and not self.zs_sold(gs, x, y) else "sold"

    def zs_at_most(self, color, gs):
        """购买确认's number is the most the day allows: its 最大 is at its place and grey, not
        purple any more (the two look alike without their colour; a dialog that is still coming
        in shows no 最大 there)."""
        if self.at_place("ZZsMax", gs, DT["zs_max"]) is None:
            return False
        (x, y), (hx, hy) = DT["zs_max"], DT["zs_max_half"]
        box = color[int((y - hy) * self.sft):int((y + hy) * self.sft),
                    int((x - hx) * self.sft):int((x + hx) * self.sft)].astype(int)
        return bool(box.size) and float((box[..., 2] - box[..., 1]).mean()) < ZS_MAX_PURPLE

    def zs_gift(self, gs):
        """A gift page is open: 恭喜获得, or its 点击任意处继续 alone."""
        return self.visible("ZWbReward", gs) or self.visible("ZContinueHint", gs)

    def zs_close_gift(self):
        """The gift page is closed by a tap under its hint (under the page's middle when the hint
        is not found); True when it is gone."""
        for _ in range(4):
            gs = self.look()[1]
            if not self.zs_gift(gs):
                return True
            c = self.at("ZContinueHint", gs, MATCH_TH)
            spot = DT["zs_gift_blank"] if c is None else (c.x, c.y + CONTINUE_TAP_DY)
            self.click(spot[0], spot[1], 1.2, "点击任意处继续 (星际商店)", force=True)
        return not self.zs_gift(self.look()[1])

    def zs_buy_out(self, i, what):
        """The shop's tile `i`: bought out for the day. "sold" when it was already, "bought"
        when this run bought it out, "dry" in a dry run, None when it is not the tile this step
        knows or its purchase did not go as it should (nothing is tapped blind: 购买 only on a
        购买确认 whose 最大 is seen grey, which is the whole of what the day still sells)."""
        end = time.monotonic() + BANNER_WAIT        # (a gift banner over the page: its tiles are read once it has passed)
        while True:
            color, gs = self.look()
            state = self.zs_tile(color, gs, i) if self.zs_shop(gs) else None
            if state is not None or time.monotonic() >= end or self.stop_requested:
                break
            pause(0.5)
        if state is None:
            log(f"星际商店: {what} is not read (the shop is not plain, or the tile's name is not the one this step buys): left alone")
            return None
        if state == "sold":
            return "sold"
        if self.dry_run:
            log(f"[DRY] 星际商店: {what} is not bought out; it would be (最大, 购买)")
            return "dry"
        x, y = DT["zs_tiles_x"][i % 3], DT["zs_tiles_y"][i // 3]
        self.click(x, y + DT["zs_tile_buy_dy"], 1.0, f"{what} (星际商店)", force=True)
        end = time.monotonic() + BANNER_WAIT
        while time.monotonic() < end:
            color, gs = self.look()
            if self.zs_gift(gs):            # (the tile that is 免费: its gift at once)
                break
            if self.zs_buying(gs):
                time.sleep(CH_SETTLE)       # (the dialog comes in with a move: read once it stands)
                color, gs = self.look()
                for _ in range(3):
                    if not self.zs_buying(gs) or self.zs_at_most(color, gs):
                        break
                    self.click(*DT["zs_max"], 0.8, "最大 (购买确认)", force=True)
                    color, gs = self.look()
                if not (self.zs_buying(gs) and self.zs_at_most(color, gs)):
                    log(f"星际商店: {what}: 最大 is not seen taken in 购买确认: nothing is bought")
                    return None
                self.click(*DT["zs_buy"], 1.0, f"购买 ({what}, 最大)", force=True)
                gift = time.monotonic() + REWARD_WAIT
                while time.monotonic() < gift and not self.zs_gift(self.look()[1]):
                    pause(0.4)
                break
            pause(0.4)
        if not self.zs_close_gift():
            log(f"星际商店: {what}: its gift page does not close")
            return None
        end = time.monotonic() + BANNER_WAIT
        while time.monotonic() < end:
            color, gs = self.look()
            if self.zs_shop(gs) and self.zs_tile(color, gs, i) == "sold":
                return "bought"
            pause(0.5)
        log(f"星际商店: {what} is not seen bought out after its purchase")
        return None

    def step_starshop(self):
        """星际探险 -> 商店: the first two rows of 星际商店 are bought out for the day (the user's
        rule). The tiles and the buttons are at fixed places; the captures tell the page, that
        each tile is the one this step knows by name, which tiles are bought out already, and
        that 最大 was taken before 购买."""
        if not self.home():
            log("Not on the game's main page (星际玩法 and 星球活动 are not both seen)")
            return False
        if not (self.tap_to(DT["zs_icon"], "星际探险", self.zs_map, frm=self.on_main, wait=PAGE_WAIT)
                and self.tap_to(DT["zs_bar_shop"], "商店 (星际探险)", self.zs_shop, frm=self.zs_map)):
            log("星际商店 did not open (the way: 星际探险, 商店)")
            self.save_debug("zs_odd")
            return False
        states = []
        for i in range(len(ZS_TILES)):
            if self.stop_requested:
                return False
            states.append(self.zs_buy_out(i, f"row {i // 3 + 1}, tile {i % 3 + 1}"))
            if states[-1] is None:
                self.save_debug("zs_odd")
                if not self.zs_shop(self.look()[1]) and not self.go_shop_back():
                    break
        if not self.dry_run:
            log(f"星际商店: of the first two rows' six tiles {states.count('bought')} bought out in this run, "
                f"{states.count('sold')} were already" + (f", {states.count(None)} not" if None in states else ""))
        return len(states) == 6 and None not in states

    def go_shop_back(self):
        """Back to the plain 星际商店 from what a purchase left on it (a gift page, its dialog): the
        gift is closed; a tap under the shop closes the dialog, and the shop too, which is
        opened again."""
        for _ in range(3):
            gs = self.look()[1]
            if self.zs_shop(gs):
                return True
            if self.zs_gift(gs):
                self.zs_close_gift()
            elif self.zs_map(gs):
                self.click(*DT["zs_bar_shop"], 1.5, "商店 (星际探险)", force=True)
            elif self.zs_buying(gs):
                self.click(*DT["zs_shop_blank"], 1.5, "below 星际商店 (closes 购买确认; nothing is bought)", force=True)
            else:
                pause(1.0)
        return self.zs_shop(self.look()[1])

    # ------------------------------------------------------------------ 星际探险: our army's base (据点)
    def zs_top(self, key, gs, place, slack=FIXED_SLACK):
        """The picture `key` at its fixed place and as bright as it was cut: the top thing of the
        page, not one under a popup (a picture is found through any dimming)."""
        c = self.at_place(key, gs, place, slack=slack)
        return c is not None and self.brightness(key, gs, c) >= BRIGHT

    def zs_offer(self, gs):
        """Where a tap closes a thing for sale that the game put over a page of 星际探险 by itself
        (the bar's 商店 at its place, dimmed; known by the 点券 mark on its price and its own
        点击空白处关闭: WorldBoss.sale_blank, StarMap.offer), or None."""
        if self.at_place("ZZsBarShop", gs, DT["zs_bar_shop"]) is None or self.zs_map(gs):
            return None
        return self.sale_blank(gs, None)

    def zs_plain_map(self):
        """The plain map page of 星际探险, such a thing for sale closed first. True on it."""
        for _ in range(4):
            gs = self.look()[1]
            if self.zs_map(gs):
                return True
            at = self.zs_offer(gs)
            if at is None:
                pause(1.0)
            else:
                self.click(at.x, at.y, 1.5, SALE_WHAT, force=True)
        return self.zs_map(self.look()[1])

    def zs_fleets(self, key, gs):
        """The fleets (0 to 4) with the status `key` under them in the bar on top of the map page:
        "ZZsIdle" (空闲中) or "ZZsInBase" (据点中: inside a base)."""
        dx = DT["zs_in_base_dx"] if key == "ZZsInBase" else 0.0
        return [n for n, x in enumerate(DT["zs_fleets_x"]) if self.at_place(key, gs, (x + dx, DT["zs_fleet_y"])) is not None]

    def zs_army(self, gs):
        """Our army's page (归帆远征军 on jx): its 前往据点 at its place."""
        return self.zs_top("ZZsArmyGo", gs, DT["zs_army_go"])

    def zs_base_popup(self, gs):
        """Where 查看 of the popup of our army's base is: at its place in the map's middle, with
        the base's name (…据点) at the end of the popup's first line, left of it. None for
        another thing's popup, or none."""
        c = self.at_place("ZZsBaseView", gs, DT["zs_base_view"], slack=BASE_VIEW_SLACK)
        if c is None or self.brightness("ZZsBaseView", gs, c) < BRIGHT:
            return None
        dx, dy = DT["zs_base_name"]
        return c if self.at_place("ZZsBaseName", gs, (c.x + dx, c.y + dy)) is not None else None

    def zs_base(self, gs):
        """The page of our army's base with nothing on it: its title at its place, as bright as
        its picture."""
        return self.zs_top("ZZsBaseTitle", gs, DT["zs_base_title"])

    def zs_base_foot(self, key, gs):
        """The button at the foot of the base's page is `key`: "ZZsBaseSend" (派遣舰队: no fleet of
        ours is inside) or "ZZsBaseBack" (返航: one is)."""
        return self.zs_base(gs) and self.zs_top(key, gs, DT["zs_base_button"])

    def zs_base_list(self, gs):
        """派遣舰队, the list of fleets, as the top thing of the page."""
        return self.zs_top("ZZsListTitle", gs, DT["zs_list_title"])

    def zs_base_fleets(self, gs):
        """The fleets (0 to 4) that can be sent from the list the base's page opens: those whose
        card has its 能量 line (a fleet that is under way has none)."""
        x, y = DT["zs_base_energy"]
        return [n for n in range(5) if self.at_place("ZZsCardEnergy", gs, (x, y + n * DT["zs_card_dy"])) is not None]

    def zs_post(self, gs):
        """指挥所's page as the top thing: its title at its place, as bright as its picture."""
        return self.zs_top("ZZsPostTitle", gs, DT["zs_post_title"])

    def zs_return_ask(self, gs):
        """是否确认返航?, the prompt after 返航."""
        return self.zs_top("ZZsReturnAsk", gs, DT["zs_return_ask"])

    def zs_base_way(self, gs):
        """(the way home) One tap that leaves a page of the way to our army's base: the prompt of
        返航 by its 取消 (the fleet stays where it is), 指挥所, 资源库, the base's shop, their
        dialogs and the army's page by their 点击空白处关闭 (nothing is handed in or bought on the
        way home), the list of fleets by a tap above it, the game's prompt to buy 星际指令 by
        its 取消, the pages 开图 opens for a repair or a fight (我的舰队 and a ship's page by their
        点击空白处关闭, the prompt of 修理舰队 and 战斗预估 by their 取消: nothing is repaired and
        nobody fought on the way home), the base's page by its "<"; the base's popup on the map by its 查看, whose page
        is left by "<" then (the popup has no blank part at a fixed place: under it is the map
        with its things); the popup of a fleet on the galaxy's page by a tap on an empty part
        of that page. False when the page is none of them."""
        if self.zs_return_ask(gs):
            self.click(*DT["zs_return_cancel"], 1.5, "取消 (是否确认返航?: the fleet stays)", force=True)
        elif self.zs_galaxy_dim(gs):
            return self.zs_galaxy_clear(gs)
        elif self.zs_post(gs):
            self.click(*DT["zs_post_blank"], 1.5, "点击空白处关闭 (指挥所)", force=True)
        elif self.zs_top("ZZsSubmitTitle", gs, DT["zs_submit_title"]):
            self.click(*DT["zs_submit_blank"], 1.5, "点击空白处关闭 (提交物资: nothing is handed in)", force=True)
        elif self.zs_top("ZZsStoreTitle", gs, DT["zs_store_title"]):
            self.click(*DT["zs_store_blank"], 1.5, "点击空白处关闭 (资源库)", force=True)
        elif self.zs_top("ZZsBshopBuyTitle", gs, DT["zs_bbuy_title"]):
            self.click(*DT["zs_bbuy_blank"], 1.5, "点击空白处关闭 (据点商店's 购买确认: nothing is bought)", force=True)
        elif self.zs_top("ZZsBshopTitle", gs, DT["zs_bshop_title"]):
            self.click(*DT["zs_bshop_blank"], 1.5, "点击空白处关闭 (据点商店)", force=True)
        elif self.zs_army(gs):
            self.click(*DT["zs_army_blank"], 1.5, "点击空白处关闭 (our army's page)", force=True)
        elif self.at_place("ZZsBuyAsk", gs, DT["zs_buy_ask"]) is not None:
            self.click(*DT["zs_buy_cancel"], 1.5, "取消 (the prompt to buy 星际指令: nothing is bought)", force=True)
        elif self.zs_top("ZZsRepairAsk", gs, DT["zs_repair_ask"]):
            self.click(*DT["zs_repair_cancel"], 1.5, "取消 (是否确认修理舰队?: nothing is repaired on the way home)", force=True)
        elif self.zs_top("ZZsFleetsTitle", gs, DT["zs_fleets_title"]):
            self.click(*DT["zs_fleets_blank"], 1.5, "点击空白处关闭 (我的舰队)", force=True)
        elif self.zs_top("ZZsBagTitle", gs, DT["zs_bag_title"]):
            self.click(*DT["zs_bag_blank"], 1.5, "点击空白处关闭 (星际背包)", force=True)
        elif self.zs_top("ZZsMineTitle", gs, DT["zs_mine_title"]):
            self.click(*DT["zs_mine_blank"], 1.5, "点击空白处关闭 (a mine's page: no fleet is sent)", force=True)
        elif self.zs_top("ZZsForecastGo", gs, DT["zs_forecast_go"]):
            self.click(*DT["zs_forecast_cancel"], 1.5, "取消 (战斗预估: no fight on the way home)", force=True)
        elif self.zs_base_list(gs):
            self.click(*DT["zs_list_close"], 1.5, "above 派遣舰队 (closes it; no fleet is sent)", force=True)
        elif self.zs_top("ZZsShipAttack", gs, DT["zs_ship_attack"]):
            self.click(*DT["zs_ship_blank"], 1.5, "点击空白处关闭 (a ship's page)", force=True)
        elif self.zs_base(gs):
            self.click(*DT["zs_base_left"], 2.0, "< (our army's base)", force=True)
        elif self.zs_base_popup(gs) is not None:
            c = self.zs_base_popup(gs)
            self.click(c.x, c.y, 2.0, "查看 (the base's popup: its page is left by <)", force=True)
        else:
            return False
        return True

    def zs_galaxy_dim(self, gs):
        """The galaxy's page under a popup: its title at its place, dimmed. A fleet of ours on its
        way between two zones is drawn on that page, on the islands it leaves and comes to, and
        a tap on it opens its popup (加速, 返航) in place of the zone."""
        c = self.at_place("ZZsGalaxyTitle", gs, DT["zs_galaxy_title"])
        return c is not None and self.brightness("ZZsGalaxyTitle", gs, c) < BRIGHT

    def zs_island(self, spots, what, opened, galaxy):
        """A zone's island on the galaxy's page is tapped, at `spots` one after the other, until
        `opened` holds. A tap that opened something else (the popup of a fleet that lies on the
        island: the page is dimmed) is undone by one on an empty part of the page before the
        next place is tried: that popup's 加速 and 返航 are never under a tap. Only the plain
        galaxy's page is tapped (`galaxy`, and not dimmed). True when the zone's map is open."""
        plain = lambda gs: galaxy(gs) and not self.zs_galaxy_dim(gs)
        for spot in spots:
            if self.tap_to(spot, what, opened, frm=plain, taps=1, wait=PAGE_WAIT):
                return True
            gs = self.look()[1]
            if self.zs_galaxy_dim(gs):
                log(f"{what}: the tap on its island opened something else (a fleet on its way lies there?); closed, and the island is tapped beside it")
                self.save_debug("zs_odd")
                self.zs_galaxy_clear(gs)
        return opened(self.look()[1])

    def zs_galaxy_clear(self, gs):
        """One tap that closes what lies over the dimmed galaxy's page: a thing for sale by its
        own blank part (zs_offer); else an empty part of the page between the islands, the first
        of DT's that is far enough from the buttons of a flying fleet's popup (加速 and 返航 stand
        beside the fleet, wherever on its way it is: no tap within FLEET_POPUP_CLEAR of them).
        False when none is far enough: nothing is tapped."""
        at = self.zs_offer(gs)
        if at is not None:
            self.click(at.x, at.y, 1.5, SALE_WHAT, force=True)
            return True
        spots = list(DT["zs_galaxy_blank"])
        c = self.at("ZZsFleetSpeed", gs, FLEET_POPUP_TH)
        if c is not None:
            dx, dy = DT["zs_fleet_back"]
            far = lambda p: min(((p[0] - c.x) ** 2 + (p[1] - c.y) ** 2) ** 0.5, ((p[0] - c.x - dx) ** 2 + (p[1] - c.y - dy) ** 2) ** 0.5)
            spots = [p for p in spots if far(p) >= FLEET_POPUP_CLEAR]
            if not spots:
                log("No empty part of the galaxy's page is far enough from the fleet's 加速 and 返航: nothing is tapped")
                return False
        self.click(spots[0][0], spots[0][1], 1.5, "an empty part of the galaxy's page (closes a fleet's popup; never its 加速 or 返航)", force=True)
        return True

    def zs_battlefield(self):
        """The map page shows the battlefield (彼岸争夺战场: its name over the map), where our
        army's base stands; from another zone's map by the round button at the bottom right
        (the galaxy's zones) and the battlefield's island there. 前往据点 is on our army's page
        only while the map is the battlefield's (jx, 2026-12-31, our own base moved to 彼岸06区:
        opened from that zone's map the page had no such button). True on it."""
        here = lambda gs: self.zs_map(gs) and self.at_place("ZZsZoneBattle", gs, DT["zs_zone"]) is not None
        if here(self.look()[1]):
            return True
        title = lambda gs: self.at_place("ZZsGalaxyTitle", gs, DT["zs_galaxy_title"]) is not None
        galaxy = lambda gs: title(gs) and self.at_place("ZZsGalaxyBattle", gs, DT["zs_galaxy_battle"]) is not None
        # (the round button is on the galaxy's page too, and leads back from there: tapped on a zone's map only)
        if not self.tap_to(DT["zs_overview"], "the galaxy's zones (星际探险)", galaxy, frm=lambda gs: self.zs_map(gs) and not title(gs), wait=PAGE_WAIT):
            log("The galaxy's page with the battlefield at its place did not open")
            return False
        if not self.zs_island(DT["zs_battle_spots"], "彼岸争夺战场 (the galaxy's page)", here, galaxy):
            log("The battlefield's map did not open from the galaxy's page")
            return False
        return True

    def zs_to_base(self):
        """From the plain map page of 星际探险 to the page of our army's base: the battlefield's
        map (zs_battlefield), our army's button at its left side, 前往据点 on its page, which
        closes it and brings the base to the map's middle, the base there, and 查看 of its
        popup. Fixed places all of them; the captures tell each page, and that the popup in the
        map's middle is the base's own before its 查看 is tapped. True on the base's page."""
        if not self.zs_battlefield():
            return False
        # (the base's place in the map's middle and 查看 of its popup are those of a map at 50%. A game that was
        # started anew shows 100%: jx, 2027-01-01 00:32, after the night's restart the base's popup stood open
        # with 查看 32 px from its place, "The popup of our army's base did not open in the map's middle", and
        # the day's 报到 was not made. A zoom that could not be set is said, and the way is tried as it is)
        self.zs_zoom50()
        if not self.tap_to(DT["zs_army"], "our army (星际探险, left side)", self.zs_army, frm=self.zs_map):
            log("Our army's page did not open (星际探险, the button at the map's left side)")
            return False
        if not self.tap_to(DT["zs_army_go"], "前往据点", self.zs_map, frm=self.zs_army):
            log("前往据点 did not bring the map back")
            return False
        pause(BASE_SETTLE)
        popup = lambda gs: self.zs_base_popup(gs) is not None
        if not self.tap_to(DT["zs_base"], "our army's base (the map's middle)", popup, frm=self.zs_map, taps=2):
            log("The popup of our army's base did not open in the map's middle")
            self.save_debug("zs_odd")
            self.zs_shake_off()
            return False
        c = self.zs_base_popup(self.look()[1])
        if c is None or not self.tap_to((c.x, c.y), "查看 (our army's base)", self.zs_base, frm=popup, wait=PAGE_WAIT):
            log("The page of our army's base did not open after 查看")
            return False
        return True

    def zoom50_chosen(self, color):
        """The zoom's 50% is the chosen one on the capture: the purple under its words (the picture
        of the words is the same on one that is not chosen)."""
        (x, y), (hx, hy) = DT["zs_zoom50"], ZOOM_HALF
        box = color[int((y - hy) * self.sft):int((y + hy) * self.sft),
                    int((x - hx) * self.sft):int((x + hx) * self.sft), :3].astype(float)
        return bool(box.size) and float((box[..., 0] - box[..., 1]).mean()) >= ZOOM_CHOSEN

    def zs_zoom50(self):
        """The map of 星际探险 at 50%: its 50% is tapped when another zoom is the chosen one. Judged
        on the plain map page only (under a popup the purple is dimmed, and a map at 50% would
        pass for one at another zoom). True when 50% is the chosen one."""
        color, gs = self.look()
        if not self.zs_map(gs):
            return False
        if self.zoom50_chosen(color):
            return True
        zoomed = lambda g: self.zs_map(g) and self.zoom50_chosen(self.shot()[0])
        if not self.tap_to(DT["zs_zoom50"], "50% (the map's zoom)", zoomed, frm=self.zs_map):
            log("The map's zoom is not seen at 50%")
            self.save_debug("zs_odd")
            return False
        log("The map's zoom was not 50%: it is now")
        return True

    def zs_shake_off(self):
        """After the tap on the map's middle brought something that is not our base's popup (a
        fleet or another thing lay there): the map is tapped away from the middle, at BASE_AWAY's
        places one after the other, until its page is plain again. A tap on an empty cell closes
        a thing's popup; one that falls on another thing opens that thing's, and the next place
        is tried. Nothing is tapped on a page that is not the map's (its bar's 商店 at its
        place), nor on a thing for sale, which is closed by its own blank part. Without this the
        way home had no tap for such a popup: the routine ended off the main page, the dice run
        not started again."""
        for spot in BASE_AWAY:
            gs = self.look()[1]
            if self.zs_map(gs) or self.at_place("ZZsBarShop", gs, DT["zs_bar_shop"]) is None or self.zs_base_popup(gs) is not None:
                break
            at = self.zs_offer(gs)
            if at is not None:
                self.click(at.x, at.y, 1.5, SALE_WHAT, force=True)
            else:
                self.click(spot[0], spot[1], 1.5, "the map, away from its middle (closes a thing's popup)", force=True)
        return self.zs_map(self.look()[1])

    def zs_send_base(self):
        """派遣舰队 of the base's page and the card of an idle fleet: the last of the idle ones (on
        jx the fleets are listed strongest first, and the strong ones are for what takes
        strength; this way takes none). The fleet's number once it is under way: the list and
        the base's page close by themselves then, and the map is back. None when no fleet went:
        none is idle, a dry run, the game asks to buy 星际指令 (取消: none is bought for this), or
        the card's taps brought nothing; the list is closed again where it stays."""
        send = lambda gs: self.zs_base_foot("ZZsBaseSend", gs)
        if not self.tap_to(DT["zs_base_button"], "派遣舰队 (our army's base)", self.zs_base_list, frm=send):
            log("派遣舰队 did not open from the base's page")
            return None
        idle = self.zs_base_fleets(self.look()[1])
        if not idle or self.dry_run:
            log(f"[DRY] fleet {idle[-1] + 1} would be sent to our army's base" if idle else
                "No fleet is idle in 派遣舰队: none is sent to our army's base")
            self.click(*DT["zs_list_close"], 1.5, "above 派遣舰队 (closes it; no fleet is sent)", force=True)
            return None
        n = idle[-1]
        spot = (DT["zs_base_card_x"], DT["zs_base_energy"][1] + n * DT["zs_card_dy"])
        asked = lambda gs: self.at_place("ZZsBuyAsk", gs, DT["zs_buy_ask"]) is not None
        # (the fleet is under way: the map page is back, plain or under a thing for sale the game put over it.
        # A tap that was not taken leaves the list with the fleet's card as it was, and only then it is repeated)
        went = lambda gs: self.zs_map(gs) or self.zs_offer(gs) is not None
        waiting = lambda gs: self.zs_base_list(gs) and n in self.zs_base_fleets(gs)
        self.tap_to(spot, f"fleet {n + 1} (to our army's base)", lambda gs: went(gs) or asked(gs), frm=waiting)
        gs = self.look()[1]
        if asked(gs):
            log("No 星际指令 is left for the way to our army's base, and none is bought for it: 取消; a later run makes it")
            self.click(*DT["zs_buy_cancel"], 1.5, "取消 (the prompt to buy 星际指令: nothing is bought)", force=True)
            return None
        if went(gs) and self.zs_plain_map():
            return n
        log(f"Fleet {n + 1} is not seen under way to our army's base after its card was tapped")
        self.save_debug("zs_odd")
        return None

    def zs_wait_fleet(self, key, seconds, fleet=None):
        """On the map page: a look at the bar on top every BASE_POLL seconds until a fleet shows
        the status `key` (`fleet`: that one; another fleet in the base may be the user's), for
        `seconds` at most. True once it does; False when the time is up or on a stop. Nothing is
        tapped (a thing the game puts over the map meanwhile dims the bar, and its words are
        read through that)."""
        end = time.monotonic() + seconds
        while True:
            got = self.zs_fleets(key, self.look()[1])
            if (fleet in got) if fleet is not None else bool(got):
                return True
            if time.monotonic() >= end or not self.nap(BASE_POLL):
                return False

    def base_note(self, note):
        """The note of a fleet this script sent into our army's base, [when, fleet], or None once
        it is sent home: kept in the day's state (load_state carries it over the day's turn).
        Only the fleet with this note is sent home; one the user put there stays. False when
        the state could not be written (the note is kept in this run's memory then: base_noted)."""
        state = self.day_state()
        if note is None:
            state.pop("base_sent", None)
        else:
            state["base_sent"] = note
        self.base_memo = note
        return self.day_save(state)

    def base_noted(self):
        """That note, by the day's state; or as this run last set it, when the state is one that
        could not be written (a phone whose storage is full: without it every pass would find no
        fleet noted and send the next one)."""
        note = self.day_state().get("base_sent")
        return note if note else getattr(self, "base_memo", None)

    def base_done(self, day=None):
        """The day's 报到 is made, by the day's state; with `day` (the game's day when its page
        was seen): it is noted there, unless the day has turned since."""
        state = self.day_state()
        if day is not None and state["day"] == day:
            state["done"]["starbase"] = True
            self.day_save(state)
            self.base_made = day
        return state["done"].get("starbase") is True or getattr(self, "base_made", None) == state["day"]

    def base_tried(self, day=None):
        """The day's 报到 was tried with a fleet inside and could not be made (指挥所 did not
        open, 今日已报到 did not come): with `day` it is noted. No further fleet is sent for it
        that day by a script that would send one visit after visit (开图)."""
        state = self.day_state()
        if day is not None and state["day"] == day:
            state["base_tried"] = day
            self.day_save(state)
            self.base_miss = day
        return state.get("base_tried") == state["day"] or getattr(self, "base_miss", None) == state["day"]

    def zs_report(self, day):
        """On the base's page with a fleet of ours inside: 指挥所, the building in the page's
        middle (tapped where it stands, with its label at its place: the page as it opens, not
        scrolled), and 报到 of 每日报到 on its page. True once 今日已报到 stands there, by this run
        or from before it, and the day's record says so then. 指挥所 is closed again."""
        post = lambda gs: self.zs_base(gs) and self.at_place("ZZsBasePost", gs, DT["zs_base_post"]) is not None
        if not self.tap_to(DT["zs_post_tap"], "指挥所 (our army's base)", self.zs_post, frm=post, wait=PAGE_WAIT):
            log("指挥所 did not open (the building in the middle of the base's page)")
            self.save_debug("zs_odd")
            return False
        # (今日已报到 counts on 指挥所's plain page only: a picture is found through any dimming, and under the gift
        # page that 报到 brings, while 恭喜获得 is still coming in, it would pass for the page with the gift closed:
        # the day marked, 指挥所 and the fleet left as they were)
        made = lambda gs: self.zs_post(gs) and self.at_place("ZZsPostDone", gs, DT["zs_post_done"]) is not None
        gs = self.look()[1]
        before = made(gs)
        if not before and self.dry_run:
            log("[DRY] 报到 would be tapped in 指挥所")
        elif not before:
            # (报到 only where it stands bright on 指挥所's plain page; its gift page, 恭喜获得, is closed again)
            can = lambda gs: self.zs_post(gs) and self.zs_top("ZZsPostReport", gs, DT["zs_post_report"])
            self.tap_to(DT["zs_post_report"], "报到 (指挥所, 每日报到)", lambda gs: self.zs_gift(gs) or made(gs), frm=can,
                        wait=ZS_WAIT)
            gs = self.wait_plain(lambda gs: self.zs_gift(gs) or made(gs), ZS_WAIT)[1]
            if self.zs_gift(gs):
                self.zs_close_gift()
            gs = self.wait_plain(made, ZS_WAIT)[1]
        ok = made(gs)
        if ok:
            self.base_done(day)
            log("Our army's base: the day's 报到 " + ("was made before this run" if before else "is made (幻想币 and 星港券)"))
        elif not self.dry_run:
            log("Our army's base: 今日已报到 is not seen after 报到")
            self.save_debug("zs_odd")
        # (one tap: with 指挥所 gone the same spot is 返航 of the base's page)
        self.tap_to(DT["zs_post_blank"], "点击空白处关闭 (指挥所)", self.zs_base, frm=self.zs_post, taps=1)
        return ok or self.dry_run

    def zs_most(self, max_at, box, what):
        """最大 of a dialog with a number: tapped, and once more when the number's box is as it
        was (the tap was not taken; where one piece is the most it changes nothing either). The
        box is taken for what it was only once two looks agree on it: a dialog that is still
        coming in changes it by itself, and a tap the game dropped would pass for one it took.
        True when the number changed."""
        x1, y1, x2, y2 = (int(round(v * self.sft)) for v in box)
        cut = lambda: self.look()[1][y1:y2, x1:x2].astype(int)
        same = lambda p, q: p.shape == q.shape and float(np.abs(p - q).mean()) < COUNT_SAME
        was = cut()
        for _ in range(6):
            pause(0.3)
            now = cut()
            if same(now, was):
                break
            was = now
        for _ in range(2):
            self.click(max_at[0], max_at[1], 0.6, f"最大 ({what})", force=True)
            if not same(cut(), was):
                return True
        return False

    def zs_store_hand_in(self):
        """资源库 of our army's base, with a fleet inside: 星港合金 is handed in for 星港券 (the
        user, 2026-12-31: "开图的所得可以每天换300币，但是先得换成本队的积分 ... 在资源库可以看到";
        that day they handed in 2500 pieces themselves). As many as the dialog's 最大 gives: what
        is held, as far as the day still allows (2500 星港券 a day). A dialog whose numbers went
        stale takes no 提交 (确认内容已变化，请重新预览): it is closed and opened once more; so it
        is after a 提交 whose 最大 changed nothing (one piece went, or the day's last). Only
        星港合金, the first tile, known by its name; 远征军章 and the other armies' 遗徽 are not
        handed in. True when a 提交 was taken (the dialog went by itself), or in a dry run."""
        store = lambda gs: self.zs_top("ZZsStoreTitle", gs, DT["zs_store_title"])
        inside = lambda gs: self.zs_base_foot("ZZsBaseBack", gs)
        if not self.tap_to(DT["zs_store_tap"], "资源库 (our army's base)", store, frm=inside, wait=PAGE_WAIT):
            log("资源库 did not open (the building at the lower left of the base's page)")
            self.save_debug("zs_odd")
            return False
        alloy = lambda gs: (store(gs) and self.at_place("ZZsStoreAlloy", gs, DT["zs_store_alloy"]) is not None
                            and self.zs_top("ZZsStoreSubmit", gs, DT["zs_store_submit"]))
        dialog = lambda gs: self.zs_top("ZZsSubmitTitle", gs, DT["zs_submit_title"])
        done = False
        for attempt in (1, 2):
            if self.stop_requested:
                break
            if not self.tap_to(DT["zs_store_submit"], "提交 (星港合金, 资源库)", dialog, frm=alloy):
                if not done:
                    log("资源库: 提交物资 did not open for 星港合金 (none is held, or the day's 星港券 are all had)")
                break
            if self.dry_run:
                log("[DRY] 最大 and 提交 would be tapped (星港合金 for 星港券)")
                self.click(*DT["zs_submit_blank"], 1.0, "点击空白处关闭 (提交物资)", force=True)
                done = True
                break
            most = self.zs_most(DT["zs_submit_max"], DT["zs_submit_count"], "提交物资")
            if dialog(self.look()[1]):
                self.click(*DT["zs_submit_go"], 1.0, "提交 (星港合金)", force=True)
            took = store(self.wait_plain(store, ZS_WAIT)[1])
            if took:
                done = True
                log("资源库: 星港合金 handed in for 星港券" + (" (最大)" if most else " (the number did not change under 最大: one piece, or the last of the day's)"))
                if most:
                    break
                continue                    # (once more: what 最大 leaves to hand in, if anything)
            # (the dialog is still there: its numbers went stale, or nothing could be handed in)
            if dialog(self.look()[1]):
                self.click(*DT["zs_submit_blank"], 1.0, "点击空白处关闭 (提交物资)", force=True)
            log("资源库: 提交 was not taken" + ("; the dialog is opened once more" if attempt == 1 else ""))
        self.tap_to(DT["zs_store_blank"], "点击空白处关闭 (资源库)", self.zs_base, frm=store, taps=1)
        return done

    def zs_bshop_coins(self):
        """据点商店 of our army's base, with a fleet inside: 幻想币x100 is bought as often as the
        day allows a person (three times: 300 幻想币 for 2400 星港券; 最大 of its 购买确认). A
        purchase that left the tile not bought out (refused: too few 星港券; or fewer than the
        day's were bought) is made once more with one piece less, three tries in all. Its tile
        is found by its name wherever the shop has it (the goods change); 个人已购满 on its bar:
        the day's are bought. The price and the dialog's "-" are tapped only on the dialog
        itself, over that tile; the gift page of a purchase, which may come a moment after the
        dialog went, is waited for and closed. Nothing else of the shop is bought, its dice
        never (the user's rule). True when the day's are bought, by this run or before it, or
        in a dry run."""
        shop = lambda gs: self.zs_top("ZZsBshopTitle", gs, DT["zs_bshop_title"])
        inside = lambda gs: self.zs_base_foot("ZZsBaseBack", gs)
        if not self.tap_to(DT["zs_bshop_tap"], "商店 (our army's base)", shop, frm=inside, wait=PAGE_WAIT):
            log("据点商店 did not open (the building at the upper left of the base's page)")
            self.save_debug("zs_odd")
            return False
        gs = self.look()[1]
        c = self.at("ZZsBshopCoin", gs, LABEL_TH)
        bar = None if c is None else (c.x, c.y + DT["zs_bshop_bar_dy"])
        full = lambda g: bar is not None and self.at_place("ZZsBshopFull", g, bar) is not None
        done = False
        if c is None:
            log("据点商店: 幻想币x100 is not among its goods today")
        elif full(gs):
            log("据点商店: 幻想币x100 is bought out for the day already")
            done = True
        elif self.dry_run:
            log("[DRY] 幻想币x100 would be bought (最大) in 据点商店")
            done = True
        else:
            dialog = lambda g: self.zs_top("ZZsBshopBuyTitle", g, DT["zs_bbuy_title"])
            coin = lambda g: self.at_place("ZZsBshopCoin", g, (c.x, c.y)) is not None
            tile = lambda g: shop(g) and coin(g) and not full(g)
            own = lambda g: dialog(g) and coin(g)       # (购买确认 over the tile it was opened from)
            for less in range(3):
                if self.stop_requested:
                    break
                if not self.tap_to(bar, "幻想币x100 (据点商店)", dialog, frm=tile):
                    log("据点商店: 购买确认 did not open for 幻想币x100")
                    break
                self.zs_most(DT["zs_bbuy_max"], DT["zs_bbuy_count"], "购买确认, 幻想币x100")
                for _ in range(less):
                    if not own(self.look()[1]):
                        break
                    self.click(*DT["zs_bbuy_less"], 0.6, "- (购买确认: one piece less)", force=True)
                if not own(self.look()[1]):
                    break
                self.click(*DT["zs_bbuy_go"], 1.0, "the price (购买确认, 幻想币x100)", force=True)
                gs = self.wait_plain(lambda g: self.zs_gift(g) or not dialog(g), ZS_WAIT)[1]
                if not self.zs_gift(gs):
                    gs = self.wait_plain(self.zs_gift, GIFT_COMES)[1]   # (the gift page may come a moment after the dialog went)
                if self.zs_gift(gs):
                    self.zs_close_gift()
                gs = self.wait_plain(lambda g: shop(g) or dialog(g), 3.0)[1]
                if dialog(gs):              # (the purchase was not taken and its dialog stayed: closed, and tried with one less)
                    self.click(*DT["zs_bbuy_blank"], 1.0, "点击空白处关闭 (购买确认)", force=True)
                    gs = self.wait_plain(shop, 3.0)[1]
                if not shop(gs):
                    log("据点商店: a page this step does not know followed the purchase")
                    self.save_debug("zs_odd")
                    break
                if full(gs):
                    done = True
                    break
                # (the shop is plain and the tile not bought out: refused, or fewer than the day's were bought)
            log("据点商店: 幻想币x100 " + ("is bought out for the day (星港券 for 幻想币)" if done else "is not seen bought out"))
        self.tap_to(DT["zs_bshop_blank"], "点击空白处关闭 (据点商店)", self.zs_base, frm=shop, taps=1)
        return done

    def zs_base_trade(self, day):
        """What our army's base gives for the day beside the 报到, with a fleet inside and the
        base's page open: 星港合金 for 星港券 at 资源库, then 幻想币 for 星港券 in its shop; a half
        that did not come about is made once more while the fleet is there. It is one visit a
        day: what came of it is noted in the day's state ("basetrade") and said in the log, a
        trade that stayed undone plainly, since no script goes in again for it that day."""
        hand, coins = self.zs_store_hand_in(), self.zs_bshop_coins()
        if not (hand and coins) and not self.dry_run and not self.stop_requested and self.zs_base_foot("ZZsBaseBack", self.look()[1]):
            hand = hand or self.zs_store_hand_in()
            coins = coins or self.zs_bshop_coins()
        if not self.dry_run:
            state = self.day_state()
            if state["day"] == day:
                state["done"]["basetrade"] = bool(coins)
                self.day_save(state)
            if not coins:
                log("Our army's base: the day's 幻想币 are NOT bought (星港合金 handed in: " + ("yes" if hand else "no")
                    + "). No script visits the base again today for it: by hand, if wanted")
        return hand, coins

    def zs_fleet_home(self):
        """返航 of the base's page and 确认 of its prompt: the fleet inside flies home (no 星际指令;
        three minutes on jx) and the map page is back. True then; a dry run leaves the fleet
        where it is."""
        if self.dry_run:
            log("[DRY] 返航 would be tapped (the fleet stays in the base)")
            return True
        inside = lambda gs: self.zs_base_foot("ZZsBaseBack", gs)
        if not self.tap_to(DT["zs_base_button"], "返航 (our army's base)", self.zs_return_ask, frm=inside):
            log("返航 brought no prompt: the fleet stays in the base (the next run sends it home)")
            self.save_debug("zs_odd")
            return False
        back = lambda gs: self.zs_map(gs) or self.zs_offer(gs) is not None
        if not self.tap_to(DT["zs_return_ok"], "确认 (是否确认返航?)", back, frm=self.zs_return_ask, wait=PAGE_WAIT):
            log("确认 of 返航 did not bring the map back")
            self.save_debug("zs_odd")
            return False
        return True

    def zs_base_send(self, send=True):
        """(the day's visit to our army's base, its first half) From the plain map page: the
        base's page, whose foot says whether a fleet of ours is inside, whatever the bar on top
        showed. "inside" when it says 返航 (the page stays open); where it says 派遣舰队, an idle
        fleet is sent in and noted, "sent" (the map page is back), unless `send` is False:
        "empty" then (the page stays open). None when the page did not open or no fleet went
        (said in the log; a dry run sends none)."""
        if not (self.zs_plain_map() and self.zs_to_base()):
            self.save_debug("zs_odd")
            return None
        if self.zs_base_foot("ZZsBaseBack", self.look()[1]):
            return "inside"
        if not send:
            return "empty"
        fleet = self.zs_send_base()
        if fleet is None:
            return None
        if not self.base_note([time.time(), fleet]):
            log("(the note of that fleet could not be written: it is kept for this run only)")
        log(f"Fleet {fleet + 1} is under way to our army's base")
        return "sent"

    def zs_base_visit(self, day, opened=False, home=True):
        """(... its second half) With a fleet inside: the base's page (opened from the plain map
        page unless `opened`), the day's 报到 in 指挥所 where it is still to make, and with
        `home` the fleet sent home (返航): the fleet inside is the one this script sent in; the
        user's own stays. A 报到 that could not be made is noted for the day (base_tried). True
        when the day's 报到 is made and, with `home`, the fleet is on its way home."""
        if not opened and not (self.zs_plain_map() and self.zs_to_base()):
            self.save_debug("zs_odd")
            return False
        if not self.zs_base_foot("ZZsBaseBack", self.look()[1]):
            log("The base's page shows no 返航: no fleet of ours is inside")
            self.save_debug("zs_odd")
            return False
        made = self.base_done() or self.zs_report(day)
        if not made and not self.dry_run:
            self.base_tried(day)
        if self.zs_base_foot("ZZsBaseBack", self.look()[1]):
            self.zs_base_trade(day)         # (星港合金 for 星港券, 星港券 for 幻想币: the day's, as far as they go)
        if not home:
            log("The fleet inside our army's base is not the one this script sent: it stays there (no 返航)")
            return bool(made)
        back = self.zs_fleet_home()
        if back and not self.dry_run:
            self.base_note(None)
        return bool(made and back)

    def step_basego(self):
        """(no step of the list: the routine makes it after BASE_AHEAD, ahead of its last step,
        starbase) The day's fleet is sent to our army's base early, and the routine goes on:
        its last step finds the fleet inside, or waits out the rest of its way. From a zone
        the flight takes forty minutes: jx, 2027-01-02 00:33, the fleet the last step sent
        was not inside after the twenty that step waited then, and the
        day's 报到 and trade were made only because 开图 ran afterwards and went in
        (StarMap.base_turn); on a day without 开图 nobody would have. Nothing is sent on a day
        whose 报到 is made, with a noted fleet on its way, or with a fleet of ours in the base
        (its page says so, 返航 at its foot: 据点中 in the bar on top may be another base's).
        True when the matter is settled, a fleet sent or none to send; False when it is to be
        tried again after a later step: no fleet is idle now, the map or the base's page did
        not open, the fleet did not go."""
        if self.base_done():
            return True
        if not self.home():
            log("Not on the game's main page (星际玩法 and 星球活动 are not both seen)")
            return False
        opened = lambda gs: self.zs_map(gs) or self.zs_offer(gs) is not None
        if not (self.tap_to(DT["zs_icon"], "星际探险", opened, frm=self.on_main, wait=PAGE_WAIT) and self.zs_plain_map()):
            log("The map page of 星际探险 did not open")
            self.save_debug("zs_odd")
            return False
        gs = self.look()[1]
        note = self.base_noted()
        if note and time.time() - note[0] < BASE_WAY:
            log(f"Fleet {int(note[1]) + 1} is on its way to our army's base since {int(time.time() - note[0]) // 60} min: no second one is sent")
            return True
        came = self.zs_base_send(send=bool(self.zs_fleets("ZZsIdle", gs)))
        if came == "empty":
            log("No fleet is idle now: one is sent to our army's base after a later step, or by the routine's last")
            return False
        if came == "inside":
            log("Our army's base: a fleet is inside (its page says so); the visit is the routine's last step")
        return came in ("sent", "inside") or (self.dry_run and came is None)

    def step_starbase(self):
        """星际探险 -> our army's base (据点) -> 指挥所 -> 报到, once a day (the user, 2026-12-31:
        "每天要做一次派一个船去基地，中间基地可以领币", "本军的", "要进去中间的建筑点进去"; jx: 幻想币
        x160 and 星港券 x480). The base's buildings take a tap only while a fleet of ours is
        inside, so an idle fleet is sent in (one 星际指令; three to four minutes from a base of
        ours in the battlefield, forty from 彼岸06区: 跨区域前往中), the 报到 is made once the
        bar on top shows it there (据点中), and it is sent home again (返航, which costs
        nothing): it is not left in the base, where no other task could use it. With every
        fleet under way the step waits for one, BASE_IDLE_WAIT at most (a timed slot has
        stopped the script that sent them: they come home). The fleet is waited for BASE_FLIGHT
        at most; one that takes longer is met inside by a later run, or by 开图, which makes
        the same visit between its dispatches without waiting (StarMap.base_turn). In the
        whole routine the fleet is sent long before this step (step_basego, after BASE_AHEAD):
        this step then finds it on its way, noted, or inside.

        The fleet this script sent in is noted in the day's state ("base_sent": when, which)
        until it is sent home. While that fleet is on its way (BASE_WAY at most) no second one
        is sent, by this run or a later one; once it is inside it is used and sent home, also
        on a day whose 报到 is made. A fleet in the base that is not the noted one is the
        user's (put there for the base's shop, its commissions, its fleets for hire): the 报到
        is made with it inside, and it stays. Whether a fleet of ours is inside is the base's
        page to say (返航 at its foot, else 派遣舰队), whatever the bar showed. Whether the day's
        报到 is made cannot be seen from outside: daily_tasks.json says it for a day on which
        this script made or saw it; made by hand, a run finds 今日已报到 after its fleet got in,
        and comes home. Fixed places throughout; the captures tell the page before every tap."""
        day = game_day()
        if not self.home():
            log("Not on the game's main page (星际玩法 and 星球活动 are not both seen)")
            return False
        opened = lambda gs: self.zs_map(gs) or self.zs_offer(gs) is not None
        if not (self.tap_to(DT["zs_icon"], "星际探险", opened, frm=self.on_main, wait=PAGE_WAIT) and self.zs_plain_map()):
            log("The map page of 星际探险 did not open")
            self.save_debug("zs_odd")
            return False
        gs = self.look()[1]
        note = self.base_noted()
        inside = self.zs_fleets("ZZsInBase", gs)
        ours = bool(note) and int(note[1]) in inside
        if self.base_done() and not ours:
            log("Our army's base: the day's 报到 is made already"
                + (" (the fleet inside the base is not one this script sent: it stays)" if inside else ""))
            return True
        on_way = bool(note) and not ours and time.time() - note[0] < BASE_WAY
        if on_way:
            # (a fleet this script sent is still on its way: it is waited for, and no second one is sent)
            log(f"Fleet {int(note[1]) + 1} was sent to our army's base {int(time.time() - note[0]) // 60} min ago: waited for")
            # (until BASE_FLIGHT after it was sent: the routine sent it long before this step)
            ours = self.zs_wait_fleet("ZZsInBase", max(0.0, min(BASE_FLIGHT, BASE_WAY) - (time.time() - note[0])), fleet=int(note[1]))
            inside = self.zs_fleets("ZZsInBase", self.look()[1])
            if not inside:
                log("... it is not seen inside the base in this run's time: a later run goes on from there")
                return False
            on_way = not ours               # (another fleet is inside: the 报到 is made with that one, and ours is still awaited)
        elif not inside and not self.zs_fleets("ZZsIdle", gs):
            log(f"No fleet is idle: the way to our army's base waits for one, {BASE_IDLE_WAIT // 60} min at most")
            if not self.zs_wait_fleet("ZZsIdle", BASE_IDLE_WAIT):
                log("No fleet came home: our army's base is not visited in this run")
                return False
        came = self.zs_base_send(send=not on_way)   # (the base's page says whether a fleet of ours is inside: sent in where not)
        if came == "inside":
            return self.zs_base_visit(day, opened=True, home=ours)
        if came != "sent":
            if came == "empty":
                log("The base's page shows 派遣舰队, and a fleet of this script's is still on its way: no second one is sent")
            return self.dry_run and came is None
        sent = self.base_noted()
        if not self.zs_wait_fleet("ZZsInBase", BASE_FLIGHT, fleet=int(sent[1]) if sent else None):
            log(f"The fleet is not seen inside the base after {BASE_FLIGHT // 60} min: a later run goes on from there")
            self.save_debug("zs_odd")
            return False
        return self.zs_base_visit(day)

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
        try:
            return self.steps_run()
        finally:
            self.hand_on_dice()             # (a dice run that is still owed: see WorldBoss.hand_on_dice)

    def steps_run(self):
        signal.signal(signal.SIGTERM, self.on_term)
        # This script does not restart the game: 重启游戏 is a task of its own, run ahead of it. But a
        # game that was open at 0:00 shows the day before: every step would take that for today's, the
        # two draws would be made on it and kept as today's (daily_tasks.json goes by the clock), and
        # after a restart the day's own would be left out. So a real run does not start on a game whose
        # process began before the day did, also when 重启游戏 ahead of it in a timed slot did not get
        # to end the game (a visit of the dice run). A dry run only says so.
        old = None if self.any_game else before_today(current_device())
        if old:
            log(f"The game runs since {old} (Beijing time): it was not started anew after 0:00 and still shows "
                f"the day before" + (" (a dry run: it goes on)" if self.dry_run else ""))
            if not self.dry_run:
                log("每日任务 NOT RUN: 重启游戏 first (日常 -> 重启游戏, or a timed slot with it ahead of this one), "
                    "then this again. Nothing was tapped")
                return 1
        results, ahead = {}, None           # (ahead: when the fleet for our army's base is next tried to be sent; None: not, or settled)

        def back():
            """The main page again after a step; False when the way there failed: the next step could not start."""
            if not self.inside:
                return True
            try:
                return bool(self.go_home())     # (False: a page nothing here knows)
            except (PlayedElsewhere, AdbLost) as e:
                log(f"The way back to the main page was cut off ({e})")
                return False

        for name in self.steps:
            if self.stop_requested:
                break
            log(f"--- {name}")
            results[name] = self.one_step(name)
            self.save_debug(f"after_{name}")
            if not back():
                break
            if name == BASE_AHEAD:
                ahead = 0.0
            if ahead is not None and "starbase" in self.steps[self.steps.index(name) + 1:] and time.monotonic() >= ahead and not self.stop_requested:
                # (no step of its own, and no line in the run's summary: what it does not send the last step sends.
                # Until it is settled, a fleet sent or nothing to send, it is tried again after a later step. A way
                # home that fails after it is the next step's to make again, whose own start goes to the main page)
                log("--- (a fleet for our army's base, ahead of the routine's last step)")
                ahead = None if self.one_step("basego") else time.monotonic() + BASE_AHEAD_AGAIN
                back()
        note = self.base_noted() if "starbase" in self.steps and not self.dry_run else None
        if note and not results.get("starbase"):
            # (sent ahead, and the run did not get to its last step, or that step did not see the fleet in: said, since
            # the fleet stays in the base meanwhile)
            log(f"Fleet {int(note[1]) + 1} was sent to our army's base and the visit is not made in this run: 开图, or this routine's "
                f"next run, goes on from there; the fleet is in the base, or on its way, until then")
        if self.start_dice and not self.dry_run and not self.stop_requested and results and all(results.values()):
            # 星域收骰子 (the list's entry: produce, then the dice): what was collected is thrown, so the
            # dice run is started as one that this run had ended. Not after a step that was not done
            # (nothing was collected: a dice run that was off stays off), and a dry run only brings
            # back its own
            self.owe_dice()
        self.resume_dice()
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
                       arena_lead=args.arena_lead, any_game=args.any_game, start_dice=args.start_dice)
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
                                                 "free spins, 超值福利's daily gifts, 星友圈's builds, and in "
                                                 "梦幻星域 the factories, 猫神圈, 生命树's orders, five visits "
                                                 "with a like, 一键生产)")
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
    parser.add_argument("--any-game", action="store_true",
                        help="run also on a game that was started before 0:00 Beijing time of today (it shows the "
                             "day before until it is restarted, and without this the routine does not run on it)")
    parser.add_argument("--start-dice", action="store_true",
                        help="after the steps, start the game's dice run (a long press on the dice button of the main "
                             "page) also when none was on before: for the list's 星域收骰子, which collects dice")
    parser.add_argument("--debug-shots", action="store_true", help="save pages to pics/<platform>/zone/debug/")
    args = parser.parse_args()
    if not args.adb:
        parser.error("--adb SERIAL is needed (the script runs on a device)")
    sys.exit(main(args))
