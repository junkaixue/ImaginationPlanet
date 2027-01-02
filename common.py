import ctypes
import platform
import time
from datetime import datetime

import cv2
import numpy as np
from desktop import pyautogui
from platform_config import get_image_path
from collections import namedtuple

DEBUG = False

Point = namedtuple('Point', ['x', 'y'])

# Platform-specific imports
if platform.system() == "Windows":
    import ctypes
elif platform.system() == "Darwin":
    import Quartz

from click import click_at, current_device

coor_dict = {}

# Load the button templates (for multiple buttons)
main_map = {
    # Main Run
    "RunButton": get_image_path("throwbutton.png"),
    "Replace": get_image_path("replace.png"),
    "NoMore": get_image_path("no_more.png"),
    "Gift": get_image_path("gift.png"),
    "Confirm": get_image_path("confirm.png"),

    # Guess
    "Guess": get_image_path("guess.png"),
    # Temp hard code
    # "GuessL": get_image_path("guess_left.png"),
    # "GuessR": get_image_path("guess_right.png"),
    "RobotDetect": get_image_path("robot_detect.png"),

    # Visit Main
    "VisitMain": get_image_path("visiting_main.png"),
    "ChessMan": get_image_path("chessman.png"),
    "ChessManInner": get_image_path("chessman_inner.png"),
}

visit_map = {
    # Visit
    "VisitComplete": get_image_path("visiting_complete.png"),
    "Roll": get_image_path("rolling.png"),
    "Timeout": get_image_path("timeout.png"),
    "VisitBusy": get_image_path("visit_busy.png"),
    "AdsSkip": get_image_path("ads_skip.png"),
    "RobotDetect": get_image_path("robot_detect.png"),
}

fight_map = {
    # Fight
    "FightButton": get_image_path("fight_button.png"),
}

common_map = {
    # Common
    "CancelBuy": get_image_path("cancel_button.png"),
    "Exit": get_image_path("exit.png"),
    "Confirm": get_image_path("confirm.png"),
}

