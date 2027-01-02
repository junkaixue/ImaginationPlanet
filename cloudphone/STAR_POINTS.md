# 星际探险 (v8, 启明远征纪元 I): what gives 探索积分, read on jx

Read on jx on 2026-12-31 (Beijing), zone 彼岸争夺战场, by hand. The rules are the game's own
texts; the numbers of the trial are what the game showed. Nothing here is in a script yet:
`star_map.py` only opens fog. Coordinates are logical px (the reference capture, half its
width: 497 x 883).

## The boards

排行榜 has three tabs: 探索积分周榜 (settled every Sunday 23:59:59, then cleared), 积分纪元总榜
(settled on the era's last day), 幻想币周榜. The own rank and points are the bottom line of the
page. jx on 12-31 12:14: rank 81 with 146 on both boards; the first three had 669, 543, 465.

## 探索积分 (记录 -> 积分来源)

1. Every 星际指令 spent: 1.
2. 散落物资: 小型 1, 大型 3, 稀有 4. In 远征星域, 返航矿船 / 失联运输船 / 近港打捞船 / 星港补给船: 3 each.
3. 固定矿 of a 普通星河 and 船坞工坊重启: 1 for every 40000 points a single fleet contributes
   (a rest under 40000 counts nothing). 召唤矿 and 远征矿 give no points for mining.
4. Fights: 军团哨舰, 联盟哨舰, 探索哨舰 2; their 精英 3; 远航哨舰 4; 巡航指挥官 4-6; a win over
   another player for a mine's or a workshop's seat or in a 通缉 fight, with 20% or more of the
   own fleet lost, 4; 复制运输队 and 储匣运输队 2 for each member beaten; 星河掠星舰队群 3 for
   each fleet beaten.
5. 星河任务: the first to reach a 纪元任务发布处 and find the task, 5-7.
6. 星城遗址: 小型 3 (1 on a failure), 中型 4 (1), 大型 6 (2).
7. 据点: 普通守卫 2-3, 高级 3-4, 精英 3-6; another player's 雇佣军 普通 2-3, 高级 3-4, 精英 5-6,
   王牌 6-8.
8. 星骸回收: 2.

星港合金 (记录 -> 合金来源): 1 for each cell of fog opened (25 for a 5x5 block), 小型物资 10,
大型 15, 稀有 25, the four ships of 远征星域 15, sold 远征装备, some monsters.

功勋 (记录 -> 功勋来源): for beating enemy monsters that carry it, once in an army; neutral ones
give none. 远征军需: 100 功勋 is the first rank (归帆卫兵: fleets' 能量, 攻击, 防御 +1% each, and a
daily 军需), then 200, 400, 700, 1200, 2000.

## What is on the map

| Looks like | Popup's name | The unit, its power | Beaten, it gives |
|---|---|---|---|
| green chest | 小型散落物资 (资源等级 16) | | 1 point, 10 星港合金 |
| red ship | 军团护卫队 | 军团哨舰, 416-462万 | 2 points, a canister x12 (it looks like the one 发动装置 takes), 远征军章 x1 |
| blue ship | 联盟护卫队 | 联盟哨舰, 417-498万 | 2 points, 星辉炮芯 x13 (by its picture), 远征军章 x1 |
| yellow ship | 中立护卫队 | 探索哨舰, 465-526万 | 2 points, a coil (a device's material) x13, 星港合金 x16 |
| big yellow ship, two cells by two (yellow blocks) | 满载的远航哨舰 (中立, 永久) | 满载钻石的哨舰, level 1490, 367万 (彼岸06区) | 4 points, 钻石 x444, 星港合金 x20; fought 2026-12-31 by fleet 1 (612万): forecast 大胜, 1 星际指令, 20.8% of the fleet's energy lost |
| three pink ships, some four cells wide | 航道押运大队 | 存活数量 25, level 1220, gone after about 10 h | not read |
| small crystals, crossed swords | 基础星河矿脉-1级星核 | a 固定矿, see below | |
| orange crystals, a player's face | 被召唤的16级资源矿-鱼罐头 | 15 seats, a player's | no points |
| ice block with a frozen ship, five cells a side | none on 12-31; 中型星骸 on 2027-01-01 (占地规格 5x5, 回收进度 3/28, "大家共同回收，先到先得，回收完即消失") | 前往 opens 派遣舰队 at once (回收中型星骸, 5 min from the base) | 星骸回收: 2 points by the rules; not tried, and not to be: the user, 2027-01-01, "不要，打黄船4分，开这个2分，没有意义，开图是为了看到东西不是为了积分" |
| purple castle | 归帆（本军） | the army's 据点, at x7080,y8576, four cells wide | see "Our army's base" below |
| teal castle | 逐光（敌军） | another army's 据点, at about x7080,y8550 | not read |
| orange castle | 铸星（敌军） | another army's 据点, at about x7061,y8569 | not read |

The points for the ships are the rule's (4. above); only the mine's guard was fought. The
user's order for mines: 星核 first, then 骰子, the others are not worth a fleet (2026-12-31); since
2027-01-01: a 船坞工坊 before every mine, 星域币 first of the mines ("但是要考虑时间"), then 星核, 骰子. The same evening:
"如果有工厂，提前排船坐": a known 船坞工坊 takes fleets 1 to 3 before the fog and the yellow ships also while the coins last.

A popup's 前往 stands at the cell's middle + (82, -24), a mine's (its picture is bigger) at
+ (127, -12). A popup moves the map so that it fits: its cell is kept no higher than y 347.5 and
no further right than x 362 (the skill's measure for 探索, 2026-12-30; a ship tapped at y 222
stood at 347 here), and a thing's popup has its lines at the cell's left: a ship tapped at x 113
stood at x 154. A place taken from a picture before the tap is wrong after it, on every side:
the cell is found again in the page with the popup. A tap on another thing changes the popup to
that thing; a tap on an empty cell or an ice block closes it.

## A 固定矿 (基础星河矿脉)

Which seat (the user, 2027-01-02): "一般如果是大矿那种5x5的，去第二排以后得": in a big mine, whose
seats fill the grid of five by five, a seat of the second row or a later one. The script lists
the first row's seats last (`StarMap.back_rows`); the reason was not given.

Which seat is fought for (the user, 2027-01-02): "大矿抢的打是按3排以后": in a big mine a holder
is fought for its seat from the third row of the page's grid on; the holders of its first two
rows are left alone (`StarMap.fought_for`, `FIGHT_ROW`; "only", not "first", is the script's
reading of 按; the reason was not given). The rows are the page's five, the barred ones
counted: a 大型 mine (fifteen seats, rows two to four) has its third and fourth rows fought
for, a 超大 one (twenty-five) its third to fifth. A big mine is told by its page
(`StarMap.big_mine`): a free or held seat that is known in the outer ring of the grid; without
one, no crossed circle (the mark of a place that is no seat) at the ends of the second row
while the first or fifth row shows it. A 基础 and a 中型 mine show the circle at those ends; a
page that shows no circle anywhere is not taken for a big mine.

Its page: a 5x5 grid of which the six middle seats count (x 170, 248, 326; y 465, 545), three
held by 军团哨舰 of about 209万 and three free (可派舰队) when it was read. 928860 points in all;
1 星核 for every 1695 points; a fleet mines 2000 points a minute, more by its 算力 (2581 with
2901: +29%); it had 1 h 42 min left when first seen, and is gone then or when mined out: the
fleets come home by themselves. After 30 minutes in a seat a fleet can be called back or change seats, for 1 星际指令.
Two players of one army: the first has the seat, the second flies home; of different armies:
they fight, and that takes none of the day's 25 主动袭击.

A free seat: tap it, 派遣舰队 opens (cards at y 235 + 124.2 for each fleet after the first, x
230), a tap on a card sends that fleet at once: 1 星际指令, 4 minutes there.

A guard: tap its seat, 袭击 appears 68 px under it, then 抢夺采集点 (击杀奖励 星辉炮芯 x9, 远征军章 x1;
its 袭击 at (247, 703)), then 派遣舰队, then 战斗预估 (大胜, the four numbers of both sides; 取消
(160, 604), 袭击 (335, 604)).

The trial, 12-31 11:55-12:13 Beijing, three 星际指令:

| Fleet | Power | Sent to | Result |
|---|---|---|---|
| 5 | 414.58万 | a free seat | mines 2581 a minute |
| 1 | 612.62万 | a guard, 209.88万 | 大胜 as forecast, 3.9% lost, the seat is the fleet's, +2 points, +3 功勋, 星辉炮芯 x9, 远征军章 x1 |
| 2 | 502.64万 | a guard, 208.19万 | won, 6% lost, mines |

Points 139 -> 146: the three 星际指令 and the two guards, as the rules say. What the mining
itself gave (the points for every 40000, the 星核) had not come in when this was written: the
mine was to be gone at about 13:25.

By the rule's text a fleet in a 固定矿 would make a point every 15.5 minutes (40000 / 2581, with
算力 2901) for no further 星际指令, where a block of fog is 1 point for the one it costs and a
小型散落物资 2. Not confirmed: no point for mining had come in. And it ends with the mine: this one
lasts under two hours and holds 928860 points for all its seats together (23 points in all, some
5 for a fleet that sits the whole time), and what a fleet has under 40000 at the end counts
nothing. Whether the points come as the fleet mines or when it is home, and whether they are
counted for each fleet as the rule says, is to be read from 记录 after the mine is gone.

## Base, fleets, bag (jx, 12-31)

- Fleets: 612.62万, 502.64万, 486.93万, 441.09万, 414.58万; 算力 2901 (fleet 3: 3141).
- Base level 1, its five devices level 1. Level 2 of the base needs all five at 2 (gives 幻想币
  x150, 星港合金 x500; one more 普通棋子 and 飞行器 in the base's line-up; 迁移 cools 11 min less).
  Each device takes 100 of its own material for level 2, of which the bag had none:
  指挥室 (算力 +30, 连击 0.5%), 储存装置 (装备容量 80 -> 85, 防御 +1%), 发动装置 (加速器 +1.5%,
  航行速度 +15), 作战装置 (星辉炮芯; 修复时间 -1%, 攻击 +1%), 星港情报站 (cost not read; 委托: 4 情报,
  15 h, 2 运输船). Higher levels of the devices open the fleets' locked slots (宠物, 飞行器,
  主题皮肤, 航标, 星印, 战旗, 密钥).
- 星际背包: 幻想币 1738, 星港合金 2791, 加速器 小 30, 中 35, 大 17, 量子 9. A tap on an item there
  opens 合成 or its use: nothing to tap for a look.
- 归帆远征军: 归帆印记 level 3 (星际指令上限 +6, 攻击 +3%; 10/35 to the next), 今日作业 20/20.
- 任务榜: 10 tasks a day, one at a time, a task taken cannot be given up; counted when the
  fleet is home. Seen: 拾取散落物资 24 次 -> 钻石 x230, 14 次 -> 钻石 x140, 使用舰队加速器 10 次 ->
  小型加速器 x20, 开启 10 个低级远征储匣 -> a box.
- 彼岸星河: 彼岸01区 to 06区 (进入等级 1171, 1231, 1291, 1351, 1411, 1471) around the
  battlefield; the galaxy's level is 1530, jx is 1475: 收益 100%.

Seen 2027-01-01 in 彼岸04区: a 中型星河矿脉-幻想币 (x7094,y8658; 人数 5/9, 归属 军团, 56 min left, gone an hour later), its
marked cell under fog and its lower row open: a mine that gives 幻想币. Its page was not seen.

Seen 2027-01-01 evening: a 大型星河矿脉 beside the base in 彼岸04区 (level 17, fifteen seats: the grid's three middle rows, 2 h 40 min
left, 每开采10170点可获得 a box x1, 基础开采效率 2000点/分钟; seven 联盟哨舰 of 232万, three players of our own army). A mine's page
says on top 今日剩余主动袭击领主舰队次数 24/25: fights for a seat are 25 a day. A 基础 mine of the battlefield at 23:36: its six seats
held by players of 铸星 (236万 to 354万), names in red.

A 船坞工坊 was not found until 2027-01-02 (none on 12-31 with the whole battlefield walked, nor on 2027-01-01): see the
sections of that day below for its looks, its popup and what the records say of one. Not found yet: 骰子 mines; what 大型 and 稀有 散落物资 look like; the pink
group's rewards. 星港情报站's 委托 are exchanges with the armies (seen 12-31 on the user's own
taps: 1级星核 x71 for 星际探测能量 x105 and 星港合金 x53, 15 hours by a 运输船, two at a time;
1级星核 x178 for 赤曜储匣 x4; 1级星核 x122 for 中级星环 x1).

The pictures of these pages are on jx in `/ip/keep_star` (full size, 29 files).

## Our army's base (据点, 归帆 on jx; read 12-31 15:05-15:31 Beijing)

The rule's text (the page's ?): each of the three armies (逐光, 铸星, 归帆) has one base in a galaxy's
battlefield. With a fleet of ours in our own army's base its 指挥所, 商店, 资源库, 军事基地 and
委托站 can be used: without one the page opens (查看) and the buildings take no tap. A fleet sent
there costs one 星际指令, took 3 minutes from jx's base, shows 据点中 in the bar on top and stays
until 返航 (free). The base: 等级 1530, 能源 150万 (15万 a day by itself; spent on the shop's
restocking, 7500 each, on guards, mercenaries and repairs).

