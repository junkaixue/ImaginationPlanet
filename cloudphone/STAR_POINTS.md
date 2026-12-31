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
| three pink ships, some four cells wide | 航道押运大队 | 存活数量 25, level 1220, gone after about 10 h | not read |
| small crystals, crossed swords | 基础星河矿脉-1级星核 | a 固定矿, see below | |
| orange crystals, a player's face | 被召唤的16级资源矿-鱼罐头 | 15 seats, a player's | no points |
| ice block, some five cells wide | no popup | | |
| purple castle | 归帆（本军） | the army's 据点 | not read |

The points for the ships are the rule's (4. above); only the mine's guard was fought. The
user's order for mines: 星核 first, then 骰子, the others are not worth a fleet (2026-12-31).

A popup's 前往 stands at the cell's middle + (82, -24), a mine's (its picture is bigger) at
+ (127, -12). A popup moves the map so that it fits: its cell is kept no higher than y 347.5 and
no further right than x 362 (the skill's measure for 探索, 2026-12-30; a ship tapped at y 222
stood at 347 here), and a thing's popup has its lines at the cell's left: a ship tapped at x 113
stood at x 154. A place taken from a picture before the tap is wrong after it, on every side:
the cell is found again in the page with the popup. A tap on another thing changes the popup to
that thing; a tap on an empty cell or an ice block closes it.

## A 固定矿 (基础星河矿脉)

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

Not found yet: where a 船坞工坊 is and what it takes; 骰子 mines; what 大型 and 稀有 散落物资 look
like; the pink group's rewards; what 星港情报站's 委托 give.

The pictures of these pages are on jx in `/ip/keep_star` (full size, 29 files).

## Fixed places of the map page used for this

记录 (438, 820): opening it claims what the records hold; its 积分来源 (122, 180), 功勋来源 (270,
180), 合金来源 (388, 180). 排行榜 (128, 820), its back arrow (40, 843). 队伍 (335, 820). 我的基地
(460, 652): 基地升级 (403, 822), 基地配置 (218, 822), the devices at (123, 210), (372, 210),
(248, 378), (123, 542), (372, 542), a device's 升级 92 px under its middle (星港情报站's is not
there: at about (326, 637), 情报站 beside it). 任务榜 (458, 300),
通缉榜 (458, 232), 归帆远征军 (38, 205), 远征军需 (38, 270), 彼岸星河公约 (38, 325), 星际背包 (38, 735).