single_find_map = {
    # Main
    "RunButton": get_image_path("throwbutton.png"),
    "ThankGift": get_image_path("thank_gift.png"),
    "PKG": get_image_path("package.png"),
    "TW": get_image_path("twenty_throw.png"),
    "TWB": get_image_path("twenty_throw_on_bar.png"),
    "ONE": get_image_path("one_throw.png"),
    "ONEB": get_image_path("one_throw_on_bar.png"),
    "FACE_UP_LEFT": get_image_path("face_up_left.png"),
    "VISIT_FACE_UP_LEFT": get_image_path("visit_face_up_left.png"),

    # Visit
    "CardButton": get_image_path("card_button.png"),
    "CardMode": get_image_path("card_mode.png"),
    "CatCard": get_image_path("cat_card.png"),
    "AgainCard": get_image_path("again_card.png"),
    "CatHouse": get_image_path("cat_house.png"),
    "CatHouseNiu": get_image_path("cat_house_niu.png"),
    "VisitBack": get_image_path("visit_back.png"),
    "Confirm": get_image_path("confirm.png"),
    "HConfirm": get_image_path("hconfirm.png"),
    "RollComplete": get_image_path("roll_complete.png"),
    "BackVisit": get_image_path("back_normal_visit.png"),
    "VisitFriend": get_image_path("friend_list.png"),
    "VisitButton": get_image_path("visiting_button.png"),
    "FightSkip": get_image_path("fight_skip.png"),
    "CancelBuy": get_image_path("cancel_button.png"),
    "UseTicket": get_image_path("use_ticket.png"),
    "VisitBusy": get_image_path("visit_busy.png"),
    "OneMore": get_image_path("one_more.png"),
    "VisitGoHome": get_image_path("visit_go_home.png"),
    "33": get_image_path("33.png"),
    "ChessMan": get_image_path("chessman.png"),
    "ChessManInner": get_image_path("chessman_inner.png"),

    # Repair
    "Repair": get_image_path("repair.png"),
    "RepairTop": get_image_path("repair_top.png"),

    # Fight
    "TaskMain": get_image_path("task_main.png"),
    "FightMain": get_image_path("fight_main.png"),
    "FightEntry": get_image_path("fight_entry.png"),
    "Exit": get_image_path("exit.png"),
    "TicketRunout": get_image_path("ticket_runout.png"),
    "FightButton": get_image_path("fight_button.png"),

    # Red Pack
    "Chat": get_image_path("chat.png"),
    "RollRed": get_image_path("roll_red_pack.png"),
    "TakeRed": get_image_path("take_red_pack.png"),
    "RedBack": get_image_path("red_pack_back.png"),
    "DiamRed": get_image_path("diamond_red_pack.png"),
    "ChatBar": get_image_path("chat_bar.png"),
    "SendText": get_image_path("send_text.png"),
    "MainBack": get_image_path("main_back.png"),

    "TooManyRequest": get_image_path("too_many_request.png"),

    # Robot check
    "RobotDetected": get_image_path("robot_detect.png"),
    "Plus": get_image_path("plus_sign.png"),
    "Equal": get_image_path("equal_sign.png"),
    "QWD": get_image_path("question_wide.png"),
    "QConfirm": get_image_path("question_confirm.png"),
    "QReward": get_image_path("answer_reward.png"),

    # Boss fight
    "BossDiam": get_image_path("boss_diamond.png"),
    "BossFree": get_image_path("boss_free.png"),
    "BossEnd": get_image_path("boss_no_ticket.png"),
    "BossWorld": get_image_path("boss_world.png"),
    "Group": get_image_path("group.png"),
    "BossGroup": get_image_path("group_boss.png"),
    "Challenge": get_image_path("challenge.png"),
    "GoHome": get_image_path("go_home.png"),
    "BossBack": get_image_path("boss_back.png"),
    "WGoHome": get_image_path("world_go_home.png"),
    "BGift": get_image_path("boss_gift.png"),
    "GBossMain": get_image_path("group_boss_main.png"),

    # Star Pick
    "StarPick": get_image_path("star/pick_up.png"),
    "Ship1": get_image_path("star/ship_1.png"),
    "Ship2": get_image_path("star/ship_2.png"),
    "Ship3": get_image_path("star/ship_3.png"),
    "Ship4": get_image_path("star/ship_4.png"),
    "S1V": get_image_path("star/ship1_verify.png"),
    "S2V": get_image_path("star/ship2_verify.png"),
    "S3V": get_image_path("star/ship3_verify.png"),
    "S4V": get_image_path("star/ship4_verify.png"),
    "ShipFree": get_image_path("star/ship_free.png"),
    "ShipList": get_image_path("star/ship_list.png"),
    "Star": get_image_path("star/star.png"),
    "ShipPage": get_image_path("star/ship_list_page.png"),
    "CloseList": get_image_path("star/close_ship_list.png"),
    "Shop": get_image_path("star/shop.png"),
    "Details": get_image_path("star/details.png"),
    "SConfirm": get_image_path("star/ship_confirm.png"),
    "SSConfirm": get_image_path("star/s_confirm.png"),
    "Disconnected": get_image_path("star/disconnected.png"),
    "SChat": get_image_path("star/ship_chat.png"),
    "Bag": get_image_path("star/bag.png"),
    "Acc": get_image_path("star/acc.png"),
    "PPT": get_image_path("star/property.png"),
    "SendShip": get_image_path("star/send_ship.png"),
    "SBack": get_image_path("star/go_back.png"),
    "SEntry": get_image_path("star/star_entry.png"),
    "75": get_image_path("star/75.png"),
    "75V": get_image_path("star/75_verify.png"),

    # Tower Fight
    "TEntry": get_image_path("tower/entry.png"),
    "TFight": get_image_path("tower/fight_button.png"),
    "TNext": get_image_path("tower/next_page.png"),
    "TSN": get_image_path("tower/shanliu.png"),
    "TConfirm": get_image_path("tower/tconfirm.png"),
    "TTicket": get_image_path("tower/ticket.png"),
    "TClick": get_image_path("tower/tclick.png"),
    "TComplete": get_image_path("tower/tcomplete.png"),
    "TBuy": get_image_path("tower/tbuy.png"),
    "TExit": get_image_path("tower/texit.png"),
    
    # Black Market (part of star feature)
    "BlackMarket": get_image_path("star/black_market.png"),

    # Zone Explore (zone_explore.py) - page screenshots in pics/mac/zone/pages, crops in pics/mac/zone
    # map page
    "ZBase": get_image_path("zone/base.png"),
    "ZIdle": get_image_path("zone/idle.png"),
    "ZBuilding": get_image_path("zone/building.png"),
    "ZCollecting": get_image_path("zone/collecting.png"),
    "ZReturning": get_image_path("zone/returning.png"),
    "ZSailing": get_image_path("zone/sailing.png"),
    "ZRepairing": get_image_path("zone/repairing.png"),
    "ZCrossSailing": get_image_path("zone/cross_sailing.png"),
    "ZExplore": get_image_path("zone/explore.png"),
    "ZTeam": get_image_path("zone/team.png"),
    "ZZoom50": get_image_path("zone/zoom50.png"),
    "ZZoom75": get_image_path("zone/zoom75.png"),
    "ZMyBase": get_image_path("zone/my_base.png"),
    "ZSelectZone": get_image_path("zone/select_zone.png"),
    # map resources
    "ZFactory1": get_image_path("zone/factory1.png"),
    "ZFactory2": get_image_path("zone/factory2.png"),   # green factory
    "ZFactory3": get_image_path("zone/factory3.png"),   # pink/orange factory
    "ZFactory4": get_image_path("zone/factory4.png"),   # blue factory with an ore symbol (04区)
    "ZFactory5": get_image_path("zone/factory5.png"),   # orange factory with a lightning symbol
    "ZBigBattle": get_image_path("zone/big_battle.png"),
    "ZYellowBoss": get_image_path("zone/yellow_boss.png"),
    "ZBox": get_image_path("zone/box.png"),
    "ZSmallBattle": get_image_path("zone/small_battle.png"),
    "ZGreenShip": get_image_path("zone/green_ship.png"),
    "ZRedVehicle": get_image_path("zone/red_vehicle.png"),
    "ZYellowBox": get_image_path("zone/yellow_box.png"),          # golden treasure chest, 4 score (capture at 75%)
    "ZRedBigBattle": get_image_path("zone/red_big_battle.png"),   # red big battle ship with star badge (capture at 75%)
    # dialogs
    "ZGo": get_image_path("zone/go.png"),
    "ZShareCoord": get_image_path("zone/share_coord.png"),
    "ZBuyPrompt": get_image_path("zone/buy_prompt.png"),
    "ZBuyOk": get_image_path("zone/buy_ok.png"),
    "ZBuyCancel": get_image_path("zone/buy_cancel.png"),
    "ZContinueHint": get_image_path("zone/continue_hint.png"),
    "ZTargetPage": get_image_path("zone/target_page.png"),
    "ZAttackPage": get_image_path("zone/attack_page.png"),
    "ZAllyExchange": get_image_path("zone/ally_exchange.png"),
    "ZDispatchTitle": get_image_path("zone/dispatch_title.png"),
    **{f"ZFleetNo{n}": get_image_path(f"zone/fleet_no_{n}.png") for n in range(1, 6)},   # the N of "舰队N" on a 派遣舰队 card
    "ZFleetDetail": get_image_path("zone/fleet_detail.png"),
    "ZEnergy": get_image_path("zone/energy.png"),
    "ZEstimateLabel": get_image_path("zone/estimate_label.png"),
    "ZBigWin": get_image_path("zone/big_win.png"),
    "ZSmallWin": get_image_path("zone/small_win.png"),
    "ZDraw": get_image_path("zone/draw.png"),
    "ZBigLoss": get_image_path("zone/big_loss.png"),
    "ZSmallLoss": get_image_path("zone/small_loss.png"),
    "ZAttack": get_image_path("zone/attack.png"),
    "ZCancel": get_image_path("zone/cancel.png"),
    "ZCloseHint": get_image_path("zone/close_hint.png"),
    "ZBackArrow": get_image_path("zone/back_arrow.png"),
    "ZOtherDevice": get_image_path("zone/other_device.png"),    # the dialog's line 账号在其他设备登录
    "ZBagButton": get_image_path("zone/bag_button.png"),        # 星际背包, left side of the 星际探险 map (its lower part: no red dot)
    "ZBagTitle": get_image_path("zone/bag_title.png"),          # 仓库, the title of the page 星际背包 opens
    "ZCoinItem": get_image_path("zone/coin_item.png"),          # 幻想币 in 仓库 (tab 道具): the purple hexagon with a rocket
    "ZBagDigits": get_image_path("zone/bag_digits.png"),        # the digits 0-9 of a 仓库 cell's count, 18 px each (read_bag_count)
    # the way in after the game was started anew (see zone_explore.LOGIN_PAGES)
    "ZLoginNotice": get_image_path("zone/login_notice.png"),    # the title 公告 of the notice over the title screen
    "ZStartGame": get_image_path("zone/start_game.png"),        # the title screen's 开始游戏
    "ZStartGame8": get_image_path("zone/start_game_v8.png"),    # ... as of the game's 8.0.0 (2026-12-30): a new title screen
    "ZChessOffer": get_image_path("zone/chess_offer.png"),      # 棋子招募, the title of an offer (好礼, 购买 for 点券) that comes after the login
    "ZEventBanner": get_image_path("zone/event_banner.png"),    # 立即前往>> of the event banner over the main screen
    # factory page
    "ZFactoryPage": get_image_path("zone/factory_page.png"),
    "ZOccupied": get_image_path("zone/occupied.png"),
    "ZSlotPower": get_image_path("zone/slot_power.png"),
    "ZSlotFree": get_image_path("zone/slot_free.png"),      # "可派舰队" under the + of a free factory slot
    "ZOurGoing": get_image_path("zone/our_going.png"),      # "你的舰队正在前往中" in a factory slot
    # fleet page
    "ZMyFleet": get_image_path("zone/my_fleet.png"),
    "ZRepair": get_image_path("zone/repair.png"),
    "ZRepairPrompt": get_image_path("zone/repair_prompt.png"),
    "ZRepairOk": get_image_path("zone/repair_ok.png"),
    "ZFleetRepairing": get_image_path("zone/fleet_repairing.png"),   # "舰队修理中..." on a fleet tab under repair
    # zone map
    "ZZoneList": get_image_path("zone/zone_list_title.png"),       # "远古深寒区" title of the zone chooser
    # Fleet panel (click a sailing ship in the top bar) and the boost dialog
    "ZRivalPanel": get_image_path("zone/rival_panel.png"),          # "同目标点舰队" panel on a target popup
    "ZFleetSpeed": get_image_path("zone/fleet_speed.png"),          # "当前速度:" = fleet panel open
    "ZAccelerate": get_image_path("zone/accelerate.png"),           # "加速" button on the fleet panel
    "ZReturnHome": get_image_path("zone/return_home.png"),          # "返航" button on the fleet panel
    "ZBoostPage": get_image_path("zone/boost_page.png"),            # "当前航行速度:" = boost dialog open
    "ZQuantumBoost": get_image_path("zone/quantum_boost.png"),      # "量子型舰队加速器" row label
    "ZSuperBoost": get_image_path("zone/super_boost.png"),          # "超级型舰队加速器" row label
    "ZLargeBoost": get_image_path("zone/large_boost.png"),          # "大型舰队加速器" row label
    "ZUseButton": get_image_path("zone/use_button.png"),            # "使用"
    # Fortress (铸械要塞 / 星炽要塞) boss fight and the equipment pages
    "ZFortressMap": get_image_path("zone/fortress_map.png"),          # 铸械要塞 icon on the map
    "ZFortressTitle": get_image_path("zone/fortress_title.png"),      # "铸械" of the page title (深寒铸械要塞, 封陵铸械要塞)
    "ZFortressBack": get_image_path("zone/fortress_back.png"),        # "<" bottom-left of the fortress page
    "ZGuardBright": get_image_path("zone/guard_bright.png"),          # guard rocket cell
    "ZGuardAttack": get_image_path("zone/guard_attack.png"),          # "袭击" under a selected guard
    "ZGuardAttackTop": get_image_path("zone/guard_attack_top.png"),   # its top 70% (button cut off by 停机坪)
    "ZXingzhiMap": get_image_path("zone/xingzhi_map.png"),            # 星炽要塞 icon on the map
    "ZXingzhiTitle": get_image_path("zone/xingzhi_title.png"),        # "星炽" of the page title (深寒星炽要塞, 封陵星炽要塞)
    "ZXingzhiGuard": get_image_path("zone/xingzhi_guard.png"),        # 星炽要塞 guard cell
    "ZShopLabel": get_image_path("zone/shop_label.png"),              # 商店
    "ZDepotLabel": get_image_path("zone/depot_label.png"),            # 委托站
    "ZCommandLabel": get_image_path("zone/command_label.png"),        # 指挥所
    "ZResourceLabel": get_image_path("zone/resource_label.png"),      # 资源库 (lower part of the page)
    "ZMilitaryLabel": get_image_path("zone/military_label.png"),      # 军事基地 (lower part of the page)
    "ZAutoEquip": get_image_path("zone/auto_equip.png"),              # "一键配队"
    "ZEditFleetTitle": get_image_path("zone/edit_fleet_title.png"),   # "编辑舰队"
    "ZEditArtifactTitle": get_image_path("zone/edit_artifact_title.png"),  # "编辑低级神器"
    "ZLoadoutStandard": get_image_path("zone/loadout_standard.png"),  # the complete best loadout (我的舰队 grid)
    "ZPlusSlot": get_image_path("zone/plus_slot.png"),                # "+" empty slot in 编辑舰队
    "ZEditGearTitle": get_image_path("zone/edit_gear_title.png"),     # "编辑装备" (bottom-row artifacts)
    "ZEditCatTitle": get_image_path("zone/edit_cat_title.png"),       # "编辑猫护法"
    # 金秋赏月 festival (sit in a pavilion seat)
    "ZFestMainBtn": get_image_path("zone/fest_main_btn.png"),   # 金秋赏月 button label on the game main screen (right side)
    "ZFestTitle": get_image_path("zone/fest_title.png"),        # 金秋赏月 banner on the activity page
    "ZFestGo": get_image_path("zone/fest_go.png"),              # 前往>> buttons on the activity page
    "ZFestMe": get_image_path("zone/fest_me.png"),              # yellow "我" bubble = already seated
    "ZFestPav1": get_image_path("zone/fest_pav1.png"),          # 巅峰I号赏月亭 label
    "ZFestPavilion": get_image_path("zone/fest_pavilion.png"),  # "赏月亭" suffix of every pavilion label
    "ZFestBack": get_image_path("zone/fest_back.png"),          # back arrow bottom-left
    "ZFestOccupy": get_image_path("zone/fest_occupy.png"),      # 占据 (free seat)
    "ZFestEmpty": get_image_path("zone/fest_empty.png"),        # 无人占领
    "ZFestRow": get_image_path("zone/fest_row.png"),            # "观赏位" part of a row label
    "ZFestChallenge": get_image_path("zone/fest_challenge.png"),  # 挑战 (never clicked)
    # Run (dice) mode, used by the monitor to switch into zone explore when the dice run out
    "ZStarExplore": get_image_path("zone/star_explore.png"),        # "星际探险" button, main page bottom right
    "ZAutoThrowing": get_image_path("zone/auto_throwing.png"),      # "自动投掷中..." overlay
    "ZMoreDice": get_image_path("zone/more_dice.png"),              # "更多骰子" popup title = dice ran out
    "ZDiceGameHint": get_image_path("zone/dg_hint.png"),            # "找到另外两个相同的物品": the dice board's little game (three reels)
    "ZDiceGameStop": get_image_path("zone/dg_stop.png"),            # its "停": a tap stops one reel (0.98 under its 恭喜获得 too, dark there)
    # what a throw can leave open over the main page, as running.py (the desktop's dice runner) knows them: its
    # own pictures, copied into the zone set, which is the one the cloud phone has (they are at its scale)
    "ZRunGuess": get_image_path("zone/run_guess.png"),              # "骇客任务 猜引力签 破解对方账户!" (guess.png)
    "ZRunReplace": get_image_path("zone/run_replace.png"),          # the yellow "替换" (replace.png)
    "ZRunGift": get_image_path("zone/run_gift.png"),                # "一键感谢 / 更多获赠礼物可前往个人信息查看" (gift.png)
    "ZRunPackage": get_image_path("zone/run_package.png"),          # "特惠礼包 只能进行一次购买!" (package.png)
    "ZRunTooMany": get_image_path("zone/run_too_many.png"),         # "提示 请求次数过多，请稍候再试" (too_many_request.png)
    "ZRunExit": get_image_path("zone/run_exit.png"),                # the X of such a popup (exit.png)
    "ZRunConfirm": get_image_path("zone/run_confirm.png"),          # the yellow "确定" (confirm.png)
    "ZLongPressAuto": get_image_path("zone/long_press_auto.png"),   # "长按自动" on the dice button = not running
    # World boss on a device (world_boss.py, boss_fight.py --adb): cut at the Mac reference scale
    "ZWbPlay": get_image_path("zone/wb_play.png"),                  # "星际玩法" label, main page bottom left
    "ZWbRun": get_image_path("zone/wb_run.png"),                    # "长按自动" on the dice button (the text only)
    "ZWbTitle": get_image_path("zone/wb_title.png"),                # "星际冒险": title of the list 星际玩法 opens
    "ZWbBanner": get_image_path("zone/wb_banner.png"),              # "世界BOSS" on its row of that list
    "ZWbClose": get_image_path("zone/wb_close.png"),                # the X of the list and of the boss page
    "ZWbIdle": get_image_path("zone/wb_idle.png"),                  # "没有任何威胁": the boss is not here now
    "ZWbOk": get_image_path("zone/wb_ok.png"),                      # "好的" (the last fight's result; not met on the phone yet: the desktop's)
    "ZWbChallenge": get_image_path("zone/wb_challenge.png"),        # "挑战" on the boss page
    "ZWbHome": get_image_path("zone/wb_home.png"),                  # 回家 (the house): the fight's way out (a visit's page has it too)
    "ZWbDamage": get_image_path("zone/wb_damage.png"),              # the "?" of 基础伤害: with 回家 beside it, the fight page
    "ZWbFree": get_image_path("zone/wb_free.png"),                  # "免费": the free one of the strong hits
    "ZWbBuy": get_image_path("zone/wb_buy.png"),                    # "购买" (the text) of a paid strong hit; what sells dice has it too
    "ZWbReward": get_image_path("zone/wb_reward.png"),              # "恭喜获得": a gift handed out
    "ZWbBuyConfirm": get_image_path("zone/wb_buy_confirm.png"),     # "购买确认" title: dice for sale, so none is left
    # the 星友圈's boss on a device (world_boss.CircleBoss, boss_fight.py --adb --circle): its way in
    "ZCbCircle": get_image_path("zone/cb_circle.png"),              # "星友圈" label, main page top left (星友圈排名 on the boss page scores 0.86)
    "ZCbSend": get_image_path("zone/cb_send.png"),                  # "发送" (the text): the 星友圈 page with nothing on it
    "ZCbBadge": get_image_path("zone/cb_badge.png"),                # the badge over the lion's head: crossed swords on red
    # 星际竞技场 on a device (arena_fight.py, 打死他): cut on the phone at the Mac reference scale
    "ZArBanner": get_image_path("zone/ar_banner.png"),              # "星际竞技场" on its row of the 星际冒险 list (the arena's own title scores 0.88)
    "ZArFight": get_image_path("zone/ar_fight.png"),                # "挑战" (orange, bottom right): the arena page, with nothing on it
    "ZArRowFight": get_image_path("zone/ar_row_fight.png"),         # "挑战" (pink) of a row of the challenge list
    "ZArFreeRefresh": get_image_path("zone/ar_free_refresh.png"),   # "免费刷新" under the challenge list
    "ZArPaidRefresh": get_image_path("zone/ar_paid_refresh.png"),   # the "50" (diamonds) of 刷新, while no free one is due
    "ZArBuyPrompt": get_image_path("zone/ar_buy_prompt.png"),       # "是否花费200钻石购买挑战券×3?": no ticket left
    "ZArRefreshPrompt": get_image_path("zone/ar_refresh_prompt.png"),   # "是否花费50钻石刷新一次?": the paid 刷新
    "ZArBuyOk": get_image_path("zone/ar_buy_ok.png"),               # 确定 of the two prompts
    "ZArBuyCancel": get_image_path("zone/ar_buy_cancel.png"),       # 取消 of the two prompts
    "ZArSkip": get_image_path("zone/ar_skip.png"),                  # the skip button of a fight (seen under the result too)
    "ZArWin": get_image_path("zone/ar_win.png"),                    # "战斗胜利"
    "ZArDigitsRank": get_image_path("zone/ar_digits_rank.png"),     # digit sheet: the white numbers of the arena page
    "ZArDigitsList": get_image_path("zone/ar_digits_list.png"),     # digit sheet: the scores of the challenge list
    # the day's routine (daily_tasks.py): the activity page, the boards, the lottery
    "ZDtActivity": get_image_path("zone/dt_activity.png"),      # "星球活动" label, main page left column
    "ZDtRank": get_image_path("zone/dt_rank.png"),              # "排行榜" label, main page left column
    "ZDtDraw": get_image_path("zone/dt_draw.png"),              # "抽奖" label, main page left column (累充抽奖 on the right reads alike)
    "ZDtBack": get_image_path("zone/dt_back.png"),              # the "←" at the bottom left of the activity page and of the lottery page
    "ZDtTvTitle": get_image_path("zone/dt_tv_title.png"),       # "星球小TV": the activity page's tab 星球TV
    "ZDtTabTv": get_image_path("zone/dt_tab_tv.png"),           # "星球TV" on its tab while another one is open
    "ZDtTabSign": get_image_path("zone/dt_tab_sign.png"),       # "每日签到" on its tab while another one is open
    "ZDtTabGift": get_image_path("zone/dt_tab_gift.png"),       # "星际礼遇" on its tab while another one is open
    "ZDtFreeGet": get_image_path("zone/dt_free_get.png"),       # "免费领取" of a TV gift
    "ZDtTvPrize": get_image_path("zone/dt_tv_prize.png"),       # "领取" of 观赏大奖 (0.87 on its 已领取)
    "ZDtTvPrizeDone": get_image_path("zone/dt_tv_prize_done.png"),# "已领取" of 观赏大奖
    "ZDtSkipAd": get_image_path("zone/dt_skip_ad.png"),         # "跳过广告": a 广告券 instead of the video?
    "ZDtUse": get_image_path("zone/dt_use.png"),                # "使用" of 跳过广告
    "ZDtSignTitle": get_image_path("zone/dt_sign_title.png"),   # "每日签到福利": the tab 每日签到
    "ZDtSign": get_image_path("zone/dt_sign.png"),              # the green "签到" of a day
    "ZDtGiftTitle": get_image_path("zone/dt_gift_title.png"),   # "星际礼遇": the tab of that name
    "ZDtGiftFree": get_image_path("zone/dt_gift_free.png"),     # "免费" of a row (the row in turn: as bright as this)
    "ZDtGiftBuy": get_image_path("zone/dt_gift_buy.png"),       # "购买" of a row
    "ZDtGiftPrice20": get_image_path("zone/dt_gift_price20.png"),# a row's price: 20 diamonds
    "ZDtGiftPrice100": get_image_path("zone/dt_gift_price100.png"),# a row's price: 100 diamonds
    "ZDtGiftPrompt20": get_image_path("zone/dt_gift_prompt20.png"),# "是否花费20钻石购买礼包?"
    "ZDtGiftPrompt100": get_image_path("zone/dt_gift_prompt100.png"),# "是否花费100钻石购买礼包?"
    "ZDtRankTitle": get_image_path("zone/dt_rank_title.png"),   # "排行榜": the four boards' cards
    "ZDtRankWealth": get_image_path("zone/dt_rank_wealth.png"), # "财富周榜" on its card
    "ZDtBoardWealth": get_image_path("zone/dt_board_wealth.png"),# "财富周榜" on a board's tab while another one is open
    "ZDtBoardWealthOn": get_image_path("zone/dt_board_wealth_on.png"),# ... while it is the open one
    "ZDtBoardPop": get_image_path("zone/dt_board_pop.png"),     # "人气周榜" on a board's tab while another one is open
    "ZDtBoardPopOn": get_image_path("zone/dt_board_pop_on.png"),# ... while it is the open one
    "ZDtThumb": get_image_path("zone/dt_thumb.png"),            # a thumb (a like) on a board
    "ZDtRankBack": get_image_path("zone/dt_rank_back.png"),     # the "←" of a board (bottom left)
    "ZDtBoxTitle": get_image_path("zone/dt_box_title.png"),     # "星际盲盒": the lottery page's tab 盲盒机
    "ZDtBoxNormal": get_image_path("zone/dt_box_normal.png"),   # "普通盲盒" on its tile
    "ZDtDraw10": get_image_path("zone/dt_draw10.png"),          # "抽十次" (抽一次 reads alike: the right one)
    "ZDtBoxShare": get_image_path("zone/dt_box_share.png"),     # "炫耀": the ten gifts are out
    "ZDtTabBox": get_image_path("zone/dt_tab_box.png"),         # "盲盒机" on its tab while 扭蛋机 is open
    "ZDtTabGacha": get_image_path("zone/dt_tab_gacha.png"),     # "扭蛋机" on its tab while 盲盒机 is open
    "ZDtGachaTitle": get_image_path("zone/dt_gacha_title.png"), # "超级扭蛋": the tab 扭蛋机
    "ZDtGacha50": get_image_path("zone/dt_gacha50.png"),        # "扭50次" (扭10次 reads alike: the rightmost)
    "ZDtAdvChallenge": get_image_path("zone/dt_adv_challenge.png"),# "星际挑战" on its row of the 星际冒险 list
    "ZDtAdvMine": get_image_path("zone/dt_adv_mine.png"),       # "梦幻矿星" on its row
    "ZDtAdvZone": get_image_path("zone/dt_adv_zone.png"),       # "禁区寻宝" on its row
    "ZDtChTitleCandy": get_image_path("zone/dt_ch_title_candy.png"),# "糖果挑战": the open tab of 星际挑战
    "ZDtChTitleGame": get_image_path("zone/dt_ch_title_game.png"),# "电玩挑战": ...
    "ZDtChTitleMicro": get_image_path("zone/dt_ch_title_micro.png"),# "微观挑战": ...
    "ZDtChTitleBeast": get_image_path("zone/dt_ch_title_beast.png"),# "异兽挑战": ...
    "ZDtChTabCandy": get_image_path("zone/dt_ch_tab_candy.png"),# "糖果挑战" on its card of the tabs' strip (open or not)
    "ZDtChTabGame": get_image_path("zone/dt_ch_tab_game.png"),  # "电玩挑战" on its card
    "ZDtChTabMicro": get_image_path("zone/dt_ch_tab_micro.png"),# "微观挑战" on its card
    "ZDtChTabBeast": get_image_path("zone/dt_ch_tab_beast.png"),# "异兽挑战" on its card
    "ZDtChSweep": get_image_path("zone/dt_ch_sweep.png"),       # "扫荡" of a tab (the button under the last difficulty)
    "ZDtChQuick": get_image_path("zone/dt_ch_quick.png"),       # "快速扫荡": how many tickets to sweep with
    "ZDtChLimit": get_image_path("zone/dt_ch_limit.png"),       # "每日限购" of the tickets' 购买确认 (its title and 购买 are the dice dialog's too)
    "ZDtChMax": get_image_path("zone/dt_ch_max.png"),           # "最大" of both dialogs (grey once it is the number)
    "ZDtChBuy": get_image_path("zone/dt_ch_buy.png"),           # "购买" of that 购买确认
    "ZDtChGo": get_image_path("zone/dt_ch_go.png"),             # "扫荡" of 快速扫荡
    "ZDtMineTitle": get_image_path("zone/dt_mine_title.png"),   # "梦幻矿星": its page
    "ZDtMineDaily": get_image_path("zone/dt_mine_daily.png"),   # "每日福利" under a layer's brick
    "ZDtMineGot": get_image_path("zone/dt_mine_got.png"),       # "已领取" on a brick
    "ZDtMineClose": get_image_path("zone/dt_mine_close.png"),   # the X of 梦幻矿星 (pink: wb_close scores 0.64)
    "ZDtZoneTitle": get_image_path("zone/dt_zone_title.png"),   # "禁区寻宝": its page
    "ZDtZoneBless": get_image_path("zone/dt_zone_bless.png"),   # "选择祝福" on the middle button: the day's 跃迁 is made
    "ZDtZoneBack": get_image_path("zone/dt_zone_back.png"),     # "返回" of 禁区寻宝
    "ZDtMedalTitle": get_image_path("zone/dt_medal_title.png"), # "每日挑战" on the arena page: its five medals lie right of it
    "ZDtMedalGot": get_image_path("zone/dt_medal_got.png"),     # "已领取" on one of those medals
    "ZDtItemTitle": get_image_path("zone/dt_item_title.png"),   # "道具详情": what a tap on a medal that is taken opens (its X: right of the title)
    "ZDtArenaShop": get_image_path("zone/dt_arena_shop.png"),   # "商城" under the arena page's shop button
    "ZDtShopClose": get_image_path("zone/dt_shop_close.png"),   # the X of the shop (pink: the other X pictures score 0.77 at the most)
    "ZDtShopOnArena": get_image_path("zone/dt_shop_on_arena.png"),# "竞技场" on the shop's tab while it is the open one (yellow)
    "ZDtShopOnStar": get_image_path("zone/dt_shop_on_star.png"),# "幸运星", the same
    "ZDtShopOnStore": get_image_path("zone/dt_shop_on_store.png"),# "星际百货", the same
    "ZDtShopTabArena": get_image_path("zone/dt_shop_tab_arena.png"),# "竞技场" on its tab while another one is open
    "ZDtShopTabStar": get_image_path("zone/dt_shop_tab_star.png"),# "幸运星", the same
    "ZDtShopTabStore": get_image_path("zone/dt_shop_tab_store.png"),# "星际百货", the same
    "ZDtShopLimit": get_image_path("zone/dt_shop_limit.png"),   # "每日限购": the first section of the tabs 竞技场 and 幸运星
    "ZDtShopDaily": get_image_path("zone/dt_shop_daily.png"),   # "每日折扣": the first section of 星际百货
    "ZDtShopSupply": get_image_path("zone/dt_shop_supply.png"), # "资源补给": its second section
    "ZDtShopFree": get_image_path("zone/dt_shop_free.png"),     # "免费" on a shop tile's bar (a tile that was taken is half as bright)
    "ZDtShopP30m": get_image_path("zone/dt_shop_p30m.png"),     # a tile's price: 30 medals (the 300 of another tile scores 0.98 six px beside its own place)
    "ZDtShopP300": get_image_path("zone/dt_shop_p300.png"),     # ... 300 diamonds (a 400: 0.89)
    "ZDtShopP1600": get_image_path("zone/dt_shop_p1600.png"),   # ... 1600 diamonds
    "ZDtShopP400": get_image_path("zone/dt_shop_p400.png"),     # ... 400 diamonds
    "ZDtShopP200": get_image_path("zone/dt_shop_p200.png"),     # ... 200 diamonds
    "ZDtShopPay30m": get_image_path("zone/dt_shop_pay30m.png"), # the number on 购买确认's 购买 for one piece: 30 (another number: 0.86 at the most)
    "ZDtShopPay300": get_image_path("zone/dt_shop_pay300.png"), # ... 300
    "ZDtShopPay1600": get_image_path("zone/dt_shop_pay1600.png"),# ... 1600
    "ZDtShopPay400": get_image_path("zone/dt_shop_pay400.png"), # ... 400 (the 4000 of ten pieces: 0.93, 4 px beside its place)
    "ZDtShopPay200": get_image_path("zone/dt_shop_pay200.png"), # ... 200
    "ZDtMainStar": get_image_path("zone/dt_main_star.png"),     # "超级幸运星" label, main page right column
    "ZDtMainWelfare": get_image_path("zone/dt_main_welfare.png"),# "超值福利" label, main page right column
    "ZDtStarTitle": get_image_path("zone/dt_star_title.png"),   # "超级幸运星": its page
    "ZDtStarOnNormal": get_image_path("zone/dt_star_on_normal.png"),# "普通幸运星" on its tab while it is the open one
    "ZDtStarOnGlory": get_image_path("zone/dt_star_on_glory.png"),# "荣耀幸运星", the same
    "ZDtStarTabNormal": get_image_path("zone/dt_star_tab_normal.png"),# "普通幸运星" on its tab while the other one is open
    "ZDtStarTabGlory": get_image_path("zone/dt_star_tab_glory.png"),# "荣耀幸运星", the same
    "ZDtStarFree": get_image_path("zone/dt_star_free.png"),     # "免费次数" on the free spin's button (the number after it is not read: a 9 scores 0.97 on a 0)
    "ZDtStarSkip": get_image_path("zone/dt_star_skip.png"),     # "跳过动画" beside its box
    "ZDtStarSkipOn": get_image_path("zone/dt_star_skip_on.png"),# that box, ticked
    "ZDtStarClose": get_image_path("zone/dt_star_close.png"),   # the X of 超级幸运星
    "ZDtWfOnRec": get_image_path("zone/dt_wf_on_rec.png"),      # "推荐商品" on 超值福利's tab while it is the open one (yellow)
    "ZDtWfOnCard": get_image_path("zone/dt_wf_on_card.png"),    # "至尊卡", the same
    "ZDtWfOnVip": get_image_path("zone/dt_wf_on_vip.png"),      # "星际特权", the same
    "ZDtWfOnPay": get_image_path("zone/dt_wf_on_pay.png"),      # "充值", the same
    "ZDtWfTabRec": get_image_path("zone/dt_wf_tab_rec.png"),    # "推荐商品" on its tab while another one is open
    "ZDtWfTabCard": get_image_path("zone/dt_wf_tab_card.png"),  # "至尊卡", the same
    "ZDtWfTabVip": get_image_path("zone/dt_wf_tab_vip.png"),    # "星际特权", the same
    "ZDtWfTabPay": get_image_path("zone/dt_wf_tab_pay.png"),    # "充值", the same
    "ZDtWfFree": get_image_path("zone/dt_wf_free.png"),         # "免费" on the free pack's blue button (推荐商品)
    "ZDtWfGet": get_image_path("zone/dt_wf_get.png"),           # "领取" on a yellow button (至尊卡, 星际特权, 特权+); 0.88 on the grey 已领取
    "ZDtWfPlus": get_image_path("zone/dt_wf_plus.png"),         # "权益+" on 星际特权
    "ZDtWfPlusTitle": get_image_path("zone/dt_wf_plus_title.png"),# "特权+": the dialog behind it
    "ZDtWfGems": get_image_path("zone/dt_wf_gems.png"),         # "购买钻石": the second section of the tab 充值
    "ZDtWfGemFree": get_image_path("zone/dt_wf_gem_free.png"),  # "免费" on the bar of its first tile
    "ZDtMainRealm": get_image_path("zone/dt_main_realm.png"),   # "梦幻星域" label, main page right column
    "ZDtCircleBuild": get_image_path("zone/dt_circle_build.png"),# "圈子建设" under its button on the 星友圈 page
    "ZDtBuildTitle": get_image_path("zone/dt_build_title.png"), # "建设星友圈": the dialog behind it
    "ZDtBuildFree": get_image_path("zone/dt_build_free.png"),   # "免费建设" on its button: the day's first build
    "ZDtBuildPay": get_image_path("zone/dt_build_pay.png"),     # "建设" on the button of a build for diamonds (yellow; grey with the day's ten made: told by colour)
    "ZDtBuildPrompt": get_image_path("zone/dt_build_prompt.png"),# "钻石进行一次星友圈建设?": the prompt of such a build, after its price
    "ZDtBuildFull": get_image_path("zone/dt_build_full.png"),   # "设:10/10" of 今日建设:10/10 (1/10 is under 0.75)
    "ZDtRealmManage": get_image_path("zone/dt_realm_manage.png"),# "生产管理" label of the 梦幻星域 map
    "ZDtRealmRank": get_image_path("zone/dt_realm_rank.png"),   # "排行榜" label of the map (7 px lower on a map that is being visited)
    "ZDtRealmHome": get_image_path("zone/dt_realm_home.png"),   # "返回领地" label of the map
    "ZDtRealmCat": get_image_path("zone/dt_realm_cat.png"),     # the purple bubble with a cat's face over the cat statue: 猫神圈
    "ZDtRealmCoin": get_image_path("zone/dt_realm_coin.png"),   # the coin in the bubble on the tree: the day's coins (it bobs: 0.93 a few px up)
    "ZDtRealmBang": get_image_path("zone/dt_realm_bang.png"),   # the "!!" bubble on the tree: 生命树
    "ZDtRealmOffer": get_image_path("zone/dt_realm_offer.png"), # "限时礼包": the banner that comes up on the map now and then (it sells for 点券)
    "ZDtFacGoto": get_image_path("zone/dt_fac_goto.png"),       # "前往>>" at the left of every factory's title in 生产管理
    "ZDtFacWood": get_image_path("zone/dt_fac_wood.png"),       # "木材厂" in a factory's title (木材精炼厂 does not match)
    "ZDtFacStone": get_image_path("zone/dt_fac_stone.png"),     # "采石厂", the same
    "ZDtFacWater": get_image_path("zone/dt_fac_water.png"),     # "水滴工厂", the same
    "ZDtFacMake": get_image_path("zone/dt_fac_make.png"),       # "生产" on a factory's tile (一键生产 holds it too: 0.99)
    "ZDtFacTake": get_image_path("zone/dt_fac_take.png"),       # "领取" on a factory's tile (一键领取并生产 holds it too: 0.94)
    "ZDtFacAll": get_image_path("zone/dt_fac_all.png"),         # "一键生产" at the bottom of 生产管理
    "ZDtFacAllTitle": get_image_path("zone/dt_fac_all_title.png"),# "一键生产": the dialog behind it
    "ZDtFacAllGo": get_image_path("zone/dt_fac_all_go.png"),    # "一键领取并生产" in that dialog
    "ZDtFacAllClose": get_image_path("zone/dt_fac_all_close.png"),# its X
    "ZDtCatExit": get_image_path("zone/dt_cat_exit.png"),       # "退出" of 猫神圈
    "ZDtCatShop": get_image_path("zone/dt_cat_shop.png"),       # "杂货铺" under its button
    "ZDtCatRoom": get_image_path("zone/dt_cat_room.png"),       # "培育室" on its button
    "ZDtCatBox": get_image_path("zone/dt_cat_box.png"),         # "领取礼盒" under the day's gift box
    "ZDtCatBoxDone": get_image_path("zone/dt_cat_box_done.png"),# "明天再来" under it once it is taken
    "ZDtCatSend": get_image_path("zone/dt_cat_send.png"),       # "送礼物" under its button
    "ZDtMsTitle": get_image_path("zone/dt_ms_title.png"),       # "梦幻商店": 杂货铺's page
    "ZDtMsOnCat": get_image_path("zone/dt_ms_on_cat.png"),      # "猫猫" on its tab while it is the open one
    "ZDtMsOnGoods": get_image_path("zone/dt_ms_on_goods.png"),  # "商品", the same
    "ZDtMsTabCat": get_image_path("zone/dt_ms_tab_cat.png"),    # "猫猫" on its tab while the other one is open
    "ZDtMsTabGoods": get_image_path("zone/dt_ms_tab_goods.png"),# "商品", the same
    "ZDtMsP200": get_image_path("zone/dt_ms_p200.png"),         # a tile's price: 200 星域币 (the kittens; a tile that was bought reads 已兑换)
    "ZDtMsFree": get_image_path("zone/dt_ms_free.png"),         # "免费" on the first tile of 商品
    "ZDtMsP150": get_image_path("zone/dt_ms_p150.png"),         # a tile's price: 150 diamonds (星域币 x100, the second tile of 商品)
    "ZDtMsPay150": get_image_path("zone/dt_ms_pay150.png"),     # the number on 购买确认's 购买 for one piece: 150
    "ZDtRoomTitle": get_image_path("zone/dt_room_title.png"),   # "培育室": its page
    "ZDtRoomTake": get_image_path("zone/dt_room_take.png"),     # "带我走" beside a cat that is grown
    "ZDtRoomPlus": get_image_path("zone/dt_room_plus.png"),     # the "+" on the cat's shape of an empty floor
    "ZDtRoomOk": get_image_path("zone/dt_room_ok.png"),         # "确定" of the dialog that puts a kitten on the floor
    "ZDtRoomNeed": get_image_path("zone/dt_room_need.png"),     # "需要成长值:" over that 确定: the dialog is the kitten's (another 确定 is not tapped)
    "ZDtRoomBack": get_image_path("zone/dt_room_back.png"),     # "返回猫神圈"
    "ZDtTreeTitle": get_image_path("zone/dt_tree_title.png"),   # "生命树": its page
    "ZDtTreeClose": get_image_path("zone/dt_tree_close.png"),   # its X (the kitten dialog's is the same picture)
    "ZDtTreeGet": get_image_path("zone/dt_tree_get.png"),       # "领取" of a task that is done
    "ZDtTreeSubmit": get_image_path("zone/dt_tree_submit.png"), # "提交" of the order
    "ZDtTreeRefresh": get_image_path("zone/dt_tree_refresh.png"),# the arrows that bring another order (免费 once, then for diamonds)
    "ZDtTreeCounts": get_image_path("zone/dt_tree_counts.png"), # sixteen rows, "N次）" for N = 0..15, as masks: the order's 今日提交 (read_tree_count)
    "ZDtRbTitle": get_image_path("zone/dt_rb_title.png"),       # "排行榜": the map's board
    "ZDtRbTabPair": get_image_path("zone/dt_rb_tab_pair.png"),  # "双人榜" on its tab while 单人榜 is open (the board opens on that one each time)
    "ZDtRbOnPair": get_image_path("zone/dt_rb_on_pair.png"),    # "双人榜" while it is the open one
    "ZDtRbVisit": get_image_path("zone/dt_rb_visit.png"),       # "参观" of a row (0.92 on the podium's three)
    "ZDtVisitHome": get_image_path("zone/dt_visit_home.png"),   # "回家" of a map that is being visited
    # 星际探险 as of the game's 8.0.0 (2026-12-30): a new map (fog, 探索), new pages
    "ZZsBarShop": get_image_path("zone/zs_bar_shop.png"),        # 商店 of the map page's bottom bar (the page, at its fixed place)
    "ZZsBack": get_image_path("zone/zs_back.png"),               # the bar's "<"
    "ZZsZoneBattle": get_image_path("zone/zs_zone_battle.png"),  # 彼岸争夺战场, the zone's name over the map
    "ZZsZoneSub": get_image_path("zone/zs_zone_sub.png"),        # 彼岸0 of another zone's name there (彼岸01区 to 彼岸06区)
    "ZZsGalaxyTitle": get_image_path("zone/zs_galaxy_title.png"),# 彼岸星河, the title of the galaxy's page (the zones' islands)
    "ZZsGalaxyBattle": get_image_path("zone/zs_galaxy_battle.png"),      # the label of 彼岸争夺战场 on that page ...
    "ZZsGalaxy01": get_image_path("zone/zs_galaxy_01.png"),      # ... and those of 彼岸01区 to 彼岸06区, each at its own place
    "ZZsGalaxy02": get_image_path("zone/zs_galaxy_02.png"),
    "ZZsGalaxy03": get_image_path("zone/zs_galaxy_03.png"),
    "ZZsGalaxy04": get_image_path("zone/zs_galaxy_04.png"),
    "ZZsGalaxy05": get_image_path("zone/zs_galaxy_05.png"),
    "ZZsGalaxy06": get_image_path("zone/zs_galaxy_06.png"),
    "ZZsBookTitle": get_image_path("zone/zs_book_title.png"),    # 探索手册, the handbook's title (the button at the map page's left side)
    "ZZsBookClaim": get_image_path("zone/zs_book_claim.png"),    # 领取 of a task there that is reached (and of 纪元卡's daily gift)
    "ZZsBuyAsk": get_image_path("zone/zs_buy_ask.png"),          # 是否花费150幻想币购买星际指令×5? (a dispatch with no 星际指令 left)
    "ZSaleX": get_image_path("zone/sale_x_party.png"),           # the X of a thing for sale that has no 点击空白处关闭 (派对礼盒's look) ...
    "ZSaleX2": get_image_path("zone/sale_x_chess.png"),          # ... and 棋子招募's look of it
    "ZZsCoupon": get_image_path("zone/zs_coupon.png"),           # the 点券 mark on the price of a thing for sale (an offer the game puts over a page)
    "ZZsZoom50": get_image_path("zone/zs_zoom50.png"),           # 50% of the map's zoom while it is the chosen one
    "ZZsIdle": get_image_path("zone/zs_idle.png"),               # 空闲中 under a fleet in the bar on top
    "ZZsExplore": get_image_path("zone/zs_explore.png"),         # 探索 of the popup of a cell under fog (83.5 px right of the cell)
    "ZZsListTitle": get_image_path("zone/zs_dispatch_title.png"),# 派遣舰队
    "ZZsCardEnergy": get_image_path("zone/zs_card_energy.png"),  # 能量: of a fleet's card there (a fleet that is under way has none)
    "ZZsGlyphs": get_image_path("zone/zs_glyphs.png"),           # the characters of a cell's coordinates (0-9 x y z ,), 14 px each
    "ZZsShopTitle": get_image_path("zone/zs_shop_title.png"),    # 星际商店
    "ZZsSold": get_image_path("zone/zs_sold.png"),               # 已兑换, the stamp on a tile that is bought out for the day
    "ZZsBuyTitle": get_image_path("zone/zs_buy_title.png"),      # 购买确认 of the shop
    "ZZsMax": get_image_path("zone/zs_max.png"),                 # its 最大 (purple, or grey once the number is the most: told by colour)
    "ZZsBuy": get_image_path("zone/zs_buy.png"),                 # its 购买
    # the names on the six tiles of the shop's first two rows (the same picture on a tile that is bought out)
    "ZZsItemFree": get_image_path("zone/zs_item_free.png"),      # 免费幻想币
    "ZZsItemCoin50": get_image_path("zone/zs_item_coin50.png"),  # 幻想币x50
    "ZZsItemCoin100": get_image_path("zone/zs_item_coin100.png"),# 幻想币x100
    "ZZsItemSmall": get_image_path("zone/zs_item_small.png"),    # 小型舰队加速器x1
    "ZZsItemMedium": get_image_path("zone/zs_item_medium.png"),  # 中型舰队加速器x1
    "ZZsItemLarge": get_image_path("zone/zs_item_large.png"),    # 大型舰队加速器x1
    # (our army's base, 据点: the day's 报到 in its 指挥所. The army's own name, 归帆 on jx, is in none of them)
    "ZZsArmyGo": get_image_path("zone/zs_army_go.png"),          # 前往据点, the button on our army's page (the map page's left side)
    "ZZsBaseView": get_image_path("zone/zs_base_view.png"),      # 查看 of the popup of the base on the map
    "ZZsBaseName": get_image_path("zone/zs_base_name.png"),      # 据点, the end of that popup's first line (the base's name)
    "ZZsBaseTitle": get_image_path("zone/zs_base_title.png"),    # 据点, the end of the title of the base's page
    "ZZsBaseSend": get_image_path("zone/zs_base_send.png"),      # 派遣舰队, the button at that page's foot ...
    "ZZsBaseBack": get_image_path("zone/zs_base_back.png"),      # ... which is 返航 while a fleet of ours is inside
    "ZZsBasePost": get_image_path("zone/zs_base_post.png"),      # 指挥所, the label of the building in the page's middle
    "ZZsPostTitle": get_image_path("zone/zs_post_title.png"),    # 指挥所, the title of that building's page
    "ZZsPostReport": get_image_path("zone/zs_post_report.png"),  # 报到 (每日报到)
    "ZZsPostDone": get_image_path("zone/zs_post_done.png"),      # 今日已报到, in its place once the day's is made
    "ZZsReturnAsk": get_image_path("zone/zs_return_ask.png"),    # 是否确认返航? (the prompt after 返航)
    "ZZsInBase": get_image_path("zone/zs_in_base.png"),          # 据点中 under a fleet in the bar on top: it is inside a base
    "ZZsFleetSpeed": get_image_path("zone/zs_fleet_speed.png"),  # 加速, of the popup of a fleet on its way between two zones (the galaxy's page; 返航 under it)
    # (what our army's base gives for the day: 星港合金 handed in at 资源库 for 星港券, and 幻想币 bought for those in its shop)
    "ZZsStoreTitle": get_image_path("zone/zs_store_title.png"),  # 资源库
    "ZZsStoreAlloy": get_image_path("zone/zs_store_alloy.png"),  # 星港合金, the name of its first tile
    "ZZsStoreSubmit": get_image_path("zone/zs_store_submit.png"),# 提交, a tile's yellow button
    "ZZsSubmitTitle": get_image_path("zone/zs_submit_title.png"),# 提交物资, the dialog of that button
    "ZZsSubmitMax": get_image_path("zone/zs_submit_max.png"),    # 最大 of that dialog (and of the base shop's 购买确认)
    "ZZsSubmitGo": get_image_path("zone/zs_submit_go.png"),      # its 提交
    "ZZsBshopTitle": get_image_path("zone/zs_bshop_title.png"),  # 据点商店
    "ZZsBshopCoin": get_image_path("zone/zs_bshop_coin.png"),    # 幻想币x100, the name of its tile there
    "ZZsBshopFull": get_image_path("zone/zs_bshop_full.png"),    # 个人已购满, on a tile's bar once the day's are bought
    "ZZsBshopBuyTitle": get_image_path("zone/zs_bshop_buy_title.png"),   # 购买确认 of that shop (another size than 星际商店's)
    # (开图: the big yellow ship of a zone is fought, and a fleet low on energy repaired)
    "ZZsShipFar": get_image_path("zone/zs_ship_far.png"),        # 远航哨舰, the end of the name in that ship's popup (满载的远航哨舰)
    "ZZsShipGo": get_image_path("zone/zs_ship_go.png"),          # 前往 of a ship's popup
    "ZZsShipAttack": get_image_path("zone/zs_ship_attack.png"),  # 袭击 at the foot of the ship's page
    "ZZsForecastWin": get_image_path("zone/zs_forecast_win.png"),# 大胜 of 战斗预估
    "ZZsForecastGo": get_image_path("zone/zs_forecast_go.png"),  # 袭击 of 战斗预估 (the fight is begun by it)
    "ZZsFleetsTitle": get_image_path("zone/zs_fleets_title.png"),# 我的舰队 (队伍 of the map page's bar)
    "ZZsRepair": get_image_path("zone/zs_repair.png"),           # 修理舰队 at its foot
    "ZZsRepairAsk": get_image_path("zone/zs_repair_ask.png"),    # 是否确认修理舰队 ...
    "ZZsRepairing": get_image_path("zone/zs_repairing.png"),     # 舰队修理中, where 修理舰队 was (立即修理 beside it is never tapped)
    # (开图 with few 幻想币: the balance in 星际背包, and the fleets to the mines)
    "ZZsBagTitle": get_image_path("zone/zs_bag_title.png"),      # 星际背包, the page its button at the map page's left side opens
    "ZZsActionDigits": get_image_path("zone/zs_action_digits.png"),     # the digits 0-9 and the stroke of the 星际指令 count at the map
                                                                 # page's top left (9/31), 20 px each (star_map.read_actions)
    "ZZsOwnBase": get_image_path("zone/zs_own_base.png"),        # our own base on a zone's map: the green pin in its cell
    "ZZsMineMark": get_image_path("zone/zs_mine_mark.png"),      # the crossed swords at the top-left cell of a mine on the map
    "ZZsMineName": get_image_path("zone/zs_mine_name.png"),      # 河矿脉- in the name of a mine's popup (基础星河矿脉-星域币, 中型星河矿脉-...)
    "ZZsMineTitle": get_image_path("zone/zs_mine_title.png"),    # 星河矿脉, the end of a mine page's title (基础 or 中型 before it)
    "ZZsMineGain": get_image_path("zone/zs_mine_gain.png"),      # 点可获得 of that page's line 每开采N点可获得: the resource's picture follows it
    "ZZsMineFree": get_image_path("zone/zs_mine_free.png"),      # 可派舰队 under the plus of a free seat
    "ZZsSeatPower": get_image_path("zone/zs_seat_power.png"),    # 战力: of the label under a seat that another holds (军团哨舰 战力:209.88万)
    "ZZsSeatBarred": get_image_path("zone/zs_seat_barred.png"),  # the crossed circle of a place of a mine page's grid that is no seat
    "ZZsResCore": get_image_path("zone/zs_res_core.png"),        # 星核, the green gem (that line's picture)
    "ZZsResXyb": get_image_path("zone/zs_res_xyb.png"),          # 星域币, the purple coin with a star
    "ZMaintenance": get_image_path("zone/maintenance.png"),      # "服务器维护中": the server's notice (提示, 确定) over whatever page was open
    "ZCardClose": get_image_path("zone/card_close.png"),         # "点击任意处关闭" of a card that a throw of the dice brings (来自财富星系 ...)
    "ZAdPackage": get_image_path("zone/ad_package.png"),         # "只能进行一次购买！": the 特惠礼包 offer, a page of its own over the dice board
    "ZDtMainStone": get_image_path("zone/dt_main_stone.png"),   # "猫神符石", the label in the main page's top row (0.78 under a gift banner)
    "ZDtStoneCut": get_image_path("zone/dt_stone_cut.png"),     # "切石头" of 猫神符石: the page, at its fixed place
    "ZDtStoneMerge": get_image_path("zone/dt_stone_merge.png"), # "一键合成", the title of its dialog
    "ZDtStoneOpt9": get_image_path("zone/dt_stone_opt9.png"),   # "9级及以下", the last line of the open level list
    "ZDtStoneNote": get_image_path("zone/dt_stone_note.png"),   # the middle of the dialog's note, which the open list covers
    "ZDtVisitLike": get_image_path("zone/dt_visit_like.png"),   # "点赞" under the thumb there (orange; grey once the like is given: told by colour)
    "ZDtMainList": get_image_path("zone/dt_main_list.png"),     # the list button at the top right of the main page: its side menu
    "ZDtMenuFriend": get_image_path("zone/dt_menu_friend.png"), # "好友" in that menu
    "ZDtFrTitle": get_image_path("zone/dt_fr_title.png"),       # "朋友圈": the list of friends (its X is the 星际冒险 list's: wb_close)
    "ZDtFrSend": get_image_path("zone/dt_fr_send.png"),         # "送礼" on a friend's page
    "ZDtFgTab": get_image_path("zone/dt_fg_tab.png"),           # "互动礼物" on the gift panel while it is the open tab
    "ZDtFgGive": get_image_path("zone/dt_fg_give.png"),         # "赠送" at the bottom right of the gift panel
    "ZDtFgPolice": get_image_path("zone/dt_fg_police.png"),     # "派飞警" under its gift (twice: the row for diamonds, and under it the row for 点券)
    "ZDtFgShield": get_image_path("zone/dt_fg_shield.png"),     # "防护罩", the same
    "ZDtFgNone": get_image_path("zone/dt_fg_none.png"),         # "兑 0/10" of 今日限兑 0/10 under a gift: none given today (1/10 is under 0.85)
    "ZDtFgLimit": get_image_path("zone/dt_fg_limit.png"),       # "今日限" of the same line: the counter is in sight, whatever it counts
    "ZDtFgConfirm": get_image_path("zone/dt_fg_confirm.png"),   # "赠送确认": the dialog after 赠送
    "ZDtFgNoNeed": get_image_path("zone/dt_fg_no_need.png"),    # "不需要这件礼物" of the game's line 该玩家暂时不需要这件礼物: the friend has no use for the gift
    "ZDtFgOk": get_image_path("zone/dt_fg_ok.png"),             # "赠送" on that dialog's button
    "ZDtFgAskPolice": get_image_path("zone/dt_fg_ask_police.png"),# "派飞警" under the gift on that dialog: what is about to be given
    "ZDtFgAskShield": get_image_path("zone/dt_fg_ask_shield.png"),# "防护罩", the same
    "ZDtMainChat": get_image_path("zone/dt_main_chat.png"),     # the bubble at the left of the main page's chat line (under 人口): the chat opens by a tap on the line
    "ZDtChatRules": get_image_path("zone/dt_chat_rules.png"),   # "社区规范" on its button at the chat's right: the chat page
    "ZDtChatKnow": get_image_path("zone/dt_chat_know.png"),     # "我已知晓" of the 社区规范 dialog that comes on the day's first visit (10 diamonds for reading)
    "ZDtChatInput": get_image_path("zone/dt_chat_input.png"),   # "点击输入" in the chat's input line
    "ZDtChatBack": get_image_path("zone/dt_chat_back.png"),     # the chat's ← (dt_back scores 0.77 on it)
    "ZDtTabFuel": get_image_path("zone/dt_tab_fuel.png"),       # "燃料补给" on its tab, the activity page's last one (out of sight until the strip of tabs is dragged)
    "ZDtFuelTitle": get_image_path("zone/dt_fuel_title.png"),   # "燃料补给站": that tab's page
    "ZDtFuelGot": get_image_path("zone/dt_fuel_got.png"),       # "已领取" on a card's button there (星球TV's 观赏大奖 has the same words: 0.96)
    "ZDtFuelLocked": get_image_path("zone/dt_fuel_locked.png"), # "未解锁" on a card's button: not in its hours
    "ZDtFuelGet": get_image_path("zone/dt_fuel_get.png"),       # "领取" on a card's yellow button: in its hours (0.96 on the grey 已领取 too: the colour is asked first)
    "ZDtRedTake": get_image_path("zone/dt_red_take.png"),       # "领取" on a red packet (its list afterwards: its ← is the boards', dt_rank_back)
    "ZDtRedFrom": get_image_path("zone/dt_red_from.png"),       # "发出的红包" on a red packet's list
    "ZDtImeXiexie": get_image_path("zone/dt_ime_xiexie.png"),   # "谢谢" among the candidates of the phone's keyboard (搜狗, nine keys) after 9-4-3-9-4-3
    "ZDtImeDone": get_image_path("zone/dt_ime_done.png"),       # "完成" beside the keyboard's input line: it sends the line at once
    "ZDtImeTyped": get_image_path("zone/dt_ime_typed.png"),     # "谢谢" at the start of that input line

    # Restart Game
    "DingHao": get_image_path("dinghao.png"),
    "ClickGame": get_image_path("click_game.png"),
    "StartGame": get_image_path("start_game.png"),
    "AutoPick": get_image_path("auto_pick.png"),
    "Announcement": get_image_path("announcement.png"),
    "CloseTab": get_image_path("close_tab.png"),
}