- 指挥所, 每日报到: once a day, 幻想币 x160 and 星港券 x480 (taken on 12-31: 幻想币 1648 -> 1808,
  星港券 667 -> 1147). The daily routine's last step does it (`step_starbase`). Below it 据点事件
  (who reported, who handed in what) and 星门争夺战 (opens 1月8日 12:00; 逐光 0, 铸星 0, 归帆 0).
- 商店 (据点商店, for 星港券; 物资等级 21, restocked every some hours): 2级星核 x20 for 300 (个人限购 8),
  大型舰队加速器 x1 for 120 (10), 星轨矩阵 x10 for 250 (13) (these three 限时, until 1月6日 12:00),
  钻石 x100 for 500 (9), 骰子 x80 for 400 (9), 豪华经验果 x1 for 150 (21), 鱼罐头 x20 for 200 (8),
  1级星核 x100 for 300 (9), 幻想币 x100 for 800 (3). Nothing was bought; what to buy is the user's.
- 委托站 (every day at 0:00, three a day): 搜集散落物资 (3 次) -> 星港券 x170, 清剿掠星队 (3 只) ->
  星港券 x170, 探访失联移民船 (2 次) -> 星港券 x360; each is handed in at the base again (据点能源 +500).
  None was taken.
- 资源库: 星港合金 -> 0.92 星港券 and 10 能源 a piece, 远征军章 -> 36.97 and 400, 逐光遗徽 and 铸星遗徽
  -> 11.09 and 120; 2500 星港券 a day at the most. Nothing was handed in (星港合金 is also what the
  own base's upgrade takes).
- 军事基地: the base's guards (归帆守卫 lv.1535 x100, lv.1545 x50, lv.1570 x30), and fleets for hire,
  24 hours each, three at a time (我的雇佣 0/3): 归帆雇佣军 (等级 1387, 472.00万) 1120 星港券, 高级
  (1458, 527.68万) 1440, 精英 (1529, 596.67万) 2100, 王牌 (1557, 635.92万) 3600. A hired fleet sails
  in this galaxy only, fights 普通 and 精英 fleets, the other bases' guards and devices and their
  hired fleets, not players nor bosses; it is faster and takes no accelerator. Its copy sails,
  the fleet itself stays in the base's 停机区 and can be attacked there.

The user's own daily exchange (2026-12-31, "开图的所得可以每天换300币，但是先得换成本队的积分"): 星港合金 handed
in at 资源库 (that day 2500 pieces for 2311 星港券; the dialog's 最大 stops at what the day still allows,
"可提交"), then 幻想币 x100 three times in the shop (2400 星港券). The base step of the routine and 开图's turn
at the base do both after the 报到, while the fleet is inside (`zs_base_trade`). 提交物资: 最大 at (374.5,
426.5), 提交 at (248.5, 594.5); a dialog that stood open too long answers 确认内容已变化，请重新预览 and takes
no 提交 until it is opened anew. The shop's 购买确认: 最大 at (374.5, 471.5), the price is the button (248,
521); 可购买 is the person's limit, not what the 星港券 pay for.

