"""What daily_tasks.py's steps from medal on (medal, shop, star, welfare, circle, factory, cat, tree,
visit, produce, friend, chat) make of their pages, without a device: each saved page of pics/mac/zone/pages/daily/ is given to the script as the screen, and
its readings and its next tap on the way home are compared with what the page shows. The pages
were saved on jx before their gifts were taken: this is where the script meets a 免费 or a 领取
that is still offered (on the phone it only ran after they had been taken by hand).

    myenv/bin/python cloudphone/tests/daily_pages_test.py [PAGES_DIR]

No tap leaves the test: click and drag only write down where they would go."""
import json
import os
import sys
import tempfile
import time

import cv2

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
sys.path.insert(0, ROOT)
import click
import daily_tasks as dt
import world_boss
import zone_explore
import fixed_places

fixed_places.AWAY_FILE = os.path.join(tempfile.mkdtemp(), "fixed_places_away.json")   # (the checks keep nothing beside the scripts)


class Reference:
    """Stands for the device: the saved pages are at the reference scale, two px to a logical
    one, which is what the pictures are searched at on a device (and not on a Linux without one)."""
    ref_sft = 2


click._device = Reference()

PAGES = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "pics", "mac", "zone", "pages", "daily")


class Screen(dt.DailyTasks):
    """DailyTasks with a saved page for a screen."""
    def __init__(self):
        self.sft = 2
        self.dry_run = self.stop_requested = self.dry_blocked = False
        self.inside = True
        self.adb_losses = 0
        self.taps, self.keys, self.holds = [], [], []
        self.color = self.gray = None
        self.dice_was_on, self.visit_end = False, None

    def show(self, name):
        bgr = MADE.get(name)
        if bgr is None:
            bgr = cv2.imread(os.path.join(PAGES, f"{name}.png"))
        assert bgr is not None, f"no page {name}.png in {PAGES}"
        self.color, self.gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB), cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
        self.taps, self.keys = [], []
        return self.gray

    def invalidate_shot(self):
        pass

    def shot(self):
        return self.color, self.gray

    def click(self, x, y, delay=1.0, what="", force=False):
        self.taps.append((x, y, what))
        return True

    def key(self, code, what):
        self.keys.append(code)
        return True

    def press_hold(self, x, y, ms, delay, what):
        self.holds.append((round(x), round(y), ms))
        return True

    def nap(self, seconds):
        return True

    def save_debug(self, name):
        pass


MADE = {}       # pages put together here (name -> picture), for what was not seen on the phone
fails = []


def check(what, got, want):
    good = got == want
    if not good:
        fails.append(what)
    print(("ok   " if good else "FAIL ") + what + ("" if good else f": {got!r}, not {want!r}"), flush=True)


def near(points, x, y, slack=4):
    """The points are one, at (x, y)."""
    return len(points) == 1 and abs(points[0].x - x) <= slack and abs(points[0].y - y) <= slack


def home_tap(s, page):
    """Where step_home taps on `page`: (x, y) rounded, or None."""
    gs = s.show(page)
    s.step_home(gs)
    return (round(s.taps[0][0]), round(s.taps[0][1])) if s.taps else None


s = Screen()

# ---- the arena page: its five medals, all taken on the saved page
gs = s.show("arena_medals")
spots, left = s.medals(gs)
check("arena page: plain, five medals' places, none left to take",
      (s.arena_plain(gs), [round(p.x) for p in spots], left), (True, [159, 228, 297, 366, 435], []))
check("arena page: 商城 is found", near([s.at("ZDtArenaShop", gs)], 194, 825), True)

# ---- the shop's tiles, by place and bar
gs = s.show("shop_arena")
check("shop, 竞技场: open and plain", (s.shop_open(gs), s.shop_plain(gs)), ("ZDtShopOnArena", True))
for row, col, bar, want in ((0, 0, "ZDtShopFree", "open"), (0, 1, "ZDtShopP30m", "open"),
                            (0, 1, "ZDtShopFree", "other"), (0, 2, "ZDtShopP30m", "other"),
                            (2, 1, "ZDtShopP30m", "other")):        # (300 medals: the 30's picture 6 px beside)
    check(f"shop, 竞技场: row {row} column {col} as {bar}", s.shop_tile(gs, "ZDtShopLimit", row, col, bar)[0], want)
check("shop, 竞技场: no section 每日折扣 there", s.shop_tile(gs, "ZDtShopDaily", 0, 0, "ZDtShopP300")[0], "away")
gs = s.show("shop_store")
check("shop, 星际百货: open and plain", (s.shop_open(gs), s.shop_plain(gs)), ("ZDtShopOnStore", True))
for row, col, bar, want in ((0, 0, "ZDtShopP300", "open"), (0, 2, "ZDtShopP1600", "open"), (2, 0, "ZDtShopP400", "open"),
                            (0, 0, "ZDtShopP400", "other"), (0, 1, "ZDtShopP300", "other"),      # (300; 800)
                            (1, 1, "ZDtShopP300", "other"), (1, 2, "ZDtShopP1600", "open"),      # (400; 1600 too)
                            (2, 0, "ZDtShopP200", "other"), (2, 1, "ZDtShopP400", "other")):     # (400; 32 of a coupon)
    check(f"shop, 星际百货 每日折扣: row {row} column {col} as {bar}", s.shop_tile(gs, "ZDtShopDaily", row, col, bar)[0], want)
check("shop, 星际百货: 资源补给's row is under the tabs there", s.shop_tile(gs, "ZDtShopSupply", 0, 2, "ZDtShopP200")[0], "away")
gs = s.show("shop_supply")
for row, col, bar, want in ((0, 0, "ZDtShopFree", "open"), (0, 1, "ZDtShopFree", "open"), (0, 2, "ZDtShopP200", "open"),
                            (0, 2, "ZDtShopFree", "other"), (0, 0, "ZDtShopP200", "other")):
    check(f"shop, 星际百货 资源补给: row {row} column {col} as {bar}", s.shop_tile(gs, "ZDtShopSupply", row, col, bar)[0], want)
check("shop, 星际百货 one row down: 每日折扣 is out of sight", s.shop_tile(gs, "ZDtShopDaily", 0, 0, "ZDtShopP300")[0], "away")

# ---- 购买确认: bought from only with the tile's own price for one piece on its button
PAYS = ("ZDtShopPay30m", "ZDtShopPay300", "ZDtShopPay1600", "ZDtShopPay400", "ZDtShopPay200")
for page, price in (("shop_buy", "ZDtShopPay30m"), ("shop_buy_dice", "ZDtShopPay200"), ("shop_buy_most", None)):
    gs = s.show(page)
    check(f"{page}: the dialog is not the plain shop", s.shop_plain(gs), False)
    check(f"{page}: the prices its 购买 passes for", [k for k in PAYS if s.pay_shown(gs, k) is not None],
          [price] if price else [])       # (shop_buy_most: 4000, ten pieces after 最大: no price for one)
check("a page without the dialog passes for none", [k for k in PAYS if s.pay_shown(s.show("shop_store"), k) is not None], [])

# ---- 超级幸运星
gs = s.show("star")
box, ticked = s.skip_box(gs)
check("超级幸运星: plain, 跳过动画's box found and not ticked", (s.star_plain(gs), near([box], 462, 833), ticked), (True, True, False))
check("超级幸运星: 免费次数 found", near([s.at("ZDtStarFree", gs)], 69, 726), True)
check("超级幸运星: the open tab", s.seen("ZDtStarOnNormal", "ZDtStarOnGlory", gs=gs, th=dt.LABEL_TH), "ZDtStarOnNormal")
gs = s.show("star_gift")
check("a spin's gift: 炫耀 is seen and the page under it is not plain", (s.visible("ZDtBoxShare", gs, dt.LABEL_TH), s.star_plain(gs)), (True, False))

# ---- 超值福利: what is still offered on each tab (and nothing that is not)
gs = s.show("welfare")
check("推荐商品: plain, the first pack's 免费 offered", (s.wf_plain(gs), near(s.free_pack(s.color, gs), 190, 329)), (True, True))
check("推荐商品: no yellow 领取 (its prices are not one)", s.gets(s.color, gs), [])
gs = s.show("welfare_card")
check("至尊卡: one yellow 领取 (the card's; 激活 is not one)", near(s.gets(s.color, gs), 382, 698), True)
gs = s.show("welfare_vip")
check("星际特权: one yellow 领取 (每日福利; 获取积分 and the 已领取 stamp are not)", near(s.gets(s.color, gs), 406, 672), True)
check("星际特权: 权益+ found", near([s.at("ZDtWfPlus", gs)], 428, 605), True)
gs = s.show("welfare_plus")
check("特权+: its title, and one yellow 领取", (s.visible("ZDtWfPlusTitle", gs, dt.LABEL_TH), near(s.gets(s.color, gs), 393, 610)), (True, True))
gs = s.show("welfare_pay")
check("充值, its top (the tiles that sell for money): nothing to take", (s.gem_free(s.color, gs), s.gets(s.color, gs)), ([], []))
gs = s.show("welfare_gems")
check("充值, 购买钻石: the first tile's 免费 and nothing else", near(s.gem_free(s.color, gs), 87, 393), True)
check("充值, 购买钻石: no yellow 领取", s.gets(s.color, gs), [])

# ---- the way home: one tap, at what the page itself closes by
for page, want, what in (("shop_buy", (248, 700), "beside 购买确认"),
                         ("shop_buy_dice", (248, 700), "beside 购买确认 (the dice's: never its 购买)"),
                         ("shop_arena", (458, 104), "the shop's X"),
                         ("shop_supply", (458, 104), "the shop's X"),
                         ("star_gift", (60, 640), "beside the spin's gift"),
                         ("star", (436, 125), "超级幸运星's X"),
                         ("welfare_plus", (248, 60), "beside 特权+"),
                         ("welfare", (34, 831), "超值福利's ←"),
                         ("welfare_pay", (34, 831), "超值福利's ← (not a tile)"),
                         ("welfare_gems", (34, 831), "超值福利's ←"),
                         ("arena_medals", (457, 81), "the arena page's X")):
    got = home_tap(s, page)
    check(f"way home from {page}: {what}", got is not None and abs(got[0] - want[0]) <= 3 and abs(got[1] - want[1]) <= 3, True)


# ==== 星友圈's builds and 梦幻星域 (the steps circle, factory, cat, tree, visit, produce). The pages of
# what is still to be done are in the repo; those of what is done already (the "*_done" ones and their
# kind) were left on the phone: a check whose page is not in PAGES is left out, and said so.
def have(*pages):
    missing = [n for n in pages if not os.path.exists(os.path.join(PAGES, f"{n}.png"))]
    if missing:
        print(f"skip (no page {', '.join(missing)})", flush=True)
    return not missing


def spots(points):
    return [(round(p.x), round(p.y)) for p in points]


def close(got, want, slack=4):
    return len(got) == len(want) and all(abs(g[0] - w[0]) <= slack and abs(g[1] - w[1]) <= slack for g, w in zip(got, want))


# ---- 圈子建设
gs = s.show("circle_build")
pay = s.at("ZDtBuildPay", gs)
check("建设星友圈, a build for diamonds: no 免费建设, a yellow 建设, not 10/10",
      (s.lit("ZDtBuildFree", gs), pay is not None and s.yellow(s.color, pay), s.visible("ZDtBuildFull", gs, dt.LABEL_TH)),
      ([], True, False))
gs = s.show("circle_prompt")
check("the build's prompt: read, with 确定 and 取消",
      (s.visible("ZDtBuildPrompt", gs, dt.LABEL_TH), s.at("ZArBuyOk", gs, dt.MATCH_TH) is not None,
       s.at("ZArBuyCancel", gs, dt.MATCH_TH) is not None), (True, True, True))
if have("circle_free"):
    check("建设星友圈, the day's first: 免费建设 offered", close(spots(s.lit("ZDtBuildFree", s.show("circle_free"))), [(248, 510)]), True)
if have("circle_done"):
    gs = s.show("circle_done")
    pay = s.at("ZDtBuildPay", gs)
    check("建设星友圈, ten made: the button is grey and 今日建设 reads 10/10",
          (s.lit("ZDtBuildFree", gs), pay is not None and s.yellow(s.color, pay), s.visible("ZDtBuildFull", gs, dt.LABEL_TH)),
          ([], False, True))

# ---- the map
gs = s.show("realm_map")
check("the map: plain, with the cat's bubble, the tree's coins and its !!",
      (s.realm_plain(gs), near([s.at("ZDtRealmCat", gs)], 92, 350), near([s.at("ZDtRealmCoin", gs)], 291, 268),
       near([s.at("ZDtRealmBang", gs)], 292, 213)), (True, True, True, True))
gs = s.show("realm_offer")
check("the 限时礼包 banner: seen, and the map under it is not plain", (s.visible("ZDtRealmOffer", gs, dt.LABEL_TH), s.realm_plain(gs)), (True, False))
if have("realm_map_taken"):
    gs = s.show("realm_map_taken")
    check("the map after the day's coins: no coin bubble, the !! still there",
          (s.at("ZDtRealmCoin", gs), s.at("ZDtRealmBang", gs) is not None), (None, True))

# ---- 生产管理
gs = s.show("factories")
check("生产管理: plain; the first 木材厂 offers 领取, the other two 生产 (木材精炼厂 is left alone)",
      (s.fac_plain(gs), [(n, k) + spots([c])[0] for n, k, c in s.fac_buttons(s.color, gs)]),
      (True, [("木材厂", "take", 162, 238), ("木材厂", "make", 162, 359), ("木材厂", "make", 162, 546)]))
if have("factories_busy"):
    gs = s.show("factories_busy")
    check("生产管理, the three 木材厂 producing: nothing offered", s.fac_buttons(s.color, gs), [])
if have("factories_water"):
    gs = s.show("factories_water")
    check("生产管理, further down: 生产 of the three 水滴工厂, not 石材精炼厂's",
          [(n, k) for n, k, c in s.fac_buttons(s.color, gs)], [("水滴工厂", "make")] * 3)
gs = s.show("factory_all")
check("一键生产: its dialog with 一键领取并生产; the list under it is not plain",
      (s.visible("ZDtFacAllTitle", gs, dt.LABEL_TH), near([s.at("ZDtFacAllGo", gs)], 248, 562), s.fac_plain(gs)), (True, True, False))

# ---- 猫神圈
gs = s.show("cat")
check("猫神圈: plain, 领取礼盒 offered, 送礼物, 杂货铺 and 培育室 found",
      (s.cat_plain(gs), s.at("ZDtCatBox", gs) is not None, s.visible("ZDtCatBoxDone", gs, dt.LABEL_TH),
       all(s.at(k, gs) is not None for k in ("ZDtCatSend", "ZDtCatShop", "ZDtCatRoom"))), (True, True, False, True))
if have("cat_done"):
    gs = s.show("cat_done")
    check("猫神圈, the box taken: 明天再来", (s.at("ZDtCatBox", gs), s.visible("ZDtCatBoxDone", gs, dt.LABEL_TH)), (None, True))
kittens = lambda gs: [c for c in s.lit("ZDtMsP200", gs) if c.y >= dt.DT["ms_kitten_min_y"]]
gs = s.show("cat_shop")
check("梦幻商店 猫猫: plain, six kittens for 200", (s.ms_plain(gs), s.visible("ZDtMsOnCat", gs, dt.LABEL_TH), len(kittens(gs))), (True, True, 6))
for page, want in (("cat_shop_five", 5), ("cat_shop_done", 0)):
    if have(page):
        check(f"{page}: kittens still offered", len(kittens(s.show(page))), want)
gs = s.show("cat_goods")
check("梦幻商店 商品: the first tile's 免费 and the second's 150 diamonds",
      (s.visible("ZDtMsOnGoods", gs, dt.LABEL_TH), close(spots(s.lit("ZDtMsFree", gs)), [(77, 368)]),
       close(spots(s.lit("ZDtMsP150", gs)), [(190, 368)])), (True, True, True))
if have("cat_goods_done"):
    gs = s.show("cat_goods_done")
    check("梦幻商店 商品, both taken: neither offered", (s.lit("ZDtMsFree", gs), s.lit("ZDtMsP150", gs)), ([], []))
MS_PAYS = ("ZDtShopPay200", "ZDtMsPay150")
for page, want in (("cat_buy_kitten", ["ZDtShopPay200"]), ("cat_buy_coins", ["ZDtMsPay150"]), ("cat_buy_most", [])):
    if have(page):
        gs = s.show(page)
        check(f"{page}: the prices its 购买 passes for, on 梦幻商店 (and none as the arena's shop)",
              ([k for k in MS_PAYS if s.pay_shown(gs, k, s.ms_open) is not None], [k for k in MS_PAYS if s.pay_shown(gs, k) is not None]),
              (want, []))
gs = s.show("cat_room")
check("培育室: one 带我走, one empty floor", (spots(s.lit("ZDtRoomTake", gs)), close(spots(s.lit("ZDtRoomPlus", gs)), [(250, 474)])),
      ([(428, 638)], True))
if have("cat_room_grown"):
    gs = s.show("cat_room_grown")
    check("培育室, two cats grown: two 带我走, no empty floor", (len(s.lit("ZDtRoomTake", gs)), s.lit("ZDtRoomPlus", gs)), (2, []))
if have("cat_room_done"):
    gs = s.show("cat_room_done")
    check("培育室, three kittens growing: nothing to tap (投喂 is not one)", (s.lit("ZDtRoomTake", gs), s.lit("ZDtRoomPlus", gs)), ([], []))
if have("cat_room_pick"):
    gs = s.show("cat_room_pick")
    check("the kitten dialog: 确定, under 需要成长值", (near([s.at("ZDtRoomOk", gs)], 248, 694), s.visible("ZDtRoomNeed", gs, dt.LABEL_TH)), (True, True))
check("another dialog with a 确定 (the build's prompt) is not the kitten's", s.visible("ZDtRoomNeed", s.show("circle_prompt"), dt.LABEL_TH), False)

# ---- 生命树
# (tree_514: the order jx's run of 2026-12-28 did not read, "×514" under a 7倍: nothing at the smallest size)
for page, count, coins in (("tree", 0, 856), ("tree_plain", 8, 118), ("tree_second", 1, 701), ("tree_done", 15, 70),
                           ("tree_514", 0, 514)):
    if page in ("tree", "tree_plain", "tree_514") or have(page):
        gs = s.show(page)
        sub, n, c, arrows = s.tree_order(s.color, gs)
        check(f"{page}: 生命树 plain; 提交, 今日提交 {count}, {coins} 星域币, the refresh arrows",
              (s.tree_plain(gs), near([sub], 390, 461), n, c, near([arrows], 432, 413)), (True, True, count, coins, True))
rows = {}
for page in ("tree", "tree_plain"):
    gs = s.show(page)
    rows[page] = s.tree_row(gs, s.tree_order(s.color, gs)[0])
check("生命树: another order's row differs from this one's, the same one's does not",
      (s.frame_diff(rows["tree"], rows["tree_plain"]) >= dt.TREE_ROW_MOVED, s.frame_diff(rows["tree"], rows["tree"]) < dt.TREE_ROW_MOVED),
      (True, True))
gs = s.show("tree")
check("生命树: two tasks' 领取 in sight (提交 is not one)",
      close(spots([c for c in s.lit("ZDtTreeGet", gs) if s.yellow(s.color, c, (25.0, 12.0))]), [(390, 576), (390, 690)]), True)
if have("tree_tasks"):
    gs = s.show("tree_tasks")
    check("生命树, the tasks taken: no 领取 (未完成 is not one)", [c for c in s.lit("ZDtTreeGet", gs) if s.yellow(s.color, c, (25.0, 12.0))], [])

# ---- 排行榜 and a visit
gs = s.show("board")
check("双人榜: open; its 参观 in the order of the ranks",
      (s.visible("ZDtRbOnPair", gs, dt.LABEL_TH), close(spots(s.board_visits(gs)), [(248, 368), (100, 368), (396, 368), (440, 455), (440, 532), (440, 608)], 6)),
      (True, True))
s.show("board")
first, fifth = s.board_spot(0), s.board_spot(4)
check("双人榜 standing still: the 参观 of the first pair and of the fifth",
      (first is not None and close(spots([first]), [(248, 368)], 6), fifth is not None and close(spots([fifth]), [(440, 532)], 6)), (True, True))
check("... and none for a rank the board does not show", s.board_spot(9), None)
if have("board_single"):
    gs = s.show("board_single")
    check("the board as it opens: 单人榜, with 双人榜's tab to tap", (s.visible("ZDtRbOnPair", gs, dt.LABEL_TH), near([s.at("ZDtRbTabPair", gs)], 320, 137)), (False, True))
for page, want in (("visit", True), ("visit_liked", False)):
    if page == "visit" or have(page):
        gs = s.show(page)
        like = s.at("ZDtVisitLike", gs)
        check(f"{page}: 点赞 found; its thumb is orange (still to give): {want}",
              (like is not None, s.yellow(s.color, dt.Point(like.x, like.y + dt.DT["like_dy"]), dt.LIKE_FACE)), (True, want))

# ---- 好友's 送礼
gs = s.show("friend_list")
title = s.at("ZDtFrTitle", gs)
check("朋友圈: found, the third friend's avatar at its place",
      title is not None and (round(title.x + dt.DT["fr_third"][0]), round(title.y + dt.DT["fr_third"][1])) == (80, 385), True)
gs = s.show("friend_gifts")
check("the gift panel: plain, on 互动礼物; 派飞警 and 防护罩 of the row for diamonds, neither given today",
      (s.fg_plain(gs), s.visible("ZDtFgTab", gs, dt.LABEL_TH),
       [spots([c])[0] + (state,) for c, state in (s.fg_gift(gs, "Police"), s.fg_gift(gs, "Shield"))]),
      (True, True, [(68, 583, "fresh"), (424, 583, "fresh")]))
for page, want in (("friend_gifts_one", ["given", "fresh"]), ("friend_gifts_done", ["given", "given"])):
    if have(page):
        gs = s.show(page)
        check(f"{page}: what 今日限兑 says for 派飞警, 防护罩", [s.fg_gift(gs, k)[1] for k in ("Police", "Shield")], want)
gs = s.show("friend_menu")
check("the list button's menu on the main page: not the plain main page", s.on_main(gs), False)
if have("main_page"):
    check("the main page without the menu: plain", s.on_main(s.show("main_page")), True)
for page, mine, other in (("friend_confirm", "Police", "Shield"), ("friend_confirm_shield", "Shield", "Police")):
    if page == "friend_confirm" or have(page):
        gs = s.show(page)
        check(f"{page}: 赠送确认 passes for its own gift, in diamonds, and not for the other; the panel under it is not plain",
              (near([s.fg_confirmed(s.color, gs, mine)], 248, 506), s.fg_confirmed(s.color, gs, other), s.fg_plain(gs)), (True, None, False))
check("the gift panel is no 赠送确认", s.fg_confirmed(s.color, s.show("friend_gifts"), "Police"), None)

# ---- 道具详情 on the arena page (a tap on a medal that is taken)
gs = s.show("arena_item")
spots5, left5 = s.medals(gs)
check("道具详情: seen; the arena page under it is not plain; its medals all read 已领取 through the dimming",
      (s.at("ZDtItemTitle", gs) is not None, s.arena_plain(gs), left5), (True, False, []))

# ---- the chat and its red packets
gs = s.show("chat")
check("the chat with red packets: plain, the first tile of the strip at its place",
      (s.chat_plain(gs), near([s.red_tile(s.color, gs)], 468, 470)), (True, True))
# (four packets of one sender, whose frame has cat's ears and hearts that reach over the tile's top: two runs
# of 2026-12-27 read this strip as empty)
gs = s.show("chat_frame")
check("the chat with a framed sender's packets: plain, the first tile found all the same",
      (s.chat_plain(gs), near([s.red_tile(s.color, gs)], 468, 470)), (True, True))
check("no tile on a chat page under 社区规范, nor on a board", (s.red_tile(s.color, s.show("chat_rules_first")), s.red_tile(s.color, s.show("board"))), (None, None))
for page, want in (("chat_two", True), ("chat_none", False)):
    if have(page):
        gs = s.show(page)
        check(f"{page}: a tile on the strip", s.red_tile(s.color, gs) is not None, want)
gs = s.show("chat_packet")
check("a red packet: 领取 found; the chat under it is not plain", (near([s.at("ZDtRedTake", gs)], 248, 603), s.chat_plain(gs)), (True, False))
if have("chat_list"):
    gs = s.show("chat_list")
    check("a red packet's list: 发出的红包, and the boards' ←", (s.visible("ZDtRedFrom", gs, dt.LABEL_TH), near([s.at("ZDtRankBack", gs)], 42, 841)), (True, True))
if have("chat_rules"):
    check("社区规范 on the day's first visit: 我已知晓", near([s.at("ZDtChatKnow", s.show("chat_rules"))], 236, 687), True)
# (the page the routine met at 0:27 on 2026-12-27, the game started anew at midnight: the dialog was there
# with the chat, its button still counting down, and the chat passed for not opened)
gs = s.show("chat_rules_first")
know = s.at("ZDtChatKnow", gs)
check("社区规范 with the chat, 我已知晓 counting down: the chat counts as open, not as plain; 我已知晓 found; its X from the input line",
      (bool(s.chat_open(gs)), s.chat_plain(gs), know is not None,
       know is not None and close([tuple(round(v) for v in s.rules_x(gs, know))], [(414, 181)])), (True, False, True, True))
check("the chat without the dialog counts as open; a board does not", (bool(s.chat_open(s.show("chat"))), bool(s.chat_open(s.show("board")))), (True, False))
got = home_tap(s, "chat_rules_first")
check("way home from 社区规范 with its button counting down: the dialog's X", got is not None and abs(got[0] - 414) <= 4 and abs(got[1] - 181) <= 4, True)
gs = s.show("chat_keys")
top, bottom = dt.DT["ime_bar"]
check("the keyboard after 9-4-3-9-4-3: 谢谢 among the candidates, 完成 beside the line, nothing typed yet",
      (spots([p for p in s.all_at("ZDtImeXiexie", gs) if top <= p.y <= bottom]), s.at("ZDtImeDone", gs, dt.MATCH_TH) is not None,
       s.visible("ZDtImeTyped", gs, dt.LABEL_TH)), ([(143, 559)], True, False))
if have("chat_typed"):
    gs = s.show("chat_typed")
    check("the keyboard with 谢谢 in the line", (s.visible("ZDtImeTyped", gs, dt.LABEL_TH), s.at("ZDtImeDone", gs, dt.MATCH_TH) is not None), (True, True))

gs = s.show("chat_keys")
s.step_home(gs)
check("way home from the open keyboard: the phone's back key, no tap (never 完成, no key place of the keyboard)",
      (s.keys, s.taps), ([dt.KEY_BACK], []))
gs = s.show("tree")
check("another page's 领取 (生命树's) is no red packet: the way home does not tap under it",
      [t for t in (s.step_home(gs), s.taps)[1] if (round(t[0]), round(t[1])) == (248, 800)], [])

# ---- the main page's chat line: by its bubble, or at its place when a notice is on the line
gs = s.show(os.path.join("..", "worldboss", "main"))
check("the chat line with its bubble: tapped beside it, and its place from 星球活动 is the same",
      (near([s.chat_line(gs)], 248, 247), near([s.at("ZDtMainChat", gs)], 155, 247),
       near([dt.Point(s.main_label("ZDtActivity", gs).x + dt.DT["chat_from_activity"][0],
                      s.main_label("ZDtActivity", gs).y + dt.DT["chat_from_activity"][1])], 248, 247, slack=2)), (True, True, True))
gs = s.show("main_notice")
check("the chat line with a notice (a gift box at its left, no bubble): not tapped while the bubble is waited for, "
      "then at its place", (s.at("ZDtMainChat", gs), s.chat_line(gs), near([s.chat_line(gs, anyway=True)], 248, 247)), (None, None, True))
check("... and no place for it on a page that is not the main page", s.chat_line(s.show("fuel"), anyway=True), None)

# ---- 燃料补给站 (the left card taken, the right one not in its hours yet)
gs = s.show("fuel")
cards = s.fuel_cards(s.color, gs)
check("燃料补给站: its title; the left card 已领取, the right one 未解锁, at their places; no yellow button",
      (s.visible("ZDtFuelTitle", gs, dt.LABEL_TH), [c[0] for c in cards], close(spots([c[1] for c in cards]), [(145, 530), (346, 530)])),
      (True, ["taken", "locked"], True))
check("... and no cards on another page", s.fuel_cards(s.color, s.show("board")), None)
gs = s.show("fuel_open")
cards = s.fuel_cards(s.color, gs)
check("燃料补给站 in the right card's hours: the left card 已领取, the right one's 领取 on yellow, at their places",
      ([c[0] for c in cards], close(spots([c[1] for c in cards]), [(145, 530), (346, 530)])), (["taken", "open"], True))
check("... 领取's picture alone does not tell the two (it is in 已领取 too): the colour does",
      (len(s.all_at("ZDtFuelGet", gs, dt.GET_TH)), [s.yellow(s.color, c[1], dt.DT["fuel_face"]) for c in cards]), (2, [False, True]))
got = home_tap(s, "fuel")
check("way home from 燃料补给站: the activity page's ←", got is not None and abs(got[0] - 31) <= 4 and abs(got[1] - 826) <= 4, True)

# ---- the user's dice run: ended on the way to the main page, started again once the steps are done; its
# visits to other planets are waited for (the waits are cut short: the pages come from a list)
MAIN, RUN, VISIT, GONE = os.path.join("..", "worldboss", "main"), "main_dice_run", "dice_visit", os.path.join("..", "no_dice")


class Film(Screen):
    """A screen that shows the pages `pages` one look after the other (the last one stays); `on_tap`:
    the pages from the first tap or press on; `then`: the pages from each further one on."""
    def __init__(self, pages, on_tap=None, then=()):
        super().__init__()
        self.pages, self.naps = list(pages), 0
        self.after = ([on_tap] if on_tap else []) + [list(t) for t in then]
        self.inside = False

    def invalidate_shot(self):
        self.gray = None

    def shot(self):
        if self.gray is None:
            name = self.pages.pop(0) if len(self.pages) > 1 else self.pages[0]
            taps, keys = self.taps, self.keys
            self.show(name)
            self.taps, self.keys = taps, keys
        return self.color, self.gray

    def touched(self):
        if self.after:
            self.pages = list(self.after.pop(0))

    def click(self, x, y, delay=1.0, what="", force=False):
        self.touched()
        return super().click(x, y, delay, what, force)

    def press_hold(self, x, y, ms, delay, what):
        self.touched()
        return super().press_hold(x, y, ms, delay, what)

    def nap(self, seconds):
        self.naps += 1
        return True


dt.pause = world_boss.pause = zone_explore.pause = lambda seconds: None
world_boss.DICE_RESUME_WAIT = 0
world_boss.DICE_GUARD = world_boss.DICE_GUARD_AFTER = 0     # (a dice run that is on again is not looked at any longer, but in the checks of that)
OFFER = [False]                         # (the day's offer is done with: kept here, not in the temp folder's file)
world_boss.offer_done = lambda: OFFER[0]
world_boss.set_offer_done = lambda: OFFER.__setitem__(0, True)
zone_explore.DICE_STOP_WAIT = 0.5
world_boss.DICE_MARK = os.path.join(tempfile.mkdtemp(prefix="dicemark."), "mark.json")   # (not the phone's own)
os.environ.pop("IP_SLOT_NEXT", None)
gs = s.show(RUN)
check("the main page with 自动投掷中 on it: not the plain main page, and no visit", (s.on_main(gs), s.visiting(gs)), (False, False))
gs = s.show(VISIT)
check("the dice run on a visit to another planet (回家, no 星际玩法): a visit, not the main page", (s.visiting(gs), s.on_main(gs)), (True, False))
s.visit_end = time.monotonic() - 1      # (the run's time for visits is used up: no wait here)
check("... the way to the main page taps nothing there, and the dice run that is on during the visit is written down",
      (s.home(), s.taps, s.holds, s.dice_was_on, world_boss.dice_mark()), (False, [], [], True, True))
s.visit_end = None
s.dice_settled()

# ---- 好友's 送礼: a friend who has no use for a gift (jx, 2027-01-02: 该玩家暂时不需要这件礼物, and no 赠送确认)
def friends(answers, closed=()):
    """The step with the pages' taps left out: which friends are opened (`closed`: those whose page does not come), which gifts are
    asked of each, how often the way back to the list is gone."""
    f = Film([MAIN])
    f.opened, f.asked, f.backs = [], [], 0
    f.home = lambda: True
    f.fr_stages = lambda stages, way: f.opened.append(stages[0][1]) or stages[0][1] not in closed
    seen = f.visible
    f.visible = lambda key, gs, th=dt.MATCH_TH: True if key == "ZDtFgTab" else seen(key, gs, th)
    reply = iter(answers)
    f.fg_give = lambda key, name: f.asked.append((f.opened[-1], name)) or next(reply)
    f.fr_back = lambda: setattr(f, "backs", f.backs + 1) or True
    return f
f = friends(["full", True, "full", True])
check("好友送礼, the step (the user, 2027-01-02: \"可能满了，如果满了，没送出去，应该换个好友重试\"): the third friend has no use for 派飞警 and takes 防护罩; "
      "派飞警 alone goes on to the fourth, then the fifth, who takes it; nobody is asked after that",
      (f.step_friend(), f.opened, [(who.split()[-4] if "friend " in who and who != "the third friend" else "3", name) for who, name in f.asked], f.backs),
      (True, ["the list button", "the third friend", "friend 4 of the list", "friend 5 of the list"],
       [("3", "派飞警"), ("3", "防护罩"), ("4", "派飞警"), ("5", "派飞警")], 2))
f = friends(["full", "full"] * 5)
check("... five friends who have no use for either: the third, fourth, fifth, first and second are asked, each once, and the step is not done",
      (f.step_friend(), f.opened[1:], len(f.asked), f.backs),
      (False, ["the third friend", "friend 4 of the list", "friend 5 of the list", "friend 1 of the list", "friend 2 of the list"], 10, 4))
f = friends([True, False])
check("... a gift that failed for another reason is not tried on another friend (its 赠送 may have gone out): the step is not done",
      (f.step_friend(), f.opened[1:], f.backs), (False, ["the third friend"], 0))
f = friends([True, True])
check("... both taken by the third friend: nobody else is opened", (f.step_friend(), f.opened[1:]), (True, ["the third friend"]))
f = friends(["full", True, True], closed=("friend 4 of the list", "friend 5 of the list"))
check("... a friend whose page does not come (a list of three: no fourth, no fifth) does not end it: the first is asked next, from the list",
      (f.step_friend(), f.opened[1:], [who for who, _ in f.asked], f.backs),
      (True, ["the third friend", "friend 4 of the list", "friend 5 of the list", "friend 1 of the list"],
       ["the third friend", "the third friend", "friend 1 of the list"], 3))
rows = Film(["friend_list"])
rows.fr_stages = lambda stages, way: rows.taps.append(stages[0][2:4]) or True
rows.home, rows.fr_back = (lambda: True), (lambda: True)
rows.fg_give = lambda key, name: "full"
seen_ = rows.visible
rows.visible = lambda key, gs, th=dt.MATCH_TH: True if key == "ZDtFgTab" else seen_(key, gs, th)
rows.step_friend()
title = s.at("ZDtFrTitle", s.show("friend_list"))
check("... where each of the five is tapped on 朋友圈: the avatars of the rows 3, 4, 5, 1 and 2, a row apart; the list shows no 送礼 of a friend's page",
      ([(round(title.x + dx), round(title.y + dy)) for dx, dy in rows.taps[1:]], s.at("ZDtFrSend", s.gray)),
      ([(80, 385), (80, 473), (80, 561), (80, 209), (80, 297)], None))
back = Film(["friend_gifts"], on_tap=["friend_list"])
check("the way back to 朋友圈 from a friend's gift panel: a tap above the panel; the list plain on two looks ends it",
      (back.fr_back(), [(round(x), round(y)) for x, y, _ in back.taps]), (True, [(248, 50)]))
back = Film(["friend_confirm"], on_tap=["friend_gifts"], then=[["friend_list"]])
check("... with 赠送确认 left open: its X first, never its 赠送",
      (back.fr_back(), [what.split(" (")[0] for _, _, what in back.taps]), (True, ["X", "close the gift panel"]))
if have("friend_full"):
    lines = [s.visible("ZDtFgNoNeed", s.show(p), dt.FG_NO_TH) for p in ("friend_full", "friend_gifts", "friend_confirm", "friend_list", "friend_menu")]
    check("the game's line 该玩家暂时不需要这件礼物 over the gift panel: known there, and on no other page of the way",
          lines, [True, False, False, False, False])
    check("... what the game answers a 赠送 with: that line, 赠送确认, or neither; after the dialog's own 赠送 only the line is looked for",
          (Film(["friend_full"]).fg_answer(0), Film(["friend_confirm"]).fg_answer(0), Film(["friend_gifts"]).fg_answer(0),
           Film(["friend_confirm"]).fg_answer(0, dialog=False)), ("full", "confirm", None, None))
    kept = dt.FG_REFUSED_WAIT, dt.FG_CONFIRM_WAIT, dt.FG_WAIT, dt.FG_LINE_GONE
    try:
        dt.FG_REFUSED_WAIT = dt.FG_CONFIRM_WAIT = dt.FG_WAIT = 0    # (no wait for what does not come in these checks)
        words = lambda f: [what.split(" (")[0] for _, _, what in f.taps]
        f = Film(["friend_gifts"], on_tap=["friend_gifts"], then=[["friend_full"]])
        got = f.fg_give("Police", "派飞警")
        check("... a gift the friend has no use for: its tile, 赠送, the game's line: no 赠送 is tapped again, and the step is told that this friend is full",
              (got, words(f)), ("full", ["派飞警", "赠送"]))
        f = Film(["friend_gifts"], on_tap=["friend_gifts"], then=[["friend_confirm"], ["friend_full", "friend_gifts"]])
        got = f.fg_give("Police", "派飞警")
        check("... the line after 赠送确认's 赠送, with 今日限兑 still at 0/10: nothing was given, the friend is full",
              (got, words(f)), ("full", ["派飞警", "赠送", "赠送"]))
        f = Film(["friend_gifts"], on_tap=["friend_gifts", "friend_gifts"], then=[["friend_gifts"]] * 6)
        got = f.fg_give("Police", "派飞警")
        check("... 赠送 that brings neither the dialog nor the line, three times (the line was missed: it is gone within two seconds): nothing went "
              "out, and the gift is taken to another friend", (got, words(f)), ("full", ["派飞警", "赠送"] * 3))
        if have("friend_gifts_shield"):     # (jx, 2027-01-02: the panel with one 防护罩 given that day, 1/10, and no 派飞警)
            gs = s.show("friend_gifts_shield")
            check("the gift panel with one of the two given: 今日限兑 says so for 防护罩 alone",
                  [s.fg_gift(gs, k)[1] for k in ("Police", "Shield")], ["fresh", "given"])
            one = cv2.imread(os.path.join(PAGES, "friend_gifts_shield.png"))
            one[608 * 2:634 * 2, (68 - 48) * 2:(68 + 48) * 2] = one[608 * 2:634 * 2, (424 - 48) * 2:(424 + 48) * 2]    # (防护罩's line under 派飞警)
            MADE["friend_gifts_police"] = one
            f = Film(["friend_gifts"], on_tap=["friend_gifts"], then=[["friend_confirm"], ["friend_gifts_police"]])
            got = f.fg_give("Police", "派飞警")
            check("... a gift that the friend takes is given as before: its tile, 赠送, 赠送确认's 赠送, and 今日限兑 leaves 0/10",
                  (got, words(f)), (True, ["派飞警", "赠送", "赠送"]))
            f = Film(["friend_gifts"], on_tap=["friend_gifts"], then=[["friend_confirm"], ["friend_full", "friend_gifts_police"]])
            check("... the line seen after the dialog's 赠送 does not make a gift that was given one to give again: the counter left 0/10, it is given",
                  f.fg_give("Police", "派飞警"), True)
            dt.FG_LINE_GONE = (0.6, 60)
            f = Film(["friend_gifts"], on_tap=["friend_full", "friend_full", "friend_full", "friend_gifts"], then=[["friend_confirm"], ["friend_gifts_police"]])
            shown = []
            tap = f.click
            f.click = lambda x, y, delay=1.0, what="", force=False: (shown.append((what.split(" (")[0], f.gray is not None and bool(f.visible("ZDtFgNoNeed", f.gray, 0.6)))),
                                                                     tap(x, y, delay, what, force))[1]
            got = f.fg_give("Police", "派飞警")
            check("... the line of the gift before this one, still on the page when this one's tile is tapped: 赠送 waits until it is gone, and what "
                  "it is answered with is its own", (got, shown[1]), (True, ("赠送", False)))
    finally:
        dt.FG_REFUSED_WAIT, dt.FG_CONFIRM_WAIT, dt.FG_WAIT, dt.FG_LINE_GONE = kept

f = Film([RUN], on_tap=[MAIN])
check("a dice run that a tap on 星际玩法 ends is kept as one to start again",
      (f.stop_dice_run("ZWbPlay"), f.dice_was_on, [(round(x), round(y)) for x, y, _ in f.taps]), (True, True, [(50, 742)]))
f = Film([RUN], on_tap=[GONE])
check("... one that ran out of dice as it was ended (更多骰子 after its words) is not", (f.stop_dice_run("ZWbPlay"), f.dice_was_on), (True, False))
f = Film([MAIN])
check("... and with no dice run on the page none is kept, nothing is tapped", (f.stop_dice_run("ZWbPlay"), f.dice_was_on, f.taps), (True, False, []))

f = Film([MAIN], on_tap=[RUN])
f.dice_was_on = True
check("the plain main page after a run that ended the dice run: the dice button is held 1.5 s, 自动投掷中 shows, done",
      (f.resume_dice(), f.holds, f.taps), (True, [(246, 742, 1500)], []))
f = Film([MAIN])
f.dice_was_on = True
check("... a press that starts nothing is made three times at most", (f.resume_dice(), f.holds, f.taps), (False, [(246, 742, 1500)] * 3, []))
f = Film([RUN])
f.dice_was_on = True
check("... with 自动投掷中 on screen the run is on again: nothing is pressed", (f.resume_dice(), f.holds, f.taps), (True, [], []))
f = Film([VISIT])
f.dice_was_on = True
check("... on a visit nothing is pressed or tapped", (f.resume_dice() in (True, False), f.holds, f.taps), (True, [], []))
f = Film([MAIN], on_tap=[VISIT])
f.dice_was_on = True
check("... a press whose first throw leads to a visit: the run is on, the visit gets no tap", (f.resume_dice(), f.holds, f.taps), (True, [(246, 742, 1500)], []))
f = Film([GONE])
f.dice_was_on = True
got = f.resume_dice()
check("... 更多骰子 (no dice left): nothing is pressed, the popup is closed by its empty spot only",
      (got, f.holds, sorted({what for _, _, what in f.taps})), (False, [], ["close dice popup"]))
f = Film([MAIN])
check("... a run that ended no dice run presses nothing", (f.resume_dice(), f.holds, f.taps), (None, [], []))
f.dice_was_on = f.stop_requested = True
check("... nor does a run that was stopped", (f.resume_dice(), f.holds, f.taps), (False, [], []))

# ---- 排行榜 opened from the 梦幻星域 map: looks that do not show its button are not the tries
s.show("realm_map")
rank = s.at("ZDtRealmRank", s.gray)
cloud = cv2.imread(os.path.join(PAGES, "realm_map.png"))
cloud[int(rank.y * 2) - 60:int(rank.y * 2) + 30, max(int(rank.x * 2) - 70, 0):int(rank.x * 2) + 70] = 236
MADE["realm_map_cloud"] = cloud
gs = s.show("realm_map_cloud")
check("the map with a cloud over 排行榜: our own plain map, its button not in sight", (s.realm_plain(gs), s.at("ZDtRealmRank", gs)), (True, None))
board_tap = [(round(rank.x), round(rank.y + dt.DT["rank_icon_dy"]), "排行榜 (梦幻星域)")]
f = Film(["realm_map_cloud"] * 8 + ["realm_map"], on_tap=["board_single" if have("board_single") else "board"])
check("the board's button, out of sight for the first looks, is waited for; one tap, and the board it opens is looked at",
      (f.open_board(), [(round(x), round(y), what) for x, y, what in f.taps]), (True, board_tap))
f = Film(["realm_map"], on_tap=["realm_map"], then=[["board"]])
check("... a tap that did not open the board is made again", (f.open_board(), len(f.taps)), (True, 2))
wait, dt.MAP_WAIT, dt.PAGE_WAIT = (dt.MAP_WAIT, dt.PAGE_WAIT), 0.3, 0.3
f = Film(["tree"])
check("... a page that is neither the board nor a plain map, for all its time: no board, no tap", (f.open_board(), f.taps), (False, []))
f = Film(["realm_map"])
check("... three taps that open nothing are the end", (f.open_board(), len(f.taps)), (False, 3))
dt.MAP_WAIT, dt.PAGE_WAIT = wait
f = Film(["board"])
check("... a board that is open already takes no tap", (f.open_board(), f.taps), (True, []))
if have("board_single"):
    f = Film(["board_single"], on_tap=["board"])
    first = f.board_spot(0)
    check("the board as it opens (单人榜): 双人榜's tab is tapped once, then the first pair's 参观 is the one of 双人榜",
          (first is not None and close(spots([first]), [(248, 368)], 6), [what for _, _, what in f.taps]), (True, ["双人榜"]))


# ---- 猫神符石: fixed places, the captures only tell which page is open
wait, dt.RANK_LABEL_WAIT = dt.RANK_LABEL_WAIT, 0.3
f = Film(["realm_map_cloud"], on_tap=["board"])
t0 = time.monotonic()
check("the board's button under a cloud on our plain map: its label is given its time, then the button is tapped at its fixed place and the board looked at",
      (f.open_board(), [(round(x), round(y)) for x, y, _ in f.taps], time.monotonic() - t0 >= 0.3), (True, [(48, 180)], True))
dt.RANK_LABEL_WAIT = wait
if have("stone", "stone_tick", "stone_merge", "stone_levels", "stone_merge_banner"):
    reads = []
    for page in ("stone", "stone_tick", "stone_merge", "stone_levels", "stone_merge_banner", MAIN, "board", "realm_map"):
        gs = s.show(page)
        reads.append((s.stone_page(gs), s.stone_dialog(gs), s.stone_ticked(s.color)))
    check("猫神符石's pages by their pictures at fixed places: (the plain page, the dialog, 切50次 ticked)",
          reads, [(True, False, False), (True, False, True), (False, True, False), (False, True, False),
                  (False, True, False), (False, False, False), (False, False, False), (False, False, False)])
    gs = s.show("stone")
    check("a picture is looked for at its place only: 切石头 is not found a little beside it",
          (s.at_place("ZDtStoneCut", gs, (dt.DT["stone_cut"][0] + 30, dt.DT["stone_cut"][1])), near([s.at_place("ZDtStoneCut", gs, dt.DT["stone_cut"])], 250, 821, 1)),
          (None, True))
    new = cv2.imread(os.path.join(PAGES, "stone_tick.png"))
    x1, y1, x2, y2 = (int(v * 2) for v in dt.DT["stone_list"])
    new[y1:y2, x1:x2] = new[y1:y2, x1:x2][::-1]
    MADE["stone_new"] = new
    saved, dt.save_state = dt.save_state, lambda state, path=None: None
    waits, dt.STONE_MERGE_WAIT, dt.STONE_CUT_WAIT = (dt.STONE_MERGE_WAIT, dt.STONE_CUT_WAIT), 0.2, 0.5
    DAY = {"day": dt.game_day(), "done": {}, "arena_fights": 0}
    # 一键合成: its dialog; the level list's head: the list open; its last line: the list closed again (the level is chosen every time)
    OPEN = [["stone_merge"], ["stone_levels"], ["stone_merge"]]
    P = dt.DT
    spot = lambda k: (round(P[k][0]), round(P[k][1]))
    ROUND = [spot("stone_merge"), spot("stone_levels"), spot("stone_level9"), spot("stone_ok")]
    LAST = [["stone"]]                      # ▶ of the stones' list on a list of one page: nothing changes
    f = Film([MAIN], on_tap=["stone"], then=OPEN + [["stone"], ["stone_merge"], ["stone_merge"], ["stone_merge"], ["stone"]] + LAST + [["stone_tick"], ["stone_new"]])
    f.state = dict(DAY, done={})
    got = f.step_stone()
    check("猫神符石: one round merges (the dialog closes), the next 确定 changes nothing and is tapped once more, then X, ▶ to the list's last page, "
          "the tick, one cut; every tap at its fixed place; the level list is opened and its 9级及以下 tapped in the run's first dialog only "
          "(the game keeps the level); the cut is kept for the day",
          (got, [(round(x), round(y)) for x, y, _ in f.taps], f.state["done"]),
          (True, [spot("stone_icon")] + ROUND + [spot("stone_merge"), spot("stone_ok"), spot("stone_ok"), spot("stone_x"), spot("stone_next"), (276, 784),
                  spot("stone_cut_tap")], {"stone": True}))
    check("... a second run on that day taps nothing", (f.step_stone(), f.taps[len(f.taps):]), (True, []))
    f = Film([MAIN], on_tap=["stone"], then=OPEN + [["stone_merge"], ["stone_merge"], ["stone_tick"], ["stone_tick"], ["stone_tick"], ["stone_tick"]])
    f.state = dict(DAY, done={})
    got = f.step_stone()
    check("... a box that is ticked already is not tapped; a cut after which the list stays as it was, and after which ▶ brings no further page, "
          "is not made again that day",
          (got, [(round(x), round(y)) for x, y, _ in f.taps][-4:], f.state["done"], f.step_stone()),
          (False, [spot("stone_x"), spot("stone_next"), spot("stone_cut_tap"), spot("stone_next")], {"stone": "tapped"}, False))
    two = cv2.imread(os.path.join(PAGES, "stone.png"))
    two[y1:y2, x1:x2] = two[y1:y2, x1:x2][:, ::-1]
    MADE["stone_p2"] = two                  # (the list's second page: other stones, 切50次 not ticked)
    two = cv2.imread(os.path.join(PAGES, "stone_tick.png"))
    two[y1:y2, x1:x2] = two[y1:y2, x1:x2][:, ::-1]
    MADE["stone_p2_tick"] = two
    two = two.copy()
    two[y1:y2, x1:x2] = two[y1:y2, x1:x2][::-1]
    MADE["stone_p2_new"] = two
    f = Film([MAIN], on_tap=["stone"], then=OPEN + [["stone_merge"], ["stone_merge"], ["stone"], ["stone_p2"], ["stone_p2"], ["stone_p2_tick"], ["stone_p2_new"]])
    f.state = dict(DAY, done={})
    got = f.step_stone()
    full = Film([MAIN], on_tap=["stone"], then=OPEN + [["stone_merge"], ["stone_merge"], ["stone"], ["stone_p2"], ["stone_p2"], ["stone_p2_tick"], ["stone_p2_tick"],
                                                    ["stone_new"]])
    full.state = dict(DAY, done={})
    paged = full.step_stone()
    check("... the cut is told on the list's last page (jx, 2026-12-31: a first page full of level-10 stones does not change): ▶ until the list "
          "stays, the box ticked there, the cut, and the list there is another one; with a last page that was full, the new stones are a page "
          "after it, which ▶ shows",
          (got, [(round(x), round(y)) for x, y, _ in f.taps][-5:], f.state["done"], paged, [(round(x), round(y)) for x, y, _ in full.taps][-2:], full.state["done"]),
          (True, [spot("stone_x"), spot("stone_next"), spot("stone_next"), (276, 784), spot("stone_cut_tap")], {"stone": True},
           True, [spot("stone_cut_tap"), spot("stone_next")], {"stone": True}))
    f = Film([MAIN], on_tap=["stone"], then=OPEN + [["stone_merge"], ["stone_merge"], ["stone_tick"], ["stone_tick"], ["stone_new", "stone_tick"], ["stone_tick"]])
    f.state = dict(DAY, done={})
    got = f.step_stone()
    check("... a list that changes for a moment only (a toast over it) is no cut: not kept as made, not tapped again",
          (got, f.state["done"]), (False, {"stone": "tapped"}))
    banner = cv2.imread(os.path.join(PAGES, MAIN + ".png"))
    x, y = (int(v * 2) for v in dt.DT["stone_label"])
    banner[y - 60:y + 30, :x + 140] = 90
    MADE["main_banner"] = banner
    wait, dt.BANNER_WAIT = dt.BANNER_WAIT, -3.7
    f = Film(["main_banner"])
    f.state = dict(DAY, done={})
    f.reach_main = lambda: True
    check("... with a gift banner over the main page's top row the icon is not tapped (no tap goes through a banner)",
          (f.on_main(f.shot()[1]), f.step_stone(), f.taps), (True, False, []))
    f = Film(["main_banner", "main_banner", MAIN], on_tap=["stone"], then=OPEN + [["stone"]] + LAST + [["stone_tick"]])
    f.state = dict(DAY, done={})
    f.reach_main = lambda: True
    f.dry_run = True
    dt.BANNER_WAIT = 4
    check("... and tapped once the banner has passed", (f.step_stone(), [(round(x), round(y)) for x, y, _ in f.taps][:1]), (True, [spot("stone_icon")]))
    dt.BANNER_WAIT = wait
    if have("stone_merge5", "stone_levels5"):
        reads = [(s.stone_ready(s.show(p)), s.stone_list_open(s.gray), s.stone_list_closed(s.gray))
                 for p in ("stone_merge", "stone_merge_banner", "stone_merge5", "stone_levels", "stone_levels5", "stone")]
        check("一键合成's level list is seen open by its last line at its place and closed by the note it would cover; the dialog is ready for 确定 "
              "with the list closed, whatever its head reads (the user: the digits are too small to go by): (ready, the list open, the list closed)",
              reads, [(True, False, True), (True, False, True), (True, False, True), (False, True, False), (False, True, False), (False, False, False)])
        f = Film([MAIN], on_tap=["stone"], then=[["stone_merge5"], ["stone_levels5"], ["stone_merge"], ["stone_merge"], ["stone_merge"], ["stone"]] + LAST + [["stone_tick"], ["stone_new"]])
        f.state = dict(DAY, done={})
        got = f.step_stone()
        check("... a dialog that opens on 5级及以下 (a game started anew): the list's head, the list seen open, its last line, the list seen closed, and only then 确定",
              (got, [(round(x), round(y)) for x, y, _ in f.taps][:5]),
              (True, [spot("stone_icon"), spot("stone_merge"), spot("stone_levels"), spot("stone_level9"), spot("stone_ok")]))
        f = Film([MAIN], on_tap=["stone"], then=[["stone_merge5"], ["stone_merge5"], ["stone_merge5"], ["stone_merge5"], ["stone"]])
        f.state = dict(DAY, done={})
        wait, dt.STONE_LIST_WAIT = dt.STONE_LIST_WAIT, 0.3
        got = f.step_stone()
        check("... a list that does not open: its last line is never tapped, no 确定 at another level, no cut",
              (got, spot("stone_level9") in [(round(x), round(y)) for x, y, _ in f.taps], spot("stone_ok") in [(round(x), round(y)) for x, y, _ in f.taps],
               spot("stone_cut_tap") in [(round(x), round(y)) for x, y, _ in f.taps]), (False, False, False, False))
        f = Film([MAIN], on_tap=["stone"], then=[["stone_merge5"], ["stone_levels5"], ["stone_levels5"], ["stone_merge"], ["stone_merge"], ["stone_merge"], ["stone"]]
                 + LAST + [["stone_tick"], ["stone_new"]])
        f.state = dict(DAY, done={})
        got = f.step_stone()
        lost = Film([MAIN], on_tap=["stone"], then=[["stone_merge5"], ["stone_levels5"], ["stone_levels5"], ["stone_levels5"], ["stone_levels5"], ["stone"]])
        lost.state = dict(DAY, done={})
        none = lost.step_stone()
        at = lambda film: [(round(x), round(y)) for x, y, _ in film.taps]
        check("... the level counts as chosen when the list closes on the tap on its line: a tap that left the list open is made again, on the open "
              "list (its head is not tapped: that would close it), and after three such taps there is no 确定 and no cut",
              (got, at(f)[:6], none, at(lost).count(spot("stone_level9")), at(lost).count(spot("stone_levels")), spot("stone_ok") in at(lost),
               spot("stone_cut_tap") in at(lost)),
              (True, [spot("stone_icon"), spot("stone_merge"), spot("stone_levels"), spot("stone_level9"), spot("stone_level9"), spot("stone_ok")],
               False, 3, 1, False, False))
        dt.STONE_LIST_WAIT = wait
    f = Film([MAIN], on_tap=["stone"], then=OPEN + [["stone"]] + LAST + [["stone_tick"]])
    f.state = dict(DAY, done={})
    f.dry_run = True
    got = f.step_stone()
    check("... a dry run chooses the level and ticks the box at most: no 确定, no cut, nothing kept",
          (got, spot("stone_ok") in [(round(x), round(y)) for x, y, _ in f.taps], spot("stone_cut_tap") in [(round(x), round(y)) for x, y, _ in f.taps], f.state["done"]),
          (True, False, False, {}))
    f = Film([MAIN], on_tap=[MAIN])
    f.state = dict(DAY, done={})
    wait, dt.PAGE_WAIT = dt.PAGE_WAIT, 0.3
    check("... a page that does not open from the main page: three taps on the icon, nothing else",
          (f.step_stone(), [(round(x), round(y)) for x, y, _ in f.taps]), (False, [spot("stone_icon")] * 3))
    dt.PAGE_WAIT = wait
    dt.save_state = saved
    dt.STONE_MERGE_WAIT, dt.STONE_CUT_WAIT = waits

# ---- 生命树's orders: a refresh after which the order looks the same
saved = (dt.TREE_COINS, dt.TREE_REFRESHES, dt.TREE_ROW_WAIT)
dt.TREE_COINS, dt.TREE_REFRESHES, dt.TREE_ROW_WAIT = 900, 6, 0.2      # (both saved orders pay less than this: each is refreshed)
f = Film(["tree"], on_tap=["tree"], then=[["tree"], ["tree_514"], ["tree_514"], ["tree_514"], ["tree"]])
done = f.tree_orders()
g = Film(["tree"], on_tap=["tree"])
dead = g.tree_orders()
dt.TREE_COINS, dt.TREE_REFRESHES, dt.TREE_ROW_WAIT = saved
check("生命树: an order that looks the same after a refresh counts in a row only (jx, 2026-12-31: three such among 36 refreshes ended the day's orders "
      "at four of fifteen): two, another order, two more do not end the orders; three in a row do",
      (done, len(f.taps), dead, len(g.taps)), (False, 6, False, 3))

# ---- 星域收骰子: after its step the dice run is started, was it on before or not (--start-dice)
def ending(start_dice, dry=False, done=True):
    f = Film([MAIN], on_tap=[RUN])
    f.steps, f.any_game, f.start_dice, f.dry_run = ("produce",), True, start_dice, dry
    f.fights = f.wins = f.paid_refreshes = 0
    f.one_step = lambda name: done
    return f.steps_run(), f.holds, f.taps
check("--start-dice: with the step done the dice button is pressed, though no dice run was on before; "
      "not without the option, not in a dry run, not after a step that was not done",
      (ending(True), ending(False), ending(True, dry=True), ending(True, done=False)),
      ((0, [(246, 742, 1500)], []), (0, [], []), (0, [], []), (1, [], [])))

# ---- the main page with fewer dice than a throw takes: the dice button is faint
if have("main_few"):
    reads = []
    for page in ("main_few", MAIN, RUN, VISIT):
        gs = s.show(page)
        reads.append((s.find_attack_button(gs) is not None, s.faint_dice_button(gs) is not None))
    gs = s.show("main_few")
    check("the faint dice button (4 dice at ×5): 长按自动 is not found as usual, but is there at its place; a dice run's 自动中 and a visit's button are not it",
          (reads, s.on_main(gs), near([s.faint_dice_button(gs)], 246, 743.5, 2)),
          ([(False, True), (True, True), (False, False), (False, False)], True, True))
    f = Film(["main_few"])
    f.dice_was_on = True
    f.faint_since = time.monotonic() - 1
    held = (f.settled_faint(f.shot()[1], 5), f.settled_faint(f.shot()[1], 0.5), f.settled_faint(s.show(RUN)), f.faint_since)
    check("... it counts as faint only once the looks have shown it so for a while without a break", (held[0], held[1] is not None, held[2], held[3]), (None, True, None, None))
    f = Film(["main_few", MAIN], on_tap=[RUN])
    f.dice_was_on = True
    check("... one look at words that are still fading in is not that: the dice run that is owed is started on the bright button of the next look",
          (f.resume_dice(), f.holds, f.dice_was_on), (True, [(246, 742, 1500)], False))
    holds = (world_boss.FAINT_HOLD, world_boss.FAINT_RESUME)
    world_boss.FAINT_HOLD = world_boss.FAINT_RESUME = 0
    f = Film(["main_few"])
    check("... the way to the main page takes a button that stays faint for the dice at rest, without a tap", (f.reach_main(), f.taps, f.holds), (True, [], []))
    f = Film(["main_few"])
    f.dice_was_on = True
    check("... and a dice run that is owed is not started on it: no press (it would only open 更多骰子)", (f.resume_dice(), f.holds, f.taps, f.dice_was_on), (False, [], [], False))
    world_boss.FAINT_HOLD, world_boss.FAINT_RESUME = holds

# ---- the 特惠礼包 offer: a page of its own that comes up over the dice run a moment after it began, and stops it
if have("ad_package"):
    wait, world_boss.GAME_WAIT = world_boss.GAME_WAIT, 0
    gs = s.show("ad_package")
    event = s.board_event(gs)
    check("the offer page is known by its line of words at its place; its way out is the blank under the prices (no price is near: the lowest ends at 735)",
          (event is not None and [(round(p.x), round(p.y)) for p in event[0]], [s.board_event(s.show(p)) for p in (MAIN, "main_few", "stone")]),
          ([(246, 842)], [None, None, None]))
    f = Film(["ad_package"], on_tap=[MAIN])
    check("a run that starts on the offer page leaves it by that spot and is on the main page", (f.reach_main(), [(round(x), round(y)) for x, y, _ in f.taps]), (True, [(246, 842)]))
    OFFER[0] = False
    f = Film(["ad_package"], on_tap=[MAIN])
    f.reach_main()
    check("... the dice run that the offer had stopped is owed to the user from then on, and the day's offer is done with", (f.dice_was_on, OFFER[0]), (True, True))
    f = Film([VISIT, "ad_package"], on_tap=[MAIN])
    check("over a visit's board the offer is left as well (the tap on its blank ends nothing of the visit), and the visit waited for as ever",
          (f.wait_visit(), [(round(x), round(y)) for x, y, _ in f.taps]), (True, [(246, 842)]))
    guard, world_boss.DICE_GUARD = world_boss.DICE_GUARD, 1.5
    OFFER[0] = False
    f = Film([MAIN], on_tap=[RUN, RUN, "ad_package"], then=[[MAIN], [RUN]])
    f.dice_was_on = True
    t0 = time.monotonic()
    check("a dice run that was started again is looked at on a day whose offer is not done with: the offer that comes up over it and stops it is left, "
          "the dice button pressed again, and the watch is over with that",
          (f.resume_dice(), f.holds, [(round(x), round(y)) for x, y, _ in f.taps], f.dice_was_on, OFFER[0], time.monotonic() - t0 < 1.5),
          (True, [(246, 742, 1500)] * 2, [(246, 842)], False, True, True))
    OFFER[0] = False
    f = Film([MAIN], on_tap=[RUN])
    f.dice_was_on = True
    t0 = time.monotonic()
    check("... with nothing coming up it is one press, the run is taken for on when the whole watch is over, and no dice run is looked at so long again that day",
          (f.resume_dice(), f.holds, f.taps, time.monotonic() - t0 >= 1.5, OFFER[0]), (True, [(246, 742, 1500)], [], True, True))
    f = Film([MAIN], on_tap=[RUN])
    f.dice_was_on = True
    t0 = time.monotonic()
    check("... once the day's offer is done with a dice run is only seen to be on", (f.resume_dice(), f.holds, time.monotonic() - t0 < 1.0), (True, [(246, 742, 1500)], True))
    OFFER[0] = False
    f = Film([MAIN], on_tap=[RUN, VISIT, VISIT, MAIN], then=[[RUN]])
    f.dice_was_on = True
    check("... a visit within the watch gets no tap; the dice run that the game ended with it is started again on the main page that comes back",
          (f.resume_dice(), f.holds, f.taps), (True, [(246, 742, 1500)] * 2, []))
    f = Film([MAIN], on_tap=[RUN, "ad_package"])
    f.dice_was_on = True
    OFFER[0] = False
    f.click_ = f.click
    def stop_then(*a, **k):
        raise AssertionError("a tap after the stop")
    class Stopper(Film):
        def press_hold(self, x, y, ms, delay, what):
            done = super().press_hold(x, y, ms, delay, what)
            self.stop_requested = True      # (停止, as the dice run is started)
            return done
    f = Stopper([MAIN], on_tap=[RUN, "ad_package"])
    f.dice_was_on = True
    check("... a stop ends the watch: nothing more is closed or pressed", (f.resume_dice(), f.holds, f.taps), (True, [(246, 742, 1500)], []))
    world_boss.DICE_GUARD, world_boss.GAME_WAIT = guard, wait
    OFFER[0] = True

# ---- 服务器维护中: the server's notice over a visit of the dice run is no visit to wait for
if have("maintenance_visit"):
    gs = s.show("maintenance_visit")
    check("the maintenance notice is known by its words at their place (回家 of the visit under it shows through); no other page has them",
          (s.maintenance(gs), s.visiting(gs), [s.maintenance(s.show(p)) for p in (MAIN, VISIT, "ad_package")]), (True, True, [False, False, False]))
    f = Film(["maintenance_visit"])
    f.relaunch = lambda: False              # (no game is started in a check)
    check("a run that meets it waits for no visit: it ends at once, without a tap; the dice run that was on under the notice (a visit) is owed",
          (f.reach_main(), f.naps, f.taps, f.holds, f.down, f.dice_was_on), (False, 0, [], [], True, True))
    f = Film(["maintenance_visit"])
    def up():
        f.pages = [MAIN]
        f.invalidate_shot()
        return True
    f.relaunch = up
    check("... with the game started anew and its main page there, the run goes on", (f.reach_main(), f.taps), (True, []))
    f = Film([VISIT, "maintenance_visit"])
    check("... a notice that comes up while a visit is waited for ends the wait", (f.wait_visit(), f.down, f.taps), (False, True, []))
    f = Film(["maintenance_visit"])
    f.dry_run = True
    check("... a dry run starts no game", (f.relaunch(), f.relaunched), (False, False))

# ---- the game's 8.0.0 (2026-12-30): a new title screen, and an offer over the main page after the login
if have("title_v8", "chess_offer"):
    gs = s.show("title_v8")
    start = [dt.Point(c.x + dx, c.y + dy) for key, th, (dx, dy), _ in zone_explore.LOGIN_PAGES
             for c in [zone_explore.get_center_with_path(dt.single_find_map[key], gs, th)] if c is not None]
    check("the new title screen: 开始游戏 is found by its new picture (the old one is not on it), and nothing else of the login pages",
          (near(start, 248, 661, 2), zone_explore.get_center_with_path(dt.single_find_map["ZStartGame"], gs, 0.8)), (True, None))
    gs = s.show("chess_offer")
    spots_ = [(round(c.x + dx), round(c.y + dy), what) for key, th, (dx, dy), what in zone_explore.LOGIN_PAGES
              for c in [zone_explore.get_center_with_path(dt.single_find_map[key], gs, th)] if c is not None]
    event = s.board_event(gs)
    check("the 棋子招募 offer over the main page: the login's way and the way home both leave it by its X (never 购买, which is at (248, 566))",
          (spots_, event is not None and [(round(p.x), round(p.y)) for p in event[0]]),
          ([(425, 285, "the X of the 棋子招募 offer (nothing is bought)")], [(425, 285)]))
    wait, world_boss.GAME_WAIT = world_boss.GAME_WAIT, 0
    f = Film(["chess_offer"], on_tap=[MAIN])
    check("... a run that meets it over the main page closes it and is on the main page", (f.reach_main(), [(round(x), round(y)) for x, y, _ in f.taps]), (True, [(425, 285)]))
    world_boss.GAME_WAIT = wait

# ---- 星际探险 of the game's 8.0.0: its shop's first two rows are bought out (fixed places; pages in ../star)
STAR = lambda name: os.path.join("..", "star", name)
if all(os.path.exists(os.path.join(PAGES, STAR(n) + ".png")) for n in ("map_battle", "shop", "shop_buy", "shop_buy_max", "shop_reward", "shop_sold", "fog_popup")):
    tiles = [(x, y) for y in dt.DT["zs_tiles_y"] for x in dt.DT["zs_tiles_x"]]
    reads = {}
    for name in ("map_battle", "fog_popup", "shop", "shop_sold", "shop_buy", "shop_buy_max", "shop_reward"):
        gs = s.show(STAR(name))
        reads[name] = (s.zs_map(gs), s.zs_shop(gs), s.zs_buying(gs), s.zs_at_most(s.color, gs))
    check("the new 星际探险's pages by their pictures at fixed places: (the plain map, the plain shop, 购买确认, its 最大 grey)",
          (reads["map_battle"][:3], reads["fog_popup"][:3], reads["shop"][:3], reads["shop_sold"][:3], reads["shop_buy"], reads["shop_buy_max"], reads["shop_reward"][:3],
           [s.zs_map(s.show(p)) or s.zs_shop(s.gray) or s.zs_buying(s.gray) for p in (MAIN, "stone", "ad_package")]),
          ((True, False, False), (False, False, False), (False, True, False), (False, True, False), (False, False, True, False), (False, False, True, True),
           (False, False, False), [False, False, False]))
    check("the tiles that are bought out for the day are told by their 已兑换 stamp: three are left on the one page, none on the other",
          ([s.zs_sold(s.show(STAR("shop")), x, y) for x, y in tiles], [s.zs_sold(s.show(STAR("shop_sold")), x, y) for x, y in tiles]),
          ([True, False, False, True, True, False], [True] * 6))
    odd = cv2.imread(os.path.join(PAGES, STAR("shop") + ".png"))
    x, y = int(tiles[1][0] * 2), int((tiles[1][1] + dt.DT["zs_item_dy"]) * 2)
    odd[y - 20:y + 20, x - 80:x + 80] = odd[y + 30:y + 70, x - 80:x + 80]      # (the second tile's name gone: another item there)
    MADE["shop_other"] = odd
    banner = cv2.imread(os.path.join(PAGES, STAR("shop_sold") + ".png"))
    banner[440:500, 100:900] = 200          # (a gift banner over the first row's stamps)
    MADE["shop_banner"] = banner
    states = lambda page: (s.show(page), [s.zs_tile(s.color, s.gray, i) for i in range(6)])[1]
    check("a tile's state: sold by its stamp or by its dark price bar (a banner over the stamps changes nothing), open by its bright bar; "
          "a tile whose name is not the one this step knows is neither",
          (states(STAR("shop")), states(STAR("shop_sold")), states("shop_banner"), states("shop_other")),
          (["sold", "open", "open", "sold", "sold", "open"], ["sold"] * 6, ["sold"] * 6, ["sold", None, "open", "sold", "sold", "open"]))
    wait, dt.BANNER_WAIT = dt.BANNER_WAIT, 0.3
    f = Film([MAIN], on_tap=[STAR("map_battle")], then=[["shop_other"]])
    got = f.step_starshop()
    check("... and is never tapped: the step says so and is not done", (got, (250, 316) in [(round(x), round(y)) for x, y, _ in f.taps]), (False, False))
    dt.BANNER_WAIT = wait
    f = Film([MAIN], on_tap=[STAR("map_battle")], then=[[STAR("shop_sold")]])
    check("星际商店 with its first two rows bought out: the way in (星际探险, 商店) and nothing else is tapped",
          (f.step_starshop(), [(round(x), round(y)) for x, y, _ in f.taps]), (True, [(460, 715), (232, 820)]))
    f = Film([MAIN], on_tap=[STAR("map_battle")], then=[[STAR("shop")], [STAR("shop_buy")], [STAR("shop_buy_max")], [STAR("shop_reward")], [STAR("shop_sold")]])
    got = f.step_starshop()
    taps = [(round(x), round(y)) for x, y, _ in f.taps]
    check("... a tile that is not: its price bar, 最大 (seen taken: grey), 购买, the gift closed, and the tile is seen stamped",
          (got, taps[:5], len(taps)), (True, [(460, 715), (232, 820), (250, 316), (372, 468), (248, 514)], 6))
    f = Film([MAIN], on_tap=[STAR("map_battle")], then=[[STAR("shop")], [STAR("shop_buy")], [STAR("shop_buy")], [STAR("shop_buy")], [STAR("shop_buy")]])
    got = f.step_starshop()
    check("... 购买 is not tapped while 最大 is not seen taken", (got, (248, 514) in [(round(x), round(y)) for x, y, _ in f.taps]), (False, False))
    f = Film([MAIN], on_tap=[STAR("map_battle")], then=[[STAR("shop")]])
    f.dry_run = True
    check("... a dry run buys nothing", (f.step_starshop(), len(f.taps)), (True, 2))
    for page, want, what in ((STAR("map_battle"), (33, 821), "the map's <"), (STAR("shop"), (248, 855), "under the shop"),
                             (STAR("shop_buy"), (248, 855), "under the shop (购买确认 open: never its 购买)")):
        got = home_tap(s, page)
        check(f"way home from {page}: {what}", got is not None and abs(got[0] - want[0]) <= 2 and abs(got[1] - want[1]) <= 2, True)

# ---- 星际探险: the day's 报到 in our army's base (据点). A fleet has to be inside for it: sent in, 报到, sent home
BASE_PAGES = ("army", "base_centred", "base_popup", "base_page", "base_inside", "base_list", "base_list_busy", "post", "post_gift",
              "post_done", "base_return_ask", "base_in_map", "base_returning")
if all(os.path.exists(os.path.join(PAGES, STAR(n) + ".png")) for n in BASE_PAGES + ("map_battle", "dispatch", "buy_actions")):
    told = {}
    for name in BASE_PAGES + ("map_battle", "dispatch", "buy_actions"):
        gs = s.show(STAR(name))
        told[name] = "".join(k for k, v in (("m", s.zs_map(gs)), ("a", s.zs_army(gs)), ("p", s.zs_base_popup(gs) is not None), ("b", s.zs_base(gs)),
                                           ("s", s.zs_base_foot("ZZsBaseSend", gs)), ("r", s.zs_base_foot("ZZsBaseBack", gs)), ("l", s.zs_base_list(gs)),
                                           ("c", s.zs_post(gs)), ("q", s.zs_return_ask(gs)), ("g", s.zs_gift(gs))) if v)
    check("the pages of the way to our army's base, each by its own picture at its fixed place and as bright as it was cut (m the plain map, a our army's page, "
          "p the base's popup, b the base's page, s its 派遣舰队, r its 返航, l the list of fleets, c 指挥所, q the prompt of 返航, g a gift)",
          told, {"army": "a", "base_centred": "m", "base_popup": "p", "base_page": "bs", "base_inside": "br", "base_list": "l", "base_list_busy": "l",
                 "post": "c", "post_gift": "g", "post_done": "c", "base_return_ask": "q", "base_in_map": "m", "base_returning": "m",
                 "map_battle": "m", "dispatch": "l", "buy_actions": ""})
    bar = lambda page: (s.zs_fleets("ZZsIdle", s.show(STAR(page))), s.zs_fleets("ZZsInBase", s.gray))
    check("the bar on top: which fleets are idle, and which one is inside a base (据点中)",
          (bar("base_in_map"), bar("base_returning"), bar("base_centred"), bar("map_battle")),
          (([0, 1, 2, 3], [4]), ([0, 1, 2, 3], []), ([], []), ([0, 1, 2, 3, 4], [])))
    check("the list the base's page opens: the fleets with a 能量 line can be sent (its cards are lower than those of the map's list, which are not taken for them)",
          [s.zs_base_fleets(s.show(STAR(p))) for p in ("base_list", "base_list_busy", "dispatch")], [[0, 1, 2, 3, 4], [], []])
    made = lambda page: (s.at_place("ZZsPostDone", s.show(STAR(page)), dt.DT["zs_post_done"]) is not None, s.zs_top("ZZsPostReport", s.gray, dt.DT["zs_post_report"]))
    check("指挥所: 报到 can be tapped on the one page, 今日已报到 stands in its place on the other", (made("post"), made("post_done")), ((False, True), (True, False)))
    class Visit(Film):
        """(the visit's own checks: the day's trade in the base is counted here, not made; its checks follow)"""
        def __init__(self, pages, on_tap=None, then=()):
            super().__init__(pages, on_tap, then)
            self.trades = 0

        def zs_base_trade(self, day):
            self.trades += 1
            return True, True

    saved, dt.save_state = dt.save_state, lambda state, path=None: None
    today = lambda: {"day": dt.game_day(), "done": {}, "arena_fights": 0}
    flat = lambda f: [(round(x), round(y)) for x, y, _ in f.taps]
    WAY = [(38, 205), (407, 298), (248, 436), (424, 426)]       # (our army, 前往据点, the base in the map's middle, 查看)
    way = [[STAR("army")], [STAR("base_centred")], [STAR("base_popup")]]
    f = Visit([MAIN], on_tap=[STAR("base_returning")],
             then=way + [[STAR("base_page")], [STAR("base_list")], [STAR("base_returning")] * 5 + [STAR("base_in_map")]]
             + way + [[STAR("base_inside")], [STAR("post")], [STAR("post_gift")], [STAR("post_done")], [STAR("base_inside")], [STAR("base_return_ask")],
                      [STAR("base_returning")]])
    f.state = today()
    if os.path.exists(os.path.join(PAGES, STAR("map_zoom100") + ".png")):
        # (jx 2027-01-01 00:32: the night's restart had left the map at 100%, and the day's 报到 was not made)
        z = Visit([STAR("map_zoom100")], on_tap=[STAR("map_battle")], then=way + [[STAR("base_page")]])
        got, taps = z.zs_to_base(), flat(z)
        check("the way to our army's base on a map that is not at 50% (a game started anew shows 100%): the zoom's 50% first, then the way as it is",
              (got, close(taps, [(170, 740)] + WAY)), (True, True))
        z = Visit([STAR("map_battle")], on_tap=[STAR("army")], then=way[1:] + [[STAR("base_page")]])
        got, taps = z.zs_to_base(), flat(z)
        check("... at 50% the zoom gets no tap", (got, close(taps, WAY)), (True, True))
        z = Visit([STAR("map_zoom100")], on_tap=[STAR("map_zoom100")], then=[[STAR("map_zoom100")], [STAR("map_zoom100")], [STAR("army")]] + way[1:] + [[STAR("base_page")]])
        got, taps = z.zs_to_base(), flat(z)
        check("... a zoom that does not change is tapped three times, and the way is tried as the map is", (got, taps[:4]), (True, [(170, 740)] * 3 + [(38, 205)]))
    got, taps = f.step_starbase(), flat(f)
    check("the day's 报到: our army's page, 前往据点, the base, 查看, 派遣舰队, the last idle fleet's card; with the fleet seen inside the same way in again, "
          "指挥所, 报到, its gift closed, 指挥所 closed, 返航 and 确认: the step is done, the day's record says so, and it waited while the fleet flew",
          (got, close(taps[:7], [(460, 715)] + WAY + [(249, 847), (230, 746)]), close(taps[7:13], WAY + [(265, 492), (352, 242)]),
           close(taps[14:], [(248, 857), (249, 847), (339, 529)]), len(taps), f.state["done"].get("starbase"), f.naps > 0, "base_sent" in f.state, f.trades),
          (True, True, True, True, 17, True, True, False, 1))
    f = Visit([MAIN], on_tap=[STAR("base_returning")],
             then=way + [[STAR("base_page")], [STAR("base_list")], [STAR("base_in_map")]]
             + way + [[STAR("base_inside")], [STAR("post_done")], [STAR("base_inside")], [STAR("base_return_ask")], [STAR("base_returning")]])
    f.state = today()
    got, taps = f.step_starbase(), flat(f)
    check("... made by hand before: 今日已报到 is found once the fleet is inside, 报到 is not tapped, the fleet goes home, and the day's record says it",
          (got, (352, 242) in taps, close(taps[-3:], [(248, 857), (249, 847), (339, 529)]), f.state["done"].get("starbase")), (True, False, True, True))
    f = Visit([MAIN], on_tap=[STAR("base_returning")])
    f.state = dict(today(), done={"starbase": True})
    check("... on a day whose 报到 is in the record, with no fleet in the base: the map is looked at and nothing else is tapped",
          (f.step_starbase(), flat(f)), (True, [(460, 715)]))
    noted = lambda **more: dict(today(), base_sent=[time.time() - 60, 4], **more)       # (this script sent fleet 5 in a minute ago)
    f = Visit([MAIN], on_tap=[STAR("base_in_map")], then=way + [[STAR("base_inside")], [STAR("base_return_ask")], [STAR("base_returning")]])
    f.state = noted(done={"starbase": True})
    got, taps = f.step_starbase(), flat(f)
    check("... and a fleet that an earlier run of this script left inside (its note) is sent home on such a day, 指挥所 not opened, and the note is gone",
          (got, close(taps, [(460, 715)] + WAY + [(249, 847), (339, 529)]), "base_sent" in f.state), (True, True, False))
    f = Visit([MAIN], on_tap=[STAR("base_in_map")])
    f.state = dict(today(), done={"starbase": True})
    check("... a fleet inside without that note is the user's: on such a day nothing is tapped on the map", (f.step_starbase(), flat(f)), (True, [(460, 715)]))
    # (the fleet is sent long before the routine's last step: jx, 2027-01-02, forty minutes from a zone and a step that waited twenty)
    f = Visit([MAIN], on_tap=[STAR("base_returning")], then=way + [[STAR("base_page")], [STAR("base_list")], [STAR("base_returning")]])
    f.state = today()
    got, taps = f.step_basego(), flat(f)
    check("the day's fleet is sent to our army's base ahead of the routine's last step: the way to the base, 派遣舰队, the last idle fleet's card, and "
          "the fleet is noted; nothing is waited for",
          (got, close(taps, [(460, 715)] + WAY + [(249, 847), (230, 746)]), "base_sent" in f.state, f.naps), (True, True, True, 0))
    f = Visit([MAIN], on_tap=[STAR("base_returning")])
    f.state = dict(today(), done={"starbase": True})
    done_ = (f.step_basego(), flat(f))
    f = Visit([MAIN], on_tap=[STAR("base_returning")])
    f.state = noted()
    on_way = (f.step_basego(), flat(f))
    f = Visit([MAIN], on_tap=[STAR("base_in_map")], then=way + [[STAR("base_inside")]])
    f.state = today()
    got, taps = f.step_basego(), flat(f)
    check("... not on a day whose 报到 is made (nothing is tapped at all), not with a fleet of this script's on its way (the map is looked at), not with "
          "a fleet of ours in the base, which its page says (返航 at its foot; 据点中 in the bar may be another base's): no fleet is sent, the matter is settled",
          (done_, on_way, got, close(taps, [(460, 715)] + WAY), "base_sent" in f.state), ((True, []), (True, [(460, 715)]), True, True, False))
    f = Visit([MAIN], on_tap=[STAR("base_centred")], then=way + [[STAR("base_page")]])        # (a map page on which no fleet shows 空闲中)
    f.state = today()
    got, taps = f.step_basego(), flat(f)
    check("... with no fleet idle the base's page is asked all the same (a fleet of ours may be inside); it says 派遣舰队: nothing is tapped there, and "
          "the routine is told to try again later",
          (got, f.zs_fleets("ZZsIdle", s.show(STAR("base_centred"))), (249, 847) in taps, "base_sent" in f.state), (False, [], False, False))
    def routine(steps, settled=True, again=None):
        f = Film([MAIN])
        f.steps, f.any_game, f.start_dice, f.dry_run = steps, True, False, False
        f.fights = f.wins = f.paid_refreshes = 0
        f.state, f.made = today(), []
        f.one_step = lambda name: f.made.append(name) or (settled if name == "basego" else True)
        kept = dt.BASE_AHEAD_AGAIN
        try:
            if again is not None:
                dt.BASE_AHEAD_AGAIN = again
            f.steps_run()
        finally:
            dt.BASE_AHEAD_AGAIN = kept
        return f.made
    check("... the routine makes it after its third step, the last of those whose order is the user's, when the visit is among its steps; a run "
          "without the visit, or of the visit alone, sends nothing ahead",
          (routine(("star", "box", "gacha", "tv", "starbase")), routine(("star", "box", "gacha", "tv")), routine(("starbase",))),
          (["star", "box", "gacha", "basego", "tv", "starbase"], ["star", "box", "gacha", "tv"], ["starbase"]))
    check("... what could not be sent then (no fleet idle: a slot has just stopped the script that sent them) is tried again after a later step, "
          "not sooner than its time, and not after the last step",
          (routine(("star", "box", "gacha", "tv", "sign", "starbase"), settled=False, again=0),
           routine(("star", "box", "gacha", "tv", "sign", "starbase"), settled=False, again=3600)),
          (["star", "box", "gacha", "basego", "tv", "basego", "sign", "basego", "starbase"], ["star", "box", "gacha", "basego", "tv", "sign", "starbase"]))
    flight, dt.BASE_FLIGHT = dt.BASE_FLIGHT, 50 * 60
    waits = []
    f = Visit([MAIN], on_tap=[STAR("base_returning")])
    f.state = dict(today(), base_sent=[time.time() - 1500, 4])      # (sent ahead, 25 minutes ago)
    f.zs_wait_fleet = lambda key, seconds, fleet=None: waits.append((key, round(seconds / 60), fleet)) or False
    f.step_starbase()
    f = Visit([MAIN], on_tap=[STAR("base_returning")])
    f.state = dict(today(), base_sent=[time.time() - 3300, 4])      # (55 minutes ago: its time is up)
    f.zs_wait_fleet = lambda key, seconds, fleet=None: waits.append((key, round(seconds / 60), fleet)) or False
    f.step_starbase()
    dt.BASE_FLIGHT = flight
    check("... the last step waits out the flight of a fleet that was sent ahead: until fifty minutes after it went, whenever the step comes (not "
          "twenty from then on, half a zone's flight); one that is longer on its way gets a look and no wait",
          waits, [("ZZsInBase", 25, 4), ("ZZsInBase", 0, 4)])
    inside = way + [[STAR("base_inside")], [STAR("post")], [STAR("post_gift")], [STAR("post_done")], [STAR("base_inside")], [STAR("base_return_ask")],
                    [STAR("base_returning")]]
    f = Visit([MAIN], on_tap=[STAR("base_in_map")], then=inside)
    f.state = today()
    got, taps = f.step_starbase(), flat(f)
    check("... with the 报到 still to make it is made with the user's fleet inside, no other is sent, and that fleet stays: no 返航",
          (got, close(taps[:7], [(460, 715)] + WAY + [(265, 492), (352, 242)]), (230, 746) in taps, close(taps[-1:], [(248, 857)]), len(taps),
           f.state["done"].get("starbase")), (True, True, False, True, 9, True))
    f = Visit([MAIN], on_tap=[STAR("base_in_map")], then=inside)
    f.state = noted()
    got, taps = f.step_starbase(), flat(f)
    check("... a fleet of this script's that is inside already is not waited for nor is another sent: straight to 指挥所, and home",
          (got, close(taps[:7], [(460, 715)] + WAY + [(265, 492), (352, 242)]), (230, 746) in taps, close(taps[-2:], [(249, 847), (339, 529)]),
           f.state["done"].get("starbase"), "base_sent" in f.state), (True, True, False, True, True, False))
    f = Visit([MAIN], on_tap=[STAR("base_returning")] * 8 + [STAR("base_in_map")], then=inside)
    f.state = noted()
    got, taps = f.step_starbase(), flat(f)
    check("... a run that was stopped while its fleet flew: the next one waits for that fleet and sends no second one",
          (got, (230, 746) in taps, f.naps > 0, len(taps), "base_sent" in f.state), (True, False, True, 11, False))
    f = Visit([MAIN], on_tap=[STAR("base_in_map")], then=way + [[STAR("base_page")], [STAR("base_list")], [STAR("base_in_map")]] + inside)
    f.state = today()
    got, taps = f.step_starbase(), flat(f)
    check("... the bar shows a fleet inside and the base's page says 派遣舰队: the page is believed, and a fleet is sent",
          (got, close(taps[5:7], [(249, 847), (230, 746)]), len(taps), "base_sent" in f.state), (True, True, 17, False))
    flight, dt.BASE_FLIGHT = dt.BASE_FLIGHT, 0.2
    f = Visit([MAIN], on_tap=[STAR("base_returning")])
    f.state = dict(today(), base_sent=[time.time() - 1500, 4])      # (sent 25 minutes ago from another zone: forty on its way)
    check("... a fleet noted longer ago than a run waits, and not inside yet: still on its way, and no second one is sent",
          (f.step_starbase(), flat(f), f.state["base_sent"][1]), (False, [(460, 715)], 4))
    f = Visit([MAIN], on_tap=[STAR("base_in_map")], then=inside)
    f.state = dict(today(), base_sent=[time.time() - 60, 0])        # (fleet 1 is on its way; the fleet inside, 5, is the user's)
    got, taps = f.step_starbase(), flat(f)
    check("... the user's fleet inside while this script's own is still on its way: the 报到 is made with it, it is not sent home, and the note of ours stays",
          (got, (339, 529) in taps, (230, 746) in taps, close(taps[-1:], [(248, 857)]), f.state.get("base_sent", [0, 9])[1], f.state["done"].get("starbase")),
          (True, False, False, True, 0, True))
    dt.BASE_FLIGHT = flight
    under = cv2.imread(os.path.join(PAGES, STAR("post_gift") + ".png"))
    done_ = cv2.imread(os.path.join(PAGES, STAR("post_done") + ".png"))
    half = (done_ * 0.4).astype(done_.dtype)        # (指挥所 with 今日已报到, dimmed by a gift page that has not come in yet)
    MADE["post_dim"] = half
    f = Visit([MAIN], on_tap=[STAR("base_in_map")],
             then=way + [[STAR("base_inside")], [STAR("post")], ["post_dim", "post_dim", STAR("post_gift")], [STAR("post_done")], [STAR("base_inside")],
                         [STAR("base_return_ask")], [STAR("base_returning")]])
    f.state = noted()
    got, taps = f.step_starbase(), flat(f)
    check("... 今日已报到 under a gift page that is still coming in is not the plain page: the gift is waited for and closed, then the day is marked",
          (got, len(taps), close(taps[-3:], [(248, 857), (249, 847), (339, 529)]), f.state["done"].get("starbase")), (True, 11, True, True))
    f = Visit([MAIN], on_tap=[STAR("base_returning")], then=way + [[STAR("base_page")], [STAR("base_list_busy")], [STAR("base_page")]])
    f.state = today()
    got, taps = f.step_starbase(), flat(f)
    check("... a list with no fleet to send: no card is tapped, the list is closed by the tap above it, and the step is not done",
          (got, close(taps[5:], [(249, 847), (440, 100)]), "starbase" in f.state["done"]), (False, True, False))
    f = Visit([MAIN], on_tap=[STAR("base_returning")], then=way + [[STAR("base_page")], [STAR("base_list")], [STAR("buy_actions")], [STAR("base_page")]])
    f.state = today()
    got, taps = f.step_starbase(), flat(f)
    check("... the game asks to buy 星际指令 for the way: 取消, none is bought here, and the step is not done",
          (got, close(taps[5:], [(249, 847), (230, 746), (143, 551)]), (353, 551) in taps), (False, True, False))
    f = Visit([MAIN], on_tap=[STAR("base_returning")], then=way + [[STAR("base_page")], [STAR("base_list")], [STAR("base_page")]])
    f.state, f.dry_run = today(), True
    got, taps = f.step_starbase(), flat(f)
    check("... a dry run goes as far as the list and sends no fleet", (got, close(taps[5:], [(249, 847), (440, 100)]), (230, 746) in taps), (True, True, False))
    flight, dt.BASE_FLIGHT = dt.BASE_FLIGHT, 0.2
    f = Visit([MAIN], on_tap=[STAR("base_returning")], then=way + [[STAR("base_page")], [STAR("base_list")], [STAR("base_returning")]])
    f.state = today()
    got, taps = f.step_starbase(), flat(f)
    check("... a fleet that is not seen inside in its time: nothing more is tapped, the step is not done, and its note stays for a later run",
          (got, len(taps), "starbase" in f.state["done"], f.state.get("base_sent", [0, 0])[1]), (False, 7, False, 4))
    dt.BASE_FLIGHT = flight
    idle, dt.BASE_IDLE_WAIT = dt.BASE_IDLE_WAIT, 0.2
    f = Visit([MAIN], on_tap=[STAR("base_centred")])
    f.state = today()
    check("... with every fleet under way the step waits for one, and gives up when none came home in its time: nothing is tapped on the map",
          (f.step_starbase(), flat(f)), (False, [(460, 715)]))
    dt.BASE_IDLE_WAIT = idle
    f = Visit([MAIN], on_tap=[STAR("base_centred")] * 8 + [STAR("base_returning")],
             then=way + [[STAR("base_page")], [STAR("base_list")], [STAR("base_in_map")]]
             + way + [[STAR("base_inside")], [STAR("post_done")], [STAR("base_inside")], [STAR("base_return_ask")], [STAR("base_returning")]])
    f.state = today()
    check("... and goes on as soon as one is idle", (f.step_starbase(), f.naps > 0, len(flat(f))), (True, True, 15))
    if all(os.path.exists(os.path.join(PAGES, STAR(n) + ".png")) for n in ("map_06", "galaxy")):
        f = Visit([MAIN], on_tap=[STAR("map_06")], then=[[STAR("galaxy")], [STAR("base_returning")]] + way + [[STAR("base_page")], [STAR("base_list")], [STAR("base_in_map")]] + inside)
        f.state = today()
        got, taps = f.step_starbase(), flat(f)
        check("... with another zone's map on the page (our own base moved there) the battlefield's map is opened first, by the galaxy's page: 前往据点 is offered only there",
              (got, close(taps[:7], [(460, 715), (460, 733), (248, 464)] + WAY), len(taps)), (True, True, 19))
    other = cv2.imread(os.path.join(PAGES, STAR("base_popup") + ".png"))
    other[800:850, 180:270] = other[900:950, 180:270]       # (the name line's end is another thing's: not …据点)
    MADE["popup_other"] = other
    f = Visit([MAIN], on_tap=[STAR("base_returning")], then=[[STAR("army")], [STAR("base_centred")], ["popup_other"]])
    f.state = today()
    got, taps = f.step_starbase(), flat(f)
    check("... the popup of another thing in the map's middle: its 查看 is not tapped, and the map is tapped away from its middle to close it",
          (got, (424, 426) in taps, close(taps[4:], [(190, 600), (300, 600), (190, 280), (300, 280)])), (False, False, True))
    f = Visit([MAIN], on_tap=[STAR("base_returning")], then=[[STAR("army")], [STAR("base_centred")], ["popup_other"], [STAR("base_centred")]])
    f.state = today()
    got, taps = f.step_starbase(), flat(f)
    check("... once that popup is closed no further tap goes out", (got, close(taps[4:], [(190, 600)])), (False, True))
    dt.save_state = saved
    import tempfile
    kept = os.path.join(tempfile.mkdtemp(prefix="daytest."), "daily_tasks.json")
    notes = []
    for note in ([time.time() - 3600, 4], [time.time() - 3 * 86400, 4], ["yesterday", 4], [time.time() + 600, 4], None):
        json.dump({"day": "2000-01-01", "done": {"starbase": True}, "arena_fights": 3, "base_sent": note}, open(kept, "w"))
        got = dt.load_state(kept)
        notes.append((got.get("base_sent") == note and note is not None, got["done"], got["day"] == dt.game_day()))
    check("the note of a fleet sent into the base is kept over the day's turn while it is young and well formed; the day's own things are not",
          notes, [(True, {}, True)] + [(False, {}, True)] * 4)
    if all(os.path.exists(os.path.join(PAGES, STAR(n) + ".png")) for n in ("store", "store_submit", "store_after", "store_stale", "base_shop", "base_shop_sold", "base_shop_buy")):
        # (the day's trade in the base, with a fleet inside: 星港合金 for 星港券 at 资源库, 星港券 for 幻想币 in the base's shop)
        for name, page, box in (("store_submit_max", "store_submit", dt.DT["zs_submit_count"]), ("bshop_buy_max", "base_shop_buy", dt.DT["zs_bbuy_count"])):
            most = cv2.imread(os.path.join(PAGES, STAR(page) + ".png"))
            x1, y1, x2, y2 = (int(v * 2) for v in box)
            most[y1:y2, x1 + 100:x1 + 190] = most[y1:y2, x1 + 110:x1 + 200][:, ::-1]      # (another number in the box: 最大 was taken)
            MADE[name] = most
        f = Film([STAR("base_inside")], on_tap=[STAR("store")], then=[[STAR("store_submit")], ["store_submit_max"], [STAR("store_after")], [STAR("base_inside")]])
        got, taps = f.zs_store_hand_in(), flat(f)
        check("资源库: the building at the lower left, 提交 of 星港合金, 最大 (seen taken: the number changed), 提交; the dialog goes by itself, and 资源库 is closed",
              (got, close(taps, [(133, 578), (158, 446), (374, 426), (248, 594), (248, 812)])), (True, True))
        f = Film([STAR("base_inside")], on_tap=[STAR("store")],
                 then=[[STAR("store_submit")]] * 3 + [[STAR("store_after")]] + [[STAR("store_submit")]] * 3 + [[STAR("store_after")], [STAR("base_inside")]])
        got, taps = f.zs_store_hand_in(), flat(f)
        check("... a number that stays as it was under 最大 (tapped twice): 提交 all the same, and the dialog once more for what 最大 may still give",
              (got, taps.count((374, 426)), taps.count((248, 594)), close(taps[-1:], [(248, 812)])), (True, 4, 2, True))
        f = Film([STAR("base_inside")], on_tap=[STAR("store")],
                 then=[[STAR("store_submit")], ["store_submit_max"], [STAR("store_stale")], [STAR("store")], [STAR("store_submit")], ["store_submit_max"],
                       [STAR("store_after")], [STAR("base_inside")]])
        wait, dt.ZS_WAIT = dt.ZS_WAIT, 0.3
        got, taps = f.zs_store_hand_in(), flat(f)
        dt.ZS_WAIT = wait
        check("... a dialog whose numbers went stale takes no 提交 (确认内容已变化，请重新预览): closed by its blank part and opened once more",
              (got, taps.count((248, 594)), (248, 653) in taps, close(taps[-1:], [(248, 812)])), (True, 2, True, True))
        f = Film([STAR("base_inside")], on_tap=[STAR("store")], then=[[STAR("store_submit")], [STAR("store")], [STAR("base_inside")]])
        f.dry_run = True
        got, taps = f.zs_store_hand_in(), flat(f)
        check("... a dry run opens the dialog and hands nothing in", (got, close(taps, [(133, 578), (158, 446), (248, 653), (248, 812)])), (True, True))
        bought = [[STAR("post_gift")], [STAR("base_shop_sold")], [STAR("base_inside")]]
        f = Film([STAR("base_inside")], on_tap=[STAR("base_shop")], then=[[STAR("base_shop_buy")], ["bshop_buy_max"]] + bought)
        got, taps = f.zs_bshop_coins(), flat(f)
        check("据点商店: 幻想币x100 by its name, its price bar, 最大 of 购买确认, the price; the gift is closed, the tile says 个人已购满, and the shop is closed. "
              "No other tile is tapped",
              (got, close(taps[:4], [(133, 322), (377, 678), (374, 472), (248, 521)]), close(taps[-1:], [(248, 822)]), len(taps)), (True, True, True, 6))
        f = Film([STAR("base_inside")], on_tap=[STAR("base_shop")],
                 then=[[STAR("base_shop_buy")], ["bshop_buy_max"], [STAR("base_shop"), STAR("base_shop"), STAR("post_gift")], [STAR("base_shop_sold")], [STAR("base_inside")]])
        got, taps = f.zs_bshop_coins(), flat(f)
        check("... a gift page that comes a moment after the dialog went (the shop is plain for a look between) is waited for and closed",
              (got, len(taps), close(taps[-1:], [(248, 822)])), (True, 6, True))
        f = Film([STAR("base_inside")], on_tap=[STAR("base_shop_sold")], then=[[STAR("base_inside")]])
        check("... bought out for the day already: nothing is bought", (f.zs_bshop_coins(), close(flat(f), [(133, 322), (248, 822)])), (True, True))
        f = Film([STAR("base_inside")], on_tap=[STAR("base_shop")], then=[[STAR("base_inside")]])
        f.dry_run = True
        check("... a dry run buys nothing", (f.zs_bshop_coins(), close(flat(f), [(133, 322), (248, 822)])), (True, True))
        waits = dt.ZS_WAIT, dt.GIFT_COMES
        dt.ZS_WAIT, dt.GIFT_COMES = 0.3, 0.2
        f = Film([STAR("base_inside")], on_tap=[STAR("base_shop")],
                 then=[[STAR("base_shop_buy")], ["bshop_buy_max"], ["bshop_buy_max"], [STAR("base_shop")], [STAR("base_shop_buy")], ["bshop_buy_max"], ["bshop_buy_max"]] + bought)
        got, taps = f.zs_bshop_coins(), flat(f)
        check("... a purchase that is not taken, its dialog as it was (too few 星港券 for three): closed, and made once more with one piece less",
              (got, taps.count((248, 521)), taps.count((139, 470)), taps.count((248, 593))), (True, 2, 1, 1))
        f = Film([STAR("base_inside")], on_tap=[STAR("base_shop")],
                 then=[[STAR("base_shop_buy")], ["bshop_buy_max"], [STAR("base_shop")], [STAR("base_shop_buy")], ["bshop_buy_max"], ["bshop_buy_max"]] + bought)
        got, taps = f.zs_bshop_coins(), flat(f)
        dt.ZS_WAIT, dt.GIFT_COMES = waits
        check("... one that the game refuses by closing the dialog (the shop plain, the tile not bought out): likewise once more with one less",
              (got, taps.count((248, 521)), taps.count((139, 470))), (True, 2, 1))
        f = Film([STAR("base_inside")])
        f.state, calls = today(), []
        f.zs_store_hand_in = lambda: calls.append("hand") or True
        f.zs_bshop_coins = lambda: calls.append("coins") or False
        got = f.zs_base_trade(dt.game_day())
        check("the day's trade: a half that did not come about is made once more while the fleet is inside; what came of it is in the day's state",
              (got, calls, f.state["done"].get("basetrade")), ((True, False), ["hand", "coins", "coins"], False))
        for page, want, what in ((STAR("store"), (248, 812), "资源库 by its 点击空白处关闭"), (STAR("store_submit"), (248, 653), "提交物资 by its 点击空白处关闭 (never 提交)"),
                                 (STAR("base_shop"), (248, 822), "the base's shop by its 点击空白处关闭"),
                                 (STAR("base_shop_buy"), (248, 593), "its 购买确认 by its 点击空白处关闭 (never the price)")):
            got = home_tap(s, page)
            check(f"way home from {page}: {what}", got is not None and abs(got[0] - want[0]) <= 2 and abs(got[1] - want[1]) <= 2, True)
    for page, want, what in ((STAR("army"), (248, 818), "our army's page by its 点击空白处关闭"), (STAR("base_page"), (35, 845), "the base's page by its <"),
                             (STAR("base_inside"), (35, 845), "the base's page with a fleet inside by its < (never 返航)"),
                             (STAR("base_list"), (440, 100), "the list of fleets by the tap above it"), (STAR("post"), (248, 857), "指挥所 by its 点击空白处关闭 (never 报到)"),
                             (STAR("base_return_ask"), (157, 529), "the prompt of 返航 by its 取消"), (STAR("base_popup"), (424, 426), "the base's popup by its 查看")):
        got = home_tap(s, page)
        check(f"way home from {page}: {what}", got is not None and abs(got[0] - want[0]) <= 2 and abs(got[1] - want[1]) <= 2, True)

# ---- 开图 (star_map.py): the battlefield's grid, a cell's coordinates read back, a fleet sent
import star_map as sm
K5 = lambda a, b: sm.block_key(5, 2 + 5 * a, 2 + 5 * b)     # (the block (a, b) of a 5x5 layout by the name a plan has for it)
star_map_pages = ("popup_panned", "handbook", "handbook_claim", "handbook_gift", "handbook_packs", "map_base", "map_battle", "map_06", "galaxy", "popup_mid", "popup_edge", "offer_explore", "map_all_away", "buy_actions", "buy_gift", "fog_popup", "corner_tl", "corner_br", "coord_7048_8537", "coord_7054_8536", "coord_7073_8586",
                  "coord_7102_8592", "coord_7105_8594", "dispatch_far", "dispatch_busy", "map_tl_sent", "map_tl_sent2")
if all(os.path.exists(os.path.join(PAGES, STAR(n) + ".png")) for n in star_map_pages):
    class MapFilm(Film, sm.StarMap):
        def __init__(self, pages, on_tap=None, then=(), zone="battle", pattern=None):
            Film.__init__(self, pages, on_tap, then)
            # (the kind of 开图 is the run's own, --pattern. Where a check names none: the one that fits the page it plays)
            self.pattern = pattern or ("5x5" if zone == "battle" else "3x3-2")
            self.reveal, self.step = sm.PATTERNS[self.pattern]
            self.origin, self.sheet, self.blocked, self.verified = None, sm.glyph_sheet(), None, False
            self.state, self.resurvey, self.refused, self.misses = {"sent": {}, "open": {}, "zones": {}}, False, None, 0
            self.plain_color = self.plain_origin = None
            self.skip_fleets, self.round_idle, self.buys, self.no_icon, self.bring_why, self.card_misses, self.drags = set(), 0, 0, False, "page", 0, 0
            self.book_after = self.book_due = 0.0
            self.base_after = float("inf")      # (no turn at our army's base in these runs, but where one is asked for)
            self.misfits = {}
            self.set_zone(zone)

        def to_real(self, x, y):
            return x, y
    save_real = sm.save_state               # (the real one, for the check of what a plan keeps over a restart)
    sm.save_state = lambda state, path=None: None
    sm.drag = dt.drag = lambda *a: None
    sheet = sm.glyph_sheet()
    reads = []
    for name, x, y in (("coord_7048_8537", 155, 193), ("coord_7054_8536", 279, 173), ("coord_7073_8586", 196.5, 534.5), ("coord_7102_8592", 321, 659),
                       ("coord_7105_8594", 383, 700)):
        s.show(STAR(name))
        reads.append((sm.read_coords(s.color, x, y, sheet), sm.read_coords(s.color, x + 1.5, y - 1.0, sheet)))
    check("a cell's coordinates are read from its popup (also with the cell's middle a little off), and not from a page without one",
          (reads, sm.read_coords((s.show(STAR("map_battle")), s.color)[1], 196.5, 534.5, sheet)),
          ([((7048, 8537),) * 2, ((7054, 8536),) * 2, ((7073, 8586),) * 2, ((7102, 8592),) * 2, ((7105, 8594),) * 2], None))
    m = MapFilm([STAR("map_battle")])
    check("the map page of 彼岸争夺战场 is told from another zone's and from one under a cell's popup; the fleets that are idle by 空闲中 under them",
          ([m.on_zone(s.show(STAR(p))) for p in ("map_battle", "corner_tl", "map_06", "fog_popup", "dispatch_far")],
           [m.idle_fleets(s.show(STAR(p))) for p in ("map_battle", "map_tl_sent", "map_tl_sent2")]),
          ([True, True, False, False, False], [[0, 1, 2, 3, 4], [1, 2, 3, 4], [2, 3, 4]]))
    if os.path.exists(os.path.join(PAGES, STAR("map_zoom100") + ".png")):
        zooms = []
        for p_ in ("map_battle", "corner_tl", "map_zoom100"):
            gs_ = s.show(STAR(p_))
            zooms.append((m.at_place("ZZsZoom50", gs_, sm.SM["zoom50"]) is not None, m.zoom50_chosen(s.color)))
        check("the map's zoom: the words 50% look the same chosen or not; the chosen one is told by its colour (a game started anew shows 100%)",
              zooms, [(True, True), (True, True), (True, False)])
        z = MapFilm([dt.os.path.join("..", "worldboss", "main")], on_tap=[STAR("map_zoom100")], then=[[STAR("map_battle")]])
        z.reach_main = lambda: True
        z.main_for_icon = lambda gs: True
        check("... a map that opens at 100% is put to 50% by a tap on it before anything else",
              (z.enter(), [(round(x_), round(y_)) for x_, y_, _ in z.taps][-1], z.origin), (True, (170, 740), None))
        z = MapFilm([dt.os.path.join("..", "worldboss", "main")], on_tap=[STAR("map_battle")])
        z.reach_main = lambda: True
        z.main_for_icon = lambda gs: True
        z.origin = sm.ORIGIN_TL
        check("... a map that opens at 50% gets no tap on its zoom, and the view that was known is kept",
              (z.enter(), len(z.taps), z.origin), (True, 1, sm.ORIGIN_TL))
        z = MapFilm([dt.os.path.join("..", "worldboss", "main")], on_tap=[STAR("map_battle")] * 3 + [STAR("fog_popup"), STAR("fog_popup"), STAR("map_battle")])    # (it dims the map as the zoom is looked at)
        z.reach_main = lambda: True
        z.main_for_icon = lambda gs: True
        z.origin = sm.ORIGIN_TL
        check("... a map at 50% under something that dims it for a moment is not taken for another zoom: no tap on the zoom, the view kept",
              (z.enter(), len(z.taps), z.origin), (True, 1, sm.ORIGIN_TL))
    m.origin = sm.ORIGIN_TL
    x, y = m.spot(2, 2)
    s.show(STAR("corner_tl"))
    tl = m.measure(s.gray, (sm.ORIGIN_TL[0] + 6, sm.ORIGIN_TL[1] - 7))
    s.show(STAR("corner_br"))
    br_true = (sm.EDGE_BR[0] - sm.SIDE * sm.CELL, sm.EDGE_BR[1] - sm.SIDE * sm.CELL)
    br = m.measure(s.gray, (br_true[0] - 8, br_true[1] + 5))
    s.show(STAR("map_battle"))
    check("the grid: the first block's middle cell with the view at the top-left corner; a drag that came out some px off is measured by the grid's lines; "
          "a cell under fog is told from one that is open by its colour",
          (abs(x - 154.8) < 0.5 and abs(y - 193.3) < 0.5, max(abs(tl[0] - sm.ORIGIN_TL[0]), abs(tl[1] - sm.ORIGIN_TL[1])) < 1.5,
           max(abs(br[0] - br_true[0]), abs(br[1] - br_true[1])) < 1.5, m.fog(s.color, 150, 400), m.fog(s.color, 217, 556), m.fog(s.color, 290, 515)),
          (True, True, True, True, False, False))
    # (jx, 2026-12-31: in the bottom-right corner, all of it open, the view was believed five cells left of where it stood; no cell under fog
    # was there to say so, every block "could not be reached", and the visit ended before the blocks that were still fog were come to)
    if os.path.exists(os.path.join(PAGES, STAR("corner_br_open") + ".png")):
        fo = lambda page: (s.show(STAR(page)), m.frame_origin(s.color))[1]
        told = lambda got, want: all((g is None) == (w is None) and (g is None or abs(g - w) < 2.0) for g, w in zip(got, want))
        check("the frame's lines around the map say where the view is: both at a corner, one at an end, none under a popup or on another page",
              (told(fo("corner_tl"), sm.ORIGIN_TL), told(fo("corner_br"), br_true), told(fo("corner_br_open"), br_true),
               told(fo("map_battle"), (None, br_true[1])), fo("fog_popup"), fo("handbook_packs")),
              (True, True, True, True, (None, None), (None, None)))
        c = MapFilm([STAR("corner_br_open")])
        c.origin, moved = (-746.8, -532.6), []
        sm.drag = lambda *a: moved.append(a)
        at = c.bring(57, 47)
        came = (at is not None and max(abs(at[0] - (br_true[0] + 57.5 * sm.CELL)), abs(at[1] - (br_true[1] + 47.5 * sm.CELL))) < 1.5, len(moved),
                bool(max(abs(a - b) for a, b in zip(c.origin, br_true)) < 1.5), c.verified)
        c.origin, c.verified = (-746.8, -532.6), False
        got = c.pick(57, 47)
        sm.drag = dt.drag
        half = MapFilm([STAR("map_battle")])
        half.origin = (196.5 - 22.5 * sm.CELL, br_true[1] + 3 * sm.CELL)     # (five cells off across, where no line says so; three down, where one does)
        half.frame_view(half.shot())
        check("a view believed five cells from the map's end, with the frame in sight: put right by it with no drag, the block is taken where it stands, "
              "and with both lines in sight a block without fog is called open; one line puts its own axis right and bears nothing out",
              (came, got, len(moved), [round(half.origin[0] - (196.5 - 22.5 * sm.CELL), 1), bool(abs(half.origin[1] - br_true[1]) < 1.5)], half.verified, c.framed),
              ((True, 0, True, True), "open", 0, [0.0, True], False, 2))      # (put right twice: in the bring, and in the pick that began off again)
        kept = MapFilm([STAR("corner_br_open")])
        kept.origin, kept.verified = (-746.8, -532.6), True
        held = (kept.frame_view(kept.shot()), kept.origin, kept.verified, kept.framed)
        z6 = MapFilm([STAR("map_06")], zone="06")       # (another zone, its size measured on a visit: 40 x 50 here, off by what the measure may be)
        z6.cols, z6.rows = 40, 50
        z6.origin = (sm.ORIGIN_TL[0] - 3 * sm.CELL, sm.ORIGIN_TL[1])
        z6.frame_view(z6.shot())
        s.show(STAR("corner_br_open"))
        thin = s.color.copy()
        thin[int(430 * 2):int(650 * 2), int(385 * 2):int(400 * 2)] = thin[int(430 * 2):int(650 * 2), int(360 * 2):int(375 * 2)]   # (the upright line, half its stretch only)
        check("... a view that a cell's coordinates bore out is not given up for the frame; on a map whose size was measured the left and upper lines put "
              "the view right and bear nothing out, the right and lower ones are not gone by; a purple line that does not run all along its stretch is no "
              "line of the frame",
              (held, max(abs(a - b) for a, b in zip(z6.origin, sm.ORIGIN_TL)) < 1.5, z6.verified,
               (z6.show(STAR("corner_br_open")), z6.frame_origin(z6.color))[1], told(m.frame_origin(thin), (None, br_true[1]))),
              ((False, (-746.8, -532.6), True, 0), True, False, (None, None), True))
        o = MapFilm([STAR("map_battle")])
        fresh = list(o.blocks())
        o.plan["sent"][K5(6, 10)] = 1.0
        o.plan.setdefault("stuck", {})[K5(6, 9)] = 1.0
        late = list(o.blocks())
        check("a block no fleet was ever sent to comes before those that were sent to long ago, among each the nearest to our base first; one that was "
              "put off and never sent to keeps its place among the first",
              (fresh[0], len(late) == len(fresh), late[:2], late[-1]), ((6, 10), True, [(5, 10), (6, 9)], (6, 10)))
    m = MapFilm([STAR("corner_tl")], on_tap=[STAR("coord_7048_8537")], then=[[STAR("dispatch_far")], [STAR("map_tl_sent")]])
    m.origin = sm.ORIGIN_TL
    at = m.pick(2, 2)
    sent = at not in (None, "open") and m.send(at[0], at[1], 0, "the first block")
    check("the first block: its middle cell is tapped at its place, its coordinates are the ones meant, then 探索 and the first fleet's card; the fleet is seen under way",
          (sent, at[2], [(round(x), round(y)) for x, y, _ in m.taps]), (True, (2, 2), [(155, 193), (238, 193), (230, 236)]))
    m = MapFilm([STAR("corner_tl")], on_tap=[STAR("coord_7048_8537")], then=[[STAR("dispatch_busy")], [STAR("corner_tl")]])
    m.origin = sm.ORIGIN_TL
    at = m.pick(2, 2)
    check("... a fleet that is under way in 派遣舰队 gets no tap on its card: the list is closed", (m.send(at[0], at[1], 0, "the first block"), [(round(x), round(y)) for x, y, _ in m.taps][-1]), (False, (440, 100)))
    TRUE = (196.5 - 27.5 * sm.CELL, 534.5 - 51.5 * sm.CELL)          # (the view of the page map_battle: the cell (27, 51) at (196.5, 534.5))
    m = MapFilm([STAR("map_battle")], on_tap=[STAR("coord_7073_8586")], then=[[STAR("map_battle")], [STAR("coord_7073_8586")]])
    m.origin = (TRUE[0] - sm.CELL, TRUE[1])                           # (the view believed one cell further left than it is)
    got = m.pick(28, 51)
    check("a view that is a cell off: the coordinates under the tap are not the ones meant, no 探索 is tapped, and the view is put right by them; "
          "of the block, which is open in part, the fog cell nearest its middle is picked then",
          (got is not None and got[2], abs(m.origin[0] - TRUE[0]) < 0.01, [(round(x), round(y)) for x, y, _ in m.taps][::2], len(m.taps), m.verified),
          ((27, 51), True, [(196, 534), (196, 534)], 3, True))
    m = MapFilm([STAR("map_battle")])
    m.origin = TRUE
    s.show(STAR("map_battle"))
    check("a block's cells under fog, the nearest to its middle first: none of our base's block, all of one beside it, two columns of one that is open in part; "
          "cells under the page's buttons are not read (three columns of a block at the page's left)",
          (m.block_fog(s.color, 30, 51), len(m.block_fog(s.color, 24, 51)), m.block_fog(s.color, 24, 51)[0], sorted({c for c, r in m.block_fog(s.color, 28, 51)}),
           sorted({c for c, r in m.block_fog(s.color, 22, 51)})),
          ([], 25, (24, 51), [26, 27], [22, 23, 24]))
    wait, dt.FROM_WAIT = dt.FROM_WAIT, 0.3
    m = MapFilm([STAR("map_battle")], on_tap=[STAR("map_battle")])
    m.origin = TRUE
    got = m.pick(30, 51)
    check("a block without fog is called open only on a view that coordinates bore out since the last drag: else a fog cell in sight is asked, "
          "and with no answer the block is left for later, not written down",
          (got, m.plan["open"], len(m.taps)), ("unsure", {}, 1))
    m = MapFilm([STAR("map_battle")])
    m.origin, m.verified = TRUE, True
    check("... on a view that is borne out it is open, without a tap", (m.pick(30, 51), m.taps), ("open", []))
    dt.FROM_WAIT = wait
    f = Film([STAR("map_battle")], on_tap=[MAIN])
    check("the way to the main page from the new 星际探险 map (the old map's picture is found on it): its <, nothing of the old map's ways",
          (f.reach_main(), [(round(x), round(y)) for x, y, _ in f.taps]), (True, [(33, 821)]))
    f = Film([STAR("coord_7048_8537")], on_tap=[STAR("corner_tl")], then=[[MAIN]])
    check("... under a cell's popup (探索 on it) the map is tapped first; under the list of fleets, which this way does not know, nothing",
          (f.reach_main(), [(round(x), round(y)) for x, y, _ in f.taps], Film([STAR("dispatch_far")]).main_page(), ), (True, [(285, 382), (33, 821)], False))
    # (jx, 2026-12-30: a drag of 12 px at the map's right end was taken for a tap; the popup of the cell under it came up, and thirty taps
    # on that very cell, where popups used to be closed, left it open: the page of that moment)
    f = Film([STAR("popup_mid")], on_tap=[STAR("map_battle")], then=[[MAIN]])
    m = MapFilm([STAR("popup_mid")], on_tap=[STAR("map_battle")])
    h = MapFilm([STAR("popup_mid")])
    h.step_home(h.shot()[1])
    check("a popup whose cell lies where popups used to be closed by a tap: every way closes it by a tap well away from its own cell (the way to the main "
          "page, the map script before it reads the map, the map script's way home)",
          (f.reach_main(), [(round(x), round(y)) for x, y, _ in f.taps], m.plain_map() is not None, [(round(x), round(y)) for x, y, _ in m.taps],
           [(round(x), round(y)) for x, y, _ in h.taps], [round(v) for v in h.popup_cell(h.shot()[1])]),
          (True, [(285, 610), (33, 821)], True, [(285, 610)], [(285, 610)], [238, 420]))
    # (jx, 2026-12-30: 启明探索礼, 里程5千万礼包, came up over the map in the middle of a drag; the script did not know it and could not go home.
    # The user: such things differ from time to time, and are known by the 点券 mark on their price: a tap on the blank part closes them)
    f = Film([STAR("offer_explore")], on_tap=[STAR("map_battle")], then=[[MAIN]])
    m = MapFilm([STAR("offer_explore")], on_tap=[STAR("map_battle")])
    h = MapFilm([STAR("offer_explore")])
    h.step_home(h.shot()[1])
    c = MapFilm([STAR("offer_explore")])
    c.close_cell_popup(300, 300)
    check("a thing for sale over the map (the 点券 mark on its price: 启明探索礼) is closed by a tap on its 点击空白处关闭 (the blank part), never on its "
          "price, by every way: to the main page, before the map is read, the map script's way home; a cell's popup is not closed by a tap on the map while "
          "it lies there; no other page of 星际探险 is one",
          (f.reach_main(), [(round(x), round(y)) for x, y, _ in f.taps], m.plain_map() is not None, [(round(x), round(y)) for x, y, _ in m.taps],
           [(round(x), round(y)) for x, y, _ in h.taps], [(round(x), round(y)) for x, y, _ in c.taps],
           [m.offer(s.show(STAR(p))) for p in ("offer_explore", "map_battle", "popup_mid", "galaxy", "shop", "shop_buy", "shop_reward", "dispatch_far", "fog_popup")]),
          (True, [(248, 581), (33, 821)], True, [(248, 581)], [(248, 581)], [(248, 581)], [True] + [False] * 8))
    blank = cv2.imread(os.path.join(PAGES, STAR("offer_explore") + ".png"))
    blank[1130:1190, 300:700] = blank[1230:1290, 300:700]       # (the same thing without its 点击空白处关闭)
    MADE["offer_no_hint"] = blank
    m = MapFilm(["offer_no_hint"])
    m.step_home(m.shot()[1])
    a = MapFilm(["ad_package"])
    a.step_home(a.shot()[1])
    check("... one that does not say where its blank part is gets no tap from the map script (a prompt of the game's: left alone), nor on the way to the main "
          "page; the two that come over the main page carry the same mark and are not the map script's: no tap of its own on 特惠礼包, whose 我全都要 is "
          "where 启明探索礼 had nothing",
          ([(round(x), round(y)) for x, y, _ in m.taps], m.offer(m.shot()[1]), [s.sale_blank(s.show(p), (1, 2)) is not None for p in ("ad_package", "chess_offer", MAIN, GONE, RUN)],
           s.board_event(s.show("offer_no_hint")), s.board_event(s.show(os.path.join("..", "worldboss", "buy_confirm"))),
           a.offer(a.shot()[1]), [(round(x), round(y)) for x, y, _ in a.taps if 600 < y < 760]),
          ([], False, [True, True, False, False, False], None, None, False, []))
    m = MapFilm([STAR("map_tl_sent2")])
    m.origin = sm.ORIGIN_TL
    short = MapFilm([STAR("map_tl_sent2")])
    short.origin = (sm.ORIGIN_TL[0] - 2 * sm.CELL, sm.ORIGIN_TL[1])
    o = MapFilm([STAR("map_battle")])
    o.origin, o.verified, o.all_read, asked = (196.5 - 27.5 * sm.CELL, 534.5 - 51.5 * sm.CELL), True, (lambda col, row: False), []
    o.block_fog = lambda color, col, row: []
    def taken(col, row, exact=False):       # (the view as bring() leaves it: where it was; taken all the way when asked to)
        asked.append(exact)
        if exact:
            o.origin = (sm.PREFER[0] - (col + 0.5) * sm.CELL, sm.EDGE_BR[1] - sm.SIDE * sm.CELL)
        return o.spot(col, row)
    o.bring = taken
    away = o.in_place(30, 51)
    never = MapFilm([STAR("map_battle")])
    never.origin, never.verified, never.all_read = o.origin, True, (lambda col, row: False)
    never.block_fog = lambda color, col, row: []
    never.bring = lambda col, row, exact=False: never.spot(col, row)
    check("a block is called open only when all of it was read, or the view is as far as the map's edge lets it (the top row under the page's bar is never "
          "read; with the view two cells short of the left end a block's first column would not be): a block without fog of which a part was not read is "
          "looked at once more with the view taken all the way",
          (m.all_read(2, 2), m.all_read(2, 12), short.all_read(2, 12), away, o.pick(30, 51), asked, o.taps, o.in_place(30, 51), never.pick(30, 51)),
          (False, True, False, False, "open", [False, True], [], True, "unsure"))
    # (jx, 2026-12-30: above our base a drag went wrong more often than not, and each try to bring a block to the usual place undid the
    # view that a cell's coordinates had just borne out)
    m = MapFilm([STAR("map_battle")])
    m.origin, m.verified = (196.5 - 27.5 * sm.CELL, 534.5 - 51.5 * sm.CELL), True
    stay = m.bring(32, 46)
    m.verified = False
    drags = []
    sm.drag = lambda *a: drags.append(a)
    m.bring(32, 46)
    sm.drag = dt.drag
    rest = MapFilm([STAR("corner_tl"), STAR("corner_tl")]).settled() is not None
    still = MapFilm([STAR("corner_tl"), STAR("map_battle"), STAR("map_all_away"), STAR("map_all_away")])
    came = still.settled()
    edge = MapFilm([STAR("map_battle")])
    edge.origin, edge.verified = (196.5 - 27.5 * sm.CELL, 534.5 - 51.5 * sm.CELL), True
    check("on a view that coordinates bore out, a block whose cells can all be read and tapped where they are gets no drag for the sake of the usual "
          "place (not one with a column too far right for its 探索); after a drag the map is looked at until it rests (two looks with the grid's lines at "
          "the same place and the same picture)",
          (stay is not None and [round(v) for v in stay], len(drags) > 0, rest, came is not None, len(still.pages),
           edge.all_tappable(32, 46), edge.all_tappable(33, 46), edge.near_enough(*edge.spot(33, 46))),
          ([300, 431], True, True, True, 1, True, False, True))
    # (jx, 2026-12-30: after the view was put right by a cell's coordinates alone it stayed off by a part of a cell; the next cell's 探索 then
    # stood 9 px off its place and counted as "no 探索")
    m = MapFilm([STAR("coord_7048_8537")])
    m.origin = (sm.ORIGIN_TL[0] + 9.0, sm.ORIGIN_TL[1] - 7.0)        # (the view believed 9 px to the right and 7 px up of where it is)
    at = m.read_cell(2, 2)
    p = MapFilm([STAR("corner_tl")], on_tap=[STAR("coord_7048_8537")])
    p.origin = (sm.ORIGIN_TL[0] + 9.0, sm.ORIGIN_TL[1] - 7.0)
    p.plain_map()
    p.read_cell(2, 2)
    check("a tap that falls off a cell's middle (the view off by a part of a cell): the popup's own cell is found by its 探索, its coordinates are "
          "read there, and the view is put right by what it was off by; the capture of the plain map stays the one to choose a fog cell from",
          (at is not None and at != "blank" and [round(v) for v in at], [round(v, 1) for v in m.origin], m.verified, len(m.taps),
           p.plain_origin == p.origin, [round(v) for v in p.away_spot(155, 193)] != [285, 383]),
          ([155, 193], [103.2, 141.2], True, 1, True, True))
    # (jx, 2026-12-30: around our base, where the open cells are full of things, whole drags were lost: the view 8 and 4 rows off)
    m = MapFilm([STAR("map_base")])
    s.show(STAR("map_base")); base = s.color
    s.show(STAR("map_06")); fog = s.color
    ends = [m.drag_ends(fog, 0, -155.4), m.drag_ends(fog, 1, 155.4), m.drag_ends(fog, 1, -155.4), m.drag_ends(fog, 0, -155.4, used={(245.0, 420.0)}), m.drag_ends(fog, 0, 331.6)]
    h = int(12 * 2)
    def plain(color, a):
        return float(color[int(a[1] * 2) - h:int(a[1] * 2) + h, int(a[0] * 2) - h:int(a[0] * 2) + h, :3].reshape(-1, 3).astype(float).std(0).max()) < sm.PLAIN_STD
    s.show(STAR("map_all_away")); things = s.color
    thing = cv2.imread(os.path.join(PAGES, STAR("map_all_away") + ".png"))
    thing[840 - 60:840 + 60, 490 - 60:490 + 60] = thing[324 - 60:324 + 60, 366 - 60:366 + 60]     # (a chest of the top rows put where drags begin)
    MADE["map_thing"] = thing
    s.show("map_thing"); busy = s.color
    check("a drag of the map begins on a spot with nothing on it and has room for all of its way on the map; after a drag that was not taken another "
          "spot is used; a move longer than any spot has room for begins at the page's far side; with a thing where drags used to begin, the next spot",
          ([(round(a[0]), round(a[1]), round(b[0]), round(b[1])) for a, b in ends], plain(things, (245.0, 420.0)), plain(things, (183.0, 162.0)),
           all(sm.CLEAR[0] <= b[0] <= sm.CLEAR[2] and sm.CLEAR[1] <= b[1] <= sm.CLEAR[3] for _, b in ends[:4]),
           [round(v) for v in m.drag_ends(busy, 0, -100.0)[0]], [round(v) for v in m.drag_ends(base, 0, -100.0)[0]],
           [round(v) for v in m.drag_ends(busy, 0, -100.0, used={(205.0, 540.0)})[0]],
           [round(v) for v in m.drag_ends(fog, 0, -100.0, used=set(sm.DRAG_STARTS))[0]]),
          ([(245, 420, 90, 420), (245, 420, 245, 575), (245, 420, 245, 265), (300, 330, 145, 330), (94, 420, 426, 420)], True, False, True, [205, 540], [245, 420],
           [300, 330], [245, 420]))
    # (jx, 2026-12-30 22:48: "The map does not move under four drags in a row" for three blocks one after the other, and the visit ended)
    g = MapFilm([STAR("map_all_away")])
    g.origin = sm.ORIGIN_TL
    first = g.drag_ends(busy, 0, -100.0)[0]
    second = g.drag_ends(busy, 0, -100.0, used={first})[0]
    cell = [(first[i] - g.origin[i]) / sm.CELL - 0.5 for i in (0, 1)]
    inner = lambda a: float(busy[int(a[1] * 2) - 14:int(a[1] * 2) + 14, int(a[0] * 2) - 14:int(a[0] * 2) + 14, :3].reshape(-1, 3).astype(float).std(0).max()) < sm.PLAIN_STD
    g.origin = (260.0, 300.0)                 # (the map's corner in the page's middle: the nearest cell's middle is beyond its frame)
    flat = busy * 0 + 30                      # (a page of one colour: every cell is free)
    edge = g.drag_ends(flat, 1, 100.0)[0]
    g.origin = sm.ORIGIN_TL
    check("with the view known a drag begins in the middle of a cell with nothing in it, the nearest to the page's middle with room for the drag (six "
          "fixed spots are few where most cells hold a thing); after a drag that was not taken, more than three cells from where that one began; "
          "never beyond the map's frame",
          (max(abs(v - round(v)) for v in cell) < 0.01, inner(first), inner(second), abs(first[0] - 245) < 3 * sm.CELL and abs(first[1] - 420) < 3 * sm.CELL,
           max(abs(first[0] - second[0]), abs(first[1] - second[1])) > 3.5 * sm.CELL, first[0] - 100.0 >= sm.CLEAR[0],
           [round((edge[0] - 260.0) / sm.CELL - 0.5, 2), round((edge[1] - 300.0) / sm.CELL - 0.5, 2)]),
          (True, True, True, True, True, True, [0.0, 5.0]))
    TRUE = (196.5 - 27.5 * sm.CELL, 534.5 - 51.5 * sm.CELL)          # (the view of the page map_battle: the cell (27, 51) at (196.5, 534.5))
    drags, asks = [], []
    sm.drag = lambda *a: drags.append(a)
    b = MapFilm([STAR("map_battle")])
    OFF = (TRUE[0] + 8 * sm.CELL, TRUE[1])    # (the view believed eight columns right of where it is; the page shows the frame's lower line
    b.origin = OFF                            # only, which says nothing across: a line in sight would put the view right before any drag)
    def put_right(color, skip=()):
        asks.append(len(drags))
        b.origin, b.verified = TRUE, True
        return "moved"
    b.bear_out = put_right
    got = b.bring(27, 51)
    n = MapFilm([STAR("map_battle")])
    n.origin = OFF
    held = []
    n.bear_out = lambda color, skip=(): held.append(len(drags)) or True
    before = len(drags)
    none = n.bring(27, 51)
    made, spots = len(drags) - before, len({(round(a[0]), round(a[1])) for a in drags[before:]})
    u = MapFilm([STAR("map_battle")])
    u.origin = OFF
    u.bear_out = lambda color, skip=(): setattr(u, "origin", TRUE) or False      # (the line was not read, and the game moved the map for the popup)
    unread = u.bring(27, 51)
    o = MapFilm([STAR("map_battle")])
    o.origin = OFF
    o.bear_out = lambda color, skip=(): setattr(o, "plain_map", lambda: None) or True     # (the tap that asked opened a page of its own)
    other = (o.bring(27, 51), o.bring_why)
    sm.drag = dt.drag
    check("two drags in a row that the map did not make: a cell's coordinates are asked, once; with the view put right by them the block is where "
          "it can be tapped, and no further drag is made; with the view as it was believed two more are tried from other spots, then the block is "
          "given up (the page is kept); a map that the asking itself moved is a new view also when the cell's line was not read; a page that the "
          "asking tap brought is no fault of the block",
          (asks, got is not None and [round(v) for v in got], made, [h - before for h in held], none, n.bring_why, spots,
           unread is not None and [round(v) for v in unread], other),
          ([2], [196, 534], 4, [2], None, "reach", 4, [196, 534], (None, "view")))
    # (jx, 2026-12-30 20:30, the cause of an evening's trouble above our base: the game itself moves the map when a cell's popup opens, so
    # that the cell stands no higher than y 347.5 and no further right than x 362; the script did not know, and its view was 8 to 13 rows off)
    TRUE = (196.5 - 27.5 * sm.CELL, 534.5 - 51.5 * sm.CELL)
    m = MapFilm([STAR("popup_panned")])                   # (the page kept on the phone: the cell 7069,8569 with its popup, on the line)
    cell = m.popup_cell(m.shot()[1])
    m.origin = (cell[0] - 23.5 * sm.CELL, cell[1] - 63.5 - 34.5 * sm.CELL)     # (the cell is tapped 63.5 px higher than the page shows it)
    believed = m.origin
    at = m.read_cell(23, 34)
    far = MapFilm([STAR("coord_7073_8586")])
    far.origin = (TRUE[0], TRUE[1] - 63.5)               # (a popup 63.5 px under the tap, and not on the game's line: not the tapped cell's)
    other = far.read_cell(27, 51)
    mid = MapFilm([STAR("map_battle")])
    mid.origin = TRUE
    top = MapFilm([STAR("corner_tl")])
    top.origin = sm.ORIGIN_TL
    s.show(STAR("map_battle"))
    high = mid.fog_in_sight(s.color)
    check("the game moves the map for a popup that would not fit: a cell tapped higher than it may stand is found where it stands with its popup open, "
          "and the view is moved with it; cells are tapped where nothing moves (below y 348, left of x 362), but at the map's own top and right ends, "
          "where it cannot move",
          (at is not None and at != "blank" and [round(v) for v in at], [round(m.origin[0] - believed[0], 1), round(m.origin[1] - believed[1], 1)], m.verified,
           [mid.pan_free(200, 300), mid.pan_free(200, 360), mid.pan_free(380, 450), top.pan_free(200, 200)],
           high is not None and mid.spot(*high)[1] >= sm.PAN_TOP, sm.SAFE[1] - 2 * sm.CELL >= sm.PAN_TOP, other,
           [mid.own_popup((200.0, 347.5), 200.0, 284.0), mid.own_popup((200.0, 347.5), 212.0, 284.0), mid.own_popup((362.0, 450.0), 400.0, 450.0),
            mid.own_popup((200.0, 460.0), 200.0, 450.0), mid.own_popup((200.0, 470.0), 200.0, 450.0)]),
          ([round(cell[0]), round(cell[1])], [0.0, 63.5], True, [False, True, False, True], True, True, "blank", [True, False, True, True, False]))
    g = MapFilm([STAR("dispatch_far")])
    g.origin = TRUE
    check("... a pick on a page that is not the plain map says so: no fault of the block", g.pick(30, 51), "page")
    # (jx, 2026-12-30 21:41: ten tries of one pick each bore the view out by another cell, and each next try dragged the map anew)
    w = MapFilm([STAR("map_battle")])
    w.origin, calls = (196.5 - 27.5 * sm.CELL, 534.5 - 51.5 * sm.CELL), []
    def drags_each_time(col, row, exact=False):
        calls.append(exact)
        w.verified = False                  # (as after a drag)
        return w.spot(col, row)
    w.bring = drags_each_time
    w.block_fog = lambda color, col, row: []
    def borne(color, skip=()):              # (as read_cell leaves it: the view put right by a fraction of a pixel, and borne out)
        w.origin, w.verified = (w.origin[0] + 0.3, w.origin[1] - 0.2), True
        return True
    w.bear_out = borne
    w.all_read = lambda col, row: True
    check("a view that another cell has just borne out is not dragged again in the same pick: the block is looked at as it stands; a correction of "
          "a fraction of a pixel is no new view",
          (w.pick(30, 51), calls), ("open", [False]))
    # (jx, 2026-12-30 evening: above our base a block could not be reached in try after try, and was the first one tried again on every visit)
    m = MapFilm([STAR("map_tl_sent2")])
    m.origin, m.verified = sm.ORIGIN_TL, True
    answers = iter([None, "open"])
    m.pick = lambda col, row: next(answers)
    m.plan = {"sent": {}, "open": {K5(a, b): time.time() for a in range(12) for b in range(12) if (a, b) not in ((6, 10), (5, 10))}}
    came = m.round()
    n = MapFilm([STAR("map_tl_sent2")])
    n.origin, n.verified = sm.ORIGIN_TL, True
    n.pick = lambda col, row: None
    n.plan = {"sent": {}, "open": {K5(a, b): time.time() for a in range(12) for b in range(12) if (a, b) not in ((6, 10), (5, 10), (6, 9), (5, 9))}}
    check("a block that could not be brought into view or picked is put off for half an hour, like one whose cells give no 探索, once a block after it "
          "was reached: the visit after this one does not begin with it again. Three in a row are no fault of theirs: the visit ends, none is put off, "
          "and the view they have in common is not kept (the next visit begins at the corner)",
          (came, sorted(m.plan.get("stuck", {})), K5(5, 10) in m.plan["open"], m.origin is not None, n.round(), n.plan.get("stuck", {}), n.origin),
          ("none", [K5(6, 10)], True, True, "none", {}, None))
    g = MapFilm([STAR("map_tl_sent2")])
    g.origin, g.verified = sm.ORIGIN_TL, True
    g.in_clear = lambda x, y, button=False: True
    ring = [(c, r) for c in range(30, 35) for r in range(50, 55) if max(abs(c - 32), abs(r - 52)) == 2]
    shapes = []
    for fog in (ring, ring[:12], ring[:8], ring + [(32, 51)], []):
        g.block_fog = lambda color, col, row, fog=fog: list(fog)
        shapes.append(g.opened_less(None, 32, 52))
    three = MapFilm([STAR("map_tl_sent2")], pattern="3x3-2")
    three.origin = sm.ORIGIN_TL
    three.in_clear = lambda x, y, button=False: True
    three.block_fog = lambda color, col, row: []
    check("a block that shows what an exploration leaves that opens less than the run's kind says: all its inner cells open and its outer ones fog (three "
          "quarters of them will do; with half of them, or with an inner cell under fog, it is another player's work or an exploration still to come); a "
          "block that is open is none", (shapes, three.opened_less(None, 16, 6)), ([True, True, False, False, False], False))
    long_ago = time.time() - sm.RESEND - 5
    def misfit_map(left, misfits=None):
        f = MapFilm([STAR("map_tl_sent2")])
        f.origin, f.verified, f.misfits = sm.ORIGIN_TL, True, dict(misfits or {})
        f.plan = {"sent": {K5(*ab): long_ago for ab in left}, "open": {K5(a, b): time.time() for a in range(12) for b in range(12) if (a, b) not in left}}
        f.pick = lambda col, row: (200.0, 300.0, (col - 2, row))        # (a cell of the block's outer ones is what is left under fog)
        f.opened_less = lambda color, col, row: True
        f.closed, f.gone = [], []
        f.close_cell_popup = lambda x, y: f.closed.append((x, y))
        f.send = lambda *a, **k: f.gone.append(a) or True
        return f
    g = misfit_map(((6, 10), (5, 10), (6, 9)))
    came = g.round()
    lone = misfit_map(((6, 10),), {K5(6, 10): time.time() - sm.STUCK_TRUST - 5})
    check("... in a round: a fleet was sent to a block's middle and only its inner cells are open. The first such block is left alone for a while, the "
          "second ends the run, and no fleet went to either (5x5 on a map where an exploration opens 3x3 would fill every block cell by cell: the kind is "
          "the user's pick, and the base may have moved with the run on); one that is still the only one when its time is up is opened as any other",
          (came, "开图 5x5 does not fit" in (g.blocked or ""), g.gone, len(g.closed), sorted(g.plan.get("stuck", {})), len(g.misfits),
           lone.round(), len(lone.gone), lone.blocked),
          ("blocked", True, [], 2, [K5(6, 10)], 2, "sent", 1, None))
    # 探索手册 (the user, 2026-12-30: "探索手册如果有可以领取的奖励及时领取"): 领取 where 未达成 was, a gift page after each, the next mark of the
    # same task may be claimable again; 补给礼包 has packs for 点券 (never tapped) and 纪元卡's daily gift
    m = MapFilm([STAR("map_all_away")], on_tap=[STAR("handbook_claim")],
                then=[[STAR("handbook_gift")], [STAR("handbook")], [STAR("handbook_packs")], [STAR("map_base")]])
    taken = m.claim_book()
    n = MapFilm([STAR("map_all_away")], on_tap=[STAR("handbook_claim")], then=[[STAR("handbook_claim")], [STAR("handbook_packs")], [STAR("map_base")]])
    none = (n.claim_book(), [w.split(" (")[0] for _, _, w in n.taps])
    s.show(STAR("handbook")); tabs1 = [m.book_tab(s.color, x) for x, _ in sm.SM["book_tabs"]]
    s.show(STAR("handbook_packs")); tabs3 = [m.book_tab(s.color, x) for x, _ in sm.SM["book_tabs"]]
    s.show(STAR("map_all_away")); dot = m.book_dot(s.color)
    s.show(STAR("map_base")); no_dot = m.book_dot(s.color)
    quiet = MapFilm([STAR("map_base")])
    quiet.book_after, quiet.book_due = 0.0, time.monotonic() + 600
    quiet.maybe_book()
    h = MapFilm([STAR("handbook_packs")])
    h.step_home(h.shot()[1])
    check("探索手册: a task that is reached is claimed by its 领取, the gift page closed; nothing else is tapped there, and on 补给礼包, with its packs for "
          "点券, nothing at all when 纪元卡's gift is taken; the handbook is closed by its 点击空白处关闭. Its button's red dot says when to look; "
          "without it, and before the time is up, no look. On a way home the handbook is closed",
          (taken, [w.split(" (")[0] for _, _, w in m.taps], [(round(x), round(y)) for x, y, _ in m.taps][1], dot, no_dot, quiet.taps,
           [m.book_open(s.show(STAR(p))) for p in ("handbook", "handbook_claim", "handbook_gift", "handbook_packs", "map_base")],
           len(m.lit("ZZsBookClaim", s.show(STAR("handbook_claim")))), len(m.lit("ZZsBookClaim", s.show(STAR("handbook_gift")))),
           len(m.lit("ZZsBookClaim", s.show(STAR("handbook_packs")))), [(round(x), round(y)) for x, y, _ in h.taps]),
          (1, ["探索手册", "领取", "点击任意处继续", "补给礼包", "点击空白处关闭"], (380, 306), True, False, [],
           [True, True, False, True, False], 2, 0, 0, [(248, 810)]))
    c = MapFilm([STAR("map_all_away")], on_tap=[STAR("handbook")], then=[[STAR("handbook_packs")], [STAR("handbook_packs"), STAR("map_base")]])
    c.claim_book()
    pm = MapFilm([STAR("handbook_packs")], on_tap=[STAR("handbook_packs"), STAR("map_base")])
    seen = pm.plain_map()
    hm = MapFilm([STAR("handbook_claim")], on_tap=[STAR("handbook_claim"), STAR("map_base")])
    hm.step_home(hm.shot()[1])
    check("... the handbook is closed by one tap on its 点击空白处关闭, and the map page is waited for: the place is not tapped again while it fades "
          "(the same spot is 商店 of the map's bar once it is gone), by the claims, before the map is read and on a way home alike; its 补给礼包, "
          "with prices for 点券, is not taken for a thing for sale",
          ([w.split(" (")[0] for _, _, w in c.taps].count("点击空白处关闭"), seen is not None, [w.split(" (")[0] for _, _, w in pm.taps],
           [w.split(" (")[0] for _, _, w in hm.taps], [c.offer(s.show(STAR(p))) for p in ("handbook_packs", "handbook_gift", "offer_explore")]),
          (1, True, ["点击空白处关闭"], ["点击空白处关闭"], [False, False, True]))
    check("... a 领取 counts when its gift page came: one that brings none is not tapped again, and nothing is counted; a tab is tapped only when it is "
          "not the chosen one (told by its orange button)",
          (none, tabs1, tabs3), ((0, ["探索手册", "领取", "补给礼包", "点击空白处关闭"]), [True, False], [False, True]))
    # (jx, 2026-12-30: a cell that looked like fog gave no 探索, five taps a visit, half a minute each time)
    m = MapFilm([STAR("map_tl_sent2")])
    m.origin, m.verified = sm.ORIGIN_TL, True
    got = m.pick(7, 12)
    cells = [what for _, _, what in m.taps]
    key = K5(1, 2)
    m.plan = {"sent": {}, "open": {}}
    before = (1, 2) in list(m.blocks())
    m.plan["stuck"] = {key: time.time()}
    later = dict(m.plan, stuck={key: time.time() - sm.STUCK_TRUST - 5})
    skipped = (1, 2) in list(m.blocks())
    m.plan = later
    u = MapFilm([STAR("map_tl_sent2")])
    u.origin = sm.ORIGIN_TL
    u.frame_view = lambda seen: False       # (as on a view with the frame out of sight: at this corner both its lines bear the view out)
    unsure = u.pick(7, 12)
    block = {(c, r) for c in range(5, 10) for r in range(10, 15)}
    asked = [w for _, _, w in u.taps][3:]
    d = MapFilm([STAR("map_tl_sent2")])
    d.plan = {"sent": {}, "open": {K5(a, b): time.time() for a in range(12) for b in range(12) if (a, b) != (1, 2)}, "stuck": {K5(1, 2): time.time()}}
    put_off = (d.round(), d.round_idle > 0)
    d.plan["open"][K5(1, 2)] = time.time()
    d.plan["stuck"]["3:33,1"] = time.time()                 # (a block of another kind's layout that was put off: none of this run's)
    check("a block whose cells look like fog but give no 探索 (a fleet's picture passing, a building of ours in the fog): another cell of the block is "
          "tried after one that gave none, three in all, no cell twice; then the block is left alone for half an hour and looked at again after that. "
          "On a view that nothing bore out (no cell's coordinates, no frame in sight) a cell outside the block is asked first (not one of its own), "
          "and without an answer nothing is said of the block. "
          "Blocks that are only put off do not end the run as done; one of another kind's layout, left in the zone's plan, is none of this run's",
          (got, len(cells), len(set(cells)), before, skipped, (1, 2) in list(m.blocks()), unsure, len(asked),
           all(f"({sm.X0 + c}, {sm.Y0 + r})" not in w for w in asked for c, r in block), put_off, d.round()),
          ("stuck", 3, 3, True, False, True, "unsure", 1, True, ("none", True), "done"))
    e = MapFilm([MAIN], on_tap=[STAR("map_battle")])
    e.origin, e.verified = (-300.0, -200.0), True
    back = (e.enter(), e.origin, e.verified)
    z = MapFilm([MAIN], on_tap=[STAR("map_06")], then=[[STAR("galaxy")], [STAR("map_battle")]])
    z.origin, z.verified = (-300.0, -200.0), True
    check("back on the map after a look at the dice the view's origin is kept, not borne out (the first cell read says whether it holds): no way to "
          "the corner on every visit; when the zone's map had to be opened anew nothing is known of the view",
          (back, z.enter(), z.origin, z.verified), ((True, (-300.0, -200.0), False), True, None, False))
    # (jx, 2026-12-30 21:53: a tap on a fleet's card that the game did not take ended the whole run)
    m = MapFilm([STAR("coord_7048_8537")], on_tap=[STAR("dispatch_far")], then=[[STAR("dispatch_far")], [STAR("map_tl_sent")]])
    m.origin = sm.ORIGIN_TL
    went = m.send(154.8, 193.3, 0, "a block")
    n = MapFilm([STAR("coord_7048_8537")], on_tap=[STAR("dispatch_far")], then=[[STAR("dispatch_far")], [STAR("dispatch_far")], [STAR("dispatch_far")], [STAR("coord_7048_8537")]])
    n.origin = sm.ORIGIN_TL
    lost = n.send(154.8, 193.3, 0, "a block")
    check("a tap on a fleet's card that the game does not take (the list stays as it was) is made again, three times in all; when none is taken the "
          "list is closed and the run goes on with the other fleets: nothing the script does not know has come up",
          (went, [w.split(" (")[0] for _, _, w in m.taps], lost, n.blocked, [w.split(" (")[0] for _, _, w in n.taps][-2:], n.card_misses),
          (True, ["探索", "fleet 1", "fleet 1"], False, None, ["above 派遣舰队", "the map"], 1))
    b = MapFilm([STAR("coord_7048_8537")], on_tap=[STAR("dispatch_far")],
                then=[[STAR("buy_actions")], [STAR("buy_gift")], [STAR("coord_7048_8537")], [STAR("dispatch_far")], [STAR("map_tl_sent")]])
    b.origin = sm.ORIGIN_TL
    bought = b.send(154.8, 193.3, 0, "a block")
    k = MapFilm([STAR("coord_7048_8537")], on_tap=[STAR("dispatch_far")], then=[[STAR("dispatch_far")], [STAR("dispatch_far")], [STAR("dispatch_far")], [STAR("coord_7048_8537")]])
    k.origin, k.card_misses = sm.ORIGIN_TL, sm.CARD_MISSES - 1
    k.send(154.8, 193.3, 0, "a block")
    u = MapFilm([STAR("map_tl_sent2")])
    u.origin, u.verified = (-300.0, -200.0), False
    u.pick = lambda col, row: "unsure"
    u.plan = {"sent": {}, "open": {K5(a, b): time.time() for a in range(12) for b in range(12) if (a, b) != (6, 10)}}
    u.round()
    check("... with the game's prompt over the list the card is not tapped again (the prompt is answered); cards that take no tap, fleet after fleet, "
          "end the run; a kept view that no cell could bear out on a whole visit is dropped, for the corner next time",
          (bought, [w.split(" (")[0] for _, _, w in b.taps].count("fleet 1"), k.blocked is not None, u.origin), (True, 2, True, None))
    # (jx, 2026-12-30: with no 星际指令 left the game asks 是否花费150幻想币购买星际指令×5?; the user's rule from the start: bought for 幻想币.
    # 确定 -> 恭喜获得 星际指令×5 -> the cell's popup is still open under it -> 探索 and the card again)
    m = MapFilm([STAR("coord_7048_8537")], on_tap=[STAR("dispatch_far")],
                then=[[STAR("buy_actions")], [STAR("buy_gift")], [STAR("coord_7048_8537")], [STAR("dispatch_far")], [STAR("map_tl_sent")]])
    m.origin = sm.ORIGIN_TL
    went = m.send(154.8, 193.3, 0, "a block")
    h = MapFilm([STAR("buy_actions")])
    h.step_home(h.shot()[1])
    f = Film([STAR("buy_actions")], on_tap=[STAR("popup_mid")], then=[[STAR("map_battle")], [MAIN]])
    check("a dispatch with no 星际指令 left: the game's prompt is answered by 确定 (five for 150 幻想币), the gift page is closed, and the fleet is sent again "
          "from the cell's popup; on a way home the prompt is answered by 取消, and a popup under a prompt is not taken for one to close by a tap on the map",
          (went, m.buys, [what.split(" (")[0] for _, _, what in m.taps], [(round(x), round(y)) for x, y, _ in m.taps][2], m.buy_ask(s.show(STAR("buy_actions"))),
           [m.buy_ask(s.show(STAR(p))) for p in ("buy_gift", "popup_mid", "offer_explore", "shop_buy", "map_battle")],
           [(round(x), round(y)) for x, y, _ in h.taps], h.popup_cell(s.show(STAR("buy_actions"))), h.popup_cell(s.show(STAR("buy_gift"))),
           f.reach_main(), [(round(x), round(y)) for x, y, _ in f.taps][0]),
          (True, 1, ["探索", "fleet 1", "确定", "点击任意处继续", "探索", "fleet 1"], (353, 551), True, [False] * 5, [(143, 551)], None, None, True, (143, 551)))
    other = cv2.imread(os.path.join(PAGES, STAR("buy_actions") + ".png"))
    x0, y0 = int(244.0 * 2 - 504 / 2), int(410.0 * 2 - 36 / 2)
    other[y0:y0 + 36, x0 + 145:x0 + 160] = other[y0:y0 + 36, x0 + 162:x0 + 177]      # (150 -> 100: the 0 where the 5 was)
    MADE["buy_other_price"] = other
    m = MapFilm([STAR("coord_7048_8537")], on_tap=[STAR("dispatch_far")], then=[["buy_other_price"]])
    m.origin = sm.ORIGIN_TL
    went = m.send(154.8, 193.3, 0, "a block")
    g = s.show("buy_other_price")
    r = MapFilm([STAR("buy_gift")])
    check("... only those very words: with another price in the line (one digit) the prompt is still known, for 取消 on a way home, but 确定 is not tapped; "
          "the page is then one the script leaves as it is, as is a gift page that stays",
          (went, m.buys, [what.split(" (")[0] for _, _, what in m.taps], m.blocked is not None, m.buy_ask(g), m.buy_ask(g, exact=True),
           m.buy_ask(s.show(STAR("buy_actions")), exact=True), m.unknown_page(s.show(STAR("buy_actions"))), m.unknown_page(s.show(STAR("popup_mid"))),
           m.unknown_page(s.show(STAR("map_battle"))), m.unknown_page(s.show(STAR("handbook")))),
          (False, 0, ["探索", "fleet 1"], True, True, False, True, False, False, False, True))
    f = Film([STAR("buy_gift")], on_tap=[STAR("popup_mid")], then=[[STAR("map_battle")], [MAIN]])
    check("... the gift page of that purchase, left over the map by a run that was stopped there (no way to the main page knew it, and the map script could "
          "not start): a tap under its 点击任意处继续, then the popup under it, then the map's <",
          (f.reach_main(), [what.split(" (")[0] for _, _, what in f.taps], len(f.taps)), (True, ["点击任意处继续", "the map", "<"], 3))
    # (jx, 2026-12-30: at the map's right end the page's side button 任务榜 lies over the right part of a cell's 探索: the cell 7103,8542)
    m = MapFilm([STAR("popup_edge")])
    g = m.shot()[1]
    check("a cell at the map's right end, its 探索 half under a button of the page's side: known by the left half, the popup's cell found by it, and 探索 "
          "tapped on its left part; elsewhere 探索 is tapped in its middle, and half a picture is not looked for",
          (m.at_place("ZZsExplore", g, (347.7 + 83.5, 296.0), slack=8.0) is None, m.explore_shown(g, 347.7, 296.5), [round(v) for v in m.popup_cell(g)],
           [round(v) for v in m.explore_spot(347.7, 296.5)], [round(v) for v in m.explore_spot(155.0, 193.3)], m.explore_shown(g, 155.0, 193.3),
           sm.read_coords(m.color, 347.7, 296.5, sheet)),
          (True, True, [348, 296], [417, 296], [238, 193], False, (7103, 8542)))
    m = MapFilm([STAR("corner_tl")])
    m.origin = sm.ORIGIN_TL
    m.plain_map()
    spot = m.away_spot(155, 193)
    far = m.away_spot(155, 193, clear=sm.THING_CLEAR)
    m.origin = (sm.ORIGIN_TL[0] - 62.0, sm.ORIGIN_TL[1])
    check("... with a capture of the plain map at hand the tap goes to the middle of a cell under fog with fog all around (a thing in an open cell would "
          "open at a tap), well away from the popup; not by a capture of another view",
          ([round(v) for v in spot], m.fog(m.plain_color, *spot), abs(spot[1] - 193) >= 4 * sm.CELL, [round(v) for v in m.away_spot(155, 193)]),
          ([279, 380], True, True, [285, 383]))
    check("... and farther away for a thing's popup, whose picture covers cells of its own under the mark (a 超大 mine: eight cells a side)",
          (m.fog(m.plain_color, *far), abs(far[1] - 193) >= sm.THING_CLEAR * sm.CELL), (True, True))
    C = sm.CELL
    moves = [sm.next_move(d * C, near, nudged) for d, near, nudged in ((-46, False, False), (-8.49, False, False), (-0.99, True, False), (-0.99, False, False),
                                                                        (-0.99, False, True), (0.4, False, False), (5, False, False), (2.5, False, False), (-7.6, False, False))]
    check("no drag is too short to be one (12 px were taken for a tap): the long drags first, what is left shared by the last two, a short way left alone when "
          "the cell can be tapped where it is, else gone back on once",
          [(None if mv is None else round(mv / C, 2), n) for mv, n in moves],
          [(-7.5, False), (-3.6, False), (None, False), (3.5, True), (None, True), (None, False), (4.6, False), (2.5, False), (-3.6, False)])
    pos, way = 0.0, []
    while len(way) < 12:
        mv, _ = sm.next_move(-46 * C - pos, False, False)
        if mv is None or abs(mv) < sm.MIN_DRAG - 0.4 * C - 0.01:
            break
        way.append(round(mv / C, 2)); pos += mv
    check("... the whole way from one end of the map to the other: every drag long enough, the view within a part of a cell of where it should be",
          (min(abs(v) for v in way) >= 2.1, abs(-46 * C - pos) < 0.45 * C, len(way)), (True, True, 7))
    m = MapFilm([STAR("corner_tl")], on_tap=[STAR("coord_7048_8537")], then=[[STAR("dispatch_far")], [STAR("corner_tl")]])
    m.origin, m.dry_run = sm.ORIGIN_TL, True
    at = m.pick(2, 2)
    check("... a dry run opens 派遣舰队 and closes it: no card is tapped", (m.send(at[0], at[1], 0, "the first block"), (230, 236) in [(round(x), round(y)) for x, y, _ in m.taps]), (False, False))
    m = MapFilm([MAIN])
    check("the dice go first: a dice run that is on, or on a visit, is not over; the main page with the dice at rest (bright or faint), 更多骰子 and "
          "the map page itself are; another page says neither",
          [m.dice_over(s.show(p)) for p in (RUN, VISIT, MAIN, "main_few", GONE, STAR("map_battle"), "stone")], [False, False, True, True, True, True, None])
    m = MapFilm([MAIN], on_tap=[RUN])
    left = (m.dice_left(), m.holds, m.taps)
    m = MapFilm(["main_few"])
    faint = (m.dice_left(), m.holds)
    wait, world_boss.GAME_WAIT = world_boss.GAME_WAIT, 0
    m = MapFilm(["card_wealth"], on_tap=[MAIN], then=[[RUN]])
    check("... dice that are left with the run off are thrown first (the dice button is pressed, the run is on); a faint button has none to throw: no press; "
          "under a card that lies on the main page the dice are not taken for used up: the card is closed, then the press",
          (left, faint, m.dice_left(), m.holds), ((True, [(246, 742, 1500)], []), (False, []), True, [(246, 742, 1500)]))
    world_boss.GAME_WAIT = wait
    # (fewer dice than the multiplier takes: the press is answered by 更多骰子. The multiplier is the user's: never changed)
    m = MapFilm([MAIN], on_tap=[GONE], then=[[MAIN]])
    short = (m.dice_left(), list(m.holds), [what for _, _, what in m.taps])
    again = (m.dice_left(), list(m.holds), [what for _, _, what in m.taps])
    x1, y1, x2, y2 = (int(v * 2) for v in sm.SM["dice_count"])
    more = cv2.imread(os.path.join(PAGES, MAIN + ".png"))
    more[y1:y2, x1:x2] = cv2.imread(os.path.join(PAGES, "main_few.png"))[y1:y2, x1:x2]
    MADE["main_other_count"] = more
    m.pages, m.after = ["main_other_count"], [[RUN]]
    check("... a press that 更多骰子 answers (fewer dice than a throw takes at the multiplier that is set): its popup is closed, nothing else is tapped, "
          "and the button is not pressed again while the count and the multiplier are what they were; with another count it is",
          (short, again, m.dice_left(), m.holds),
          ((False, [(246, 742, 1500)], ["close dice popup"]), (False, [(246, 742, 1500)], ["close dice popup"]), True, [(246, 742, 1500), (246, 742, 1500)]))
    check("... and no tap of the map script is on the multiplier or its row of choices",
          [what for _, _, what in m.taps if "倍数" in what or what.startswith("x")], [])
    m = MapFilm([STAR("map_all_away"), STAR("map_all_away"), STAR("map_battle")])
    back = (m.wait_fleet(time.monotonic() + 600), m.naps, m.taps)
    m = MapFilm([STAR("map_all_away")])
    late = (m.wait_fleet(time.monotonic() - 1), m.naps)
    f = MapFilm([STAR("offer_explore")], on_tap=[STAR("map_battle")])
    g = MapFilm([STAR("dispatch_far")])
    k = MapFilm([STAR("map_tl_sent2"), STAR("map_tl_sent2"), STAR("map_tl_sent")])
    k.skip_fleets = {1, 2, 3, 4}
    r = MapFilm([STAR("map_all_away")])
    none = (r.round(), r.round_idle, MapFilm([STAR("map_battle")]).free_fleets(s.show(STAR("map_tl_sent2"))))
    check("with the fleets under way the map script stays on the map page and looks at them now and then, without a tap, until one is idle again; not past "
          "its time there (the dice are looked at again); a thing for sale that comes up meanwhile is closed; a page that is not the map any more is told "
          "from the time being up; a fleet that showed 空闲中 but could not be sent does not count as back",
          (back, late, f.wait_fleet(time.monotonic() + 600), [(round(x), round(y)) for x, y, _ in f.taps], g.wait_fleet(time.monotonic() + 600),
           k.free_fleets(s.show(STAR("map_tl_sent2"))), none),
          (("idle", 3, []), ("time", 0), "idle", [(248, 581)], "gone", [], ("none", 0, [2, 3, 4])))
    m = MapFilm([RUN, RUN, VISIT, MAIN])
    check("... the map waits for the dice run without a tap, a look now and then, until the dice are at rest", (m.wait_dice(), m.taps, m.holds, m.naps), (True, [], [], 3))
    m = MapFilm([STAR("map_tl_sent2")])
    m.plan = {"sent": {K5(0, 0): time.time(), K5(1, 0): time.time() - sm.RESEND - 5}, "open": {K5(2, 0): time.time(), K5(3, 0): time.time() - sm.OPEN_TRUST - 5}}
    plan = list(m.blocks())
    top = sorted(b for b in plan if b[1] == 0)[:3]
    m.plan = {"sent": {K5(6, 10): time.time()}, "open": {K5(5, 10): time.time()}}
    check("the blocks still to look at: not one seen open lately, nor one a fleet was sent to a while ago only; one seen open long ago is looked at again. "
          "Their order: the nearest to our base first (a fleet is back from there in a minute, from the far corner in half an hour), the far corners last, "
          "and after them the one a fleet was sent to before",
          (top, len(plan), plan[:4], plan[-2:], list(m.blocks())[:2]), ([(1, 0), (3, 0), (4, 0)], 142, [(6, 10), (5, 10), (6, 9), (5, 9)], [(11, 0), (1, 0)], [(6, 9), (5, 9)]))
    old = os.path.join(tempfile.mkdtemp(prefix="starmap."), "star_map.json")
    with open(old, "w") as fh:
        json.dump({"sent": {"7,0": 5.0}, "open": ["0,0"], "zones": {"03": {"sent": {}, "open": {"1,1": 7.0}, "grid": {"x0": 1, "y0": 2, "cols": 40, "rows": 50, "z": 9}}}}, fh)
    got = sm.load_state(old)
    check("the state: no file, and a file of the first form (a list of open blocks) with another zone's part beside the battlefield's; the blocks, "
          "named there by their places in the layouts of then (5x5 on the battlefield, 3x3 four apart in a zone), come back named by their middle cells",
          (sm.load_state(os.path.join(PAGES, "no_such_file.json")), got["sent"], list(got["open"]), got["zones"]["03"]["open"], got["zones"]["03"]["grid"]["cols"]),
          ({"sent": {}, "open": {}, "zones": {}}, {"5:37,2": 5.0}, ["5:2,2"], {"3:5,5": 7.0}, 40))

    # ---- the other zones (彼岸01区 to 彼岸06区): 3x3 explorations, the cells four apart; not seen on the phone yet but for the pages
    m = MapFilm([STAR("map_06")], zone="06")
    g06 = s.show(STAR("map_06"))
    untold = m.on_zone(g06)
    m.title = m.cut_title(g06)
    x1, y1, x2, y2 = (int(round(v * 2)) for v in sm.SM["zone_digit"])
    other = MapFilm([STAR("map_06")], zone="05")
    other.title = g06[y1:y2, x1 - 19:x2 - 19].copy()          # (the digit before it: another number)
    check("another zone's map page: told by 彼岸0 in its title and the number cut when the zone was opened (not before that); the battlefield's is not it, "
          "nor is the page with another number",
          (untold, m.on_zone(g06), m.on_zone(s.show(STAR("map_battle"))), m.zone_title(s.show(STAR("galaxy"))), other.on_zone(g06)),
          (False, True, False, False, False))
    m.cols, m.rows, m.x0, m.y0 = 60, 60, 1000, 2000
    plan = list(m.blocks())
    m.cols = 62
    check("... its blocks: 3x3 around the cells 1, 6, 11, ... of each axis (two rows and two columns stay under fog between two: the user, 2027-01-01), "
          "12 x 12 of them on 60 x 60 cells; a last one at the edge as long as its middle cell lies two cells or more inside the map (62 columns: one more, "
          "at 61; 61 would leave three columns of fog at that edge, which is the cheaper side of the user's rule)",
          (len(plan), plan[:3], [m.middle(*b) for b in ((0, 0), (1, 0), (0, 1), (11, 11))], m.reveal, m.step, len(list(m.blocks())), m.plan_key(3, 1)),
          (144, [(0, 0), (1, 0), (2, 0)], [(1, 1), (6, 1), (1, 6), (56, 56)], 3, 5, 13 * 12, "3:16,6"))
    kinds = {}
    for kind in sorted(sm.PATTERNS):
        k = MapFilm([STAR("map_06")], zone="06", pattern=kind)
        k.x0, k.y0, k.cols, k.rows = 7001, 8645, 45, 40
        kinds[kind] = (k.reveal, k.step, len(list(k.blocks())), k.middle(1, 0), k.plan_key(3, 1))
    check("the kinds of 开图, which are the run's and no zone's (the user, 2027-01-01: \"开图只有那种5x5, 3x3隔一个，3x3隔两格这种\"), on a map of 45 x 40 "
          "cells: 5x5 block beside block (72 blocks around the cells 2, 7, 12, ...), 3x3 with a row and a column of fog between (110, around 1, 5, 9, ...), "
          "3x3 with two (72, around 1, 6, 11, ...); a block's name in the plan is what is opened and its middle cell",
          kinds, {"5x5": (5, 5, 72, (7, 2), "5:17,7"), "3x3-1": (3, 4, 110, (5, 1), "3:13,5"), "3x3-2": (3, 5, 72, (6, 1), "3:16,6")})
    edge = {}
    for kind, cols in (("5x5", 60), ("5x5", 61), ("5x5", 62), ("5x5", 63), ("3x3-2", 61), ("3x3-2", 62), ("3x3-1", 62)):
        k = MapFilm([STAR("map_06")], zone="06", pattern=kind)
        k.x0, k.y0, k.cols, k.rows = 7001, 8645, cols, 40
        edge[(kind, cols)] = (k.span(cols), k.middle(k.span(cols) - 1, 0)[0], len(k.layout()))
    check("... block beside block leaves no fog at the map's far edge either: where cells are left past the last whole block, one more block has the "
          "map's last cell for its middle; the kinds that leave fog between have a block only where its middle lies on the map",
          edge, {("5x5", 60): (12, 57, 96), ("5x5", 61): (13, 60, 104), ("5x5", 62): (13, 61, 104), ("5x5", 63): (13, 62, 104), ("3x3-2", 61): (12, 56, 96),
                 ("3x3-2", 62): (13, 61, 104), ("3x3-1", 62): (16, 61, 160)})
    one = MapFilm([STAR("map_06")], zone="06", pattern="3x3-1")
    one.x0, one.y0, one.cols, one.rows = 7001, 8645, 45, 40
    one.plan["sent"][one.plan_key(5, 0)] = one.plan["sent"][one.plan_key(1, 0)] = time.time()     # (fleets under way to the cells (21, 1) and (5, 1))
    two = MapFilm([STAR("map_06")], zone="06", pattern="3x3-2")
    two.state = one.state
    two.set_zone("06")
    two.x0, two.y0, two.cols, two.rows = 7001, 8645, 45, 40
    left = list(two.blocks())
    check("... a zone's plan goes on under another kind: the cell a fleet is under way to is not sent to again where the new layout has it too (21 is "
          "the sixth cell four apart and the fifth five apart), every other block of the new layout is to look at",
          (two.middle(4, 0), (4, 0) in left, len(left), one.plan_key(5, 0) == two.plan_key(4, 0)), ((21, 1), False, 71, True))
    import tempfile
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "star_map.json")
        with open(path, "w") as fh:         # (a file of before 2027-01-01: the blocks named by their places, a zone's plan with how far apart they were)
            json.dump({"sent": {"7,0": 5.0}, "open": {"0,0": 6.0}, "stuck": {"1,2": 7.0}, "step": 5, "here": "04",
                       "zones": {"02": {"sent": {"3,1": time.time()}, "open": {}, "step": 5, "grid": {"x0": 6900, "y0": 8400, "cols": 45, "rows": 40}, "base": [12, 7], "base_seen": 5.0},
                                 "06": {"sent": {"3,1": 1.0}, "open": {"0,0": 2.0}, "stuck": {"8,0": 3.0}}}}, fh)
        again = MapFilm([STAR("map_06")], zone="05")
        again.state = sm.load_state(path)
        again.set_zone("02")
        back = (list(again.plan["sent"]), len(list(again.blocks())), again.plan.get("base"), "step" in again.plan)
        z6 = again.state["zones"]["06"]
        save_real(again.state, path)
        twice = sm.load_state(path)
        check("... a plan of before the blocks were named by their cells comes back so when the script starts: the battlefield's by 5x5, a zone's by how "
              "far apart its blocks were (five where its plan said so, else four, as 彼岸06区 was laid out); the zone begun five apart goes on with the "
              "block that was just sent to not looked at yet, and the base's cell that was found there with the time its marker was last seen; saved and "
              "read again it is the same",
              (again.state["sent"], again.state["open"], again.state.get("stuck"), back, (z6["sent"], z6["open"], z6["stuck"]), "step" in again.state,
               again.state.get("here"), twice == again.state, again.state["zones"]["02"].get("base_seen")),
              ({"5:37,2": 5.0}, {"5:2,2": 6.0}, {"5:7,12": 7.0}, (["3:16,6"], 71, [12, 7], False), ({"3:13,5": 1.0}, {"3:1,1": 2.0}, {"3:33,1": 3.0}), False,
               "04", True, 5.0))
    m.cols, m.origin = 60, sm.ORIGIN_TL
    s.show(STAR("map_06"))
    check("... a block's cells under fog there: the first block's (its top row lies under the page's bar and is not read), and none of a block that is open",
          (m.block_fog(s.color, 1, 1), m.block_fog(s.color, 13, 9), len(m.block_fog(s.color, 13, 13)), m.block_fog(s.color, 13, 13)[:1]),
          ([(1, 1), (0, 1), (1, 2), (2, 1), (0, 2), (2, 2)], [(13, 9), (12, 9), (13, 8), (13, 10), (14, 9), (12, 8), (12, 10), (14, 8), (14, 10)], 6, [(13, 13)]))
    m.cols = 14
    at_edge = m.block_fog(s.color, 13, 9)
    m.cols = 60
    check("... a block at the map's edge has the map's own cells only (what lies beyond the last column is no fog to open)",
          at_edge, [(13, 9), (12, 9), (13, 8), (13, 10), (12, 8), (12, 10)])
    gal = s.show(STAR("galaxy"))
    swapped = cv2.imread(os.path.join(PAGES, STAR("galaxy") + ".png"))
    swapped[1197:1222, 446:544] = swapped[885:910, 210:308]     # (the label of 06 where 05's is)
    MADE["galaxy_swapped"] = swapped
    check("the galaxy's page: each zone's label is seen at its own place, and not another zone's label there; a zone's map is not that page",
          ([MapFilm([MAIN], zone=z).galaxy(gal) for z in ("battle", "01", "02", "03", "04", "05", "06")],
           MapFilm([MAIN], zone="05").galaxy(s.show("galaxy_swapped")), MapFilm([MAIN], zone="06").galaxy(s.show("galaxy_swapped")),
           MapFilm([MAIN], zone="06").galaxy(s.show(STAR("map_06")))),
          ([True] * 7, False, True, False))
    # (jx, 2026-12-30 18:28: gift banners crossed the main page's top-left labels for twenty seconds; the map script did not tap 星际探险 and ended)
    b = MapFilm(["main_banner"], on_tap=[STAR("map_battle")])
    b.inside = True
    check("the main page with a gift banner crossing its top-left labels (the page kept when 星际探险 had not opened): 星际探险, at the other end of the "
          "page, is tapped on it by the fights' notion of the plain main page too; not with the list button's menu open over the right column, nor on a "
          "dice run, a visit or under 更多骰子",
          (b.main_for_icon(s.show("main_banner")), b.tap_to(dt.DT["zs_icon"], "星际探险", b.zs_map, frm=b.main_for_icon), [(round(x), round(y)) for x, y, _ in b.taps],
           [b.main_for_icon(s.show(p)) for p in ("friend_menu", RUN, VISIT, GONE, MAIN)]),
          (True, True, [(460, 715)], [False, False, False, False, True]))
    m = MapFilm([MAIN], on_tap=[STAR("map_battle")], then=[[STAR("galaxy")], [STAR("map_06")]], zone="06")
    went = m.enter()
    b = MapFilm([MAIN], on_tap=[STAR("map_06")], then=[[STAR("galaxy")], [STAR("map_battle")]])
    check("a numbered zone is opened from the galaxy's page: 星际探险, the round button, the zone's island under its label, on its side away from the page's "
          "middle; its number is cut from the title then. The battlefield from another zone's map likewise, by its own island",
          (went, [(round(x), round(y)) for x, y, _ in m.taps], m.title is not None and m.on_zone(m.shot()[1]), b.enter(), [(round(x), round(y)) for x, y, _ in b.taps]),
          (True, [(460, 715), (460, 733), (108, 488)], True, True, [(460, 715), (460, 733), (248, 464)]))
    if all(os.path.exists(os.path.join(PAGES, STAR(n) + ".png")) for n in ("galaxy_fleet", "galaxy_fleet_popup")):
        # (jx, 2026-12-31: a fleet on its way from 彼岸06区 to the battlefield is drawn on 06's island; the tap on the island's middle opened its 加速 / 返航)
        check("the galaxy's page under the popup of a fleet that lies on an island is told by its dimmed title; with the fleet only drawn there it is plain",
              [m.zs_galaxy_dim(s.show(STAR(n))) for n in ("galaxy", "galaxy_fleet", "galaxy_fleet_popup", "map_06")], [False, False, True, False])
        m = MapFilm([MAIN], on_tap=[STAR("map_battle")], then=[[STAR("galaxy_fleet")], [STAR("galaxy_fleet_popup")], [STAR("galaxy_fleet")], [STAR("map_06")]], zone="06")
        went, taps = m.enter(), [(round(x), round(y)) for x, y, _ in m.taps]
        check("... a tap on the island that opened such a popup: closed on an empty part of the page, and the island is tapped at its next place; no tap near 加速 or 返航",
              (went, taps, any(200 <= x <= 262 and 455 <= y <= 535 for x, y in taps)), (True, [(460, 715), (460, 733), (108, 488), (330, 590), (129, 471)], False))
        got = home_tap(m, STAR("galaxy_fleet_popup"))
        check("... and the way home leaves that popup by the same empty part", got, (330, 590))
    if all(os.path.exists(os.path.join(PAGES, STAR(n) + ".png")) for n in ("base_returning", "base_in_map", "base_centred", "army", "base_popup", "base_page",
                                                                             "base_inside", "base_list", "base_return_ask")):
        # (开图 makes the day's visit to our army's base between its dispatches, without waiting for the fleet: forty minutes from 彼岸06区)
        day = {"day": dt.game_day(), "done": {}, "arena_fights": 0}
        kept_state = dt.load_state, dt.save_state, sm.before_today
        dt.load_state, dt.save_state = (lambda path=None: day), (lambda state, path=None: True)
        sm.before_today = lambda device, now=None: None
        way = [[STAR("army")], [STAR("base_centred")], [STAR("base_popup")]]
        flat = lambda f: [(round(x), round(y)) for x, y, _ in f.taps]
        MapFilm.zs_base_trade = lambda self, day: (True, True)  # (the day's trade in the base has its own checks)
        t = MapFilm([STAR("base_returning")], then=way + [[STAR("base_page")], [STAR("base_list")], [STAR("base_returning")]])
        t.base_after, t.origin = 0.0, sm.ORIGIN_TL
        went = t.base_turn()
        check("开图, on a day whose 报到 is still to make, with an idle fleet and none noted as on its way: one is sent to our army's base and noted; the view is "
              "not known after it, and nothing waits for the fleet",
              (went, close(flat(t), [(38, 205), (407, 298), (248, 436), (424, 426), (249, 847), (230, 746)]), day.get("base_sent", [0, 0])[1], t.origin, t.naps),
              (True, True, 4, None, 0))
        t = MapFilm([STAR("base_returning")])
        t.base_after = 0.0
        check("... with that fleet on its way nothing more is done for the base", (t.base_turn(), flat(t)), (False, []))
        t = MapFilm([STAR("base_in_map")], then=way + [[STAR("base_inside")], [STAR("base_return_ask")], [STAR("base_returning")]])
        t.base_after = 0.0
        day["done"]["starbase"] = True
        went = t.base_turn()
        check("... once it is inside (据点中): the base's page, and with the day's 报到 made already it is sent home; its note is gone",
              (went, close(flat(t), [(38, 205), (407, 298), (248, 436), (424, 426), (249, 847), (339, 529)]), "base_sent" in day), (True, True, False))
        t = MapFilm([STAR("base_in_map")])
        t.base_after = 0.0
        check("... a fleet inside that this script did not send, on a day whose 报到 is made: left alone", (t.base_turn(), flat(t)), (False, []))
        day["base_sent"] = [time.time() - 600, 0]
        t = MapFilm([STAR("base_in_map")])
        t.base_after = 0.0
        check("... nor is the user's fleet inside touched while this script's own is still on its way", (t.base_turn(), flat(t), day["base_sent"][1]), (False, [], 0))
        day.pop("base_sent")
        day["done"].pop("starbase")
        t = MapFilm([STAR("base_returning")])
        t.base_after, t.dry_run = 0.0, True
        check("... a dry run makes no such turn; nor does a run within its time after one that brought nothing",
              (t.base_turn(), MapFilm([STAR("base_returning")]).base_turn()), (False, False))
        t = MapFilm([STAR("base_returning")])
        t.base_after = 0.0
        sm.before_today = lambda device, now=None: "12-30 23:10"
        early = (t.base_turn(), flat(t))
        sm.before_today = lambda device, now=None: None
        day["base_tried"] = day["day"]
        tried = (t.base_turn(), flat(t))
        check("... no turn while the game still shows the day before (its 今日已报到 would pass for today's); no fleet is sent on a day whose 报到 was tried and "
              "could not be made", (early, tried), ((False, []), (False, [])))
        day.pop("base_tried")
        memo = MapFilm([STAR("base_returning")], then=way + [[STAR("base_page")], [STAR("base_list")], [STAR("base_returning")]])
        memo.base_after = 0.0
        dt.save_state = lambda state, path=None: False          # (the phone's storage is full: nothing is written)
        dt.load_state = lambda path=None: {"day": dt.game_day(), "done": {}, "arena_fights": 0}
        first = memo.base_turn()
        memo.taps = []
        check("... a note that could not be written is kept by the run: no second fleet is sent on the next pass", (first, memo.base_turn(), flat(memo)), (True, False, []))
        dt.load_state, dt.save_state, sm.before_today = kept_state
        del MapFilm.zs_base_trade
    m = MapFilm([MAIN], on_tap=[STAR("map_battle")], then=[["galaxy_swapped"]], zone="05")
    check("... with another label where the zone's should be, no island is tapped", (m.enter(), [(round(x), round(y)) for x, y, _ in m.taps]), (False, [(460, 715), (460, 733)]))

    # ---- a zone's grid measured on the spot (the battlefield's pages, whose grid is known: 60 x 60 from (7046, 8535))
    m = MapFilm([STAR("corner_tl")], on_tap=[STAR("coord_7048_8537")],
                then=[[STAR("corner_tl")], [STAR("coord_7054_8536")], [STAR("corner_br")], [STAR("coord_7102_8592")], [STAR("corner_br")]])
    asked = iter([(2, 2), (8, 1), (56, 57)])
    m.fog_in_sight = lambda color, line=False, skip=None: next(asked)
    grid = m.survey()
    check("the grid measured: two cells near the top-left corner give the first cell's coordinates, one near the bottom-right corner the numbers of columns and "
          "rows; every popup is closed again and no 探索 is tapped",
          (grid, len(m.taps), [what for _, _, what in m.taps if "探索" in what]), ({"x0": 7046, "y0": 8535, "cols": 60, "rows": 60, "z": 6966}, 6, []))
    m = MapFilm([STAR("corner_tl")], on_tap=[STAR("coord_7048_8537")], then=[[STAR("corner_tl")], [STAR("coord_7054_8536")], [STAR("corner_br")]])
    asked = iter([(2, 2), (9, 1), None])
    m.fog_in_sight = lambda color, line=False, skip=None: next(asked)
    check("... two cells that do not agree on the first cell: no grid", (m.survey(), m.origin), (None, None))
    m = MapFilm([STAR("corner_tl")], on_tap=[STAR("corner_tl")], then=[[STAR("coord_7048_8537")], [STAR("corner_tl")]])
    m.origin = sm.ORIGIN_TL
    asked, skips = iter([(3, 7), (2, 2)]), []
    def scripted(color, line=False, skip=None):
        at = next(asked)
        skips.append((skip(3, 7), skip(2, 2)))
        return at
    m.fog_in_sight = scripted
    check("... a cell that does not give its coordinates: another one is asked, the first not again",
          (m.ask(), skips, len(m.taps)), ((2, 2, (7048, 8537, 6966)), [(False, False), (True, False)], 3))
    s.show(STAR("corner_tl")); tl = s.color
    s.show(STAR("corner_br")); br = s.color
    s.show(STAR("map_battle")); mid = s.color
    s.show(STAR("map_06")); z06 = s.color
    m = MapFilm([STAR("corner_tl")])
    check("the frame's lines say that the view is at a corner of the map: the top-left one (the battlefield's, zone 06's), the bottom-right one; not the "
          "other corner, not the middle of the map",
          ([m.at_corner(c) for c in (tl, z06, br, mid)], [m.at_corner(c, br=True) for c in (br, tl, mid)]), ([True, True, False, False], [True, False, False]))
    m = MapFilm([STAR("map_battle")])
    check("... a view that rests elsewhere (drags the game did not take) is not taken for the corner: no origin", (m.anchor_view(), m.origin), (False, None))
    if os.path.exists(os.path.join(PAGES, STAR("corner_tl_hint") + ".png")):
        # (jx 2027-01-01, 彼岸04区, never explored: the hint 点击任意迷雾区域探索吧！ hangs over the stretch the upper line was read on)
        n = MapFilm([STAR("corner_tl_hint")], zone="04")
        n.title = n.cut_title(s.show(STAR("corner_tl_hint")))
        s.show(STAR("corner_tl_hint"))
        by = n.frame_origin(s.color)
        check("the corner of a zone that was never explored, under its hint: the upper frame line is read left of the chat line where the hint covers it, "
              "the corner is known, and the view's origin is the corner's",
              (n.at_corner(s.color), by[0] is not None and abs(by[0] - sm.ORIGIN_TL[0]) < 1.0, by[1] is not None and abs(by[1] - sm.ORIGIN_TL[1]) < 1.0,
               n.anchor_view(), n.origin), (True, True, True, True, sm.ORIGIN_TL))
    if all(os.path.exists(os.path.join(PAGES, STAR(n) + ".png")) for n in ("galaxy", "galaxy_fleet", "galaxy_fleet_popup")):
        # (the panel's one entry, --zone auto: "名字不要带区域的，要be generic", the user, 2027-01-01)
        a = MapFilm([STAR("map_battle")])
        where = [(s.show(STAR(n)), a.base_zone(s.color))[1] for n in ("galaxy", "galaxy_fleet", "galaxy_fleet_popup", "map_battle")]
        check("the zone our base stands in is read from the galaxy's page, by the player's own face over that zone: the battlefield on 12-30, 彼岸06区 after "
              "the move; under a fleet's popup, and on a page that is not the galaxy's, none", where, ["battle", "06", None, None])
        if os.path.exists(os.path.join(PAGES, STAR("galaxy_04") + ".png")):
            check("... 彼岸04区 on 2027-01-01, with the chat line's white words over the place above 彼岸02区 (the first generic run took neither, and opened "
                  "no map)", (s.show(STAR("galaxy_04")), a.base_zone(s.color))[1], "04")
        a = MapFilm([STAR("map_battle")], on_tap=[STAR("galaxy_fleet")])
        a.auto, a.zone_sure, a.origin, a.ships, a.mines = True, False, (1.0, 2.0), {(1, 1): 0}, {(2, 2): {}}
        a.state["zones"] = {"04": {"sent": {}, "open": {}, "base": [17, 14], "base_seen": 5.0}, "06": {"sent": {}, "open": {}, "base": [17, 13], "base_seen": 6.0}}
        got = a.find_zone()
        check("... the generic run goes to the galaxy's page by the round button and takes the zone from there: what was known of the other map is dropped, "
              "and so is the base's cell that another zone's plan remembers (that stay is over)",
              (got, a.zone, a.zone_sure, a.origin, a.ships, a.mines, a.base, [(round(x), round(y)) for x, y, _ in a.taps], a.state["zones"]["04"],
               a.state["zones"]["06"].get("base")),
              (True, "06", True, None, None, None, None, [(460, 733)], {"sent": {}, "open": {}}, [17, 13]))
        a = MapFilm([dt.os.path.join("..", "worldboss", "main")], on_tap=[STAR("map_battle")], then=[[STAR("galaxy_fleet")], [STAR("map_06")]])
        a.auto, a.zone_sure = True, False
        a.reach_main = lambda: True
        a.main_for_icon = lambda gs: True
        got = a.enter()
        check("... its way in: 星际探险, the galaxy's page, the island of the zone our base stands in; that zone's map is the one it opens",
              (got, a.zone, a.on_zone(a.shot()[1]), [what.split(" (")[0] for _, _, what in a.taps]), (True, "06", True, ["星际探险", "the galaxy's zones", "彼岸06区"]))
        a = MapFilm([STAR("map_battle")], on_tap=[STAR("galaxy_fleet_popup")])
        a.auto, a.zone_sure = True, False
        check("... a galaxy's page that does not show it: the zone is not guessed", (a.find_zone(), a.zone, a.zone_sure), (False, "battle", False))
        a = MapFilm([STAR("map_battle")], on_tap=[STAR("galaxy_fleet_popup")])
        a.auto, a.zone_sure = True, False
        a.state["here"] = "06"
        check("... but the zone it was last read in is gone on with (the run does not end on a page that cannot be read for a while), and the page is read "
              "again on the next visit", (a.find_zone(), a.zone, a.zone_sure), (True, "06", False))
        a = MapFilm([dt.os.path.join("..", "worldboss", "main")], on_tap=[STAR("map_06")])
        a.auto, a.zone_sure, a.zone_read = True, True, time.time() - sm.ZONE_AGAIN - 1
        a.set_zone("06")
        a.title = a.cut_title(s.show(STAR("map_06")))
        a.reach_main = lambda: True
        a.main_for_icon = lambda gs: True
        asked_zone = []
        a.find_zone = lambda: asked_zone.append(1) or True
        a.enter()
        a.zone_read, a.zone_sure = time.time(), True
        a.enter()
        check("... the generic run reads the galaxy's page anew half an hour after it last did (a base that moved while it ran is followed), not before",
              asked_zone, [1])
        if os.path.exists(os.path.join(PAGES, STAR("galaxy_04") + ".png")):
            moved = cv2.imread(os.path.join(PAGES, STAR("galaxy_04") + ".png"))
            face = moved[(414 - 14) * 2:(414 + 14) * 2, (363 - 14) * 2:(363 + 14) * 2].copy()
            moved[(414 - 14) * 2:(414 + 14) * 2, (363 - 14) * 2:(363 + 14) * 2] = moved[(414 - 14) * 2:(414 + 14) * 2, (127 - 14) * 2:(127 + 14) * 2]
            moved[(131 - 14) * 2:(131 + 14) * 2, 463:463 + 56] = face         # (the face over 彼岸02区, whose lower rows the chat line has)
            MADE["galaxy_02"] = moved
            check("... a face over 彼岸02区, of which the chat line leaves the upper rows only, is still that zone's (made of the page of 彼岸04区: no such "
                  "page was seen)", (s.show("galaxy_02"), a.base_zone(s.color))[1], "02")
        auto = sm.StarMap.__new__(sm.StarMap)
        auto.state = {"sent": {}, "open": {}, "zones": {}}
        auto.auto = True
        auto.set_zone("battle")
        check("... the generic run has no base's cell of its own for the battlefield (the known one is where the base once was): it is looked for on the map",
              auto.base, None)
    moves = [sm.off_grid(k * sm.CELL) / sm.CELL for k in (5, 4, -4, 4.1, 7.5, 0.9, -1.0, 3.5, 0.2)]
    check("a drag is never a whole number of cells long, nor near one (under fog such a move would look like no move at all)",
          [round(v, 2) for v in moves], [4.6, 3.6, -3.6, 3.6, 7.5, 0.6, -0.6, 3.5, 0.2])
    m = MapFilm([STAR("map_06")], zone="03")
    m.survey = lambda: None
    tries = [(m.round(), m.blocked is None) for _ in range(sm.SURVEY_TRIES)]
    b = MapFilm([STAR("map_tl_sent2")])
    b.survey, b.resurvey = (lambda: None), True
    check("... a grid that could not be measured: tried again in the next rounds, then the run ends for it; with a grid known from before the round goes on",
          (tries, b.round(), b.blocked), ([("none", True)] * (sm.SURVEY_TRIES - 1) + [("blocked", False)], "none", None))
    m = MapFilm([STAR("map_06")], zone="03")
    m.survey = lambda: {"x0": 6900, "y0": 8400, "cols": 48, "rows": 52, "z": 7000}
    check("... a numbered zone's grid is kept in its part of the state, the battlefield's own stays what is known",
          (m.cols, m.learn_grid(), (m.x0, m.y0, m.cols, m.rows), m.state["zones"]["03"]["grid"]["rows"], len(list(m.blocks())), "grid" in m.state),
          (None, True, (6900, 8400, 48, 52), 52, 10 * 11, False))

    # ---- a cell so near the screen's left edge that its coordinate line is cut off (a numbered zone's first column):
    # the popup of the battlefield's cell (7048, 8537), moved a cell to the left
    cut = cv2.imread(os.path.join(PAGES, STAR("coord_7048_8537") + ".png"))
    cut[:, :-41] = cut[:, 41:].copy()
    MADE["coord_cut"] = cut
    blank = cut.copy()
    blank[int((193.3 + 6) * 2):int((193.3 + 30) * 2), :int((134.5 - 28) * 2)] = 0      # (nothing of the line is left)
    MADE["coord_cut_blank"] = blank
    def cut_cell(verified, y0=8535, page="coord_cut"):
        m = MapFilm([page], zone="06")
        m.x0, m.y0, m.cols, m.rows = 7047, y0, 60, 60
        m.origin, m.verified = (sm.ORIGIN_TL[0] - 0.3, sm.ORIGIN_TL[1]), verified
        return m.read_cell(1, 2) is not None, len(m.taps)
    s.show("coord_cut")
    check("a cell whose coordinate line is cut off by the screen's edge: not taken on a view that nothing bore out; taken on one that another cell's coordinates "
          "bore out, when what is left of the line says the row and the end of the column; not with another row there, nor with nothing left to read",
          (sm.read_coords(s.color, 134.5, 193.3, sheet), sm.read_chars(s.color, 134.5, 193.3, sheet)[-13:], cut_cell(False), cut_cell(True), cut_cell(True, 8534),
           cut_cell(True, page="coord_cut_blank")),
          (None, "8,y8537,z6966", (False, 2), (True, 1), (False, 2), (False, 2)))
    for page, want, what in ((STAR("dispatch_far"), (440, 100), "above 派遣舰队"), (STAR("coord_7048_8537"), (285, 383), "the map away from the popup's cell"),
                             (STAR("corner_tl"), (33, 821), "the map's <")):
        m = MapFilm([page])
        m.step_home(m.shot()[1])
        check(f"开图's way home from {page}: {what}", [(round(x), round(y)) for x, y, _ in m.taps], [want])

# ---- 开图: the banner of a tracked task lies over the map's first rows (jx 12-31, 彼岸06区: its first row of blocks gave no 探索)
if "MapFilm" in globals() and all(os.path.exists(os.path.join(PAGES, STAR(n) + ".png")) for n in ("map_06_banner", "map_06", "map_battle", "corner_tl", "map_base", "fog_popup")):
    def banner_map():
        f = MapFilm([STAR("map_06_banner")], zone="06", pattern="3x3-1")   # (彼岸06区 as it was laid out: its blocks four apart, 110 of them)
        f.title = f.cut_title(s.show(STAR("map_06_banner")))
        f.x0, f.y0, f.cols, f.rows = 7001, 8645, 45, 40
        f.origin = sm.ORIGIN_TL
        return f
    b = banner_map()
    seen_on = [n for n in ("map_06_banner", "map_06", "map_battle", "corner_tl", "map_base", "fog_popup") if (s.show(STAR(n)), b.banner_there(s.color))[1]]
    check("the banner of a tracked task over the map's top is told by the two lines of its outline: on the page that has it, on no other", seen_on, ["map_06_banner"])
    if all(os.path.exists(os.path.join(PAGES, STAR(n) + ".png")) for n in ("base_centred", "base_in_map", "base_popup", "base_page")):
        check("... also with the open map under it, which shows through; not under a popup, nor on another page",
              [(s.show(STAR(n)), b.banner_there(s.color))[1] for n in ("base_centred", "base_in_map", "base_popup", "base_page")], [True, True, False, False])
    plain = b.plain_map()
    check("... a look at the plain map notes it; a cell whose middle lies under it is none to tap, to read or to begin a drag on, the cells beside and below it are",
          (plain is not None, b.banner, b.in_clear(190, 172.6), b.near_enough(190, 172.6), b.in_clear(134.1, 172.6), b.in_clear(112, 193.3), b.in_clear(190, 214.0),
           b.in_clear(372, 172.6)),
          (True, True, False, False, True, True, True, True))
    cells = ((1, 1), (5, 1), (29, 1), (32, 1), (33, 1), (41, 1), (5, 5))
    at = lambda w, c, r: None if w is None else (round(w[0] + (c + 0.5) * sm.CELL, 1), round(w[1] + (r + 0.5) * sm.CELL, 1))
    check("the first row's cells are aimed left of the banner, as far as the map's right end lets them come; the last ones stay under it; a row below is aimed as ever",
          [at(b.aim(c, r), c, r) for c, r in cells], [(134.1, 172.6), (112.0, 172.6), (112.0, 172.6), (134.4, 172.6), None, None, (190.0, 255.5)])
    b.banner = False
    check("... without the banner every cell is aimed as ever", [at(b.aim(c, 1), c, 1) for c in (5, 33)], [(190.0, 172.6), (190.0, 172.6)])
    b = banner_map()
    got = b.bring(33, 1)
    check("a cell that stays under the banner is not dragged to: bring says why, the pick calls its block covered, and no tap went out",
          (got, b.bring_why, b.pick(33, 1), b.taps), (None, "banner", "covered", []))
    b.pick = lambda col, row: "covered" if (col, row) == (33, 1) else "open"
    came = b.round()
    check("... the round puts such a block off, for as long as one whose cells gave no 探索, and goes on to the next ones",
          (came, list(b.plan.get("stuck", {})), b.plan_key(8, 0) in b.plan["open"], len(b.plan["open"])), ("none", ["3:33,1"], False, 109))
    check("... and a round with nothing left but blocks that are put off does not end the run: they are looked at again", (b.round(), b.round_idle >= 1), ("none", True))
    o = banner_map()
    first = next(o.blocks())
    o.base = sm.cell_arg("17,13")
    near_base = next(o.blocks())
    check("our base's cell in another zone (--base, in the account's own list of scripts): the blocks nearest to it come first; without it row by row from the top-left",
          (first, near_base, o.middle(*near_base)), ((0, 0), (4, 3), (17, 13)))

# ---- 开图: the game moves the map to the right for the popup of a cell left of x 154.5 (jx 12-31, 彼岸06区: "no 探索 came", tap after tap)
if "MapFilm" in globals() and all(os.path.exists(os.path.join(PAGES, STAR(n) + ".png")) for n in ("popup_left", "map_06", "coord_7048_8537", "map_tl_sent", "dispatch_far")):
    def left_map(pages, **more):
        f = MapFilm(pages, zone="06", **more)
        f.title = f.cut_title(s.show(STAR("map_06")))
        f.x0, f.y0, f.cols, f.rows = 7001, 8645, 45, 40
        return f
    l = left_map([STAR("popup_left")])
    gl = s.show(STAR("popup_left"))
    cell = l.popup_cell(gl)
    l.origin = (-168.5, 141.1)              # (the view is thirteen cells from the map's left end: room for the whole move)
    check("a popup whose cell the game put on its line at the left: the cell is where the popup shows it, and it is the tapped cell's own though it stands two cells "
          "right of the tap; one further off, or off its row, is not",
          (cell is not None and abs(cell[0] - sm.PAN_LEFT) < 1.5 and abs(cell[1] - 255.0) < 1.5, l.near_popup(gl, 111.3, 255.0) == cell, l.own_popup(cell, 111.3, 255.0),
           l.near_popup(gl, 111.3, 300.0), l.own_popup(cell, 111.3, 300.0), l.own_popup(cell, 200.0, 255.0)),
          (True, True, True, None, False, False))
    inner = (l.pan_free(111.3, 255.0), l.pan_free(190.0, 255.0))
    l.origin = sm.ORIGIN_TL
    check("a cell left of that line is not one the game leaves the map alone for, but at the map's left end, where it cannot move", (inner, l.pan_free(134.1, 255.0)), ((False, True), True))
    check("... and there a popup that stands at the line is the neighbour's, a cell further right, not the tapped cell's moved",
          (l.own_popup(cell, 134.1, 255.0), l.near_popup(gl, 111.3, 255.0)), (False, None))
    l.origin = (75.0, 141.1)                # (28 px of room before the map's left end: the game moves the map by that, no more)
    check("near the map's left end the move is what the map has room for: a cell tapped at x 106 stands at 134, and that popup is its own; one at the line is not",
          (l.left_move(106.0), l.own_popup((134.0, 255.0), 106.0, 255.0), l.own_popup((154.5, 255.0), 106.0, 255.0), l.left_move(190.0)), (28.0, True, False, 0.0))
    l = left_map([STAR("map_06")], on_tap=[STAR("popup_left")])
    l.origin = (111.3 - 17.5 * sm.CELL, 255.0 - 5.5 * sm.CELL)      # (the cell 7018,8650 believed at x 111.3)
    was = l.origin
    at = l.read_cell(17, 5)
    check("... tapped there, its popup is read where the game put it: the coordinates are the cell's own, and the view is put right by the move",
          (isinstance(at, tuple) and abs(at[0] - sm.PAN_LEFT) < 1.5 and abs(at[1] - 255.0) < 1.5, abs(l.origin[0] - was[0] - (sm.PAN_LEFT - 111.3)) < 1.5,
           abs(l.origin[1] - was[1]) < 1.5, l.verified), (True, True, True, True))
    m = MapFilm([STAR("coord_7048_8537")], on_tap=[STAR("map_tl_sent")])
    m.origin = sm.ORIGIN_TL
    x, y = m.spot(2, 2)
    check("a dispatch whose list was never seen, with the plain map back and the fleet under way: taken as sent, and nothing stops the run",
          (m.send(x, y, 0, "a cell"), m.blocked, len(m.taps)), (True, None, 1))
    m = MapFilm([STAR("coord_7048_8537")], on_tap=[STAR("map_battle")])
    m.origin = sm.ORIGIN_TL
    check("... with the fleet still idle there it is what it was: no dispatch, and the run is told why", (m.send(x, y, 0, "a cell"), m.blocked is not None), (False, True))
    m = MapFilm([STAR("coord_7048_8537")], on_tap=[STAR("coord_7048_8537")], then=[[STAR("dispatch_far")], [STAR("map_tl_sent")]])
    m.origin = sm.ORIGIN_TL
    check("a 探索 that was not taken, its popup as it was: tapped once more, then the list and the fleet's card", (m.send(x, y, 0, "a cell"), m.blocked, len(m.taps)), (True, None, 3))

# ---- 开图: a gift page that the game puts over the map by itself (jx 2027-01-02, 彼岸03区: 恭喜获得 幻想币×140 at a cell's tap; the page was
# none that the map's reading knew, the visit ended with the fleet idle, and five minutes passed on the main page; four such visits in an hour)
GIFT_PAGES = ("gift_over_map", "buy_gift", "handbook_gift", "shop_reward", "corner_tl", "coord_7048_8537", "dispatch_far", "map_tl_sent", "map_tl_sent2", "map_battle",
              "offer_explore", "popup_mid", "galaxy")
if "MapFilm" in globals() and all(os.path.exists(os.path.join(PAGES, STAR(n) + ".png")) for n in GIFT_PAGES):
    def gifted(pages, **more):
        f = MapFilm(pages, **more)
        f.kept = []
        f.save_debug = f.kept.append
        return f
    g = gifted([STAR("gift_over_map")])
    check("a gift page over the map is known (恭喜获得 with the map's bar under it), as is the one a purchase of 星际指令 brings; not the handbook's and the "
          "shop's gifts, whose pages cover the bar, nor a page without a gift",
          [g.gift_over_map(s.show(STAR(p))) for p in ("gift_over_map", "buy_gift", "handbook_gift", "shop_reward", "map_battle", "popup_mid", "offer_explore",
                                                      "dispatch_far", "galaxy")],
          [True, True] + [False] * 7)
    m = gifted([STAR("gift_over_map")], on_tap=[STAR("map_battle")])
    seen = m.plain_map()
    stay = gifted([STAR("gift_over_map")])
    check("the map is read with such a page over it: it is closed by one tap under its hint, its picture kept, and the map is there; one that does not go "
          "leaves the page as not the map, after four taps",
          (seen is not None, close([(x, y) for x, y, _ in m.taps], [(250, 574)]), m.kept, m.gifts, stay.plain_map(), len(stay.taps), stay.kept, stay.gifts),
          (True, True, ["zs_gift"], 1, None, 4, ["zs_gift"], 1))
    w = gifted([STAR("gift_over_map")], on_tap=[STAR("map_battle")])
    check("... while the fleets are waited for it is closed as well, and the wait goes on: the map is not gone", (w.wait_fleet(time.monotonic() + 600), len(w.taps), w.gifts),
          ("idle", 1, 1))
    c = gifted([STAR("corner_tl")], on_tap=[STAR("gift_over_map")], then=[[STAR("corner_tl")], [STAR("coord_7048_8537")]])
    c.origin = sm.ORIGIN_TL
    first = c.read_cell(2, 2)
    twice = gifted([STAR("corner_tl")], on_tap=[STAR("gift_over_map")], then=[[STAR("corner_tl")], [STAR("gift_over_map")], [STAR("corner_tl")]])
    twice.origin = sm.ORIGIN_TL
    check("a cell whose tap a gift answers is not one that gave no 探索 (another cell of the block would be taken in its place): the gift is closed, and the "
          "cell asked once more, at once; a second gift in a row leaves the cell not read, for whoever asked to ask again",
          (isinstance(first, tuple) and [round(v) for v in first], len(c.taps), c.kept, c.verified, twice.read_cell(2, 2), len(twice.taps), twice.kept),
          ([155, 193], 3, ["zs_gift"], True, None, 4, ["zs_gift", "zs_gift"]))
    # (a popup's 探索 and its line are found through the dimming of a gift page: the gift is looked for before the popup is read)
    over = gifted([STAR("corner_tl")], on_tap=[STAR("buy_gift")], then=[[STAR("coord_7048_8537")], [STAR("corner_tl")], [STAR("coord_7048_8537")]])
    over.origin = sm.ORIGIN_TL
    got = over.read_cell(2, 2)
    b = gifted([STAR("corner_tl")], on_tap=[STAR("gift_over_map")], then=[[STAR("corner_tl")], [STAR("coord_7048_8537")], [STAR("corner_tl")]])
    b.origin = sm.ORIGIN_TL
    b.fog_in_sight = lambda color, line=False, skip=None, anywhere=False: (2, 2)
    check("... a gift that lies over the cell's popup is closed before the popup is read, then the popup under it, and the cell is asked anew; a view that is to "
          "be borne out by a cell is, when a gift answers that cell's tap",
          (isinstance(got, tuple) and [round(v) for v in got], [w.split(" (")[0] for _, _, w in over.taps], over.kept, b.bear_out(b.shot()[0]), b.verified, b.kept),
          ([155, 193], ["the cell", "点击任意处继续", "the map", "the cell"], ["zs_gift"], True, True, ["zs_gift"]))
    check("a page is searched for a gift only when the map's bar is as dark as a gift page leaves it: not the plain map, not a cell's popup",
          [round(g.brightness("ZZsBarShop", s.show(STAR(p)), g.at_place("ZZsBarShop", s.gray, dt.DT["zs_bar_shop"])), 2) <= sm.GIFT_DIM
           for p in ("gift_over_map", "buy_gift", "map_battle", "corner_tl", "popup_mid", "coord_7048_8537", "fog_popup")],
          [True, True, False, False, False, False, False])
    d = gifted([STAR("coord_7048_8537")], on_tap=[STAR("dispatch_far")], then=[[STAR("gift_over_map")], [STAR("map_tl_sent")]])
    d.origin = sm.ORIGIN_TL
    x, y = d.spot(2, 2)
    went = d.send(x, y, 0, "a cell")
    e = gifted([STAR("coord_7048_8537")], on_tap=[STAR("gift_over_map")], then=[[STAR("coord_7048_8537")], [STAR("dispatch_far")], [STAR("map_tl_sent")]])
    e.origin = sm.ORIGIN_TL
    check("a dispatch with such a page in its way does not end the run: after the tap on the fleet's card it is closed and the fleet is seen under way; where "
          "it took the tap on 探索 it is closed, and 探索 is tapped once more on the cell's popup under it",
          (went, d.blocked, [w.split(" (")[0] for _, _, w in d.taps], e.send(x, y, 0, "a cell"), e.blocked, [w.split(" (")[0] for _, _, w in e.taps]),
          (True, None, ["探索", "fleet 1", "点击任意处继续"], True, None, ["探索", "点击任意处继续", "探索", "fleet 1"]))
    stuck = gifted([STAR("coord_7048_8537")], on_tap=[STAR("dispatch_far")], then=[[STAR("gift_over_map")]])
    stuck.origin = sm.ORIGIN_TL
    held = gifted([STAR("coord_7048_8537")], on_tap=[STAR("gift_over_map")])
    held.origin = sm.ORIGIN_TL
    two = gifted([STAR("coord_7048_8537")], on_tap=[STAR("gift_over_map")],
                 then=[[STAR("coord_7048_8537")], [STAR("gift_over_map")], [STAR("coord_7048_8537")], [STAR("dispatch_far")], [STAR("map_tl_sent")]])
    two.origin = sm.ORIGIN_TL
    both = gifted([STAR("coord_7048_8537")], on_tap=[STAR("dispatch_far")], then=[[STAR("gift_over_map")], [STAR("offer_explore")], [STAR("map_tl_sent")]])
    both.origin = sm.ORIGIN_TL
    check("... a gift page that does not go ends the dispatch, not the run (after the card, and after 探索); a second gift on the 探索 that is tapped again "
          "is closed as the first; a thing for sale under the gift is closed after it, and the fleet is seen under way",
          (stuck.send(x, y, 0, "a cell"), stuck.blocked, held.send(x, y, 0, "a cell"), held.blocked, two.send(x, y, 0, "a cell"),
           [w.split(" (")[0] for _, _, w in two.taps], both.send(x, y, 0, "a cell"), both.blocked, both.kept, close([(a, b) for a, b, _ in both.taps][-1:], [(248, 581)])),
          (False, None, False, None, True, ["探索", "点击任意处继续", "探索", "点击任意处继续", "探索", "fleet 1"], True, None, ["zs_gift", "zs_odd"], True))
    r = gifted([STAR("map_tl_sent2")])
    r.origin, r.verified = sm.ORIGIN_TL, True
    r.plan = {"sent": {}, "open": {K5(a, b): time.time() for a in range(12) for b in range(12) if (a, b) != (6, 10)}}
    def covered(col, row):                  # (a page that no way of the map's closes came up while the block was looked for)
        r.pages = [STAR("galaxy")]
        return "page"
    r.pick = covered
    came = r.round()
    r.say_covered("said a second time")
    check("a visit that ends because the page is not the plain map any more says so, once a visit, and keeps the page (it used to end without a word)",
          (came, r.round_idle > 0, r.kept, r.covered_said), ("none", True, ["zs_odd"], True))

# ---- 开图: the zone's big yellow ship is fought by the strongest fleet, and a fleet low on energy is repaired (jx 12-31, 彼岸06区)
HUNT_PAGES = ("ships_map", "fleet_79", "ship_popup", "ship_page", "ship_list", "ship_forecast", "fleets_79", "fleets_idle", "repair_ask", "repairing", "map_repairing")
if "MapFilm" in globals() and all(os.path.exists(os.path.join(PAGES, STAR(n) + ".png")) for n in HUNT_PAGES + ("base_in_map", "base_popup", "base_centred", "map_battle")):
    def zone_map(pages, **more):
        f = MapFilm(pages, zone="06", **more)
        f.title = f.cut_title(s.show(STAR("ships_map")))
        f.x0, f.y0, f.cols, f.rows = 7001, 8645, 45, 40
        return f
    flat = lambda f: [(round(x), round(y)) for x, y, _ in f.taps]
    h = zone_map([STAR("ships_map")])
    reads = {n: [None if e is None else round(e) for e in ((s.show(STAR(n)), [h.fleet_energy(s.color, k) for k in range(5)])[1])] for n in ("fleet_79", "base_in_map", "ships_map", "map_repairing")}
    check("a fleet's energy by the fill of its bar on top: 79%, 96% and 94% (read a little high), 100%, and none for a fleet under repair",
          (reads["fleet_79"][0], 95 <= reads["base_in_map"][0] <= 100, 92 <= reads["base_in_map"][1] <= 97, reads["ships_map"], reads["map_repairing"][0], reads["map_repairing"][1]),
          (79, True, True, [100] * 5, None, 100))
    blind = {n: (s.show(STAR(n)), [h.fleet_energy(s.color, k, green=False) for k in range(5)])[1] for n in ("fleet_79", "base_in_map", "map_repairing")}
    check("... and by any strong colour inside the bar's frame, for a bar whose fill is not that green: the same within two points, and none under repair",
          (abs(blind["fleet_79"][0] - 79) <= 2, abs(blind["base_in_map"][1] - 95) <= 2, [round(e) for e in blind["fleet_79"][1:]], blind["map_repairing"][0]),
          (True, True, [100] * 4, None))
    ships = {n: [(round(x), round(y)) for x, y in (s.show(STAR(n)), h.yellow_ships(s.color))[1]] for n in ("ships_map", "fleet_79", "base_centred", "map_battle")}
    check("the big yellow ship by its size in strong yellow: one on the zone's map (not the one half under fog, nor the small yellow things), none once it is sunk, "
          "none where a mine's yellow crystals stand", ships, {"ships_map": [(186, 597)], "fleet_79": [], "base_centred": [], "map_battle": []})
    cut = cv2.imread(os.path.join(PAGES, STAR("fleet_79") + ".png"))
    cut[900:960, 780:900] = (40, 220, 255)                  # (a yellow thing 60 px wide, of which 30 lie inside the part that is read: BGR)
    MADE["ship_cut"] = cut
    whole = cut.copy()
    whole[900:960, 780:900] = cut[1000:1060, 780:900]
    whole[900:960, 700:760] = (40, 220, 255)                # (the same 30 px, all inside it)
    MADE["ship_whole"] = whole
    check("... a yellow thing that reaches the edge of the part that is read is not measured whole, and is none; the same width inside it is one",
          ([(round(x), round(y)) for x, y in (s.show("ship_cut"), h.yellow_ships(s.color))[1]], [(round(x), round(y)) for x, y in (s.show("ship_whole"), h.yellow_ships(s.color))[1]]),
          ([], [(365, 465)]))
    go = h.ship_popup(s.show(STAR("ship_popup")))
    check("a 远航哨舰's popup by 前往 with the end of its name left of it and above; our army's base has 前往 too and is none, nor is a cell's popup",
          (go is not None and (round(go.x), round(go.y)), h.ship_popup(s.show(STAR("base_popup"))), h.ship_popup(s.show(STAR("fog_popup")))), ((300, 580), None, None))
    check("我的舰队: the chosen fleet's tab is told by its colour",
          ([h.tab_chosen((s.show(STAR("fleets_79")), s.color)[1], k) for k in range(5)], [h.tab_chosen((s.show(STAR("fleets_idle")), s.color)[1], k) for k in range(5)]),
          ([True, False, False, False, False], [False, True, False, False, False]))
    r = zone_map([STAR("map_repairing")], on_tap=[STAR("fleets_idle")], then=[[STAR("fleets_79")], [STAR("repair_ask")], [STAR("repairing")], [STAR("map_repairing")]])
    got, taps = r.repair(0), flat(r)
    check("修理舰队: 队伍, the fleet's tab (seen chosen), 修理舰队, 确认 of its prompt; 舰队修理中 stands there, and the page is closed. Never 立即修理 nor 一键配队",
          (got, close(taps, [(335, 820), (99, 177), (163, 776), (339, 529), (248, 868)]), any(abs(x - 335) < 60 and abs(y - 775) < 25 for x, y in taps)), (True, True, False))
    r = zone_map([STAR("map_repairing")], on_tap=[STAR("repairing")], then=[[STAR("map_repairing")]])
    check("... a fleet that is under repair already: nothing is tapped but the page's way in and out", (r.repair(0), close(flat(r), [(335, 820), (248, 868)])), (True, True))
    low = cv2.imread(os.path.join(PAGES, STAR("ships_map") + ".png"))
    low[86:112, 286:334] = (53, 51, 12)                      # (fleet 1's bar filled to a half: its right half in the bar's dark ground, BGR)
    MADE["ships_low"] = low
    m = zone_map(["ships_low"])
    mended = []
    m.repair = lambda fleet: mended.append(fleet) or True
    s.show("ships_low")
    left = m.mend(s.color, [0, 1, 2])
    check("an idle fleet under 60% of its energy is sent to repair before anything else, and is none to send; the others are",
          (round(m.fleet_energy(s.color, 0)) < 60, mended, left), (True, [0], [1, 2]))
    a = zone_map([STAR("ships_map")], on_tap=[STAR("ship_popup")], then=[[STAR("ship_page")], [STAR("ship_list")], [STAR("ship_forecast")], [STAR("fleet_79")]])
    a.origin = (-100.0, 141.1)
    got, taps = a.fight_ship(186.5, 596.8), flat(a)
    check("the big yellow ship is fought: the ship, 前往 of its popup, 袭击 of its page, the strongest fleet's card, and 袭击 of 战斗预估, which says 大胜; "
          "the fleet is under way on the plain map", (got, close(taps, [(186, 597), (300, 580), (247, 708), (230, 236), (336, 604)])), (True, True))
    even = cv2.imread(os.path.join(PAGES, STAR("ship_forecast") + ".png"))
    even[470:560, 500:660] = even[470:560, 300:460]         # (another verdict where 大胜 stood)
    MADE["forecast_even"] = even
    a = zone_map([STAR("ships_map")], on_tap=[STAR("ship_popup")], then=[[STAR("ship_page")], [STAR("ship_list")], ["forecast_even"], [STAR("ship_page")], [STAR("ship_popup")],
                                                                       [STAR("ships_map")]])
    a.origin = (-100.0, 141.1)
    got, taps = a.fight_ship(186.5, 596.8), flat(a)
    check("... a forecast that does not say 大胜: 取消, the ship's page and its popup are closed, and the ship is not gone to again for a while",
          (got, (336, 604) in taps, close(taps[4:6], [(160, 604), (248, 785)]), len(taps)), ("weak", False, True, 7))
    a = zone_map([STAR("ships_map")], on_tap=[STAR("base_popup")], then=[[STAR("ships_map")]])
    a.origin = (-100.0, 141.1)
    got, taps = a.fight_ship(186.5, 596.8), flat(a)
    check("... a big yellow thing whose popup is no 远航哨舰's: its 前往 is not tapped, the popup is closed by a tap on the map", (got, len(taps), (300, 580) in taps), ("other", 2, False))
    if os.path.exists(os.path.join(PAGES, STAR("offer_explore") + ".png")):
        a = zone_map([STAR("ships_map")], on_tap=[STAR("offer_explore")], then=[[STAR("ships_map")]])
        a.origin = (-100.0, 141.1)
        check("... a thing for sale that came up over the tap is closed, and the ship is not taken for another thing (a try that did not come about)",
              (a.fight_ship(186.5, 596.8), len(a.taps)), (False, 2))
    a = zone_map([STAR("ships_map")])
    a.origin = (-100.0, 141.1)
    check("... a tap that opened nothing is a try that did not come about, not a thing that is no ship", (a.fight_ship(186.5, 596.8), len(a.taps)), (False, 1))
    # (a method must not bear the name of a thing the classes keep on the object: WorldBoss keeps the dice button's place in
    # self.attack, and a method of that name was hidden by it on the phone, where every run goes by the main page)
    import ast as _ast
    kept, made = set(), {}
    for _mod in ("zone_explore.py", "world_boss.py", "arena_fight.py", "daily_tasks.py", "star_map.py"):
        _tree = _ast.parse(open(os.path.join(os.path.dirname(os.path.abspath(sm.__file__)), _mod), encoding="utf-8").read())
        for _node in _ast.walk(_tree):
            if isinstance(_node, _ast.ClassDef):
                made.update({f.name: _mod for f in _node.body if isinstance(f, _ast.FunctionDef)})
            _targets = list(_node.targets) if isinstance(_node, _ast.Assign) else [_node.target] if isinstance(_node, (_ast.AugAssign, _ast.AnnAssign)) else []
            while _targets:                 # (self.x = ..., and self.x in a tuple of targets; not what stands inside an index)
                _target = _targets.pop()
                if isinstance(_target, (_ast.Tuple, _ast.List)):
                    _targets.extend(_target.elts)
                elif isinstance(_target, _ast.Starred):
                    _targets.append(_target.value)
                elif isinstance(_target, _ast.Attribute) and isinstance(_target.value, _ast.Name) and _target.value.id == "self":
                    kept.add(_target.attr)
    check("no method of these scripts bears the name of something they keep on the object (self.attack is the dice button's place: the ship is fought by "
          "fight_ship; self.fights is the arena's count: the boss fight's loop is fight_through)",
          (sorted(n for n in made if n in kept), "attack" in kept, "fights" in kept, hasattr(sm.StarMap, "fight_ship"), hasattr(world_boss.WorldBoss, "fight_through")),
          ([], True, True, True, True))
    # (nor the name of a method of the classes it is built on that is called in another way: DailyTasks.key presses a key of
    # the device, and a StarMap.key(a, b) for a block's name would have answered its calls)
    import inspect as _inspect
    hidden = []
    for _klass in sm.StarMap.__mro__[:-1]:
        for _name, _fn in vars(_klass).items():
            _below = next((vars(p)[_name] for p in _klass.__mro__[1:-1] if _name in vars(p)), None)
            if _name != "__init__" and _inspect.isfunction(_fn) and _inspect.isfunction(_below) and list(_inspect.signature(_fn).parameters) != list(_inspect.signature(_below).parameters):
                hidden.append(f"{_klass.__name__}.{_name}")
    check("... and a method that stands in for one of the classes below takes what that one takes (but the arena's fight, which is its own: the boss's "
          "loop is not run by an arena)", hidden, ["ArenaFight.fight"])
    hn = zone_map([STAR("ships_map")])
    hn.origin, hn.verified = (-100.0, 141.1), True
    fought = []
    hn.fight_ship = lambda x, y: fought.append((round(x), round(y))) or True
    s.show(STAR("ships_map"))
    went = hn.hunt(s.color)
    hn.note_ships(s.color)
    check("the hunt: a ship in sight is noted by its cell, gone to, and fought; while the fleet is under way it is not noted anew, though it stands there still",
          (went, fought, hn.ships, [round((t - time.time()) / 60) for t in hn.ships_off.values()]), (True, [(186, 597)], {}, [10]))
    hn = zone_map([STAR("ships_map")])
    hn.origin, hn.verified = (-100.0, 141.1), True
    calls = []
    hn.fight_ship = lambda x, y: (calls.append((round(x), round(y))), "again" if len(calls) == 1 else True)[1]
    s.show(STAR("ships_map"))
    check("... 星际指令 bought in the middle of it: the ship is found again by sight and the attack made anew", (hn.hunt(s.color), calls), (True, [(186, 597)] * 2))
    hn = zone_map([STAR("ships_map")])
    hn.origin, hn.verified, hn.ships, hn.ships_off = (-100.0, 141.1), True, {(14, 16): 0}, {}
    hn.fight_ship = lambda x, y: calls.append("far") or True
    s.show(STAR("fleet_79"))
    check("... a ship that was noted and is gone is not replaced by the yellow ship further off on the same view: forgotten, no attack",
          (hn.hunt(s.color), hn.find_ship((14, 16)), "far" in calls, hn.ships), (False, None, False, {}))
    dark = cv2.imread(os.path.join(PAGES, STAR("ships_map") + ".png"))
    dark[86:112, 240:334] = (53, 51, 12)                     # (fleet 1's bar without a fill)
    MADE["ships_unread"] = dark
    hn = zone_map(["ships_unread"])
    hn.origin, hn.verified = (-100.0, 141.1), True
    hn.fight_ship = lambda x, y: calls.append("unread") or True
    s.show("ships_unread")
    check("... not with the fleet's energy not read", (hn.fleet_energy(s.color, 0), hn.hunt(s.color), "unread" in calls), (None, False, False))
    hn = zone_map(["ships_low"])
    hn.origin, hn.verified = (-100.0, 141.1), True
    hn.fight_ship = lambda x, y: fought.append("low") or True
    s.show("ships_low")
    check("... not with the fleet under 60% of its energy (its repair did not come about): the ship stays noted, nothing is tapped",
          (hn.hunt(s.color), fought, len(hn.ships), hn.taps), (False, [(186, 597)], 1, []))
    hn = zone_map([STAR("ships_map")])
    hn.origin, hn.verified = (-100.0, 141.1), True
    hn.fight_ship = lambda x, y: "weak"
    s.show(STAR("ships_map"))
    first = hn.hunt(s.color)
    hn.note_ships(s.color)
    rest = [round((t - time.time()) / 60) for t in hn.ships_off.values()]
    hn.ships_off = {cell: time.time() - 1 for cell in hn.ships_off}
    hn.note_ships(s.color)
    check("... a ship whose forecast said no is left alone for half an hour: not noted again on the next view, and noted anew after that time",
          (first, rest, len(hn.ships)), (False, [30], 1))
    hn = zone_map([STAR("ships_map")])
    hn.origin, hn.verified = (-100.0, 141.1), True
    tries = []
    hn.fight_ship = lambda x, y: tries.append(1) and False
    s.show(STAR("ships_map"))
    went = [hn.hunt(s.color), hn.hunt(s.color), hn.hunt(s.color)]
    check("... an attack that did not come about is tried once more on a later look, then the ship rests", (went, len(tries), len(hn.ships), len(hn.ships_off)), ([False] * 3, 2, 0, 1))
    hn = zone_map([STAR("fleet_79")])
    hn.origin, hn.verified, hn.ships, hn.ships_off = (-100.0, 141.1), True, {(13, 21): 0}, {}
    s.show(STAR("fleet_79"))
    check("... a ship that was noted and is not there any more (sunk by somebody) is forgotten, and nothing is tapped", (hn.hunt(s.color), hn.ships, hn.taps), (False, {}, []))
    for page, want, what in ((STAR("repair_ask"), (157, 529), "the prompt of 修理舰队 by its 取消"), (STAR("fleets_79"), (248, 868), "我的舰队 by its 点击空白处关闭"),
                             (STAR("ship_forecast"), (160, 604), "战斗预估 by its 取消 (never its 袭击)"), (STAR("ship_page"), (248, 785), "a ship's page by its 点击空白处关闭")):
        # (开图's own way, and the routine's: a timed run finds the page that 开图 was cut off on)
        for who, film in (("开图", h), ("the routine", Film([page]))):
            got = home_tap(film, page)
            check(f"way home from {page} ({who}): {what}", got is not None and abs(got[0] - want[0]) <= 2 and abs(got[1] - want[1]) <= 2, True)

# ---- 开图 of a zone the base has just moved to: our base is looked for on its map, and nothing is sent before it stands there
if "zone_map" in globals() and os.path.exists(os.path.join(PAGES, STAR("base_pin_06") + ".png")):
    f = zone_map([STAR("base_pin_06")])     # (彼岸06区 on 2027-01-01, the walk's second view: our base's pin in the cell (17, 13))
    f.origin, f.need_base = (-245.2, 141.1), True
    f.state = {"sent": {}, "open": {}, "zones": {}}
    f.set_zone("06")
    f.title = f.cut_title(s.show(STAR("ships_map")))
    f.x0, f.y0, f.cols, f.rows, f.origin = 7001, 8645, 45, 40, (-245.2, 141.1)
    got = f.find_base()
    check("our own base on a zone's map is found by its marker, the green pin in its cell, and kept in the zone's plan; no 探索 is tapped for it",
          (got, f.plan.get("base"), [w for _, _, w in f.taps if "探索" in w]), ((17, 13), [17, 13], []))
    asked = []
    f.pick = lambda col, row: asked.append((col, row)) or None
    f.mine_round = lambda idle: "none"
    f.coins = 1004
    f.round()
    check("... the round of a numbered zone without a given base takes it from there, and the blocks nearest to it come first",
          (f.base, asked[:1], f.middle(*next(f.blocks()))), ((17, 13), [(16, 11)], (16, 11)))
    f = zone_map([STAR("mines_06")])        # (a view of the same zone that does not show it)
    f.origin, f.need_base, f.coins = (-463.4, 141.1), True, 1004
    f.state = {"sent": {}, "open": {}, "zones": {"06": {"sent": {}, "open": {}, "base": [3, 3]}}}
    f.set_zone("06")
    f.title = f.cut_title(s.show(STAR("ships_map")))
    f.x0, f.y0, f.cols, f.rows, f.origin = 7001, 8645, 45, 40, (-463.4, 141.1)
    f.pick = lambda col, row: asked.append("a block is picked") or None
    f.bring = lambda c, r, exact=False: (190.0, 430.0)          # (the walk's views: the film shows the same page at each)
    asked[:] = []
    came = f.round()
    check("... a zone whose map does not show our base (it stands in another zone, or has not landed): nothing is sent, the round says none with a fleet "
          "counted idle, so that the next visit looks again; a cell remembered from before is forgotten",
          (came, f.round_idle, asked, f.base, "base" in f.plan, f.taps), ("none", 1, [], None, False, []))
    given = zone_map([STAR("mines_06")])
    check("... a base given with --base, and the battlefield, are not looked for", (given.need_base, sm.StarMap.need_base), (False, False))
    f.coins, mined_ = 120, []
    f.mine_round = lambda idle, away=False: mined_.append((list(idle), away)) or "none"
    came = f.round()
    check("... with few 幻想币 the fleets sit in mines also while our base is not on the map: every mine is a long way off then, this zone's as well; no "
          "block is opened", (came, mined_, asked, f.round_idle), ("none", [([0, 1, 2, 3, 4], True)], [], 1))
    f.auto, f.zone_sure, f.coins = True, True, 1004
    f.round()
    check("... the generic run, whose zone's map does not show our base, reads the galaxy's page anew on its next visit: the base has moved",
          f.zone_sure, False)
    off = zone_map([STAR("base_pin_06")])
    off.origin, off.need_base = (-245.2 - 30 * sm.CELL, 141.1), True       # (the view believed thirty cells further right: the pin's cell is off the grid)
    off.state = {"sent": {}, "open": {}, "zones": {}}
    off.set_zone("06")
    off.title = off.cut_title(s.show(STAR("ships_map")))
    off.x0, off.y0, off.cols, off.rows, off.origin = 7001, 8645, 45, 40, (-245.2 - 30 * sm.CELL, 141.1)
    views = []
    off.bring = lambda c, r, exact=False: views.append((c, r)) or (190.0, 430.0)
    check("... a marker that falls off the grid (the view is believed elsewhere) is none, and does not end the walk: every view is looked at",
          (off.find_base(), len(views)), (None, 6))
    kept = zone_map([STAR("map_06")])
    kept.need_base = True
    kept.state = {"sent": {}, "open": {}, "zones": {"06": {"sent": {}, "open": {}, "base": [17, 13], "base_seen": time.time() - 3600}}}
    kept.set_zone("06")
    kept.title = kept.cut_title(s.show(STAR("ships_map")))
    kept.x0, kept.y0, kept.cols, kept.rows, kept.origin = 7001, 8645, 45, 40, sm.ORIGIN_TL
    kept.all_at = lambda key, gs, th=0.9: [] if key == "ZZsOwnBase" else sm.StarMap.all_at(kept, key, gs, th)  # (no pin in sight on that walk)
    walked = []
    kept.bring = lambda c, r, exact=False: walked.append((c, r)) or (190.0, 430.0)
    kept.auto, kept.zone_sure = True, True
    sure = (kept.find_base(), kept.plan.get("base"), kept.base_guess, list(walked))
    kept.plan["base_seen"] = time.time() - sm.BASE_TRUST - 5
    stale = (kept.find_base(), kept.plan.get("base"), kept.base_guess, "base_seen" in kept.plan)
    kept.plan.update(base=[17, 13], base_seen=time.time())
    kept.zone_sure = False
    check("... a base whose marker was seen in this zone not long ago and is out of sight now (the lines of fleets on their way home end on it: jx "
          "2027-01-01, three 返航中, and nothing was opened) stays where it is known, as long as the galaxy's page has just said that it stands in this "
          "zone: only its own place is looked at, and the cell counts as a guess. One seen too long ago, or without the page's word, is looked for on "
          "the whole map and forgotten when it is not there",
          (sure, stale, kept.find_base(), kept.plan.get("base")), (((17, 13), [17, 13], True, [(17, 13)]), (None, None, False, False), None, None))
    ban = zone_map([STAR("map_06_banner")])
    ban.origin, ban.need_base = sm.ORIGIN_TL, True
    ban.state = {"sent": {}, "open": {}, "zones": {"06": {"sent": {}, "open": {}, "base": [2, 30]}}}
    ban.set_zone("06")
    ban.title = ban.cut_title(s.show(STAR("map_06_banner")))
    ban.x0, ban.y0, ban.cols, ban.rows, ban.origin = 7001, 8645, 45, 30, sm.ORIGIN_TL
    ban.all_at = lambda key, gs, th=0.9: [] if key == "ZZsOwnBase" else sm.StarMap.all_at(ban, key, gs, th)   # (no pin in sight on that walk)
    ban.bring = lambda c, r, exact=False: (190.0, 430.0)
    check("... a walk that saw the banner of a tracked task over the map's first rows and no base does not say that the base is elsewhere: the map "
          "could not be gone through, and what the plan remembers stays", (ban.find_base(), ban.plan.get("base")), (False, [2, 30]))

# ---- 开图 with few 幻想币: the fleets only sit in mines (the user, 2027-01-01; jx's pages of that day, 彼岸06区)
MINE_PAGES = ("bag", "bag_473", "mines_06", "map_mines", "mine_popup", "mine_popup_mid", "mine_popup_big", "mine_page", "mine_page_06", "mine_page_mid", "mine_list", "mine_sent")
if "zone_map" in globals() and all(os.path.exists(os.path.join(PAGES, STAR(n) + ".png")) for n in MINE_PAGES):
    w = MapFilm([STAR("map_battle")], on_tap=[STAR("bag_473")], then=[[STAR("map_battle")]])
    got, taps = w.count_coins(), flat(w)
    old = MapFilm([STAR("map_battle")], on_tap=[STAR("bag")], then=[[STAR("map_battle")]])
    check("幻想币 are counted in 星际背包: its button, the count under the coin's picture wherever the coin stands among the things, the page closed; "
          "473 and 1738 are no few, 299 would be",
          (got, close(taps, [(38, 735), (248, 797)]), w.low(), old.count_coins(), old.low(), (setattr(old, "coins", 299), old.low())[1]),
          (473, True, False, 1738, False, True))
    w = MapFilm([STAR("map_battle")], on_tap=[STAR("map_battle")])
    check("... a bag that does not open: the coins are not known, which is not few (the run buys as it did), and nothing else is tapped",
          (w.count_coins(), w.low(), sorted(set(flat(w)))), (None, False, [(38, 735)]))
    for page, want, what in ((STAR("bag"), (248, 797), "星际背包 by its 点击空白处关闭"), (STAR("mine_page_06"), (248, 830), "a mine's page by its 点击空白处关闭")):
        for who, film in (("开图", h), ("the routine", Film([page]))):
            got = home_tap(film, page)
            check(f"way home from {page} ({who}): {what}", got is not None and abs(got[0] - want[0]) <= 2 and abs(got[1] - want[1]) <= 2, True)
    # (a dispatch that the game answers with its prompt for 星际指令)
    b = MapFilm([STAR("coord_7048_8537")], on_tap=[STAR("dispatch_far")], then=[[STAR("buy_actions")], [STAR("coord_7048_8537")], [STAR("map_battle")]])
    b.origin, b.coins = sm.ORIGIN_TL, 200
    went = b.send(154.8, 193.3, 0, "a block")
    check("with fewer than 300 幻想币 the game's prompt for 星际指令 is answered by 取消: nothing is bought, the visit ends there and the run does not",
          (went, b.buys, [what.split(" (")[0] for _, _, what in b.taps][-1], b.short, b.blocked, b.coins), (False, 0, "取消", True, None, 200))
    b = MapFilm([STAR("coord_7048_8537")], on_tap=[STAR("dispatch_far")], then=[[STAR("buy_actions")], [STAR("buy_actions")], [STAR("coord_7048_8537")], [STAR("map_battle")]])
    b.origin = sm.ORIGIN_TL
    went = b.send(154.8, 193.3, 0, "a block")
    check("... coins that are not known: 确定 is tapped; a purchase that fails is taken for none left (the fleets go to the mines), the prompt is left by "
          "取消, and the run goes on (it used to end there: jx 12-31 20:24, seven hours with nothing done)",
          (went, b.buys, [what.split(" (")[0] for _, _, what in b.taps][-2:], b.short, b.blocked, b.coins, b.low()), (False, 0, ["确定", "取消"], True, None, 0, True))
    b = MapFilm([STAR("coord_7048_8537")], on_tap=[STAR("dispatch_far")],
                then=[[STAR("buy_actions")], [STAR("buy_gift")], [STAR("coord_7048_8537")], [STAR("dispatch_far")], [STAR("map_tl_sent")]])
    b.origin, b.coins = sm.ORIGIN_TL, 473
    check("... with 473 they are bought as before, and 323 are left in the count", (b.send(154.8, 193.3, 0, "a block"), b.buys, b.coins, b.low()), (True, 1, 323, False))
    # (the mines on the map, their popup, their page)
    marks = {n: [(round(x), round(y)) for x, y in h.mine_marks(s.show(STAR(n)))] for n in ("mines_06", "map_mines", "map_battle", "ships_map")}
    check("the mines on the map by the crossed swords at their top-left cell, also one half under fog; one at the page's left side, under its buttons, is none",
          (close(marks["mines_06"], [(207, 190), (166, 604)]), close(marks["map_mines"], [(338, 262), (400, 594)]), marks["map_battle"], marks["ships_map"]),
          (True, True, [], []))
    pops = [h.mine_popup(s.show(STAR(n))) for n in ("mine_popup", "mine_popup_mid", "mine_popup_big", "ship_popup", "base_popup", "fog_popup")]
    check("a mine's popup by 前往 with 河矿脉- of its name left of it and above (基础星河矿脉-星域币, 中型星河矿脉-星域币; a 超大星河矿脉-原石, whose "
          "picture is wider and its name farther left: jx 2027-01-01, \"The mine's popup is not seen after the tap\" four times); a ship's, our army's "
          "base's and a cell's are none, and a mine's is no 远航哨舰's",
          ([p is not None and (int(p.x), int(p.y)) for p in pops], [h.ship_popup(s.show(STAR(n))) for n in ("mine_popup", "mine_popup_mid", "mine_popup_big")]),
          ([(334, 187), (293, 601), (396, 473), False, False, False], [None, None, None]))
    lefts = [(s.show(STAR(n)), h.mine_left(s.color, h.popup_name(s.gray, h.mine_popup(s.gray))))[1] for n in ("mine_popup", "mine_popup_mid", "mine_popup_big")]
    check("the time a mine is still there, read from its popup under its name, whatever the mine's size: 00:26:15, 01:35:45 and 02:26:35; none without a name",
          (lefts, h.mine_left(s.color, None)), ([26 * 60 + 15, 3600 + 35 * 60 + 45, 2 * 3600 + 26 * 60 + 35], None))
    import re as _re
    said = set(_re.findall(r'save_debug\("([a-z_0-9]+)"\)', open(sm.__file__, encoding="utf-8").read()))
    check("every picture 开图 says it keeps is one that is kept without --debug-shots (the page of a mine whose resource has no picture was not: the log "
          "named a picture that was never written)", (sorted(said - set(dt.KEPT)), "zs_mine_kind" in said), ([], True))
    pages = {n: (h.mine_page(s.show(STAR(n))), h.mine_kind(s.gray), [(round(x), round(y)) for x, y in h.mine_seats(s.gray)])
             for n in ("mine_page", "mine_page_06", "mine_page_mid", "mine_list", "ship_page")}
    check("a mine's page: what it gives by the picture after 每开采N点可获得 (星核, 星域币), and its free seats by their 可派舰队 (two of six beside guards and "
          "our own fleets, three of six, all nine of a 中型); under the list of fleets, and on a ship's page, there is none",
          (pages["mine_page"][:2], close(pages["mine_page"][2], [(328, 484), (328, 563)]), pages["mine_page_06"][:2],
           close(pages["mine_page_06"][2], [(170, 484), (170, 563), (328, 563)]), pages["mine_page_mid"][:2],
           len(pages["mine_page_mid"][2]), pages["mine_list"][0], pages["ship_page"][0]),
          ((True, "core"), True, (True, "xyb"), True, (True, "xyb"), 9, False, False))
    # (a mine is opened and sat in: jx 2027-01-01 04:19, fleet 5 into a free seat of 基础星河矿脉-星域币 by hand, one 星际指令)
    VIEW = (-463.4, 141.1)                  # (the view of mines_06 as the phone's walk had it: the mark at (207, 190) is the cell (32, 2), x7033,y8647)
    def mining(pages, **more):
        f = zone_map(pages, **more)
        f.origin, f.verified, f.mines = VIEW, True, {(32, 2): {"seen": time.time()}}
        f.far_looked = time.time()          # (the other zones were looked at a moment ago: these are the own zone's checks)
        return f
    o = mining([STAR("mines_06")], on_tap=[STAR("mine_popup")], then=[[STAR("mine_page_06")]])
    got, taps = o.open_mine((32, 2)), flat(o)
    check("a mine that was noted is opened: found by its mark near its cell's place, the mark tapped, 前往 of its popup; what it gives, its free seats and "
          "its time are read, and the view counts as not borne out",
          (got[0], len(got[1]), got[2], close(taps, [(207, 190), (334, 187)]), o.verified, o.mines[(32, 2)]["kind"]), ("xyb", 3, 26 * 60 + 15, True, False, "xyb"))
    big_go = h.mine_popup(s.show(STAR("mine_popup_big")))
    def big_mine(at, opens):
        """A mine whose popup shows its name; 前往 with it only once the mine was brought to the page's middle, where `opens`."""
        f = mining([STAR("mines_06")])
        f.moved, f.left = [], []
        f.find_mine = lambda cell: at
        f.bring = lambda c, r, exact=False: f.moved.append(exact) or (190.0, 430.0)
        f.mine_popup = lambda gs: big_go if opens and f.moved else None
        f.all_at = lambda key, gs, th=0.9: [big_go] if key == "ZZsMineName" else sm.StarMap.all_at(f, key, gs, th)
        f.wait_plain = lambda told, wait: f.shot()
        f.leave_ship = lambda x, y: f.left.append((round(x), round(y))) or True
        f.popup_name, f.mine_left = (lambda gs, go: big_go), (lambda color, name: 600)
        f.tap_to = lambda at, what, page, **more: True
        f.mine_kind, f.mine_seats = (lambda gs: "core"), (lambda gs: [(170.5, 484.0)])
        return f
    o = big_mine((207.0, 190.0), True)
    got = o.open_mine((32, 2))
    p = big_mine((300.0, 190.0), False)
    check("... a mine whose popup shows its name and no 前往 where its mark stood (a big mine's popup reaches farther right than the part of the page a "
          "small one's fits in) is brought to the page's middle and tapped again, once; one that was brought there before its tap is not tapped twice",
          (got, flat(o), o.moved, o.left, p.open_mine((32, 2)), flat(p), p.moved),
          (("core", [(170.5, 484.0)], 600), [(207, 190), (207, 190)], [True], [(207, 190)], False, [(300, 190)], [True]))
    if all(os.path.exists(os.path.join(PAGES, STAR(n) + ".png")) for n in ("seat_page", "seat_chosen", "seat_fight")):
        held = {n: [(round(x), round(y)) for x, y in h.mine_holders(s.show(STAR(n)))] for n in ("seat_page", "mine_page_06", "mine_page_mid", "ship_page")}
        check("the seats of a mine's page that another holds, by 战力: of the label under each (three guards; none where all nine seats are free, nor on a "
              "ship's page); the seat of a fleet of our own, which shows what it mines a minute, is none",
              held, {"seat_page": [(170, 465), (170, 544), (248, 544)], "mine_page_06": [(248, 465), (328, 465), (248, 544)], "mine_page_mid": [], "ship_page": []})
        s.show(STAR("seat_chosen"))
        lit = (h.seat_button(s.color, (170.0, 465.0)), h.seat_button(s.color, (248.5, 543.5)))
        s.show(STAR("seat_page"))
        check("袭击 under a held seat that was tapped, by its teal: under that seat and no other, and not before the tap",
              (lit, h.seat_button(s.color, (170.0, 465.0))), ((True, False), False))
        a = mining([STAR("seat_page")], on_tap=[STAR("seat_chosen")], then=[[STAR("seat_fight")], [STAR("ship_list")], [STAR("ship_forecast")], [STAR("fleet_79")]])
        got, taps = a.take_seat(0, (170.0, 465.0), 207.0, 190.0), flat(a)
        check("a held seat is fought for (the user, 2027-01-01: \"如果有人抢，比我船小的直接打\"): the seat, 袭击 under it, 袭击 of its holder's page (抢夺采集点), the "
              "fleet's card, and 袭击 of 战斗预估, which says 大胜; the fleet is under way",
              (got, close(taps, [(170, 465), (170, 533), (247, 708), (230, 236), (336, 604)])), (True, True))
        a = mining([STAR("seat_page")], on_tap=[STAR("seat_chosen")], then=[[STAR("seat_fight")], [STAR("ship_list")], ["forecast_even"], [STAR("seat_fight")], [STAR("seat_page")],
                                                                          [STAR("mines_06")]])
        got, taps = a.take_seat(0, (170.0, 465.0), 207.0, 190.0), flat(a)
        check("... a holder the forecast gives no 大胜 over is not fought: 取消, its page and the mine's are closed",
              (got, (336, 604) in taps, close(taps[4:], [(160, 604), (248, 785), (248, 830)])), ("weak", False, True))
        a = mining([STAR("seat_page")])
        got, taps = a.take_seat(0, (170.0, 465.0), 207.0, 190.0), flat(a)
        check("... a seat that shows no 袭击 after its tap (a fleet of our own army) is none to fight: nothing is tapped where the button would be",
              (got, (170, 533) in taps, all(t == (170, 465) for t in taps)), ("none", False, True))
        z = mining([STAR("mines_06")])
        seats = [(170.0, 465.0), (170.0, 543.5), (248.5, 543.5)]
        z.mines = {(32, 2): {"seen": time.time(), "kind": "xyb", "held": list(seats), "at": (207.0, 190.0)}}
        answers, tried = iter(["weak", True, "none"]), []
        z.take_seat = lambda fleet, seat, x, y: tried.append((fleet, seat)) or next(answers)
        check("... holder after holder: one that was no 大胜 is not tried again by that fleet or a smaller one, nor one a fleet of ours set out for; with "
              "none left the mine rests",
              ([z.seat_fight((32, 2), f) for f in (0, 0, 1, 1)], tried), (["next", True, None, None], [(0, seats[0]), (0, seats[1]), (1, seats[2])]))
        z.mines[(32, 2)]["found"] = [{"seat": seats[0], "fleet": 3, "what": "weak", "at": time.time()},
                                     {"seat": seats[1], "fleet": 0, "what": "weak", "at": time.time() - sm.MINE_FULL - 5},
                                     {"seat": seats[2], "fleet": 0, "what": "ours", "at": time.time() - 60}]
        answers, tried = iter(["fleet", "again", False, "weak"]), []
        check("... what a smaller fleet could not beat a stronger one tries; what was found of a holder counts for a quarter of an hour; a fleet that "
              "cannot go, 星际指令 bought meanwhile and a fight that did not come about are none of the holder's",
              ([z.seat_fight((32, 2), f) for f in (0, 0, 0)], tried, z.seat_fight((32, 2), 4), len(z.mines[(32, 2)]["found"])),
              (["fleet", "next", False], [(0, seats[0])] * 3 + [(4, seats[1])], None, 3))
        two = mining([STAR("mines_06")])
        two.mines = {(32, 2): {"seen": time.time(), "kind": "xyb", "held": list(seats), "at": (207.0, 190.0)}}
        two.take_seat = lambda fleet, seat, x, y: "weak"
        check("... two holders that were no 大胜 and the mine rests, with a third not looked into",
              [two.seat_fight((32, 2), 0) for _ in range(3)], ["next", None, None])
        made = cv2.imread(os.path.join(PAGES, STAR("seat_page") + ".png"))
        made[430 * 2:515 * 2, 369 * 2:445 * 2] = made[430 * 2:515 * 2, 290 * 2:366 * 2]     # (a free seat in the outer column, as a big mine has)
        MADE["seat_outer"] = made
        check("... a free seat in the grid's outer column is one (a mine of twenty-five seats: a fleet is not sent to fight where it can sit)",
              close([(round(x), round(y)) for x, y in h.mine_seats(s.show("seat_outer"))], [(328, 484), (407, 484), (328, 563)]), True)
        z = mining([STAR("mines_06")])
        z.mines, z.mine_scan = {(32, 2): {"seen": time.time(), "kind": "xyb"}}, time.time()
        z.open_mine = lambda cell: z.mines[cell].update(held=[(170.0, 465.0)], at=(207.0, 190.0)) or ("xyb", [], 3600)
        fights, fought = iter(["next", "fleet", True, None]), []
        z.seat_fight = lambda cell, fleet: fought.append(fleet) or next(fights)
        z.leave_ship = lambda x, y: True
        check("... a mine without a free seat whose seats others hold: the idle fleets fight for them, fleet after fleet, the mine opened anew for each "
              "try; a fleet that cannot go is left out and the next one tried; with no holder left to fight the mine rests as a full one",
              (z.mine_zone([0, 1, 2]), fought, sorted(z.skip_fleets), z.mines[(32, 2)].get("full", 0) > time.time()), ((1, True), [0, 0, 1, 2], [0], True))
        z = mining([STAR("mines_06")])
        z.mines, z.mine_scan = {(32, 2): {"seen": time.time(), "kind": "xyb"}}, time.time()
        z.open_mine = lambda cell: z.mines[cell].update(held=[(170.0, 465.0)], at=(207.0, 190.0)) or ("xyb", [], 3600)
        z.seat_fight = lambda cell, fleet: False
        z.leave_ship = lambda x, y: True
        check("... a fight that did not come about says nothing of the mine: it is not put to rest",
              (z.mine_zone([0, 1]), "full" in z.mines[(32, 2)]), ((0, False), False))
    if all(os.path.exists(os.path.join(PAGES, STAR(n) + ".png")) for n in ("seat_players", "mine_page_large", "popup_bright")):
        rounded = lambda seats: [(round(x), round(y)) for x, y in seats]
        sp = s.show(STAR("seat_players"))       # (jx, 2027-01-01 23:36: a 基础 mine of the battlefield, its six seats held by players of 铸星)
        check("the seats that players of another army hold, by the red of the name under each (the user: \"如果有人抢，比我船小的直接打\"; the label "
              "under such a seat names the army, not 战力:, and the mine passed for one with nobody to fight): all six; by 战力: alone none, and no seat is free",
              (close(rounded(h.mine_holders(sp, s.color)), [(170, 464), (249, 464), (328, 464), (170, 543), (249, 543), (328, 543)]), h.mine_holders(sp), h.mine_seats(sp),
               bool(h.mine_page(sp))), (True, [], [], True))
        lg = s.show(STAR("mine_page_large"))    # (jx, 2027-01-01 19:14: a 大型 mine of 彼岸04区, fifteen seats)
        check("... a page with guards, players of our own army (a green name, 本军) and free seats: the seven guards and nobody else; five seats are free, "
              "those of the outer columns among them",
              (rounded(h.mine_holders(lg, s.color)) == rounded(h.mine_holders(lg)), len(h.mine_holders(lg)), h.enemy_seats(s.color),
               close(rounded(h.mine_seats(lg)), [(92, 484), (249, 484), (407, 484), (328, 563), (407, 563)]), bool(h.mine_page(lg))), (True, 7, [], True, True))
        # (the user, 2027-01-02: "一般如果是大矿那种5x5的，去第二排以后得". No mine of twenty-five was seen from inside: its first row is
        # made here of the second row of the 大型 one, whose own first row is barred)
        top = cv2.imread(os.path.join(PAGES, STAR("mine_page_large") + ".png"))
        a, b = int(round((385.25 + 78.75 - 27.0) * 2)), int(round((385.25 + 78.75 + 52.0) * 2))    # (a row's seats with the two lines under each)
        top[a - 157:b - 157, 100:890] = top[a:b, 100:890]
        MADE["mine_first_row"] = top
        tp = s.show("mine_first_row")
        free, held = rounded(h.mine_seats(tp)), rounded(h.mine_holders(tp, s.color))
        check("in a big mine with seats in the grid's first row, the seats of the second row and the later ones come first, row by row, and those of the "
              "first row last: the free seats, and the held ones; a mine without a first row is read as before",
              (close(free, [(92, 484), (249, 484), (407, 484), (328, 563), (407, 563), (92, 405), (249, 405), (407, 405)], slack=3),
               [y < 430 for _, y in held], h.back_rows([(170.0, 385.0), (92.0, 700.0), (328.0, 464.0), (92.0, 464.0)]),
               rounded(h.mine_seats(lg)) == rounded(sorted(h.mine_seats(lg), key=lambda p: (round(p[1] / 10), p[0])))),
              (True, [False] * 7 + [True] * 2, [(92.0, 464.0), (328.0, 464.0), (92.0, 700.0), (170.0, 385.0)], True))
        # (the user, 2027-01-02: "大矿抢的打是按3排以后")
        grid = lambda n: (s.show(n if n in MADE else STAR(n)), ["".join("x" if h.barred(s.gray, c, r) else "." for c in range(1, 6)) for r in range(1, 6)],
                          h.big_mine(s.gray, h.mine_seats(s.gray), h.mine_holders(s.gray, s.color)), h.big_mine(s.gray))[1:]
        small, mid, none = ["xxxxx", "x...x", "x...x", "xxxxx", "xxxxx"], ["xxxxx"] + ["x...x"] * 3 + ["xxxxx"], ["....."] * 3
        check("the places of a mine page's grid that are no seats, by the crossed circle at each, and whether the mine is a big one, with its seats "
              "known and by the circles alone: a 基础 (six), a 中型 (nine), a 大型 (fifteen: a seat in an outer column; without one, no circle at the "
              "second row's ends and circles in the first row), the page made with a first row, and one with a seat in an outer column and a circle "
              "at the row's other end (a seat that is known there tells more than a circle: no mine of twenty-five was seen from inside)",
              {n: grid(n) for n in ("seat_players", "seat_page", "mine_page_mid", "mine_page_large", "mine_first_row", "seat_outer")},
              {"seat_players": (small, False, False), "seat_page": (small, False, False), "mine_page_mid": (mid, False, False),
               "mine_page_large": (["xxxxx"] + none + ["xxxxx"], True, True), "mine_first_row": (["....."] + none + ["xxxxx"], True, True),
               "seat_outer": (["xxxxx", "x....", "x...x", "xxxxx", "xxxxx"], True, False)})
        mp = s.show(STAR("mines_06"))
        check("... a capture that shows no crossed circle anywhere tells nothing of the mine's size: not taken for a big one (its second row's "
              "holders would go unfought for a circle that was not read), unless a seat is known in the outer ring: a holder in the first column, a "
              "free seat in the first row; seats of the middle alone say nothing",
              (h.big_mine(mp), h.fought_for(mp, [(170.0, 464.0), (249.0, 543.0)]), h.big_mine(mp, [], [(92.0, 543.0)]), h.big_mine(mp, [(249.0, 405.0)]),
               h.big_mine(mp, [(249.0, 484.0)], [(170.0, 464.0), (328.0, 622.0)])),
              (False, [(170.0, 464.0), (249.0, 543.0)], True, True, False))
        rows34 = [(92, 543), (170, 543), (249, 543), (92, 622), (407, 622)]
        lg, lg_held = s.show(STAR("mine_page_large")), h.mine_holders(s.gray, s.color)
        tp, tp_held = s.show("mine_first_row"), h.mine_holders(s.gray, s.color)
        sp, sp_held = s.show(STAR("seat_players")), h.mine_holders(s.gray, s.color)
        check("in a big mine a seat is fought for from the grid's third row on (the user: \"大矿抢的打是按3排以后\"): of the 大型 mine's seven guards "
              "the five of its third and fourth rows, the two of its second row not; the same five with a first row of seats; holders of the second "
              "row alone are nobody to fight; in a mine of six every holder is one, as before",
              (sm.FIGHT_ROW, len(lg_held), close(rounded(h.fought_for(lg, lg_held)), rows34, slack=3), len(tp_held), close(rounded(h.fought_for(tp, tp_held)), rows34, slack=3),
               h.fought_for(lg, [(249.0, 464.0), (407.0, 464.0)]), len(sp_held), rounded(h.fought_for(sp, sp_held)) == rounded(sp_held), [h.seat_row(p) for p in sp_held]),
              (3, 7, True, 9, True, [], 6, True, [2, 2, 2, 3, 3, 3]))
        o = mining([STAR("mines_06")], on_tap=[STAR("mine_popup")], then=[[STAR("mine_page_large")]])
        got = o.open_mine((32, 2))
        check("... the big mine's page is opened with those five noted as the ones to fight for, and its five free seats",
              (got is not None and got is not False and len(got[1]), close(rounded(o.mines[(32, 2)]["held"]), rows34, slack=3)), (5, True))
        full = cv2.imread(os.path.join(PAGES, STAR("mine_page_large") + ".png"))
        cell = lambda c, r: (slice(int(round((385.25 + (r - 1) * 78.75 - 27.0) * 2)), int(round((385.25 + (r - 1) * 78.75 - 27.0) * 2)) + 158),
                             slice(int(round((91.75 + (c - 1) * 78.75 - 38.0) * 2)), int(round((91.75 + (c - 1) * 78.75 - 38.0) * 2)) + 152))
        guard = full[cell(1, 3)].copy()
        for c, r in ((1, 2), (3, 2), (5, 2), (4, 3), (5, 3)):   # (a guard in each of its five free seats: no mine without a free seat
            full[cell(c, r)] = guard                            # in its outer columns was seen)
        MADE["mine_large_full"] = full
        fp, tried = s.show("mine_large_full"), []
        o = mining([STAR("mines_06")], on_tap=[STAR("mine_popup")], then=[["mine_large_full"]])
        got = o.open_mine((32, 2))
        o.take_seat = lambda fleet, seat, x, y: tried.append((round(seat[0]), round(seat[1]))) or True
        check("... a big mine without a free seat: of its twelve holders the seven of the third and fourth rows are noted, the mine is not taken for "
              "a full one, and the fleet fights for the first seat of the third row",
              (h.mine_seats(fp), len(h.mine_holders(fp, s.color)), got is not None and got is not False and got[1], len(o.mines[(32, 2)]["held"]),
               min(y for _, y in o.mines[(32, 2)]["held"]) > 530, "full" in o.mines[(32, 2)], o.seat_fight((32, 2), 0), close(tried, [(92, 543)], slack=3)),
              ([], 12, [], 7, True, False, True, True))
        reds = {n: (s.show(STAR(n)), h.enemy_seats(s.color))[1] for n in ("seat_page", "mine_page_06", "mine_page_mid", "seat_chosen", "ship_page", "mines_06")}
        check("... a fleet of our own, guards, free seats, a ship's page, the map: no seat of another army's player", reds, {n: [] for n in reds})
        o = mining([STAR("mines_06")], on_tap=[STAR("mine_popup")], then=[[STAR("seat_players")]])
        got = o.open_mine((32, 2))
        check("... the mine's page is opened with them noted as its holders: no free seat, six to fight for",
              (got is not None and got is not False and got[1], len(o.mines[(32, 2)]["held"])), ([], 6))
        dim = (cv2.imread(os.path.join(PAGES, STAR("seat_players") + ".png")) * 0.8).astype("uint8")
        MADE["seat_players_dim"] = dim          # (the page while it is still coming up: at 0.8 of its brightness)
        s.show("seat_players_dim")
        check("... read as the full page while the page is still coming up (the red is told by its colours' shares): the same six",
              close(rounded(h.enemy_seats(s.color)), [(170, 464), (249, 464), (328, 464), (170, 543), (249, 543), (328, 543)]), True)
        short = cv2.imread(os.path.join(PAGES, STAR("seat_players") + ".png"))
        short[(464 + 22) * 2:(464 + 38) * 2, (170 - 7) * 2:(170 + 38) * 2] = short[(464 + 22) * 2, (170 + 37) * 2]      # (the first seat's name: its
        MADE["seat_short_name"] = short         # server's mark and nothing after it, "S4 ·")
        s.show("seat_short_name")
        check("... a name that is as short as a name can be, the server's mark alone, is still one", len(h.enemy_seats(s.color)), 6)
        pb = s.show(STAR("popup_bright"))       # (jx, 2027-01-02 02:35: the popup of the cell x7125,y8666, ice in the open cells under 探索's left part)
        at = h.popup_cell(pb)
        check("探索 of a cell's popup that lies over a bright thing (the button is see-through: its score is under a label's, and five taps that each "
              "brought it were read as no 探索): known at its own place beside the cell, and by everything that asks for a cell's popup",
              (h.explore_shown(pb, 176.5, 422.5), at is not None and close([(round(at[0]), round(at[1]))], [(176, 422)]),
               h.near_popup(pb, 170.0, 430.0) is not None, h.unknown_page(pb)), (True, True, True, False))
        others = ("map_06", "mines_06", "ships_map", "mine_popup", "mine_popup_mid", "mine_popup_big", "ship_popup", "base_popup", "galaxy_fleet_popup", "army",
                  "base_shop", "seat_chosen", "buy_gift", "mine_page_06", "seat_players", "galaxy")
        plain = {n: (h.popup_cell(s.show(STAR(n))), h.explore_shown(s.gray, 176.5, 422.5)) for n in others}
        check("... the plain map, the popup of a mine, a ship, a base or a fleet, and the other pages of 星际探险 show no cell's popup by that score: the "
              "button of another thing's popup does not pass for 探索, nor does 探索度 of the bar on top",
              plain, {n: (None, False) for n in plain})
        tpl = cv2.imread(sm.single_find_map["ZZsExplore"], cv2.IMREAD_GRAYSCALE)
        best = {}
        for n in sorted(os.listdir(os.path.join(PAGES, "..", "star"))):
            page = cv2.imread(os.path.join(PAGES, "..", "star", n), cv2.IMREAD_GRAYSCALE)
            if n.endswith(".png") and page is not None and page.shape[1] == 994:
                part = page[int(sm.EXPLORE_FROM[1] * 2):, int(sm.EXPLORE_FROM[0] * 2 - tpl.shape[1] / 2):]
                best[n] = float(cv2.matchTemplate(part, tpl, cv2.TM_CCOEFF_NORMED).max())
        with_popup = sorted(n for n, v in best.items() if v >= sm.EXPLORE_TH)
        check("... of all the saved pages of 星际探险 those that count as a cell's popup are the eleven that show one, and no other page comes within "
              "0.05 of the score that counts",
              (len(with_popup), "popup_bright.png" in with_popup, [n for n, v in best.items() if sm.EXPLORE_TH - 0.05 < v < sm.EXPLORE_TH]), (11, True, []))
    z = mining([STAR("mines_06")])
    now = time.time()
    z.mines = {(1, 1): {"seen": now, "kind": "xyb", "gone": now + 20 * 60}, (2, 2): {"seen": now, "kind": "core", "gone": now + 90 * 60},
               (3, 3): {"seen": now, "kind": "xyb", "gone": now + 80 * 60}, (4, 4): {"seen": now, "kind": None, "gone": now + 100 * 60},
               (5, 5): {"seen": now, "kind": "workshop", "gone": now + 100 * 60}}
    z.mine_scan, asked = now, []
    z.open_mine = lambda cell: asked.append(cell)
    z.mine_zone([0])
    check("the order the mines are gone to (the user, 2027-01-01: \"坐矿工厂优先\", \"星域币是最高优先级的矿，但是要考虑时间\"): a 船坞工坊 before every mine, then "
          "星域币, 星核, any other; a mine that is gone in less than half an hour after all that last longer, whatever it gives",
          asked, [(5, 5), (3, 3), (2, 2), (4, 4), (1, 1)])
    # (the user, 2027-01-01: "如果有工厂，提前排船坐")
    w = mining([STAR("mines_06")])
    w.mines = {(5, 5): {"seen": now, "kind": "workshop"}, (2, 2): {"seen": now, "kind": "core"}}
    w.mine_scan, w.coins, asked, sat = 0.0, 1004, [], []
    w.scan_mines = lambda: asked.append("the map is walked")
    w.open_mine = lambda cell: asked.append(cell) or ("workshop", [(170.5, 484.0)], None)
    w.sit = lambda fleet, seat: sat.append(fleet) or True
    w.leave_ship = lambda x, y: True
    idle = [0, 1, 3, 4]
    got = w.workshop_first(idle)
    check("a 船坞工坊 that is known takes the idle fleets whatever the coins (the user, 2027-01-01: \"如果有工厂，提前排船坐\"): every one but the two that "
          "stay on fog, the strongest first, its page opened anew for each; no mine is gone to, and the map is not walked",
          (got, sat, idle, asked), (2, [0, 1], [3, 4], [(5, 5), (5, 5)]))
    none = w.workshop_first([3, 4])
    w.mines.pop((5, 5))
    check("... with only the fog fleets idle, or with no 船坞工坊 known and nothing left to look at, nothing is done: no page is touched",
          (none, w.workshop_first([0, 1]), asked[2:]), (None, None, []))
    u = mining([STAR("mines_06")])
    u.coins, shut, sat = 1004, [], []
    u.open_mine = lambda cell: u.mines[cell].update(kind="xyb", at=(207.0, 190.0)) or ("xyb", [(170.5, 484.0)], 3600)
    u.sit = lambda fleet, seat: sat.append(fleet) or True
    u.leave_ship = lambda x, y: shut.append((x, y)) or True
    idle = [0, 1]
    check("... a thing with the mines' mark that was not looked at yet is looked at for what it is, once: a mine's page is closed again and nobody sits "
          "there (the mines are the round with few coins's)",
          (u.workshop_first(idle), sat, idle, shut, u.workshop_first(idle)), (0, [], [0, 1], [(207.0, 190.0)], None))
    u.mines = {(32, 2): {"seen": time.time()}}
    u.open_mine = lambda cell: u.mines[cell].update(kind="workshop", at=(207.0, 190.0)) or ("workshop", [(170.5, 484.0)], None)
    check("... and one that turns out a 船坞工坊 is sat in at once", (u.workshop_first(idle), sat, idle), (2, [0, 1], []))
    a = mining([STAR("mines_06")])
    a.mines = {(5, 5): {"seen": time.time(), "kind": "workshop"}}
    a.coins, opened, answers = 1004, [], iter(["again", True, "again", "again"])
    a.open_mine = lambda cell: opened.append(cell) or ("workshop", [(170.5, 484.0)], None)
    a.sit = lambda fleet, seat: next(answers)
    a.leave_ship = lambda x, y: True
    idle = [0, 1]
    check("... 星际指令 that were bought at its seat: the thing is opened anew and the fleet sent; not a second time at the same thing in one round",
          (a.workshop_first(idle), idle, len(opened)), (1, [1], 3))
    g2 = zone_map([STAR("mines_06")])
    g2.origin, g2.verified, g2.coins, g2.state = VIEW, True, 1004, {"sent": {}, "open": {}, "zones": {}}
    g2.set_zone("06")
    g2.title = g2.cut_title(s.show(STAR("ships_map")))
    g2.x0, g2.y0, g2.cols, g2.rows, g2.origin = 7001, 8645, 45, 40, VIEW
    order = []
    def posted(idle, only=None, **more):    # (the 船坞工坊 takes the two strongest of those it is given)
        order.append(("the 船坞工坊", list(idle), only))
        del idle[:2]
        return 2, False
    g2.mines = {(5, 5): {"seen": time.time(), "kind": "workshop"}}
    g2.mine_zone = posted
    g2.note_mines = lambda gs: None
    g2.pick = lambda col, row: order.append("a block is picked") or None
    g2.hunt = lambda color: order.append("a ship is hunted") or False
    got = g2.round()
    check("the round with coins enough and a 船坞工坊 known: fleets 1 to 3 are offered to it before a block is picked or a ship hunted; those it has no "
          "seat for go on with the fog, as the two that are kept for it; the round counts the fleets that went",
          (got, order[0], order[1], "a ship is hunted" in order), ("sent", ("the 船坞工坊", [0, 1, 2], "workshop"), "a block is picked", False))
    g2.coins, order[:] = 120, []
    g2.mine_round = lambda idle: order.append(("the round with few coins", list(idle))) or "none"
    g2.low_plan = lambda idle, color: (order.append(("the round with few coins", list(idle))), ([], 0))[1]
    g2.round()
    check("... with few coins the 船坞工坊 is the mines' round's, where it comes first by its rank: not asked twice",
          [o[0] for o in order if isinstance(o, tuple)], ["the round with few coins"])
    g2.coins, g2.done_said, order[:] = 1004, False, []
    g2.blocks = lambda: iter(())            # (every block is open)
    seats = [2, 0, 0, 0]                    # (the 船坞工坊 has two seats, then none)
    def seated(idle, only=None, **more):
        took = min(seats.pop(0), len(idle))
        order.append((list(idle), took))
        del idle[:took]
        return took, False
    g2.mine_zone = seated
    got = [g2.round(), g2.round()]
    g2.mines.clear()
    check("... with every block open the run does not end while a 船坞工坊 stands on the map: it says once that the map is open and goes on for it, the "
          "fleets kept for fog offered to it as well (no fog is left for them); with the 船坞工坊 gone the run ends as before",
          (got, order, g2.done_said, g2.round()), (["sent", "none"], [([0, 1, 2], 2), ([2, 3, 4], 0), ([0, 1, 2], 0), ([0, 1, 2, 3, 4], 0)], True, "done"))
    k = mining([STAR("mines_06")])
    k.mines = {(5, 5): {"seen": time.time() - sm.MINE_KEEP - 60, "kind": "workshop"}, (2, 2): {"seen": time.time() - sm.MINE_KEEP - 60, "kind": "core"}}
    k.mine_scan, k.coins, opened = time.time(), 1004, []
    k.open_mine = lambda cell: opened.append(cell) or k.mines.pop(cell, None) and None
    k.leave_ship = lambda x, y: True
    check("... a 船坞工坊 is not forgotten for not being seen a long while, as a mine is: it is looked for where it stood, and forgotten when its mark "
          "is not there", (k.workshops(), k.workshop_first([0]), opened, k.mines, k.workshops()), ([(5, 5)], 0, [(5, 5)], {}, []))
    o = mining([STAR("ships_map")])
    brought = []
    o.bring = lambda c, r, exact=False: brought.append((c, r, exact)) or (190.0, 430.0)
    check("... one whose mark is not in sight has its cell brought to the page's middle; no mark there either: it is not there any more, forgotten, nothing tapped",
          (o.open_mine((32, 2)), brought, o.mines, o.taps), (None, [(32, 2, True)], {}, []))
    o = mining([STAR("ships_map")])
    o.bring = lambda c, r, exact=False: None
    check("... a cell that did not come into view is no reason to forget the mine", (o.open_mine((32, 2)), list(o.mines), o.taps), (False, [(32, 2)], []))
    o = MapFilm([STAR("map_mines")], on_tap=[STAR("mine_popup")], then=[[STAR("mine_page_06")]])   # (the battlefield's map of 12-31)
    o.origin, o.verified = VIEW, True
    o.mines = {(38, 5): {"seen": time.time()}}                          # (its mark at (338, 262) on that page: right of where a popup fits)
    o.bring = lambda c, r, exact=False: brought.append((c, r, exact)) or (190.0, 430.0)
    brought[:] = []
    got = o.open_mine((38, 5))
    check("... a mine at the page's side, where its popup would not fit, is not tapped as it stands: its cell is brought to the middle first",
          (brought, got is not False and got is not None), ([(38, 5, True)], True))
    o = mining([STAR("mines_06")])
    o.origin = None
    o.anchor_view = lambda: False
    o.coins = 120
    check("... a view whose origin is not known is taken to the corner first; when that fails no mine is gone to, and nothing breaks",
          (o.open_mine((32, 2)), o.mine_round([4]), o.taps), (False, "none", []))
    o = mining([STAR("mines_06")], on_tap=[STAR("ship_popup")], then=[[STAR("mines_06")]])
    got, taps = o.open_mine((32, 2)), flat(o)
    check("... a thing with crossed swords whose popup shows no mine's name: its 前往 is not tapped, the popup is closed, and the thing is left alone for "
          "two hours (not forgotten: its mark would have it noted and tapped again)",
          (got, len(taps), (300, 580) in taps, round((o.mines[(32, 2)]["full"] - time.time()) / 3600)), (None, 2, False, 2))
    t = zone_map([STAR("mine_page_06")], on_tap=[STAR("mine_list")], then=[[STAR("mine_sent")]])
    got, taps = t.sit(4, (170.5, 484.25)), flat(t)
    check("a fleet is sent into a free seat: the seat's plus, the fleet's card in 派遣舰队; it is under way on the plain map",
          (got, close(taps, [(170, 484), (230, 732)])), (True, True))
    t = zone_map([STAR("mine_page_06")], on_tap=[STAR("buy_actions")], then=[[STAR("mine_page_06")], [STAR("mines_06")]])
    t.coins = 120
    got = t.sit(4, (170.5, 484.25))
    check("... with no 星际指令 left and few 幻想币 none are bought for a mine: 取消, and the visit ends",
          (got, t.buys, [what.split(" (")[0] for _, _, what in t.taps][-1], t.short), (False, 0, "取消", True))
    t = zone_map([STAR("mine_page_06")], on_tap=[STAR("buy_actions")], then=[[STAR("buy_gift")], [STAR("mine_page_06")]])
    t.coins = 473
    got = t.sit(4, (170.5, 484.25))
    check("... with coins enough (a 船坞工坊 before the fog) five are bought as for an exploration, and the seat is gone to anew",
          (got, t.buys, t.coins, t.short, [what.split(" (")[0] for _, _, what in t.taps][1]), ("again", 1, 323, False, "确定"))
    t = zone_map([STAR("mine_page_06")], on_tap=[STAR("buy_actions")], then=[[STAR("buy_actions")], [STAR("mine_page_06")]])
    t.coins = 473
    got = t.sit(4, (170.5, 484.25))
    check("... a purchase that fails is taken for no coins left: 取消, the visit ends, and the next one is the mines'",
          (got, t.buys, t.coins, t.short, t.low(), [what.split(" (")[0] for _, _, what in t.taps][-2:]), (False, 0, 0, True, True, ["确定", "取消"]))
    t = zone_map([STAR("mine_page_06")], on_tap=[STAR("buy_actions")], then=[[STAR("buy_gift")], [STAR("mine_page_06")]])
    t.coins, t.dry_run = 473, True
    got = t.sit(4, (170.5, 484.25))
    check("... a dry run buys nothing, whatever the coins: 取消, not 确定",
          (got, t.buys, t.coins, [what.split(" (")[0] for _, _, what in t.taps][1:]), (False, 0, 473, ["取消"]))
    r = mining([STAR("mines_06")], on_tap=[STAR("mine_popup")], then=[[STAR("mine_page_06")], [STAR("mine_list")], [STAR("mine_sent")]])
    r.coins, r.mine_scan = 120, time.time()
    got, taps = r.mine_round([4]), flat(r)
    check("a round with few coins: the mine that is known is opened and the idle fleet sent into its first free seat (星域币 is no 星核, but no other mine is known)",
          (got, close(taps, [(207, 190), (334, 187), (170, 484), (230, 732)]), r.round_idle), ("sent", True, 0))
    r = mining([STAR("mines_06")], on_tap=[STAR("mine_popup")], then=[[STAR("mine_page_06")], [STAR("mines_06")]])
    r.coins, r.mine_scan = 120, time.time()
    r.mines[(30, 22)] = {"seen": time.time(), "kind": "core"}       # (the other mine of that view, known to give 星核)
    seats = []
    r.sit = lambda fleet, seat: seats.append(fleet) or False
    r.mine_round([4])
    check("... a mine that is looked at for the first time is not sat in while one that gives more is known: its page is closed, and the better one comes first",
          (r.mines[(32, 2)].get("kind"), seats, (248, 830) in flat(r)), ("xyb", [], True))
    r = mining([STAR("mines_06")], on_tap=[STAR("mines_06")])
    r.coins, r.mine_scan = 120, time.time()
    r.mine_round([4]); r.mine_round([4])
    taps = len(r.taps)
    r.mine_round([4])
    check("... a mine whose popup does not come on two rounds rests a while: not tapped on the third", (taps, len(r.taps), "full" in r.mines[(32, 2)]), (2, 2, True))
    r = mining([STAR("mines_06")], on_tap=[STAR("mine_popup")], then=[[STAR("mine_page_06")], [STAR("mines_06")], [STAR("mine_popup")], [STAR("mine_page_06")]])
    r.coins, r.mine_scan = 120, time.time()
    asked_ = []
    r.sit = lambda fleet, seat: asked_.append(fleet) or ("fleet" if fleet == 0 else True)
    r.leave_ship = lambda x, y: r.click(248.0, 830.0, 0.0, "点击空白处关闭 (the mine's page)", force=True) or True    # (the page is closed: the map again)
    got = r.mine_round([0, 3])
    check("... a fleet that cannot be sent (no 能量 line on its card) does not hold the others up: the next one is tried at the same mine, and the first not "
          "again on this visit", (got, asked_, r.skip_fleets, r.round_idle), ("sent", [0, 3], {0}, 0))
    c = mining([STAR("mines_06")])
    c.mines, c.origin = {}, None
    c.anchor_view = lambda: False
    made = c.scan_mines()
    check("a walk of the zone that could not be made is not counted as made: it is due again in five minutes, not in twenty",
          (made, round((time.time() - c.mine_scan) / 60)), (False, 15))
    home = zone_map([STAR("mine_popup")])
    home.origin = VIEW
    got = home_tap(home, STAR("mine_popup"))
    check("way home from a mine's popup (开图): a tap on the map away from it, not its 前往", got is not None and abs(got[0] - 334) > 40, True)
    sm.MINE_LEFT, kept = 30 * 60, sm.MINE_LEFT
    r = mining([STAR("mines_06")], on_tap=[STAR("mine_popup")], then=[[STAR("mine_page_06")], [STAR("mines_06")]])
    r.coins, r.mine_scan = 120, time.time()
    got, taps = r.mine_round([4]), flat(r)
    again = r.mine_round([4])
    sm.MINE_LEFT = kept
    check("... a mine that is gone too soon is not worth a 星际指令: its page is closed, no seat is tapped, and it is not opened again while it lasts",
          (got, close(taps, [(207, 190), (334, 187), (248, 830)]), r.round_idle, again, len(flat(r))), ("none", True, 1, "none", 3))
    r = mining([STAR("mines_06")])
    r.coins, r.mines = 120, {}
    walked, asked = [], []
    r.scan_mines = lambda: walked.append(1)
    r.mine_scan = 0.0
    first = r.mine_round([0, 1])
    r.mine_scan = time.time()
    check("... no mine known: the zone's map is walked for them, and not again before its time",
          (first, r.mine_round([0, 1]), len(walked), r.round_idle, r.taps), ("none", "none", 1, 2, []))
    # (the user, 2027-01-01: "找矿要先本图，如果没有，看别的图")
    z = zone_map([STAR("mines_06")])
    z.state = {"sent": {}, "open": {}, "zones": {"06": {"grid": {"x0": 7001, "y0": 8645, "cols": 45, "rows": 40}}, "03": {"sent": {}, "open": {}}}}
    there = z.other_zones()
    z.set_zone("battle")
    check("the other zones a mine is looked for in are those whose map is known: from 彼岸06区 the battlefield; from the battlefield 彼岸06区, whose grid was "
          "measured; a zone that was never opened is none (it is fog all over)", (there, z.other_zones()), (["battle"], ["06"]))
    z.set_zone("06")
    z.base, z.origin, z.coins = (17, 13), VIEW, 120
    z.mines, z.mine_scan = {(1, 1): {"seen": time.time(), "full": time.time() + 600}}, time.time()
    trail = []
    z.open_zone = lambda: trail.append(("open", z.zone)) or True
    z.on_zone = lambda gs: True
    gone_through = [True]
    def in_zone(idle, least=None, sure=False):
        trail.append(("mines", z.zone, sm.MINE_LEFT if least is None else least, z.base, sorted(z.mines)) + (("sure",) if sure else ()))
        if z.zone == "battle":
            z.mines[(40, 40)] = {"seen": time.time()}
            idle.pop(0)
            return 1, True
        return 0, gone_through[0]
    z.mine_zone = in_zone
    z.zs_zoom50 = lambda: trail.append(("zoom", z.zone)) or True
    idle = [2, 3]
    got = z.mine_round(idle)
    check("a round with few coins and no seat in the zone's own mines: the battlefield's map is opened and gone through for the fleets that are left, with an "
          "hour asked of a mine there; then the own zone's map again, its base, its mines and its walk's time as they were, its view not known",
          (got, trail, idle, z.zone, z.base, sorted(z.mines), z.origin, sorted(z.far["battle"][0])),
          ("sent", [("mines", "06", sm.MINE_LEFT, (17, 13), [(1, 1)]), ("open", "battle"), ("zoom", "battle"),
                    ("mines", "battle", sm.MINE_FAR_LEFT, sm.ZONES["battle"].get("base"), [], "sure"), ("open", "06"), ("zoom", "06")],
           [3], "06", (17, 13), [(1, 1)], None, [(40, 40)]))
    trail[:] = []
    z.mine_round(idle)
    check("... the other zones are not looked at again within twenty minutes", [step[:2] for step in trail], [("mines", "06")])
    z.far_looked, trail[:] = 0.0, []
    z.mine_round([])
    check("... nor with no fleet left idle", [step[:2] for step in trail], [("mines", "06")])
    gone_through[0], trail[:] = False, []
    z.mine_round([3])
    check("... nor while the own zone was not gone through (its corner not reached, its walk cut short, a mine that may still open): fleets that stay idle for "
          "that are no reason for forty minutes of flight", [step[:2] for step in trail], [("mines", "06")])
    gone_through[0], z.dry_run, trail[:] = True, True, []
    z.mine_round([3])
    z.dry_run = False
    check("... nor in a dry run, which sends nobody", [step[:2] for step in trail], [("mines", "06")])
    z.open_zone = lambda: trail.append(("open", z.zone)) or z.zone != "battle"
    trail[:] = []
    z.mine_round([3])
    check("... a look that did not get into the other zone is made again in five minutes, not in twenty",
          ([step[:2] for step in trail], round((time.time() - z.far_looked) / 60)), ([("mines", "06"), ("open", "battle"), ("open", "06"), ("zoom", "06")], 15))
    z.open_zone = lambda: trail.append(("open", z.zone)) or z.zone == "battle"
    z.far_looked, trail[:] = 0.0, []
    idle = [3, 4]
    got = z.mine_round(idle)
    check("... the own zone's map that does not come back ends the visit: the round says none with the fleets counted as idle, whatever went",
          (got, idle, z.round_idle, z.zone), ("none", [4], 1, "06"))
    far = mining([STAR("mines_06")], on_tap=[STAR("mine_popup_mid")], then=[[STAR("mine_page_mid")], [STAR("mines_06")]])
    far.mine_scan = time.time()
    far.mine_left = lambda color, go: None
    seats = []
    far.sit = lambda fleet, seat: seats.append(fleet) or True
    got = far.mine_zone([4], sm.MINE_FAR_LEFT, sure=True)
    check("a mine a long way off whose time left is not read is not sat in: its page is closed, and it rests a while",
          (got, seats, (248, 830) in flat(far), "full" in far.mines[(32, 2)]), ((0, True), [], True, True))
    g = zone_map([STAR("mines_06")])
    g.origin, g.verified, g.coins, g.state = VIEW, True, 120, {"sent": {}, "open": {}, "zones": {}}
    g.set_zone("06")
    g.title = g.cut_title(s.show(STAR("ships_map")))
    g.x0, g.y0, g.cols, g.rows, g.origin = 7001, 8645, 45, 40, VIEW
    def seated(idle):                       # (the mines take every fleet they are given)
        asked.append(list(idle))
        g.mined = len(idle)
        idle[:] = []
        return "sent"
    g.mine_round = seated
    g.pick = lambda col, row: asked.append("a block is picked") or None
    g.hunt = lambda color: asked.append("a ship is hunted") or False
    counts = {n: sm.read_actions((s.show(STAR(n)), s.color)[1]) for n in ("mines_06", "mine_sent", "ships_map", "fleet_79", "map_06", "base_in_map", "map_tl_sent",
                                                                           "map_tl_sent2", "map_base", "map_06_banner", "map_all_away", "map_zoom100", "mine_page_06")}
    check("the count of 星际指令 at the page's top left is read, with its cap; under a page that covers it there is none",
          counts, {"mines_06": (9, 31), "mine_sent": (8, 31), "ships_map": (1, 31), "fleet_79": (0, 31), "map_06": (25, 27), "base_in_map": (3, 31),
                   "map_tl_sent": (24, 27), "map_tl_sent2": (23, 27), "map_base": (10, 29), "map_06_banner": (2, 31), "map_all_away": (9, 29),
                   "map_zoom100": (13, 29), "mine_page_06": None})
    got = g.round()
    check("the round with fewer than 300 幻想币 and nine 星际指令: the mines in sight are noted; fleets 1 to 3 go to the mines first, and of the six that are left "
          "for the two weakest one opens fog, the weaker, and the other goes to a mine as well; no ship is hunted",
          (got, asked, sorted(g.mines)), ("sent", [[0, 1, 2], [3], "a block is picked", "a block is picked", "a block is picked"], [(30, 22), (32, 2)]))
    n = zone_map([STAR("mines_06")])
    n.origin, n.verified, n.coins, n.state = VIEW, True, 120, {"sent": {}, "open": {}, "zones": {}}
    n.set_zone("06")
    n.title = n.cut_title(s.show(STAR("ships_map")))
    n.x0, n.y0, n.cols, n.rows, n.origin = 7001, 8645, 45, 40, VIEW
    n.mine_round = lambda idle: (setattr(n, "mined", 0), "none")[1]              # (no seat for anybody)
    n.pick = lambda col, row: None
    n.round()
    check("... fleets that found no seat are not asked again on this visit: the visit waits for the fog fleets, it does not end on a fleet that shows 空闲中 with "
          "nothing it may do", (sorted(n.skip_fleets), n.free_fleets(s.show(STAR("mines_06")))), ([0, 1, 2], [3, 4]))
    n = zone_map([STAR("mines_06")])
    n.origin, n.verified, n.coins, n.state = VIEW, True, 120, {"sent": {}, "open": {}, "zones": {}}
    n.set_zone("06")
    n.title = n.cut_title(s.show(STAR("ships_map")))
    n.x0, n.y0, n.cols, n.rows, n.origin = 7001, 8645, 45, 40, VIEW
    n.blocks = lambda: iter(())             # (every block is open)
    mined_ = []
    n.mine_round = lambda idle: mined_.append(list(idle)) or "none"
    got = [n.round(), n.round()]
    n.coins = 473
    check("... with no block left the fleets still go to the mines, all of them: the run says once that the map is open and does not end while the coins are "
          "few; with coins enough it ends as before", (got, mined_, n.done_said, n.round()), (["none", "none"], [[0, 1, 2, 3, 4]] * 2, True, "done"))
    plans = {}
    for name, page, idle_, takes in (("nine and no seat for the big ones", "mines_06", [0, 1, 2, 3, 4], 0), ("one, taken by a big one", "ships_map", [0, 3, 4], 9),
                                     ("none", "fleet_79", [0, 3, 4], 9), ("eight, the small ones alone", "mine_sent", [3, 4], 9),
                                     ("three, the weakest away", "base_in_map", [3], 9), ("three, the weakest idle", "base_in_map", [3, 4], 9)):
        q = zone_map([STAR(page)]) if page != "base_in_map" else MapFilm([STAR(page)])      # (that page is the battlefield's)
        q.coins, went = 120, []
        def some(idle, q=q, takes=takes, went=went):
            took = idle[:takes]
            went.extend(took)
            q.mined = len(took)
            idle[:] = idle[takes:]
            return "sent" if took else "none"
        q.mine_round = some
        s.show(STAR(page))
        left = list(idle_)
        fog, mined = q.low_plan(left, s.color)
        plans[name] = (fog, went, left, q.short)
    check("the share of the 星際指令 with few coins: nine and no mine for fleets 1 to 3: both of the weakest open fog, the big ones stay; one, which a big fleet "
          "takes to a mine: none is kept for fog, and the visit ends for want of 星际指令; none at all: nobody is sent; eight and only the two weakest idle: both for "
          "fog; three: the weakest alone opens fog, and with it away the other one does not take its place (it sits in a mine)",
          plans, {"nine and no seat for the big ones": ([4, 3], [], [0, 1, 2], False), "one, taken by a big one": ([], [0], [3, 4], True),
                  "none": ([], [], [0, 3, 4], True), "eight, the small ones alone": ([4, 3], [], [], False),
                  "three, the weakest away": ([], [3], [], False), "three, the weakest idle": ([4], [3], [], False)})
    q = zone_map([STAR("mine_page_06")])
    q.coins, went = 120, []
    def lost(idle):                         # (the way back from another zone failed)
        went.append(list(idle))
        q.mined, q.astray = 0, True
        return "none"
    q.mine_round = lost
    left = [0, 3, 4]
    check("... with the own zone's map not on the page after the first of them (the way back from another zone failed) nobody else is sent to a mine, and none is "
          "kept for fog", (q.low_plan(left, s.color), went, left), (([], 0), [[0]], [0, 3, 4]))
    q = zone_map([STAR("mine_page_06")])
    q.coins, went = 120, []
    q.mine_round = lambda idle: (went.append(list(idle)), setattr(q, "mined", 1), idle.pop(0))[0] or "sent"
    s.show(STAR("mine_page_06"))
    left = [1, 3, 4]
    check("... a count that is not read keeps one fleet for fog (the game's prompt says when there are none), and the rest go to the mines",
          (q.low_plan(left, s.color), went), (([4], 2), [[1], [3]]))
    g.coins, g.origin, g.blocked, asked[:] = 473, VIEW, None, []
    g.round()
    check("... with 473 the round is the map's as before", ("a block is picked" in asked, [a for a in asked if isinstance(a, list)]), (True, []))
    g.coins, g.short, g.origin, g.blocked, asked[:] = 473, False, VIEW, None, []
    g.hunt = lambda color: (asked.append("a ship is hunted"), setattr(g, "short", True))[0] or False
    g.round()
    check("... a hunt that ran out of 星际指令 with none bought ends the round's dispatches: no block is picked after it", asked, ["a ship is hunted"])

# ---- a card that the dice run's last throw brought stays over the main page: left by its own 点击任意处关闭
if have("card_wealth"):
    wait, world_boss.GAME_WAIT = world_boss.GAME_WAIT, 0
    event = s.board_event(s.show("card_wealth"))
    f = Film(["card_wealth"], on_tap=[MAIN])
    check("the card 来自财富星系 over the main page: tapped on its 点击任意处关闭, and the run is on the main page; a gift's 点击任意处继续 is not that",
          (event is not None and [(round(p.x), round(p.y)) for p in event[0]], f.reach_main(), s.board_event(s.show(STAR("shop_reward")))), ([(248, 704)], True, None))
    world_boss.GAME_WAIT = wait

# ---- 派对礼盒 (jx 12-31): a thing for sale with a smaller 点券 mark, no 点击空白处关闭, and an X
if have("sale_party"):
    gs = s.show("sale_party")
    event = s.board_event(gs)
    check("a thing for sale whose 点券 mark is drawn smaller and that has no 点击空白处关闭: known by the mark all the same, left by its X (never a price)",
          (s.coupon_mark(gs) is not None, event is not None and [(round(p.x), round(p.y)) for p in event[0]]), (True, [(474, 308)]))
    gs = s.show(os.path.join("..", "worldboss", "buy_confirm"))
    check("... the fights' 购买确认 carries the mark and has neither such words nor an X: it stays the fights' to close", (s.coupon_mark(gs) is not None, s.sale_blank(gs, None)), (True, None))
    wait, world_boss.GAME_WAIT = world_boss.GAME_WAIT, 0
    f = Film(["sale_party"], on_tap=[MAIN])
    check("... a run that starts on it (no board seen yet) leaves it by that X, and the dice run it came over is owed",
          (f.reach_main(), [(round(x), round(y)) for x, y, _ in f.taps], f.dice_was_on), (True, [(474, 308)], True))
    world_boss.GAME_WAIT = wait
    import glob
    marked = []
    for path in sorted(glob.glob(os.path.join(PAGES, "..", "*", "*.png"))):
        name = os.path.join("..", os.path.basename(os.path.dirname(path)), os.path.basename(path)[:-4])
        page = cv2.imread(path, 0)
        if page is not None and page.shape == (1767, 994) and s.coupon_mark(page) is not None:
            marked.append(name)
    check("... the 点券 mark, at its two sizes, is on no saved page but the things for sale and the fights' 购买确认",
          marked, sorted([os.path.join("..", "daily", n) for n in ("ad_package", "chess_offer", "sale_party")]
                         + [os.path.join("..", "star", n) for n in ("handbook_packs", "offer_explore")] + [os.path.join("..", "worldboss", "buy_confirm")]))


class BossFilm(Film):
    """Film with the boss fights' own notion of the plain main page and of the way home (WorldBoss's:
    DailyTasks has its own)."""
    plain_main = world_boss.WorldBoss.plain_main
    way_home = world_boss.WorldBoss.way_home


f = BossFilm([MAIN])
check("the boss fights' plain main page: the main page, not one with 自动投掷中, under 更多骰子, on a visit or with the 星际冒险 list",
      [f.plain_main(f.show(page)) for page in (MAIN, RUN, GONE, VISIT, os.path.join("..", "worldboss", "list"))],
      [True, False, False, False, False])
f = BossFilm([MAIN], on_tap=[RUN])
f.dice_was_on = True
check("a boss fight that ended the dice run: back on the main page the dice button is held 1.5 s, 自动投掷中 shows, done",
      (f.resume_dice(), f.holds, f.taps), (True, [(246, 742, 1500)], []))
for page, what in ((VISIT, "on a visit"), (GONE, "under 更多骰子")):
    f = BossFilm([page])
    f.dice_was_on = True
    f.resume_dice()
    check(f"... {what} nothing is pressed", (f.holds, [t for t in f.taps if t[2] != "close dice popup"]), ([], []))
f = BossFilm([VISIT, VISIT, MAIN, MAIN, MAIN])
check("a boss fight that meets a visit of the dice run waits for it, without a tap, and goes on from the main page",
      (f.reach_main(), f.naps, f.taps, f.holds, f.dice_was_on), (True, 1, [], [], True))
f = BossFilm([VISIT])
f.visit_end = time.monotonic() - 1
check("... and gives up, without a tap, once the run's time for visits is used up", (f.reach_main(), f.taps, f.holds), (False, [], []))
f = BossFilm([VISIT])
f.visit_end = time.monotonic() - 1
check("... which ends the fight's run as done (no start again a minute later), nothing tapped",
      (world_boss.WorldBoss.enter(f), f.status, f.taps, f.holds), (False, 0, [], []))
f.dice_settled()
f = BossFilm([os.path.join("..", "worldboss", "list")], on_tap=[MAIN], then=[[RUN]])
f.dice_was_on = True
check("the 星际冒险 list left open after a fight: its X, then the press on the main page",
      (f.resume_dice(), [what for _, _, what in f.taps], f.holds), (True, ["X (close)"], [(246, 742, 1500)]))

# the dice board's little game, left open when a dice run is ended as it comes
GAME, GAME_END = os.path.join("..", "worldboss", "dice_game"), os.path.join("..", "worldboss", "dice_game_reward")
f = BossFilm([GAME])
got = f.dice_game(f.shot()[1])
check("the dice board's little game: its 停 is found", got is not None and near([got[0]], 246, 714) and got[1].startswith("停"), True)
f = BossFilm([GAME_END])
got = f.dice_game(f.shot()[1])
check("... under its 恭喜获得 the tap goes to that, not to the dark 停", got is not None and got[1].startswith("恭喜获得") and got[0].y < 300, True)
check("... and no other page passes for it", [BossFilm([page]).dice_game(BossFilm([page]).shot()[1]) for page in (MAIN, RUN, VISIT, GONE, "fuel")], [None] * 5)
world_boss.GAME_WAIT = 0            # (a game that was left open: no dice run plays it)
f = BossFilm([GAME], on_tap=[GAME], then=[[GAME_END], [MAIN]])
check("the way to the main page plays it out: 停 for each reel that still turns, 恭喜获得 closed, then the main page",
      (f.main_page(), [what[:2] for _, _, what in f.taps], f.holds), (True, ["停 ", "停 ", "恭喜"], []))
f = BossFilm([GAME], on_tap=[MAIN])
f.step_home(f.shot()[1])
check("... the fights' way home knows it too", [what[:1] for _, _, what in f.taps], ["停"])
world_boss.GAME_WAIT = 3600         # (from here on a game is given the time a dice run needs for it)
f = BossFilm([GAME, GAME, GAME, RUN], on_tap=[MAIN])
check("a game that a dice run is playing is only looked at: it goes by itself, and the dice run is ended, and kept, afterwards",
      (f.main_page(), [what for _, _, what in f.taps], f.dice_was_on), (True, ["stop the dice run"], True))
f.dice_settled()
f = BossFilm([RUN], on_tap=[GAME], then=[[GAME_END], [MAIN], [RUN]])
check("a dice run ended as the game comes: the game is nobody's, played out at once; the fight goes on from the main "
      "page, and the dice run is started again afterwards",
      (f.reach_main(), f.dice_was_on, [what[:2] for _, _, what in f.taps], f.resume_dice(), f.holds),
      (True, True, ["st", "停 ", "恭喜"], True, [(246, 742, 1500)]))
f.dice_settled()
f = BossFilm([MAIN], on_tap=[GAME, GAME, RUN])
f.dice_was_on = True
check("the dice run started again, its first throw brings the game: left to it, not tapped; 自动投掷中 is back, done",
      (f.resume_dice(), f.holds, f.taps), (True, [(246, 742, 1500)], []))
f = BossFilm([VISIT, GAME])
check("a game on a visit's board (the board seen last: the game covers the page) is the dice run's: nothing is tapped",
      (f.main_page(), f.main_page(), f.visit_seen, f.taps, f.holds), (False, False, True, [], []))
f.dice_settled()
f = BossFilm([VISIT, GAME, GAME, MAIN, MAIN, MAIN])
check("... the fight waits for it as for the visit, and goes on when the main page is back",
      (f.reach_main(), f.taps, f.holds), (True, [], []))
f.dice_settled()

# what else a throw leaves open over the main page, as running.py knows them. None of these was seen on the
# phone: its pictures are laid on the dimmed main page here, which checks the ways out, not the pages.
import glob


def laid(name, *parts, under=0.35):
    """The main page dimmed (`under` 0: a black page, nothing of the main page under it), with running.py's
    pictures `parts` ((file, x, y): its middle, logical px) on it."""
    page = (cv2.imread(os.path.join(PAGES, "..", "worldboss", "main.png")) * under).astype("uint8")
    for file, x, y in parts:
        part = cv2.imread(os.path.join(ROOT, "pics", "mac", "zone", file))
        h, w = part.shape[:2]
        x0, y0 = int(x * 2 - w / 2), int(y * 2 - h / 2)
        page[y0:y0 + h, x0:x0 + w] = part
    MADE[name] = page
    return name


world_boss.GAME_WAIT = 0
PACKAGE = laid("package", ("run_package.png", 248, 330))
for name, parts, want in (
        ("replace", [("run_replace.png", 248, 560)], [(248, 560)]),
        ("gift", [("run_gift.png", 248, 520), ("run_exit.png", 430, 250)], [(430, 250)]),
        ("package", [("run_package.png", 248, 330)], [(246, 841)]),
        ("too many", [("run_too_many.png", 248, 380), ("run_confirm.png", 248, 520)], [(248, 520)])):
    f = BossFilm([laid(name, *parts)], on_tap=[MAIN])
    check(f"running.py's {name} over the main page: its way out, then the main page",
          (f.main_page(), [(round(x), round(y)) for x, y, _ in f.taps]), (True, want))
GUESS = laid("guess", ("run_guess.png", 248, 300))
f = BossFilm([GUESS], on_tap=[GUESS], then=[[MAIN]])
check("骇客任务 (running.py's guess): one of its tags, by where its words stand, and on the next look, the page still there, the next one",
      (f.main_page(), [(round(x), round(y)) for x, y, _ in f.taps]), (True, [(154, 615), (342, 615)]))
f = BossFilm([GUESS], on_tap=[MAIN])
check("... when the first tap closes it, no second one is sent", (f.main_page(), [(round(x), round(y)) for x, y, _ in f.taps]), (True, [(154, 615)]))
if have("dice_hacker", "dice_hacker_won"):
    # (jx 12-31 18:35: the page as the phone shows it, one tag taken wrong; a timed task had ended the dice run on it and could not get home)
    f = BossFilm(["dice_hacker"], on_tap=["dice_hacker"], then=[["dice_hacker"], ["dice_hacker"], ["dice_hacker_won"], [MAIN]])
    f.ground = "main"                       # (the task had seen the main page: it ended the dice run there, and the page came then)
    got, taps = f.main_page(), [(round(x), round(y)) for x, y, _ in f.taps]
    check("... on the phone's own page the four tags' labels are tapped in turn until one is right; the card of what it won is closed, and the main page is back",
          (got, taps[:4], len(taps)), (True, [(154, 545), (342, 545), (154, 690), (340, 676)], 5))
    f = BossFilm(["dice_hacker"])
    check("... a run that starts on that page, which covers the board whole, taps nothing on it (it may lie over a visit's board)", (f.main_page(), f.taps), (False, []))
    # (a boss that is late: 没有任何威胁 inside its hours is looked at again from the main page, not taken as the day's answer)
    b = BossFilm([MAIN])
    looks, naps, fought = [], [], []
    def late_boss():                        # (away on the first two looks, there on the third: the fight page)
        looks.append(1)
        b.absent, b.status = len(looks) < 3, 0
        return len(looks) >= 3
    b.enter = late_boss
    b.nap = lambda seconds: naps.append(seconds) or True
    b.attack, b.throws, b.buys = None, 0, 0
    b.fight, b.collect, b.leave = (lambda: fought.append("fight") or True), (lambda: fought.append("gifts")), (lambda: fought.append("home"))
    b.hours_begun = lambda: True
    check("a boss whose page says 没有任何威胁 as its hours begin is looked for again a minute later, and fought when it has come",
          (b.play(), len(looks), naps, fought), (0, 3, [world_boss.ABSENT_WAIT] * 2, ["fight", "gifts", "home"]))
    b = BossFilm([MAIN])
    looks, naps = [], []
    b.enter = lambda: bool(looks.append(1) or setattr(b, "absent", True) or setattr(b, "status", 0))
    b.nap = lambda seconds: naps.append(seconds) or True
    b.attack, b.leave = None, (lambda: None)
    b.hours_begun = lambda: False
    check("... at another time the run ends at the first look, as it did", (b.play(), len(looks), naps), (0, 1, []))
    b.hours_begun, looks[:] = (lambda: True), []
    check("... and as they begin after ten more looks", (b.play(), len(looks), len(naps)), (0, world_boss.ABSENT_LOOKS + 1, world_boss.ABSENT_LOOKS))
    import calendar
    begun = lambda h, m, cls=world_boss.WorldBoss: world_boss.WorldBoss.hours_begun(
        type("Boss", (), {"HOURS": cls.HOURS})(), calendar.timegm((2026, 12, 31, h, m, 0)) - 8 * 3600)      # (h:m by Beijing's clock)
    check("its hours have just begun: the first quarter of an hour from 11:00 and from 19:00 by Beijing's clock, whatever zone the machine is set to "
          "(later the page means a boss that is gone); the 星友圈's boss has no hours",
          ([begun(*hm) for hm in ((10, 59), (11, 0), (11, 14), (11, 15), (12, 30), (19, 1), (19, 14), (19, 40), (3, 1))], begun(19, 1, world_boss.CircleBoss)),
          ([False, True, True, False, False, True, True, False, False], False))
f = BossFilm([laid("replace alone", ("run_replace.png", 248, 560), under=0)])
check("a 替换 without 星际玩法 under it (some other page's yellow button) is not tapped", (f.board_event(f.shot()[1]), f.main_page(), f.taps), (None, False, []))
f = BossFilm([PACKAGE], on_tap=[MAIN])
f.ground = "visit"
check("... on a visit's board none of them is tapped by the way home", (f.step_home(f.shot()[1]), f.taps), (False, []))
f = BossFilm([laid("package alone", ("run_package.png", 248, 330), under=0)])
f.ground = "visit"
check("... and the way to the main page takes it for the visit it is on (waited for, not a failure)", (f.main_page(), f.visit_seen, f.taps), (False, True, []))
f = BossFilm([laid("package alone", ("run_package.png", 248, 330), under=0)])
check("... one that covers the page of a run that has seen no board yet is left alone", (f.main_page(), f.visit_seen, f.taps), (False, False, []))
world_boss.GAME_WAIT = 3600
f = BossFilm([PACKAGE] * 3 + [MAIN])
check("... and one that goes by itself (a dice run is on) is only looked at", (f.main_page(), f.taps), (True, []))
world_boss.GAME_WAIT = 10
f = BossFilm([PACKAGE])
f.ground = "main"
f.game_seen, f.game_kind, f.game_last = time.monotonic() - 100, "event", time.monotonic() - 60
check("one that comes a while after another is looked at from its own beginning, not tapped on the first's time",
      (f.play_game(f.shot()[1], events=True), f.taps), ("wait", []))
f.game_seen, f.game_last = time.monotonic() - 100, time.monotonic()
check("... the one that has been there all the time is tapped", f.play_game(f.shot()[1], events=True), "tap")
world_boss.GAME_WAIT = 0
f = Film([laid("gift", ("run_gift.png", 248, 520), ("run_exit.png", 430, 250))], on_tap=[MAIN], then=[[RUN]])
f.dice_was_on = True
check("the daily routine, its steps done, finds 一键感谢 on the main page: its X, then the dice run is started again",
      (f.resume_dice(), [(round(x), round(y)) for x, y, _ in f.taps], f.holds), (True, [(430, 250)], [(246, 742, 1500)]))
world_boss.GAME_WAIT = 3600
found = []
for path in sorted(glob.glob(os.path.join(PAGES, "..", "*", "*.png"))):
    name = os.path.join("..", os.path.basename(os.path.dirname(path)), os.path.basename(path)[:-4])
    f = BossFilm([name])
    if f.board_event(f.shot()[1]) is not None:
        found.append(name)
check("... none of the saved pages (the routine's, the fights', the arena's) passes for one of them, but the offer pages, which are: the two over the main "
      "page, the card, and the thing for sale over the 星际探险 map (the 点券 mark on its price and 点击空白处关闭), and the phone's 骇客任务 with the card of "
      "what it won; the fights' 购买确认 is not",
      found, [os.path.join("..", "daily", n) for n in ("ad_package", "card_wealth", "chess_offer", "dice_hacker", "dice_hacker_won", "sale_party")
              if os.path.exists(os.path.join(PAGES, n + ".png"))]
      + [os.path.join("..", "star", n) for n in ("handbook_packs", "offer_explore") if os.path.exists(os.path.join(PAGES, "..", "star", n + ".png"))])

# the dice run that is owed goes from one process to the next by a mark
os.environ["IP_SLOT_NEXT"] = "boss_fight.py"
f = BossFilm([MAIN])
f.dice_was_on = True
got = f.resume_dice()
f.hand_on_dice()
check("a slot's task with a next one that starts the dice run again: nothing is pressed, the dice run is written down",
      (got, f.holds, f.taps, world_boss.dice_mark()), (None, [], [], True))
check("... a mark older than five minutes is nobody's", world_boss.dice_mark(now=time.time() + world_boss.DICE_MARK_AGE + 1), False)
os.environ["IP_SLOT_NEXT"] = "fortress_fight.py"
f = BossFilm([MAIN], on_tap=[RUN])
check("... the next task reads it and starts the dice run when its own work is done (a next task that is no such "
      "script does not hold it back); then nothing is owed",
      (f.reach_main(), f.dice_was_on, f.resume_dice(), f.holds, world_boss.dice_mark()),
      (True, True, True, [(246, 742, 1500)], False))
del os.environ["IP_SLOT_NEXT"]
f = BossFilm([RUN], on_tap=[MAIN])
f.resumes = False
f.stop_dice_run("ZWbPlay")
check("a script that does not start the dice run again (打死他, 重启游戏) writes nothing down", (f.dice_was_on, world_boss.dice_mark()), (True, False))
f = BossFilm([MAIN])
f.dice_was_on = True
f.resume_dice()
f.hand_on_dice()
check("a dice run that could not be started stays owed for this script's next start", world_boss.dice_mark(), True)
f.dice_settled()

f = Film([VISIT, VISIT, "fuel", VISIT, MAIN, MAIN])
check("a visit of the dice run is waited for without a tap, also while 回家 is covered: over when 星际玩法 is back on "
      "two looks; the dice run that is on during it is kept as one to start again",
      (f.wait_visit(), f.naps, f.taps, f.holds, f.dice_was_on), (True, 4, [], [], True))
f = Film([VISIT])
f.visit_end = time.monotonic() - 1
check("... and no visit is waited for past the time a run has for them", (f.wait_visit(), f.naps, f.taps), (False, 0, []))

# ---- the way home from these pages
for page, want, what in (("arena_item", (410, 325), "the X of 道具详情"),
                         ("chat", (33, 805), "the chat's ←"),
                         ("chat_packet", (248, 800), "under the red packet (never its 领取)"),
                         ("chat_rules", (414, 181), "the X of 社区规范"),
                         ("chat_list", (42, 841), "the red packet list's ←"),
                         ("friend_menu", (300, 880), "beside the list button's menu (the button does not close it)"),
                         ("friend_confirm", (402, 347), "the X of 赠送确认 (never its 赠送)"),
                         ("friend_gifts", (248, 50), "above the gift panel"),
                         ("friend_page", (248, 50), "above the friend's page"),
                         ("friend_list", (441, 140), "朋友圈's X"),
                         ("circle_prompt", (144, 552), "取消 of the build's prompt (never 确定)"),
                         ("circle_build", (248, 720), "beside 建设星友圈"),
                         ("realm_offer", (248, 730), "beside the 限时礼包 banner (never its 购买)"),
                         ("realm_map", (448, 825), "返回领地"),
                         ("factories", (38, 844), "生产管理's ←"),
                         ("factory_all", (402, 270), "the X of 一键生产"),
                         ("cat", (35, 700), "退出"),
                         ("cat_shop", (248, 823), "梦幻商店's X"),
                         ("cat_goods", (248, 823), "梦幻商店's X"),
                         ("cat_buy_kitten", (248, 700), "beside 购买确认"),
                         ("cat_room", (87, 828), "返回猫神圈"),
                         ("cat_room_gift", (248, 740), "beside the grown cat's 恭喜获得"),
                         ("cat_room_pick", (432, 138), "the kitten dialog's X (never 确定)"),
                         ("tree", (455, 98), "生命树's X"),
                         ("board", (248, 814), "the board's X"),
                         ("visit", (48, 825), "回家"),
                         ("stone", (72, 843), "返回 of 猫神符石"),
                         ("stone_tick", (72, 843), "返回 of 猫神符石"),
                         ("stone_merge", (420, 305), "the X of 一键合成"),
                         ("stone_levels", (420, 305), "the X of 一键合成 (its level list open)"),
                         ("stone_merge_banner", (420, 305), "the X of 一键合成 (gift banners above it)")):
    if os.path.exists(os.path.join(PAGES, f"{page}.png")):
        got = home_tap(s, page)
        check(f"way home from {page}: {what}", got is not None and abs(got[0] - want[0]) <= 4 and abs(got[1] - want[1]) <= 4, True)

# ---- the game's start (restart_game.game_started, before_today), on what jx's /proc printed
import restart_game


class Proc:
    """A device whose shell prints a process's stat line and the uptime."""
    def __init__(self, out):
        self.out = out

    def shell(self, cmd, timeout=30):
        return self.out


STAT = ("36265 (m.tfgame planet) S 956 956 1 0 -1 1077936448 5974715 98759 841 3 123584 13622 50 137 10 -10 132 0 "
        "397262333 39643914240 249494 18446744073709551615 1 1 0 0 0 0 4612 4097 1073775864 0 0 0 17 0 0 0 0 0 0 0\n"
        "3978216.45 13837142.75\n")
age = time.time() - restart_game.game_started(Proc(STAT))
check("the game's start is read from /proc (5593 s before: its ticks against the uptime; a name with a blank)",
      abs(age - 5593.12) < 1.0, True)
check("no start is told without the game, or when adb failed", [restart_game.game_started(Proc(o)) for o in ("", None, "x\ny")],
      [None, None, None])
started = time.time() - age
check("a game that runs since the day before (0:00 Beijing between its start and now) is told, with its start",
      restart_game.before_today(Proc(STAT), now=started + 86400), time.strftime("%m-%d %H:%M", time.gmtime(started + 8 * 3600)))
check("a game started on the day that now is in is not", restart_game.before_today(Proc(STAT), now=started), None)

# ---- fixed places (fixed_places.py): a picture is checked at its place, the capture searched only now and then
import numpy as np
import fixed_places as fp
if have("stone"):
    path = dt.single_find_map["ZDtStoneCut"]
    fresh = lambda: (fp._away.clear(), fp._searched_at.clear())
    made = lambda: fp.STATS["searches"]
    there = s.show("stone").copy()
    moved = np.roll(there, 80, axis=0)      # (the page 40 px lower: the picture is not at its place)
    absent = s.show(MAIN).copy()
    fresh()
    n = made()
    c = fp.get_center_with_path(path, there, 0.9)
    check("a picture at its fixed place: found there, the capture is not searched",
          (fp.place("ZDtStoneCut"), near([c], 250, 821, 1), made() - n, len(fp.find_all_with_path(path, there, 0.9)), made() - n),
          ((250.0, 821.0), True, 0, 1, 0))
    n = made()
    got = [fp.get_center_with_path(path, absent, 0.9), fp.single_find_with_path(path, absent, 0.9), fp.find_all_with_path(path, absent, 0.9)]
    check("... missing from its place: one search says it is nowhere, and for a while no further one is made",
          (got, made() - n), ([None, False, []], 1))
    n = made()
    check("... within that while a picture that turns up elsewhere is not seen (the price of not searching)",
          (fp.get_center_with_path(path, moved, 0.9), made() - n), (None, 0))
    fp.acted()
    absent_again = fp.get_center_with_path(path, absent, 0.9)
    check("... but the first look after the script touched the screen searches again", (absent_again, made() - n), (None, 1))
    n = made()
    fp._searched_at[(path, 0.9)] -= fp.TRUST
    c = fp.get_center_with_path(path, moved, 0.9)
    check("... after it the capture is searched again: found where it is, and searched for from then on (the table is wrong for it)",
          (near([c], 250, 861, 1), made() - n, path in fp._away, near([fp.get_center_with_path(path, moved, 0.9)], 250, 861, 1), made() - n),
          (True, 1, True, True, 2))
    fresh()
    n, k = made(), fp.STATS["checks"]
    c = fp.get_center_with_path(path, there[:-20], 0.9)
    check("... a capture of another shape than the table's is searched as ever", (near([c], 250, 821, 1), made() - n, fp.STATS["checks"] - k), (True, 1, 0))
    fresh()
print("FAILED: " + "; ".join(fails) if fails else "all passed", flush=True)
sys.exit(1 if fails else 0)