resource_map = {
    "Main": main_map,
    "Fight": fight_map,
    "Visit": visit_map,
    "Common": common_map,
    "Single": single_find_map,
}

but_list = {}

no_cache_list = ["CatHouse", "Exit", "Replace", "Chat", "RollRed", "DiamRed", "Confirm", "Challenge", "StarPick",
                 "ShipFree", "Star", "BlackMarket", "CloseTab"]
# Zone templates ("Z...") are never cached (see get_center_h); they need no entry here.

# Define a new print function with a timestamp
# Save the original built-in print function
original_print = print


def print(*args, **kwargs):
    """
    Custom print function with a timestamp.
    """
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    # Call the original print function
    original_print(f'[{timestamp}]', *args, **kwargs)


def get_scaling_factor():
    """
    Get the display scaling factor.
    """
    if current_device() is not None:    # adb: screenshots come at the Mac reference size
        return current_device().ref_sft
    if platform.system() == "Windows":
        hdc = ctypes.windll.user32.GetDC(0)
        dpi = ctypes.windll.gdi32.GetDeviceCaps(hdc, 88)  # LOGPIXELSX
        ctypes.windll.user32.ReleaseDC(0, hdc)
        return dpi / 96  # Standard DPI is 96
    elif platform.system() == "Darwin":
        # If macOS support is needed, implement Quartz-based scaling factor logic
        # Get the main display ID
        main_display_id = Quartz.CGMainDisplayID()

        # Get the display mode
        display_mode = Quartz.CGDisplayCopyDisplayMode(main_display_id)

        # Retrieve the pixel dimensions
        pixel_width = Quartz.CGDisplayModeGetPixelWidth(display_mode)
        pixel_height = Quartz.CGDisplayModeGetPixelHeight(display_mode)

        # Retrieve the point dimensions
        point_width = Quartz.CGDisplayModeGetWidth(display_mode)
        point_height = Quartz.CGDisplayModeGetHeight(display_mode)

        # Calculate the scaling factor
        scaling_factor = pixel_width / point_width

        return scaling_factor
    else:
        return 1  # Default scaling factor for other systems


