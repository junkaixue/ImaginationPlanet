"""What daily_tasks.py's last four steps (medal, shop, star, welfare) make of their pages, without a
device: each saved page of pics/mac/zone/pages/daily/ is given to the script as the screen, and
its readings and its next tap on the way home are compared with what the page shows. The pages
were saved on jx before their gifts were taken: this is where the script meets a 免费 or a 领取
that is still offered (on the phone it only ran after they had been taken by hand).

    myenv/bin/python cloudphone/tests/daily_pages_test.py [PAGES_DIR]

No tap leaves the test: click and drag only write down where they would go."""
import os
import sys

import cv2

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
sys.path.insert(0, ROOT)
import click
import daily_tasks as dt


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
        self.taps = []
        self.color = self.gray = None

    def show(self, name):
        bgr = cv2.imread(os.path.join(PAGES, f"{name}.png"))
        assert bgr is not None, f"no page {name}.png in {PAGES}"
        self.color, self.gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB), cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
        self.taps = []
        return self.gray

    def invalidate_shot(self):
        pass

    def shot(self):
        return self.color, self.gray

    def click(self, x, y, delay=1.0, what="", force=False):
        self.taps.append((x, y, what))
        return True

    def save_debug(self, name):
        pass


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

print("FAILED: " + "; ".join(fails) if fails else "all passed", flush=True)
sys.exit(1 if fails else 0)