So 星港券 is a second currency of this map: 480 a day for the 报到, up to 700 for the three
commissions, up to 2500 for materials; it buys 星核, 骰子, 幻想币, accelerators and three more
fleets for a day.

## The big yellow ship, and a fleet's repair (jx, 12-31 18:45-19:00 Beijing)

满载的远航哨舰 stands on a zone's map two cells by two, a pile of yellow blocks (彼岸06区:
x7014,y8666, 中立, 永久, 战力 367.46万). A tap on it opens a popup with its name, place and
power, 前往 and 分享坐标; 前往 opens its page (击杀奖励 钻石 x444, 星港合金 x20) with 袭击 at the foot;
袭击 opens 派遣舰队 (the cards where the map's list has them), a card 战斗预估 (大胜 for fleet 1,
612万) with 取消 and 袭击. One 星际指令; 2 min 18 s of flight; the record says 舰队战损 -20.8%, +4
points, 钻石 x444, 星港合金 x20. The fleet came home with 79% of its energy.

A fleet's energy is the bar under it on top of the map page: its green fill is 40.5 px long when
full and begins 20 px left of the fleet's x (read at 79%: 79.0; at 94%: 95.1; at 96%: 98.8). 队伍
(335, 820) opens 我的舰队 with one tab a fleet; an idle fleet's foot shows 修理舰队 and 一键配队, one
that is out 舰队派遣中. 修理舰队 asks 是否确认修理舰队? 修理时舰队将无法编辑配队，无法派遣 (取消,
确认); after 确认 the foot says 舰队修理中 with 立即修理 beside it, and the bar on top 维修中 with
a countdown: 5 min 11 s from 79%. It costs nothing else. 开图 (star_map.py) does both by itself
now: the ship by fleet 1 only and only on a forecast of 大胜, the repair for an idle fleet under
60% (the user's rules of that day).

## Mines on a zone's map, and the coins (jx, 2027-01-01 04:15-04:22 Beijing, 彼岸06区)

A mine has a pair of orange crossed swords at its top-left cell, its crystals over two cells by
two, a level badge, and under them 获得资源: with the resource's picture and the seats taken
(3/6). One half under fog shows as far as its cells are open, and takes a tap on the cell with
the swords. A mine a player called up has that player's face in the swords' place.

Its popup: the name (基础星河矿脉-星域币, 中型星河矿脉-星域币; on 12-31 基础星河矿脉-1级星核; on 2027-01-01 in 彼岸04区 a
超大星河矿脉-原石, 人数 5/25, 02:26:35 left, whose picture is four cells wider: its name stands 290 px left of 前往, a
small mine's 207.5), 位置, 坐标,
剩余资源, 人数 0/6, 存在时间 00:26:15, 归属 (联盟, 中立), 距离, 资源等级 18级; 前往 and 分享坐标. The map
did not move for it. 前往 opens the mine's page: title 基础星河矿脉 or 中型星河矿脉, the time until it
is gone, 每开采3750点可获得 and the resource's picture (星域币: a purple coin with a star; 星核: a
green gem, 1695 points each), 开采进度 0/960000 (中型: 0/2520000), 2000 points a minute, and the
seats: six (two rows of three) or nine, each a guard (联盟哨舰 256-258万), a fleet, or a plus with
可派舰队. A tap on a free seat opens 派遣舰队 (预计5分钟后到达), a tap on a card sends that fleet:
one 星际指令, and the plain map is back with the fleet under way (fleet 5, 04:19).

星际背包 (the map page's left side) showed 幻想币 x473 that night, in the second row; 星域币 is
another thing. The counts under the bag's things are read by the reader the old map's 仓库 had.
开图 reads the coins on every visit and, with fewer than 300, sends the fleets to mines only (the
user's rule of that day): see star_map.py, LOW_COINS.

The whole map of 彼岸06区 that night (47.67% open): two mines, two 满载的远航哨舰 (about x7006,y8645
and x7033,y8673), a big yellow chest (x7018,y8682).

## The battlefield is open (12-31)

探索度 100.00% at 16:00 Beijing. The last two cells under fog, x7080,y8554 and x7081,y8554, lay
right under 逐光's base: the two blocks they belong to had been opened from a cell beside their
middle, which the base covers. They were found by walking the whole map (15 views pasted by the
view's origin into one picture, the page's banner and chat line left out) and looking for the
fog's colour cell by cell. The page hides the map's first rows in its middle: the chat line
over row 0, the banner of a tracked task over rows 1 and 2.

## 彼岸03区 walked, and the galaxy's page (jx, 2027-01-02 16:37-16:47 Beijing)

With all five fleets out (the user had sent them: fleets 1 and 2 showed 建设中, 3 to 5 采矿中) the
zone's map was walked (six views, drags only) and one thing of each kind tapped for its popup;
前往 was not tapped. 探索度 36.33%, 星际指令 1/33 (the cap is 33 now), "37:29后回复1点" under the
count: a point takes longer than 37 minutes to grow back, not the half hour taken before. The
bar on top says 3级基地. A tracked task lay over the map's top: 消耗幻想币420个, 0/420, its reward
幻想币 x210.

| Looks like (50% zoom) | Popup's name | What it says |
|---|---|---|
| teal chest, one cell | 小型散落物资 | 永久, 资源等级 17级; some sixty on the open third of the map |
| red small ship | 军团掠星队 | 战力 430.61万, 等级 1292, 永久, 归属 军团 |
| blue small ship | 联盟掠星队 (the name's first line was cut off) | 455.12万, 1340, 永久, 联盟 |
| yellow small ship | 中立掠星队 | 455.12万, 1340, 永久, 中立 |
| big red ship, two cells by two | 军团精英掠星队 | 505.84万, 1350, 存在时间 04:14:56 |
| big teal ship, two cells wide | 联盟精英掠星队 | 505.84万, 1350, 存在时间 03:57:37 |
| small yellow pile, ONE cell | 满载的远航哨舰 | 319.00万, 1320, 永久, 中立, x7128,y8494 |
| pink chest | 大型散落物资 | 永久, 资源等级 18级, x7101,y8522 |
| mine's crystals, purple, half under fog | 大型星河矿脉-钻石 | 剩余资源 96.7%, 人数 0/15, 存在时间 03:07:47, 中立, x7103,y8493 |
| ice block | 小型星骸 | 占地规格 4x4, 回收进度 5/15 |

The ships of a numbered zone are 掠星队, the battlefield's 护卫队. The 满载的远航哨舰 of this zone
stands on one cell, where 彼岸06区's stood on two by two: `StarMap.yellow_ships` looks for a
cluster of a ship's size (SHIP_SIZE) and did not note it, so 开图 fought no ship here that
morning. To be mended with the ship's picture at this size.

The galaxy's page (彼岸星河): 彼岸02区 on top (进入等级 1231+, 探索度 0.00%), 01 (1171+, 0.00%) and
03 (1291+, 36.33%) under it, 06 (1471+, 56.83%) and 04 (1351+, 39.39%) lower, 05 (1411+, 0.00%)
at the foot, the battlefield in the middle, and 远征星门 between 01 and 03 over the battlefield
(not opened yet). A dashed line ran from 06 to 03: fleet 2 on its way home, 50 minutes, so the
place where fleets 1 and 2 were 建设中 is in 彼岸06区 (not seen yet).

The battlefield's map (two views of twelve, before the walk was cut off by the user's own use of
the phone): chests, ships of the three colours, mines with 4/6 and 2/6, 逐光's base, and a thing
not seen before, a blue crane holding a rock on two cells by two. Not tapped (the same picture was a
船坞石材工坊 on another map that evening: see the next section).

The user, the same day: coins can be bought for diamonds in shops on the map, "主要是1格的那种
黑市商店" (two kinds of small shop; the one-cell one is the 黑市商店). None was found on these
views; its prices and limits are the biggest unknown of `cloudphone/STAR_STRATEGY.md`.

## Where 幻想币 come from, and what the records and the boards say (jx, 2027-01-02 17:38-17:43 Beijing)

Read by hand (taps and looks; nothing bought, no 前往), on the map the user had left open:
"彼岸星河-群星港湾", 探索度 1.22%, a hint over it, "下一步: 指令不足, 00:19:24 后恢复", and 0/33
星际指令. Its side buttons are folded into 更多 (通缉榜, 任务榜, 宇宙神器, 探索手册, 星际背包). On it a
船坞石材工坊 (x21 y27, 存在时间 03:47:07 at 17:43, 资源等级 21级; the blue crane holding a rock, as the
battlefield's second view showed one at 16:46, which was not tapped) and a 中立 ship.

星际指令 grow back one in about 43 minutes: the countdowns read at 16:37 to 16:48 point to 17:15,
the ones at 17:38 to 17:58.

星际商店 (the bar's 商店), four rows, no more below. 免费幻想币 x100 (1 a day), 幻想币 x50 for 180
diamonds (3), 幻想币 x100 for 360 (2); 小型 / 中型 / 大型舰队加速器 for 10 / 30 / 120 diamonds (10,
10, 5); 星港合金 x50 for 100 diamonds (5), 低级远征储匣 for 100 (10), 初级远征储匣 for 360 (10);
and for 点券 (the purple ticket; jx had 12909): 量子型舰队加速器 x1 for 200 (10), 高级远征储匣 x1
for 200 (10), 幻想币 x200 for 200 (15 a day).

探索手册 (the saved pages of 12-30 and 12-31). 手册任务, 日常: 今日成功采集散落物资次数 12, 今日战胜
任意地图中掠星队 1, 今日消耗幻想币 100, 今日完成任务榜任务 1, 今日基地星港情报站中交换货物 1, each
幻想币 x25 and five of an energy item (more rows below were not seen). 补给礼包: 纪元卡 (幻想币 x980
and 量子 x10 at once, 飞行速度 +5%, 每日可领 幻想币 x160, 中型 x15, 大型 x10; 已领取 and 剩余有效期
102 天 on jx that day); for 点券, three a day each: 远征补给包 (幻想币 x200, 星港合金 x300) 100,
远征储匣礼包 120, 远征基地升级礼包 (four device materials, 50 each) 120.

启明探索礼 (the gift at the map page's right): packs for 点券 that a milestone opens, each 限购一次
with a clock: 加速25万礼包 (大型 x16, 小型 x32, 中型 x16) 240; 指令消耗400礼包 (幻想币 x360, one
device, 星港合金 x360) 150; 里程9亿礼包 (量子 x3, 大型 x24, 超级 x12) 600; 基地2级礼包 II (three
materials, 80 each) 已售罄.

任务榜: the tasks are 星河任务 that players found ("S1 · … 发现的星河任务"), each with a time and
接取上限 (2/10, 12/12); 每日可领取任务数量 7/10; one at a time, none can be given up. Seen:
战胜敌方舰队6个 for a 储匣, 使用加速器加速总值8100星里 for 中型 x9. The one the user had taken lay
over the map: 消耗幻想币420个, reward 幻想币 x210.

星际背包: 幻想币 417, 星港合金 1905, an orange card 892 (星港券), accelerators 65 / 110 / 58 / 13.

记录 (opening it claims; 记录仅保存最近14天内的100条; read at 17:41, the lines dated "40分钟前" and
"58分钟前"; they name no zone): fleet 1, "船坞石材工坊已建设完毕, 你本次建设
时间为01:35:19, 获得253080贡献", +6 points and 253 of a material; fleet 2, 船坞芯片工坊, 01:33:14,
255564, +6 and 255: one point for every 40000 as the rule says, one material for every 1000. An
event line: the 工坊 "成功完工", and who was first by 建设贡献 got 船坞工坊的额外奖励. Fleet 5,
"舰队已完成本次打捞, 获得了物资", +3 (the 大型散落物资), 19 of a thing and 15 星港合金. 探索迷雾完毕
lines carry 星港合金 x9, x7, x3 and no points of their own.

排行榜, 2027-01-02 17:42. 探索积分周榜 and 积分纪元总榜 (the same numbers, the era is in its first
week): 2696, 2500, 2306, then 1700, 1537, 1509, 1506, 1488; jx 53rd with 602. 幻想币周榜 ("按照本周
消耗幻想币（红包不计入）总数进行排名", settled every Monday 0:00): 43870, 41236, 28212, then 19587,
17601, 16818, 15062, 13707; jx 21st with 9607. By name, points and coins: S1·阿扎力 2696 and 41236,
S4·唐小棠 2306 and 43870, S9·温华 2500 and 28212, S7·吊带锅巴 1700 and 16818. Its prizes: first 20 of an item, 10 boxes, 15 量子;
second 15, 10, 10; third 10, 5, 5.

## More places with 幻想币, the chat, and the expedition's maps (jx, 2027-01-02 17:55-18:07 Beijing)

By hand again, nothing bought, sent or charged.

探索手册, 手册任务 in full. 日常 left that day: 今日成功采集散落物资次数 1/12, 今日战胜任意地图中掠星队 0/1,
今日基地星港情报站中交换货物 0/1 (今日消耗幻想币 and 今日完成任务榜任务 were gone from the list: done and
claimed). 纪元 tasks, each the next step of a track, 幻想币 and energy: 累计获得星港合金 10314/20000 (x30,
x15), 使用星际指令总次数 450/500 (x25, x10), 成功探索迷雾次数 409/600 (x45, x20), 成功采集散落物资总次数
1/20 (x20, x10), 战胜地图中任意非Boss掠星队 5/10 (x20, x10), 累计消耗幻想币 9607/10000 (x25, x10),
累计开启远征储匣 130/150 (x25, x10), 累计使用舰队加速器 35/40 (x20, x10), 储存装置 / 发动装置 / 作战装置 /
星港情报站升级次数 2/4 and 指挥室升级次数 3/4 (x30, x15 each); energy only: 远征设施建造和升级次数 0/1 to
0/12 (eight rows), 星骸回收次数 0/1.

集结啦星友圈 (the handbook's second tab): 390 of the energy item on top; a battery of seven cells,
"每次充能增加1～3格, 充满电池即可获得一个" point of 我的能量; 点击充能. 我的能量 21 with marks at 20
(已领取), 40 (幻想币 x50), 60 (星港合金 x150), 80 (a 储匣 x5); 圈子总能量 1281 with marks at 1200
(已领取) and 1500 (幻想币 x200); the members' own 21, 238, 116 and more.

补给礼包: 纪元卡 已领取, 剩余有效期 99 天; 远征补给包 每日限购 3/3 (not bought that day); 远征储匣礼包 and
远征基地升级礼包 0/3 已售罄; 远征加速礼包 (超级 x10, 量子 x5, 幻想币 x500) 580 点券, 1 a day; 巡天玄武礼包
(碎片 10 片) 2880, 5 a week.

归帆远征军: 归帆印记 等级4 (星际指令上限 +8, 舰队攻击 +4.0%; next +10, +5.0%), 15/50, 今日作业 20/20,
公共效果 星际指令恢复加速 每点快 2 分钟 (a level 3 mark said 1: 45 minutes less one for each level
above 2 gives the 43 measured). 军需 opens 远征军需: 无军衔, 累计功勋 61, 下一级 100; the ranks 归帆卫兵 100
(+1% 能量, 攻击, 防御), 士官 200 (+2%), 军士长 400, 少尉 700, 中尉 1200, 上尉 2000 (+7%), 少校 (+9%); a
rank's chest is its 升级奖励 (归帆卫兵: 凌风储匣 x5, 流光储匣 x5), "达到归帆卫兵后可领取每日军需"; 功勋商店
(unlocked by rank, its own coin): 星港合金 x100, 低级远征储匣, 小型舰队加速器 x5, the device materials x20
(星轨矩阵, 辉晶琥珀, 引航丝线, 跃迁燃料, 星辉炮芯) for 4 each, four kinds of 储匣 for 6. No 幻想币.

The chat (the bubble over the map, or the main page's line): 发红包 at the page's right. 我要发红包: a
幻想币红包; 总数量 from 80 to 300 (钻石红包 300 to 2000, 骰子红包 100 to 600), 红包个数 20 to 30, what
each taker gets is random, "未领取的红包将于24小时后, 通过邮件退还", 今日可发红包数量 0/15 (none sent of
fifteen, or none that may be sent: the game writes both ways, 每日限购 3/3 for a pack not bought, 接取上限
12/12 for a task that is full; whether jx can send is not known). Not sent. The
circle's tab (洛神殿) holds shared finds with 前往坐标: 彼岸05区 x7064,y8682 and x7074,y8667 船坞弹药工坊
(one and two days old), 彼岸05区 x7058,y8692 流动商栈 (23 h), 彼岸04区 x7112,y8664 星港暗市 (jx's own,
20 h). The public tab within the hour: 基础星河矿脉-幻想币 at the battlefield's x7084,y8555 and at
彼岸03区 x7094,y8487, 基础星河矿脉-星域币, -1级星核, 失联移民船 (battlefield x7057,y8563); players
calling seats ("怪位", "星核123456"); "星门, 坐标17/48, 猫粮, 救人, 完成140币" (what that is was not
looked into; the 幻想币 x140 that came up over the map that morning is the same number, and may be this or
a mark of 探索度).

彼岸04区 x7112,y8664 (cell 21,19), 18:02: fog (迷雾, 探明此处3x3范围迷雾), and no shop's picture on the open
cells beside it: whether the 星港暗市 still stands there, under the fog, is not known. The zone's walk noted mines
at (7113, 8649), (7122, 8651), (7132, 8650).

The 幻想币 mine of the battlefield (x7084,y8555, 基础星河矿脉 level 16, 18:06): 每开采9315点可获得 幻想币
x1, 开采进度 356434/919080, 01:28:01 left, all six seats held: three by one player of 逐光 (632.02万,
504.56万, 490.64万), three by players of our army (552.88万, 399.06万, 320.09万). The one of 彼岸03区
was gone (no mark near its cell). Under a mine page's title: "采集点开采完成后, 将在周围产生少量的散落物资"
(this page and the saved ones of a 基础 and a 中型 mine; "中量" on the 大型 one's, mine_page_large.png): a
mine that is mined out leaves chests around it. Whether ships and chests that were taken come back is not
known.

Beyond 远征星门 (the round button on 群星港湾's map): 初航锚地 (探索度 0.83%) and 群星港湾 (1.22%) are
open; 辉晶矿带 and 遗迹外环 "第 15 天开放, 可建观测站"; 矿心深层 "第 29 天开放, 封存货库开启"; 失落星城
"第 29 天开放, 观测、采集站可升级"; 深空外港 "第 43 天开放, 设施位增至 5 处"; 远征腹地 "第 57 天开放,
设施位增至 6 处". The hint: "下一步: 在启航星建远征港" with 前往. 远征星门 there leads back to the
galaxy's zones, where it says "建港, 开启本图采矿".

## A third look for 幻想币: the bounty board, the exploration's marks, the base (jx, 2027-01-02 18:24-18:29 Beijing)

By hand, on 彼岸03区's map; nothing bought, exchanged or synthesised.

通缉榜 (right side): "暂无被通缉玩家"; under the list, "每名领主 每条通缉最多只可获得5次通缉奖励" and "单次通缉
仅前30个到达通缉目标位置的舰队可获得奖励, 无论胜负与否". Its 规则说明 (the ?): 1, in the message list a lord
who attacked you can be put on the board for one 星际通缉令: that lord's coordinates are shown for 3 hours, the
lord cannot move the base, and everybody may attack. 2, it is announced to the whole server and called in the
galaxy's chat. 3, "最早到达目标位置的30个舰队, 可获取通缉奖励80幻想币, 无论战斗胜负与否都可以获得". 4, after 30
fleets or when the time is up the bounty ends; fleets under way still fight when the lord is still there. 5, the
lord is protected from another bounty for 8 hours from the first. 6, not where the other base's distance to
ours is 0. 7, not in a galaxy of a higher level than one's own. 8, a 星际通缉令 can be bought when one is put
up, 300 点券. (The chat's system lines that day: two "…悬赏了…".) The bag's red sheet x1 is likely that 令.

探索奖励 (the chest beside 探索度, 彼岸03区 at 36.33%): 25% 星港合金 x150 (taken), 50% 幻想币 x200, 75% a 储匣
x15, 100% 大型舰队加速器 x10. So the 幻想币 x140 of that morning, at 23%, was not a mark of this bar.

我的基地: 3级基地 (能量 606002, 攻击 89951, 防御 18801, 速度 1612); 储存装置, 发动装置, 作战装置 and 星港情报站
Lv.3, 指挥室 Lv.4. 基地升级, 3 to 4: 基地配置精英棋子数量 +1, 基地迁移冷却 -11分钟; 升级奖励 幻想币 x250 and
小型舰队加速器 x10; it takes all five at level 4.

星港情报站 Lv.3 (its popup: 舰队能量加成 +2.0%, 情报数量 6个, 委托时间 14小时24分钟, 运输船 2个; 情报站 opens
the list; on top 星港合金 1905 and 运输船 2/2; the offers change on a clock, 00:07:48 then): 豆壳 (铸星远征军,
其他军, 友好值 219), 1级星核 x70 for 星际探测能量 x105 and 星港合金 x53; 洛塔 (归帆远征军, 本军, 3132), a line
of talk with a thumb up and a thumb down; 焰团子 (烈焰补给站, 中立, 332), 幻想币 x90 for an 初级资源矿召唤仪 x1;
炭球仔 (灰烬回收站, 中立, 200), 钻石 x144 for 中型舰队加速器 x14. The handbook's daily 今日基地星港情报站中
交换货物 asks for one such exchange.

星际背包: a tap on a thing that can be made into a better one opens 合成 with its amount (蓝色神器宝石 10 for a
紫色 one, "用于升级中级阶段的神器"; 小型舰队加速器 3 for a 中型), not a description: its 合成 button is not to be
tapped in passing, and a row of taps is never sent into this page without a look between them (ten were, that
evening: the amount of one 合成 went to 6 under them; nothing was made, the counts were checked after). 幻想币's
own 道具详情: "宇宙通用货币, 在星际探险中大量需要".

The user, the same evening, of the black market and the tasks: "不一定，一般最多200币，用钻石买的，钻石不管随便
用。同时边上的任务也要有那种币的，也要接".

## Fixed places of the map page used for this

记录 (438, 820): opening it claims what the records hold; its 积分来源 (122, 180), 功勋来源 (270,
180), 合金来源 (388, 180). 排行榜 (128, 820), its back arrow (40, 843). 队伍 (335, 820): the tabs
舰队一 to 五 at x 99, 172, 248, 324, 400, y 177, 修理舰队 (163, 775), its prompt's 确认 (339, 529) and
取消 (157, 529), the page's close (248, 868). A ship's page: 袭击 (247, 708), its close (248, 785);
战斗预估: 袭击 (335, 604), 取消 (160, 604). 我的基地
(460, 652): 基地升级 (403, 822), 基地配置 (218, 822), the devices at (123, 210), (372, 210),
(248, 378), (123, 542), (372, 542), a device's 升级 92 px under its middle (星港情报站's is not
there: at about (326, 637), 情报站 beside it). 任务榜 (458, 300),
通缉榜 (458, 232), 归帆远征军 (38, 205), 远征军需 (38, 270), 彼岸星河公约 (38, 325), 星际背包 (38, 735).