def get_center(but, map_scope):
    return get_center_h(but, map_scope, 0.6)


def simple_single_find(but, map_scope, th):
    """
    Find a button on screen using template matching.
    Mac-compatible - uses cv2.matchTemplate instead of pyautogui.locateOnScreen.
    """
    try:
        template_path = resource_map[map_scope][but]
        if DEBUG:
            print(f"[DEBUG] Looking for '{but}' in scope '{map_scope}'")
            print(f"[DEBUG] Template path: {template_path}")
        result = single_find_with_path(template_path, None, th)
        if DEBUG:
            print(f"[DEBUG] Result: {result}")
        return result
    except Exception as e:
        if DEBUG:
            print(f"[DEBUG] Error in simple_single_find: {e}")
        return False


def get_center_h(but, map_scope, th):
    """
    Get the center coordinates of a button on the screen.
    Mac-compatible - uses cv2.matchTemplate instead of pyautogui.locateOnScreen.
    """
    # Zone templates ("Z...") are never cached: the map scrolls and its icons move, and a stale
    # cached position silently clicks the wrong spot (the fortress icon was clicked at its old
    # place three times in a row). Everything else keeps the original cache behaviour.
    if but in no_cache_list or but.startswith("Z") or but not in coor_dict:  # Sometimes scroll can change the position
        try:
            template_path = resource_map[map_scope][but]
            center = get_center_with_path(template_path, None, th)
            if center is not None:
                if not but.startswith("Z"):
                    coor_dict[but] = center
                return center
            else:
                print(f"Warning: Button '{but}' not found on screen.")
                return None
        except Exception as e:
            print(f"Error finding button '{but}': {e}")
            return None
    return coor_dict.get(but)


def get_all(but, map_scope):
    """
    Get all matching locations of a button on the screen.
    Mac-compatible - uses cv2.matchTemplate and adjusts for scaling factor.
    """
    try:
        template_path = resource_map[map_scope][but]
        matches = find_all_with_path(template_path, None, 0.8)
        
        # Get scaling factor for coordinate conversion
        sft = get_scaling_factor()
        
        # Filter out matches that are too close vertically (same as before)
        coors = []
        prev_y = None
        for cx, cy, confidence in matches:
            if prev_y is None or abs(prev_y - cy) > 20:
                prev_y = cy
                # Convert to logical coordinates for clicking
                coors.append(Point(cx / sft, cy / sft))
        return coors
    except Exception as e:
        print(f"Error finding all instances of '{but}': {e}")
        return []


def get_all_with_cache(but, map_scope):
    """
    Get all cached locations of a button on the screen.
    """
    if but not in but_list:
        but_list[but] = get_all(but, map_scope)
    return but_list[but]


def find_button(map_scope):
    """
    Find buttons on the screen by matching templates.
    """
    gray_screen = screen_shot()
    bts = []
    for button_name, template_path in resource_map[map_scope].items():
        if single_find_with_path(template_path, gray_screen, 0.8):
            bts.append(button_name)
    return bts


def single_find(but):
    """
    Find a single button using its pre-defined template path.
    Mac-compatible - uses cv2.matchTemplate via single_find_with_path.
    """
    return single_find_with_path(single_find_map[but], None, 0.8)


def single_find_with_path(but_path, gs, th):
    """
    Perform template matching using a specified template path.
    Mac-compatible - uses cv2.matchTemplate with grayscale images.
    
    Args:
        but_path: Path to template image
        gs: Grayscale screenshot (or None to take new one)
        th: Confidence threshold
    
    Returns:
        True if found, False otherwise
    """
    gray_screen = screen_shot() if gs is None else gs
    template = cv2.imread(but_path, 0)
    if template is None:
        if DEBUG:
            print(f"[ERROR] Unable to load template from '{but_path}'.")
        return False

    if DEBUG:
        print(f"[DEBUG] Template size: {template.shape[1]}x{template.shape[0]}")
        print(f"[DEBUG] Screen size: {gray_screen.shape[1]}x{gray_screen.shape[0]}")
    
    # Perform template matching
    result = cv2.matchTemplate(gray_screen, template, cv2.TM_CCOEFF_NORMED)
    threshold = th
    min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(result)
    
    if DEBUG:
        print(f"[DEBUG] Best match confidence: {max_val:.4f} (threshold: {threshold})")
        print(f"[DEBUG] Best match location: {max_loc}")
    
    if max_val >= threshold:
        if DEBUG:
            print(f"[DEBUG] ✅ FOUND (confidence {max_val:.4f} >= {threshold})")
        return True
    else:
        if DEBUG:
            print(f"[DEBUG] ❌ NOT FOUND (confidence {max_val:.4f} < {threshold})")
        return False


def find_all_with_path(but_path, gs, th):
    """
    Find all instances of a template and return their center coordinates.
    
    Args:
        but_path: Path to template image
        gs: Grayscale screenshot (or None to take new one)
        th: Confidence threshold
    
    Returns:
        List of (cx, cy, confidence) tuples for all matches, or empty list if none found
    """
    gray_screen = screen_shot() if gs is None else gs
    template = cv2.imread(but_path, 0)
    if template is None:
        print(f"Error: Unable to load template from '{but_path}'.")
        return []
    
    # Perform template matching
    result = cv2.matchTemplate(gray_screen, template, cv2.TM_CCOEFF_NORMED)
    h, w = template.shape[:2]
    
    matches = []
    temp_result = result.copy()
    
    # Find all matches by iterating and masking
    while True:
        min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(temp_result)
        
        if max_val < th:
            break
        
        # Found a match - calculate center
        x, y = max_loc
        cx = x + w // 2
        cy = y + h // 2
        matches.append((cx, cy, max_val))
        
        # Mask this region to find next match
        mask_size = int(max(w, h) * 1.2)
        y1 = max(0, y - mask_size // 2)
        y2 = min(temp_result.shape[0], y + mask_size // 2)
        x1 = max(0, x - mask_size // 2)
        x2 = min(temp_result.shape[1], x + mask_size // 2)
        temp_result[y1:y2, x1:x2] = 0
    
    return matches


def get_center_with_path(but_path, gs, th):
    """
    Find a template and return its center coordinates.
    Mac-compatible - uses cv2.matchTemplate and adjusts for scaling factor.
    
    Args:
        but_path: Path to template image
        gs: Grayscale screenshot (or None to take new one)
        th: Confidence threshold
    
    Returns:
        Tuple (cx, cy) in logical coordinates if found, None otherwise
    """
    matches = find_all_with_path(but_path, gs, th)
    if matches:
        cx, cy = matches[0][0], matches[0][1]
        
        # On Mac, cv2.matchTemplate returns physical pixel coordinates
        # but pyautogui.click expects logical coordinates
        # So we need to divide by scaling factor
        sft = get_scaling_factor()
        cx_logical = cx / sft
        cy_logical = cy / sft

        if DEBUG:
            print(f"[DEBUG] Physical pixels: ({cx}, {cy})")
            print(f"[DEBUG] Scaling factor: {sft}")
            print(f"[DEBUG] Logical coords: ({cx_logical:.1f}, {cy_logical:.1f})")
        
        return Point(cx_logical, cy_logical)
    return None


def screen_shot():
    """
    Take a screenshot and convert it to a grayscale image for template matching.
    """
    screenshot = pyautogui.screenshot()
    screen = np.array(screenshot)
    return cv2.cvtColor(screen, cv2.COLOR_RGB2GRAY)


def challenge_fight():
    count = 1
    while single_find("Challenge"):
        print("Chanllenge not pass, fight again!")
        center = get_center("Challenge", "Single")
        click_at(center.x, center.y)
        time.sleep(3)
        print("Start challenge fight " + str(count))
        count += 1

        while simple_single_find("FightSkip", "Single", 0.9):
            print("Found Skip Button")
            cc = get_center("FightSkip", "Single")
            click_at(cc.x, cc.y)
            time.sleep(3)
    print("Challenge fight " + str(count) + " then it succeeded!")


if __name__ == "__main__":
    challenge_fight()
