---
name: cloudphone
description: Set up, update, run and debug the game scripts (fortress_fight.py etc.) inside the Android cloud phone (红手指). Use when the user mentions the cloud phone / 云手机 / 红手指, a new or replaced phone instance, deploying or updating the scripts on the phone, the floating panel (浮窗), or testing a new feature on the phone.
---

# Cloud phone: setup, update, run, debug

The scripts run **inside** the Android cloud phone: an Alpine Linux under proot in
`/data/local/tmp/ip` (no root, no app needed), which drives the game through the phone's own
adbd at `127.0.0.1:5555` (`--adb` mode of `adb_device.py`). A supervisor (`supervisor.py`,
`http://127.0.0.1:8765`, phone-local) runs one script at a time; the floating panel app
(`com.ip.panel`, label 星球脚本) lists the scripts with 开始 / 停止 / 更新. The Mac only
talks to the phone over adb through Tailscale, with `cloudphone/cp.sh`.

Read `cloudphone/README.md` for the layout of the files; this skill is the procedure.
`cloudphone/USER_GUIDE.md` is the user's guide (Chinese): when a change alters what it
describes (panel, scripts, update, restart rules, commands), update it in the same commit.
`cloudphone/STAR_POINTS.md` holds what the new 星际探险 (v8) gives 探索积分 for, what the things
on its map are, and the mine trial of 2026-12-31: read it before changing `star_map.py`.

## Rules
- Answer the user in Chinese.
- The phone is the user's live game account. `--dry` runs stop before the final 袭击; a real
  run spends actions. Ask before starting a non-dry script unless the user asked for it.
- Never pull full-size screenshots over the network (a 1 MB PNG takes ~13 s over the Tailscale
  relay). Use `cp.sh peek` / `cp.sh pull` (JPEG made on the phone, ~1 s).
- Do not type secrets into the phone. The phone's clipboard may hold the user's Tailscale key.
- After every commit, run the code-review skill (global rule) and amend fixes while unpushed.

## Find the phone
`cloudphone/.serial` holds `HOST:5555` (git-ignored); `-s HOST:5555` or `$CP_SERIAL` override.
There are two phones, one per game account: jx (the default, `.serial`) and gs (`-a gs`, address
in `cloudphone/.serial.gs`). Know which one a command goes to before running it.
An account is a config, not an option: the phone's `/ip/account` names it, the supervisor then
lists `cloudphone/phone/scripts.NAME.json` and fortress_fight.py matches
`pics/mac/zone/loadout_standard_NAME.png`; without a name or such a file, the default ones (jx).
A new account-specific value goes into such a per-account file, never into a script option.
`adb devices` / `cp.sh status` show whether it answers. If not: Tailscale on the Mac and the
phone must be up (`/Applications/Tailscale.app/Contents/MacOS/Tailscale status`), and USB
debugging on in the phone's 开发者选项.

## New or replaced instance (the user does two things by hand)
1. On the phone (through 易览 or the 红手指 app): 设置 → 关于手机 → tap 版本号 7× → 系统 →
   开发者选项 → **USB 调试 on** (红手指 then opens adbd on port 5555).
2. Install Tailscale (APK from `https://pkgs.tailscale.com/stable/`, or the phone's shell
   `curl` once adb works) and log in with the same account as the Mac (scan the QR / open the
   login link on the Mac). Note the 100.x address → write `HOST:5555` to `cloudphone/.serial`
   (the gs account's phone: `cloudphone/.serial.gs`).
3. Then, from the Mac: `cloudphone/cp.sh all` (= setup + code --github + app + up; another
   account's phone: `cp.sh -a NAME all`, which also writes `/ip/account`). proot comes through
   the Mac when the phone has none (the gs phone cannot reach raw.githubusercontent.com). It is
   idempotent; rerun any part on failure. `setup` takes ~2 min (downloads go to the phone from
   mirrors in China; the Mac's link is not used for them).
4. Open the game on the phone once and log in (the account can be online on one device only:
   stop MuMu/other phones first, "账号在其他设备登录" otherwise).

## Update the code
- Normal (after the user pushed to GitHub): 浮窗 → 更新, or `cp.sh update` (the supervisor does
  `git fetch --depth 1 origin main && git reset --hard`, then restarts the running script).
  The first time on a phone, `cp.sh code --github` makes `/ip/app` a sparse git checkout.
- Testing unpushed changes: `cp.sh code` copies this working tree (root `*.py`, `pics/mac/zone`
  without pages/ and debug/, and `cloudphone/phone/*`) over the checkout; `cp.sh update` (or
  `code --github`) later puts it back to origin/main.
- Changed `cloudphone/phone/*` (supervisor, scripts.json, ...): `cp.sh code` (or `setup`) then
  `cp.sh restart` (the running script stops and resumes).
- Changed the panel app (`cloudphone/app/src`, manifest, the bubble's pictures
  `pics/mac/zone/overlay_*.png`): `cp.sh app` (rebuilds when the source
  hash differs from `panel.apk.src`; the first build downloads ~150 MB of Android build tools
  into `cloudphone/app/.sdk`). Commit `panel.apk` + `panel.apk.src` with the source change: 更新
  installs a changed `panel.apk` on the phone by itself. Keep the supervisor's replies readable
  by older panels (and scripts.json by older supervisors): add fields, do not reshape.
- New script entry for the panel: add a line to `cloudphone/phone/scripts.json`, a flat list
  `[{"group", "id", "name", "args", "restart"?, "input"?, "every"?}]` (flat so that every supervisor and panel
  version reads it; ids unique across the file; dry runs are never restarted). `"input": {"arg",
  "key", "kind"}`: the user gives a value at the start that replaces `args[arg]` (kind `fleets`: the
  ordered mode's fleet order, picked in the panel by tapping the five fleets big ship first, since
  the gear and with it the big ship moves; `/start?id=..&value=41032`, `cp.sh start ID VALUE`). The
  supervisor keeps the last value under `key` in `/ip/inputs.json` and uses it for a start without
  one (an old panel, a restart, a resume); the value in `args` is the default. The ids keep
  their `41032` as a name only: the order in use is `value` in /status. Groups follow the kinds of features in the repo: 星际探险 (fortress_fight,
  zone_explore), 跑图日常 (imaginationplanet/running, red_pack), 战斗 (boss_fight, tower_fight,
  fight), 活动 (festival_sit, the card games, star_pick_up, black_market_finder), 日常 (daily_tasks:
  the day's routine). The panel shows
  one group at a time; keep a group to the scripts that run on the phone. The
  supervisor appends `--adb 127.0.0.1:5555 --delay 0`, which fortress_fight.py,
  boss_fight.py (its device flow is world_boss.py; `--circle` the 星友圈's boss), zone_explore.py, arena_fight.py and daily_tasks.py accept
  today: another script needs an `--adb` option (as in fortress_fight's `__main__`) first.
- A phone's own bubble (other pictures, other words) is not a change of the repo: its three pictures go to
  `/ip/own/overlay_idle.png`, `overlay_run.png` and `overlay_panel.png` (all three or none: the app packs all
  three, and a set that is not whole, or a picture that breaks the rules, means hiding for every look) and
  the app built from them to `/ip/own/panel.apk`. With the three there the scripts read them and not the
  checkout's (`adb_device.OVERLAY_OWN`), an update installs `/ip/own/panel.apk` in place of the checkout's
  (`OWN_PANEL` in supervisor.py; `/ip/panel.apk.sha` is of that file then) and `cp.sh app` leaves it.
  No update writes into `/ip/own`, so the phone's bubble stays through every one. A changed panel source
  in the repo does not reach such a phone until its own app is built anew from it. The update that brings
  this code to a phone is still made by the old supervisor, which installs the checkout's app when
  `/ip/panel.apk.sha` is not that file's: set it to the checkout's sha before that one update.
- 更新 also copies `cloudphone/phone/*` to /ip (and restarts the supervisor when
  supervisor.py changed); `setup.sh`/`run.sh` changes need `cp.sh setup` from the Mac.

## Develop and test a feature on the phone
1. Change the code on the Mac; quick offline checks with saved screenshots where possible.
2. `cp.sh code`, then a test run: `cp.sh try fortress_fight.py -oxz 41032 --dry --debug-shots`.
   `try` stops the supervisor's script first (two scripts must never drive the game), runs
   the command in the foreground (`TRY_TIMEOUT`, default 600 s) and starts the stopped script
   again afterwards (not one that is not restarted: a dry run, the day's routine). Never run a script with `cp.sh sh` while the supervisor runs one. A dry run
   still repairs fleets for real (修理舰队); it stops before the final 袭击.
3. Look at the screen: `cp.sh peek [scale]` → JPEG path; read it. Debug shots the script saved:
   `cp.sh pull app/pics/mac/zone/debug/NAME.png`. List them with `cp.sh sh "ls app/pics/mac/zone/debug | tail"`.
4. One-off probes: write a small Python file into the phone's app folder (via `cp.sh sh` heredoc
   or `adb push`) that does `click.use_device(AdbDevice("127.0.0.1:5555"))` first, then imports
   fortress_fight; replace `click._device.tap/drag` with a function that raises when the probe
   must not touch the game.
5. Manual taps for exploring: `adb -s SERIAL shell input tap X Y` in **device px** (a peek at
   scale 0.5 → multiply by 2). Script coordinates are reference logical px: device = logical ×
   2 × (screen width / 993.8).
6. Commit, review, and tell the user to push; then 浮窗 → 更新 on the phone.

## Facts that cost time to find
- 派对礼盒 (jx 2026-12-31 02:15 Beijing): a sale page that came over a dice run just after its start, with three
  prices in 点券, a 购买 for diamonds, an X at its top right and no 点击空白处关闭. The rule for things for sale
  (the 点券 mark on a price, then the page's blank part) did not know it: its mark is drawn at 0.9 of the
  picture's size (0.54 at full size), and it has no words to tap. `coupon_mark` tries three sizes; a page with
  the mark and without those words is left by its X when that has one of two known looks (`ZSaleX`,
  `ZSaleX2`). Many pages' X buttons pass for those looks: the mark is asked first. Not seen closing on the
  phone yet: the page had gone by the morning.
- The new 星际探险 (the game's 8.0.0, 2026-12-30): the old map, its fortresses and its scripts' entries are gone
  from jx's list (the user: "新的星际开始，之前的删掉"; fortress_fight.py and zone_explore.py stay, the fights and
  the daily tasks are built on the latter). The map page: five fleets on top, the zone's name (彼岸争夺战场, the
  one with our base; 彼岸01-06区 around it, reached by the round button at the bottom right), 探索度, the
  actions (25/27, one back in about 38 min), a grid under fog, a zoom of 50/75/100%, and a bottom bar: <,
  排行榜, 商店, 队伍, 记录. A tap on a dark cell: 迷雾 with its place and 探索 ("探明此处5x5范围迷雾" in the
  battlefield; 3x3 in the other zones, the user says) -> 派遣舰队 (five cards) -> a card. 星际商店's 购买确认 is
  the arena shop's dialog at the same place: told apart by the shop's title under it. Pages: `pics/mac/zone/pages/star/`.
  开图 (`star_map.py`; the list's `star_map_5x5`, `star_map_3x3_1`, `star_map_3x3_2`, which are the three kinds there
  are and differ by `--pattern` only: the user, 2027-01-01, "开图只有那种5x5, 3x3隔一个，3x3隔两格这种，不要太多specific".
  `PATTERNS`: what an exploration opens and how far apart the cells are that fleets are sent to. The kind is the
  run's, never a zone's: no rule of the layout hangs on the zone, and the user picks the entry that fits the map.
  A plan's blocks are named by what is opened and the middle cell, `block_key`, "3:16,6", so a zone's plan goes on
  from one 3x3 kind to the other; `load_state` renames the marks of before, which were places in the layout of then.
  The one guard, by what the map shows and not by the zone: a block a fleet was sent to whose inner cells are open
  and whose outer ones are fog (`opened_less`) means an exploration opens less here than the kind says (5x5 on a
  3x3 map: a wrong tap, or the base moved with the run on); the first is put off, the second ends the run,
  `MISFIT_BLOCKS`, before any block is filled cell by cell. Not seen on the phone yet):
  the battlefield is 60 x 60 cells, 20.725 px a cell at 50%; with the view
  dragged to the top-left corner the map's corner stands at (103, 141.5), at the other end its bottom-right corner at
  (393.5, 711): the game stops a drag there, which is the one exact anchor. A cell's coordinates are (7046 + column,
  8535 + row), shown in its popup and read back by glyph pictures before every dispatch. An exploration opens the 5x5
  around its cell when the fleet arrives and costs one action; the fleet then flies back (15 min each way to the far
  corner, 1 min near the base) and is 空闲中 again only at home. All five fleets stay listed in 派遣舰队 at fixed
  places. A cell's popup stays open under the list when that is closed without a dispatch. A card that the dice
  run's last throw brought (来自财富星系, 点击任意处关闭) can lie on the main page when a run was just stopped: a tap on
  星际探险 goes into it. What the game asks when the actions are used up was not seen yet.
  The other zones (彼岸01区 to 06区, `--zone 1` to `6`; the user: to be run once the base has moved there, no entry in the
  list and no run on the phone before that): 3x3 an exploration, the cells four apart (`--pattern 3x3-1`: 1, 5, 9, ...,
  as 彼岸06区 was opened) or five (`3x3-2`: 1, 6, 11, ..., two rows and two columns of fog between two; the user:
  "改下小图开图逻辑，隔2格", asked which of three readings: "留 2 行迷雾（更省）"). A numbered zone started without `--base`
  (`need_base`; the entry for 彼岸04区, 2027-01-01: "搬家好了以后开图，我搬到04") looks for our own base on its map
  first, by its marker (`ZZsOwnBase`: the green pin in the base's cell; `find_base`: where the plan remembers it,
  then a walk of the map) and sends nothing while it is not there: the base stands in another zone or has not
  landed, and the fleets would fly forty minutes for a block. The cell is kept in `plan["base"]`; a generic run that has
  just read the zone from the galaxy's page goes by that cell when the pin is not seen on the whole walk (the lines of
  fleets on their way home end on the base and hide it: jx 2027-01-01 14:41, three 返航中, nothing opened on that visit). The panel's entries name no zone
  (`--zone auto`; the user: "名字不要带区域的，要be generic"): `find_zone` goes to the galaxy's page
  and `base_zone` reads where the player's own face stands (`HERE`: above the label of the zone the base is in,
  over the island for the battlefield; white share of a 28 px box, 0.16-0.19 with the face, 0.035 at most
  without), `set_zone` follows, and a base missed on the map makes the next visit read it anew. A zone never
  explored hangs a hint (点击任意迷雾区域探索吧！) over the stretch the upper frame line was read on: the corner was
  reached and not known (彼岸04区, 08:37-08:55, "its grid is not measured" three times, twice over); the line is
  read left of the chat line as well (`TOP_LINE`). Before that four apart (1, 5, 9, ... of each axis: a row
  and a column stay under fog between two). Reached by the round button at the bottom right -> 彼岸星河, where the
  zone's label is checked at its place (the six labels differ by one digit: only that digit tells them apart) before
  its island is tapped. A zone's grid is measured by the script on its first visit (two cells at the top-left corner,
  one at the bottom-right) and kept in star_map.json. A cell's popup has its text left of the cell, beginning 148 px
  from the cell's middle: for a cell nearer than that to the screen's left edge the coordinate line is cut off (the
  first column of a numbered zone; assumed from the battlefield's popups, not seen).
  On the map (jx, 2026-12-30, each seen once): a drag of 12 px is taken for a tap and opens the popup of the cell under
  the finger; a tap on a popup's own cell keeps the popup open (thirty taps), one on another fog cell closes it; things
  (chests, ships, buildings) lie in open cells and would open at a tap; at the map's right end the page's side buttons
  lie over the right half of a cell's 探索; the game puts things for sale over the map by itself (启明探索礼's
  里程5千万礼包, 点击空白处关闭): the user's rule is to tap the blank part whenever a 点券 mark is on a price. The map
  moves exactly as far as the finger (within 0.2 px, both ways; measured with ten drags against cells' coordinates).
  The game itself moves the map when a cell's popup opens, so that the popup fits: the cell then stands no higher than
  y 347.5 and no further right than x 362 (not at the map's own top and right ends; down to y 690 and left to x 144
  nothing moves; measured 2026-12-30 20:30: a tap at y 284 left the cell at 347.5, the map 64 px lower). Until this was
  known the script's view was rows off above our base for a whole evening, and drag starts, lost drags and settling
  were suspected in turn. A block's middle cell is brought inside (124, 395, 300, 663) (`SAFE`) and its cells that
  the game does not move the map for are tapped first (`pan_free`); any other cell is tapped all the same, its popup
  looked for where it stands and the view taken from it (`settle_origin` in `read_cell`). A view that was only put right by a fraction of
  a pixel is the same view: comparing origins exactly made a pick drag again after every check, ten times a block.
  A finger put down on a thing does not drag the map: with the view known, drags begin in the middle of a cell with
  nothing in it. A card's tap in 派遣舰队 was not taken once (21:53, the list stayed as it was): tapped again, three
  times in all, on a fresh look each time. "The map does not move under four drags in a row" came for three blocks of
  the bottom rows at 22:48 (cause not known: the map at its end with the view believed elsewhere, or starts on
  things): after two such drags a cell's coordinates are asked, and the next four keep the page (zs_odd) and say the
  drag, its starts and the believed origin in the log. Read that line and that picture first.
  The cause, seen 2026-12-31 in such a picture: the map stood in its bottom-right corner (the frame's two purple lines in
  sight at (393.5, 711)) and the view was believed five cells left of that: a drag the map's end had cut short was
  measured by the grid's lines, which say a cell's part and not which cell. All was open there, so no cell under fog
  could bear the view out, every block of the corner "could not be reached", three in a row ended each visit, and the
  ten blocks still under fog, the farthest from our base and so the last in the order, were never come to (探索度
  stood at 93%). Now the frame's lines put the view right before every step of a drag (`frame_view`: the upright ones
  are looked for between the page's side buttons, the level ones at their places; a line is thin and purple all along
  its stretch; both in sight bear the view out as a cell's coordinates do, on the battlefield, whose size is given; a
  view that a cell's coordinates bore out since the last drag is not given up for a line, the page is kept instead),
  and blocks no fleet was ever sent to come first in the order. A view in the map's middle,
  all open around it, still has nothing to bear it out: such a block stays "unsure" and is looked at again each visit.
  With no 星际指令 (action) left, the card's tap in 派遣舰队 is answered by 提示: 是否花费150幻想币购买星际指令×5? (取消 left,
  确定 right); 确定 -> 恭喜获得 星际指令×5 (点击任意处继续) -> the cell's popup is still open -> 探索 and the card again. The
  user's rule: bought ("用幻想币买"); the map script does it, and answers 取消 when it meets the prompt on a way home.
  探索手册 (left side of the map page): 手册任务 (daily and era tasks, 未达成 until reached), 集结啦星友圈 (点击充能 with
  cans, rewards at marks of energy), 补给礼包 (纪元卡's daily 领取; packs for 点券, never bought); closed by 点击空白处关闭.
  The dice multiplier (倍数: a tap on it opens a row x1 x2 x5 x10 x15 x20 x28 x36 x50) is the user's and is never
  changed; 更多骰子 opens when the dice left are fewer than the multiplier takes for one throw (3 dice at x5), and
  those dice stay unthrown.
- Server maintenance and a new game version (jx 2026-12-30, 8.0.0): the notice 提示: 服务器维护中 (确定) lies over
  whatever page was open; over a visit of the dice run its 回家 shows through, and three tasks in a row waited
  30 min each "for the visit". `maintenance(gs)` knows the notice by its words at a fixed place; a task then
  starts the game anew once (`relaunch`: restart_game.py as a process of its own) and goes on when the main
  page comes, else ends; 重启游戏 restarts at once. The version brought a new title screen (`ZStartGame8`: the
  old 开始游戏 picture scores 0.16 on it) and an offer after the login, 棋子招募好礼 (`ZChessOffer`, left by its X,
  never its 购买): both are in `LOGIN_PAGES`, the offer also among the way home's events. The main page itself
  did not change. After any game update: look at the title screen and the pages after 开始游戏 first.
- The 特惠礼包 offer (jx 2026-12-30; the user: "after 12am restart, in a couple of min, ads comes can block
  dice run"): a page of its own (three prices and 我全都要 in 点券, a countdown, no X) that the game puts over
  the dice board within a minute or two of a dice run's start (38 s after the press that night), once or
  more a day while its countdown runs. It stops the dice run and stays; every task then ended with "Not on
  the game's main page". Known by its line 只能进行一次购买！ at a fixed place (`ZAdPackage`; running.py's
  picture of it, `ZRunPackage`, scores 0.56 on the phone), left by a tap on the blank under the prices
  (246, 842; the lowest price button ends at 735): never a tap on a price. `play_game` leaves it also for a
  run that starts on it and over a visit's board, and the dice run it had stopped is owed to the user from
  then on. It comes once a day, at no fixed time but within ten minutes of the dice run's start (the user):
  `resume_dice` looks at a dice run it started for `DICE_GUARD` (600 s) on a day whose offer is not done
  with (`offer_done`: closed by a script, or one whole watch without it), leaves the offer when it comes
  and presses the dice button again, also after a visit within the watch ended the run; 20 s otherwise.
  Nobody does that for a dice run the user starts by hand: the next task that runs closes it. The 星际探险
  scripts do not know the page (left as they are: the user's word on those scripts).
- The main page's dice button is faint when fewer dice are left than one throw takes (4 dice at ×5: jx
  2026-12-29): its 长按自动 then scores 0.70, not 0.99, so the scripts did not know the main page ("Not on
  the game's main page", in 23 s, with the plain main page on screen). `faint_dice_button` checks the words
  at their fixed place from 0.6 on (自动中 and other pages: 0.36 at most); a dice run is not started on a
  faint button. A run that comes to collect dice finds exactly this state.
- A task that repeats by an interval, not by the clock: `"every": minutes` in its scripts.json entry (星域收骰子,
  `realm_dice`, 810: 梦幻星域's factories make dice in 13 h 29 min; the user: "不是固定时间点而是固定时间
  duration之后"). Each time it ends by itself, run by its slot or started by hand, the supervisor sets its
  slot's next run to that moment plus the interval (`interval_done`; the slot is made when there is none;
  `at` in schedule.json is the epoch, `time` follows it for the panel). A failed run comes again after
  15 min, four times in a row at most; a run stopped by hand sets nothing. To move the next run: save the
  slot with another time (`cp.sh schedule` or the panel's 定时); it still repeats by the interval after it.
- Fixed places (the user's rule of 2026-12-29 for everything in the panel but 星际探险, whose map is
  about to be replaced: "很多按钮是固定坐标 ... 截图为验证，而不是去判断位置"): `fixed_places.py` stands
  between world_boss.py / arena_fight.py / daily_tasks.py and common.py's matching. A picture
  with a place in `pics/mac/zone/places.json` is matched in a small box at that place (under 1 ms
  on the phone; a search of the whole capture takes 50-60, a screenshot 220); missing there, it
  counts as not on the page, with one search of the capture on the first look after the script
  touched the screen (`fixed_places.acted()`: every tap, press, drag, key) and again every 3 s
  while it stays missing. A place is given only to a picture on two saved pages or more, once a
  page, at one spot, with nothing like it elsewhere and not in `MOVES` (46 of 222). Found elsewhere: one log line "KEY is not at its fixed place", the
  picture is searched for as before from then on and kept in the device's
  `fixed_places_away.json` (not in git; add the key to `MOVES` in `cloudphone/make_places.py`).
  After saving new pages or pictures: `myenv/bin/python cloudphone/make_places.py` (4 min) and
  commit places.json with them. A run's last log line "Looking: ..." gives the checks, the
  searches spared and made, their seconds and the ten pictures searched for most: read it before
  claiming anything about speed. New code taps what never moves at its place (`at_place`,
  `tap_to` in daily_tasks.py) between a check of the page before and of the result after; a tap
  at a fixed place never goes out on a page that was not verified (a gift banner over the main
  page's top row, a dialog under another popup).
- The phone runs Python 3.14 with NumPy 2.4, the Mac's venv NumPy 2.1: code that passes every
  offline test on the Mac can still fail on the phone. A numpy bool is no index there
  (`("a", "b")[x < 0]` with a numpy float `x`: TypeError on the phone, fine on the Mac), and
  the map offsets are numpy floats once a drag was measured. A changed path is not done until
  it ran on the phone: watch its first pass there, and have the watch end on `Unexpected error
  in a pass` (a traceback's own lines carry no time stamp: a filter by time drops them). Three
  such errors end the script ("errors keep coming"), the supervisor starts it again, and the
  loop goes on without an attack: 2026-11-28, 22 minutes on jx.
- 红手指 blocks installing Termux (`INSTALL_FAILED_VERIFICATION_FAILURE`); UserLAnd's 2021
  build cannot fetch its app list. proot + Alpine under the adb shell user works.
- The phone (Android 13, 720×1280) shell has `curl`, `wget`, `nc`; `su` is not reachable from
  adb. The Alpine adb client is accepted by the phone's adbd without a prompt.
- Screenshots inside the phone: ~0.3 s. Templates are the Mac set (`pics/mac/zone`); screenshots
  are scaled to the Mac reference width 993.8 px (`adb_device.REF_WIDTH`), so no template
  needs recapturing; all checked ones score ≥ 0.98.
- Each map zoom level keeps its own view; after a new login the 75% map opens on our base, and
  `bring_fortress_into_view` searches from there by colour (暗焰要塞 has the same outline).
  The search is a spiral of three rings around the base (about 2.3 map areas to every side;
  up to a few minutes on a plain, unexplored map): after 迁移基地 the fortress may lie in any
  direction (jx 11-29: base under 暗焰要塞, 星炽要塞 two look steps straight below). "icon not
  found around our base" = farther than that, or the wrong fortress for this map.
- A page's title carries the zone's name, and 迁移基地 changes it (深寒铸械要塞 → 封陵铸械要塞):
  a template of a title holds the fortress's own two characters only (`fortress_title.png` 铸械,
  `xingzhi_title.png` 星炽). With the whole title as the template the 铸械 run on jx entered
  the fortress page and stood there for 1.5 hours (2026-11-30 03:52-05:29 by the phone's
  clock, the one its logs are dated by: "Fortress page not seen after the popup", then "Not
  on the zone map and no known page to leave; waiting" every 30 s, no attack). A page that
  opens after the script's own 袭击 and is not known by its title is now left by its "<"
  (log: 'shows the fortress page's "<" ... left by <'), so such a run fails on the map and
  says why; a "<" on a page somebody else opened is still never pressed. The box search's
  zone titles (`pics/mac/zone/zone_titles/central.png` 深寒战场, `01`-`06.png`) have not been
  looked at on the new map: gs is on the old one and uses them as they are.
- The panel bubble stays on screen while a script works (green 运行; purple 脚本 with none
  running; draggable anywhere, also during a run) and is taken out of every screenshot instead
  of being hidden: the app draws it pixel for pixel from `pics/mac/zone/overlay_idle.png` /
  `overlay_run.png` (made by `cloudphone/app/overlay_art.py`, packed into the APK by build.sh:
  change the look there, never in one place only), see-through (alpha <= 0.8) but for a 6x6
  opaque mark. `AdbDevice.clear_shot` finds the mark (`find_marks`: one pixel in 6 of every row
  and column, then the pattern), computes back what lies under the bubble, (pixel - picture) /
  (1 - alpha), and fills the mark's pixels in from their sides. Measured on jx: off by 0.2 grey
  levels on average, 2 at most; a template that scores 0.54-0.73 under the bubble scores as
  without it again; 2 ms to find, 4 ms to clear. The first run with it had the bubble on the
  fleet bar's fifth box and read every fleet. The panel has a mark of its own
  (`overlay_panel.png`): a screenshot that shows it waits up to 12 s, then a HIDE closes the
  panel. A tap is preceded by a HIDE (3 s) only when it lands on the bubble, known from a
  screenshot at most 1 s old (`LOOK_FRESH`); without one the windows are read as before. A tap
  sent on the word of a screenshot from before the panel opened would land on a panel button:
  the panel takes no touch in its first 1.5 s (`PANEL_GRACE_MS`, which has to stay above
  `LOOK_FRESH` plus a tap's way to the phone). A burst (`taps`) keeps the app aside for each of
  its pieces as before, and brings the bubble back after it. The app's window title is
  `com.ip.panel:see:<tag>`, the tag made of the three picture files on its side; a script takes
  the bubble out only when its own files give the same tag (`know_app`), so pictures that do
  not match the installed app (`cp.sh code` without `cp.sh app`, a panel install that failed)
  mean hiding, not a wrong picture taken out. The bubble's window is 88x88 px for both looks
  (no resize, so no frame with one look in the other's window); beside the smaller look's disc
  a touch is not the bubble's. A view that is its window's root gets the MOVE and UP of a touch
  whose DOWN it refused: the first build opened the panel from the window's corner that way.
  88 px is 44 dp at 320 dpi, which both phones are (720x1280, checked 2026-11-30).
  The user asked for this on 2026-11-30 ("图标时有时无不一定，修复"): before, the bubble was
  hidden from every look on (10 s, renewed) and came back only while the script waited, which
  in a busy script was never (6 min without one sighting on jx). That older way is still what
  an app without ":see" in its window title gets (`hide_for_look`, `show_overlay`,
  `clear_view`), and what an older script does to the new app; do not remove it. What cannot be
  taken out: the bubble at half strength (a running script that has not said HELLO; scripts say
  it before their first look, every minute, also from `ZoneExplore.nap`; an app started again
  mid-run knows nothing of the script), and a look whose mark is covered (a toast). For those:
  a screenshot without a bubble, with no hide of ours on, has the windows read every 5 s
  (`UNSEEN_CHECK`); a touch-through window gets a HELLO at once, one drawn as it should be gets
  a HIDE for that look. Reinstalling the app (更新 with a new panel.apk) puts the bubble back at
  the top right. Testing the panel by taps while a script works costs that script a pass (its
  wait for a page runs out behind the panel), and a tap meant for a panel button lands on the
  game when the panel is not open: check the app's windows before every such tap. Without the
  panel app installed (MuMu) AdbDevice skips all of this.
- Speed on the phone: screenshots are raw files through the folder both sides see (`/ip/tmp`,
  `shot.<pid>.raw`, one per process, removed before every capture and at exit; 0.23 s, PNG by adb
  0.4-0.6 s), a `burst` goes out in pieces of 6 s, one shell command each (within one HIDE and
  far from the adb timeout), and `fortress_fight --pace` (0.6 by default when the script runs on
  the phone) scales the fixed waits after taps and the poll while waiting. `pause()` is for
  those only. What is the game's own time stays in seconds (`time.sleep`, or a window with a
  deadline): a fade or a page that draws late before a single look, and how long a tap's effect
  is looked for before the tap is repeated (`PRESS_WAIT`, `CONFIRM_WAIT`; counted in looks they
  shrink with the pace and with faster screenshots). The fade after buying actions broke at 0.6
  this way. A burst in one shell command has its taps 0.1 s apart, so it is no safer than one
  tap against a page that is still settling: fine where the effect is checked and retried (tabs)
  or where many taps are spare (removal slots), not for a button whose effect nobody looks at.
  一键配队 was one: its three taps fell into a settling page once in 12 swaps, the fleet went out
  without the gear and came back with 0% (never in 204 swaps with single taps). Its taps, and
  those on an artifact's preview, are 0.35 s apart again (`UNCHECKED_TAP_GAP`), and a target
  whose loadout does not match the standard after 一键配队 gets it once more, then is not sent
  out: the swap stays in hand (holder stripped again, equipped again on the next pass; given up
  after 3 passes with the gear put back). To judge a pace, compare per swap: "page did not
  open", "no effect yet", "not shown after tap", "Attack not launched; next pass", and above all
  the loadout score after a swap (0.94 = all gear moved; below 0.9 the swap failed).
- A fleet's energy is read from the digits on its bar by OCR, and the OCR's first, brightest
  level returns scattered digits now and then ("3  5   2 2" on a bar that says 67%). Three of
  them passed for "100%" (`hp_value`: "three digits can only be 100"), so a fleet back from an
  attack with a part of its energy was read full, was not repaired, was sent out again and did
  not survive: in two days of jx's ordered runs 18 fleets came back "at 100%" and went out
  again as they were, and 15 of them returned with 0-3% (the user: "用半血船打...挂了", "有船
  直接打死了"; the logs show nothing but "returning(100%)", which no fleet is after a fight).
  Now every reading has to fit the bar itself (`bar_fill`, `hp_agrees` in `scan_ships`): the
  bar's green fill is measured between its frame's side lines (the frame is found first; a
  fixed box put the frame's own line into the fill when it was 3 px off; the side lines are
  the two short runs of green the bar's width apart in the gap under the top line: beside
  the last fleet's bar the panel's edge is green too), a full bar measures 0.98-1.0, and a
  reading the bar does not bear out (under the measure by more than 6, over it by more than
  12, or 100 on a bar under 0.93) is refused, which makes the OCR go on to its next level;
  with no digits that fit, the bar's own measure is the energy (plus 5 where the fill ends
  under the digits and measures short, by up to 10). The log says "S4 energy: read '352',
  which its bar (filled to 31%) does not bear out; taken as 31%". The bar can be wrong too:
  a plain "100%" read at two levels on a bar measured 0.85 or more stays 100; with no bar
  made out (or a measure that fails) the digits count as before, but a 100 only as written or
  as its known misreads ("100", "1005", "130%"), not any three digits; an inside that is
  neither green from the left nor dark is no bar this measures. The fill is green at 21% as
  at 100% (jx). `sft` is a float on the desktops: an index or a range bound made of it needs
  an `int()`. Tested on the saved pages, on the phone's own bar picture with the phone's
  Python, and on bars cut from it; not yet seen on a run's scans, so watch the first one for
  "energy:" lines on fleets that are plainly full.
- The strong hit's 免费 took no tap of the script's once (jx 2026-12-02 14:58, the 星友圈's boss,
  the fifth popup of the fight): some 40 taps in 12 minutes at the button's very place (the
  picture matches there, 0.96), no request for the hit in the game's own log (logcat,
  `jswrapper`: `requestUnionBossEvent` at each of the four hits before, none then, while
  `requestUnionBossInfo` went on every 10 s), no failed injection in the system's log, no
  window over the game; the user's tap by hand half an hour later took at once. The script
  stopped after 5 taps, could not get home (回家 is under the popup), and the supervisor's five
  restarts each tapped 免费 for half a minute more. Why is not known. What is done about it:
  a tap that left the popup open is not repeated as it was (`strong_hit`: next a tap on a blank
  spot of the popup first, as the desktop script does, then one held half a second, in turn,
  8 in all; the held one is `AdbDevice.tap(hold_ms=500)`, one touch that does not move: a
  drag from a point to itself is six MOVE events and a hold several times as long); the
  tries are counted until the page is plain again, not until one look misses 免费; the way
  home (`step_home`) goes through the same tries and then leaves the popup alone (it used
  to tap 免费 for a minute, and again on each of the supervisor's restarts); a page that has
  just darkened gets one more look before the tap that closes a notice (that tap lands
  beside a strong hit's popup while it comes in); and the pictures of what stops a fight are
  kept without `--debug-shots` (`KEPT`, `pics/mac/zone/debug/kept_YYYYMMDD_HHMMSS_wb_*.png`,
  of each kind the newest 4; a visit of the dice run is no such stop): pull the ones of the
  next stuck popup (`free_no_effect`, `popup_stuck`) before anything else. The world boss has
  the same popup; none of this was seen working on a stuck one yet.
- The fortress page does not take every scroll gesture: nothing moves, as at the page's end. On
  jx one up-scroll in 17 from the first screen in the runs' logs (15 of 257), 9 of about 55
  gestures in a probe that scrolled up and down 23 times in a row (2026-12-01). "Nothing moved"
  passed for "the end" until then: the ordered mode stopped at the first screen, logged
  "Nothing attackable ... Ranks up to ..: nothing to attack; looked for again in 3 min" and
  kept idle fleets at home with the lower screen full of guards (the user saw it: "上半页没了
  ... 同一次不会scroll到下半页"); going back up, a gesture not taken on the lower screen passed
  for the top (4 of 22), with the page position then wrong for the claims; the swap mode logged
  "Buildings not found on the page: 军事基地, 资源库" (10 in 413 attacks). Now the page tells
  (`scroll_fortress`, `labels_in_sight`): a label of the other end's screen in sight (going up
  商店, which only the first screen shows; going down 资源库 or 军事基地, which only the lower one
  shows) means the gesture was not taken, and it is made again in another column
  (`scroll_tries`, the log: "the gesture was not taken (try N of 5)"; five that moved nothing
  are "could not scroll", a page problem, not "nothing to attack"; the drops come in runs: a
  second probe had three in a row within 10 s, which is why it is five and not three). Going down, the top layout
  (`page_at_top`) is the end at once. With neither sign the gesture is made once more and the
  end taken from two that moved nothing: the bottom has no layout of its own, and a top whose
  layout is not read must not turn into "position not proven" (the ordered mode attacks
  nothing then). The probes got over all of them but that run of three, which cost one scroll
  when the tries were three. Why the game drops them is not known (the phone's log shows no
  failed injection at those moments). A page's
  end is not to be concluded from one gesture that moved nothing.
- Swap mode attacks every bright guard, whatever its level: nothing is left out (the user's
  rule; a level limit for it was tried and taken out again). Guard levels and ranks belong to
  the ordered mode only: do not carry them over to the swap mode (its log shows no levels
  either). A fleet came back with 0% twice: once with the whole gear on it, once sent out
  without the gear (the 一键配队 case above; the loadout score of the swap before tells the two
  apart). Both times it was under repair when the script looked next, without the script having
  started that (about 45 min); when it is the gear holder the gear is on it and the script
  waits ("Fleet N (best gear) is repairing; waiting"). When the page shows nothing to attack the
  script looks again every 30 s (`POLL`, not paced: the whole page is walked for it). A run buys
  as many packs of actions as its `pack_limit`; after that it attacks only as actions regrow
  ("Action purchase prompt -> cancel (the run's N packs are bought)" in the log, one attack in
  45 min): looks stuck, is the limit.
- 幻想币 and the pack limit (`settle_coin_limit`, once a run as it starts, never in a dry run):
  the balance is in 星际背包 (left side of the 星际探险 map; the page is titled 仓库, tab 道具:
  the purple hexagon with a rocket, its count "×26739" under it). The number beside the green
  gem of the game's main page is the diamonds, not 幻想币 (taken for it once, 2026-11-29: the
  user's correction). At the top of its first pass on the plain map (not with a gear swap in
  hand, not from any other page) the run taps 星际背包 (`ZBagButton`), waits for `ZBagTitle`,
  reads the count under `ZCoinItem` and closes the page by a tap beside the panel. Counts are
  white with a grey outline on the cell's colour: tesseract misreads them (25 of 30 right),
  so `read_bag_count` matches the pure white glyph fills against the digit sheet `ZBagDigits`
  and gives None unless one "×" is followed without a hole by clearly matched digits that
  reach the cell's right side. From 3000 coins on (`COIN_FLOOR`) the limit is the number of
  packs that takes that balance down to 3000 (at least 10); below 3000 it is
  `MAX_PACKS_PER_RUN` = 10 packs = 1500 coins as before. A look without the count is made
  once more on a later pass, then the 10 packs hold ("balance unknown"); a pass that does not
  find 星际背包 on the map (the panel's bubble on it) counts as no look, ten such passes end it
  the same way. 仓库 shows 点击空白处关闭 (`ZCloseHint`): `on_map` is false on it and
  `close_popup` closes it, so a page left open is closed by the next pass. The log has one line
  "幻想币 N: ..." per run; the balance is not looked at again (the user's rule).
- 打死他 (战斗 group, gs's list only; `arena_fight.py --adb`, built on WorldBoss): the 星际竞技场
  under 星际玩法. It spends the user's diamonds (3 tickets 200, a refresh of the opponents 50),
  capped per run (`--max-refreshes` 1000, the user's number; `--max-buys` 300): a test run gets small caps and
  `--watch 5` (the user: no waiting in a test; 30 s in a real run), and its output goes to a file on the Mac
  (`cp.sh try ... > file`: a tool result was lost twice with the log in it). How far behind the
  second may be before the first place is defended (`--lead`) is the user's number too, set in
  the `args` of gs's list (`cloudphone/phone/scripts.gs.json`), not in the code, whose default
  is another: a run started by hand decides as the panel's run does only with the list's
  arguments repeated (`cp.sh try arena_fight.py --lead N ...`). The one to fight is
  told by score, above the middle between his and the next player's: never by his exact
  podium score (the podium and the list differ; he was on the list and refreshed away for it,
  2026-11-30). Numbers are read by digit pictures, not OCR; a score that is not read is kept as
  `debug/ar_unread_*.png` and taught with `arena_fight.py --learn FACE NUMBER FILE`. A list with
  a score that cannot be told is never refreshed away. Pages: `pics/mac/zone/pages/arena/`.
- Daily routine (每日任务, 日常 group, jx's list only; `daily_tasks.py --adb`, built on ArenaFight;
  started by the user from the panel or by a timed slot of theirs (定时, below), never by
  anything else; the entry's `"restart": false` stays. Until 2026-12-25 the rule was "不要定时，
  我自己会跑"; that day the user asked for the timed slots). The game must be started anew after
  0:00 Beijing time before the day's things show (the user's word): 重启游戏 (restart_game.py)
  is a task of its own for that, not a part of this script. The draws come first (the user's
  order, "两种抽奖转盘先做": star, the two wheels of 超级幸运星, then box and gacha):
  twenty-six steps, each from the main page and back (`--only star,box,gacha,tv,sign,gift,rank,
  challenge,mine,zone,arena,medal,shop,welfare,circle,factory,cat,tree,visit,produce,friend,
  chat,fuel,stone,starshop,starbase`; the last one, 据点报到 (`step_starbase`), sends an idle fleet into our
  army's base, makes the day's 报到 in its 指挥所 and sends the fleet home, see below; in the whole routine the fleet is sent
  long before, after `BASE_AHEAD` (gacha, the last of the three steps whose order is the user's; `step_basego`, no step of the
  list and no line of the summary; tried again after a later step, `BASE_AHEAD_AGAIN` apart, while no fleet is idle): forty
  minutes from a zone, a last step that waited twenty, and on 2027-01-02 the day's 报到 and trade were made only because 开图 ran
  afterwards. The last step now waits until `BASE_FLIGHT`, fifty minutes, after the fleet went, whenever the step comes; 星际商店 before it buys out the first two rows of the new 星际探险's
  shop (2260 diamonds a day; six tiles at fixed places, 最大 seen grey before 购买); 猫神符石 before it taps every button at its fixed place and uses the
  capture only to tell the page and the tap's effect (`at_place`, `tap_to`: the user's rule of
  2026-12-29 for buttons that never move, to be followed in new code and where old code is
  touched; a check at a fixed place costs under 1 ms on the phone, a search of the whole capture
  50, a screenshot 220): 一键合成 with 9级及以下 until its 确定 changes nothing, then one 切石头 with
  切50次 ticked, once a day. The level is chosen in the run's first dialog (the game keeps it) and counts as chosen
  when the list closes on the tap on its last line (the user's rule of 2026-12-31: an effect is told by a state that
  is big and easy to see, a list that is gone, a page that changed, not by small digits: the 9 of the list's head
  scores 0.85 on an 8; seen working on jx that night, 6 s). The cut is told on the last page of the stones' list
  (▶ under the list, at (461, 786), stops there: a tap changes nothing and does not go round; ◀ at (387, 786)):
  the list there changes, or a page comes after it. A first page full of level-10 stones does not change. jx,
  2026-12-31 02:04: two pages of 49, both full, nothing under level 4: the cut of 00:31 was not made, the bag
  looks full (98; the limit itself was not read anywhere). A cut that is seen made was not on the phone since; the one before it, 燃料补给, is also the list's entry `fuel`, for timed slots: 星球活动's
  last tab, two cards of fifty dice, each with a button at a fixed place that is yellow 领取
  only in its hours, 11:30-14:30 and 18:30-20:30 Beijing time, 未解锁 before and 已领取 after;
  the entry runs with `--any-game`, the user wants no 重启游戏 ahead of it; a dice run of the
  user's that the routine ends is started again when its steps are done, `resume_dice`, a
  press of 1.5 s on the dice button, and a visit of the dice run is waited for without a tap,
  `wait_visit`, 30 min a run at most; the yellow 领取 was taken on jx 2026-12-27 18:58):
  星球活动's tabs 星球TV (12 gifts: 免费领取 -> 跳过广告 使用 -> 恭喜获得; then 观赏大奖's 领取),
  每日签到 (every green 签到) and 星际礼遇 (rows in their order: 免费, 购买 20, 免费, 购买 100, 免费,
  then a 购买 30 of another currency, where the user's day ends); 排行榜's 财富周榜 and 人气周榜
  (thumbs: three likes a board a day, they are gone with the third; the pink button beside a
  thumb sends a gift); 抽奖 (普通盲盒 抽十次 once, 扭蛋机 扭50次 once); three rows of the 星际冒险
  list: 星际挑战 (four tabs on a strip that scrolls; on each 扫荡 -> 快速扫荡 最大 扫荡, then with no
  ticket 扫荡 -> 购买确认 (每日限购 3/3) 最大 购买, 600 diamonds for 9 tickets, then 最大 扫荡
  again; with no ticket and no purchase left 扫荡 opens nothing: that is "done"), 梦幻矿星 (one
  tap on a 每日福利 without 已领取 hands out every layer's bricks; 快速挖掘 costs dice: never),
  禁区寻宝 (the middle button 跃迁 once; it reads 选择祝福 afterwards; 返回); then the arena's ten
  free tickets against the podium's second; as the first with more than 130 points over him
  (`--arena-lead`, the user's number: "如果超过第二名130分，直接随意打不刷新") anybody on the list is
  fought instead, the best first, each row once (`fought_rows`: no fight was lost on either
  phone yet, so whether a lost row keeps its 挑战 is not known) and a row with no digit read
  too, and the list is refreshed only when it holds nobody to fight any more (the lead is read
  anew every two fights); then, from the arena page, the five medals of 每日挑战 (fixed places
  beside the label; each without 已领取 is tapped) and 商城 (the list `SHOP`: on 竞技场 the
  first 免费 and 1级星核 最大 for medals; on 幸运星 the first 免费; on 星际百货 the tiles for
  300 and 1600 diamonds, the one for 400 最大, and a row down, under 资源补给, two 免费 and
  随机骰子 for 200: 6100 diamonds a day); 超级幸运星 (main page, right: 跳过动画 ticked, then
  免费次数 on its two tabs, ten spins a day each); 超值福利 (main page, right: 推荐商品's first
  免费, 至尊卡's 领取, 星际特权's 领取 and 权益+ -> 特权+'s 领取, 充值 -> 购买钻石's first tile
  免费); 星友圈's 圈子建设 (ten builds a day: one free, nine for 1800 diamonds, each behind a
  prompt); and in 梦幻星域 (main page, right): 生产管理 (领取 and 生产 of every 木材厂, 采石厂 and
  水滴工厂), 猫神圈 (the gift box, 送礼物 once a run, 杂货铺: six kittens for 星域币, a free tile
  and 星域币 for 3000 diamonds; 培育室: 带我走, then a kitten for each empty floor), the tree
  (its coin bubble, then 生命树: the tasks' 领取 and fifteen orders, see below), 排行榜's 双人榜
  (five visits with a like) and 一键生产; last, a gift for a friend (the main page's list
  button -> 好友 -> the third friend's avatar -> 送礼: one 派飞警 and one 防护罩 a day, 4
  diamonds; a friend who has no use for a gift answers 赠送 with a line that stands a second or two, 该玩家暂时不需要这件礼物, and
  no 赠送确认: `fg_answer` knows it, `fg_give` says "full", and `step_friend` asks the next friend of the list for that gift,
  `FRIEND_ROWS`: rows 3, 4, 5, 1, 2, back to 朋友圈 by `fr_back` (the list plain on two looks). The line floats up and fades
  within two seconds (0.98, then 0.91 a second after the tap): no 赠送 is tapped while an earlier one is on the page
  (`fg_settled`); three 赠送 without dialog or line are taken for "full" too; after the dialog's own 赠送 the line counts only
  with 今日限兑 still at 0/10 (a gift that went out is never given twice); a row that does not open is passed over. The user, 2027-01-02: "如果满了，没送出去，应该换个好友重试".
  Three nights' "赠送确认 did not come" were this line, seen only when the flow was walked with a burst of captures after each tap),
  and the chat's red packets (the tiles on the strip at the chat's right, each
  领取, then one 谢谢 for a diamond). Everything resets at 0:00 phone time. What a page shows
  decides what is done, so a second run does nothing twice; the two draws leave no trace on
  their pages and are kept in `daily_tasks.json` (a `STATE_FILES` entry: "tapped" when the tap
  goes out, true once the gifts were seen; a draw that was tapped and not seen is never tapped
  again that day and counts as not done), so a draw made by hand is not known. It spends 120 diamonds on the two rows (a prompt that does not read exactly
  "是否花费N钻石购买礼包?" is cancelled) and 50 a refresh in the arena. Facts that cost time:
  a 恭喜获得 closes by a tap under its 点击任意处继续, not on it; a picture is found whatever the
  dimming, so the row in turn (and the main page with nothing on it) is told by brightness
  (`lit`, `on_main`: a row not in turn has half); 抽十次/抽一次 and 扭50次/扭10次 are told apart
  by place only; the gacha's gifts cover its buttons (the page under them is known by its dimmed
  title); 排行榜's card page closes by the X the boss scripts know, a board's "←" leads straight
  to the main page; the first tap on a board's thumb often does nothing. The arena's challenge
  list offers the players ranked near us: from the 13th place (jx, 2026-12-24) six refreshes
  held nobody above 1428 points while the second had 1739, so `ARENA_FRUITLESS` (20) refreshes
  for diamonds in a row without him end the step, the tickets left; the user then took jx to the
  top by hand. The list's counter ("N/10") is read with the arena's own digit pictures, its
  slash as a 7 (`tickets_read`). The challenges' 购买确认 is the dice dialog's
  twin (`ZWbBuyConfirm` 0.999 and `ZWbBuy` 0.993 on it): its 购买 is tapped only with 每日限购
  on it and the challenge page's own tab labels under it, once a tab in a run. The challenge
  page has no close button: a tap on the dark area under it leaves it, a tap beside a dialog
  closes the dialog (both only on what is known: under a popup that is not, a prompt's 取消 or
  nothing). 最大 is grey once the number is the most there is and purple before (its picture
  matches both: told by colour, `most`), and a dialog is not confirmed before it is grey. 扫荡
  that opens nothing means "no ticket, no purchase left" only on the second tap in a row. The
  mine's bricks read all taken or none (one tap takes all): a mixed reading is a banner on a
  已领取 and is never tapped. 禁区寻宝's middle button gets one tap a run, whatever it reads
  afterwards (a second one would open the blessings, which are the user's). The shop: a tile
  is known by its place under its section's header and by what its bar shows (免费, a price;
  from 0.9: a dimmed bar scores 0.95 once the list was dragged), a taken one is dimmed
  (`shop_tile`: 0.42 of the picture's brightness, with 已领取 or 已兑换 on it); what is paid
  is read on 购买确认, which does not scroll: the digits on its 购买 for one piece, cut without
  the bar around them (another price scores 0.86, with the bar 0.91), within 3 px of their
  place, before 最大. That dialog is the challenges' (`ZDtChLimit`, `ZDtChBuy`, `ZDtChMax`
  match at 1.00) and closes by a tap beside it. The shop's 随机骰子 is the one dice purchase
  the user asked for (2026-12-25): dice are not bought anywhere else. 超级幸运星: the number
  on 免费次数 is not read (a 9 scores 0.97 on a 0) and the button looks the same with no spin
  left, where a tap on it does nothing: spins go on while a tap brings a gift (its page has
  炫耀: the box draw's picture matches it) and end after two taps in a row that bring none.
  超值福利: only a yellow 领取 is tapped (`gets`: the grey 已领取 scores 0.88 on its picture, so
  colour counts too); 至尊卡 has 激活 for 点券 and 特权+ sells the 权益+ itself. The 充值 tab's
  tiles sell 点券 for money and diamonds for 点券: nothing is tapped there but the first tile
  of 购买钻石, and its list is dragged between two columns of tiles, never from a tile. That
  tab opens where it was left, and a whole drag took its header out at the top once: a
  section's header is looked for both ways, in steps shorter than the window, and brought in
  by a drag of the measured length. Its header and its 免费 score 0.87 away from the height
  they were cut at (the page's pattern shows through and does not move with the list): asked
  from 0.8, the 免费 told by its place under the header. Tested on jx 2026-12-25 after the
  day's gifts had been taken by hand while the pages were looked at: the script bought the
  three tiles left (5,800 diamonds, to the diamond) and read everything else as taken; an
  untaken medal, a free spin by the script and the welfare buttons before they are taken
  were not seen by it yet on the phone. 梦幻星域 (added the same day): its map opens at the
  same view each time (the tree, the cat statue), whatever view it was left at; clouds drift
  over it and hide a bubble for seconds, and the gift banners that cross the top of the main
  page hide its labels the same way: one look that misses a bubble or a label says nothing
  (`map_spot`, `open_from_main` wait; the first dry run gave up on three steps for it). A
  限时礼包 banner comes up on the map now and then: a tap beside it (its 购买 costs 点券, and
  the shop dialog's 购买 picture matches it at 0.93). 生命树's order: 今日提交 N次 is read by
  `read_tree_count` against sixteen masks (the header's colour changes with the order's
  multiple, so the strip gets a threshold of its own; a fixed one read a 3 as nearly an 8),
  the coins by `read_bag_count` on the strip enlarged (the digits are four fifths of the
  bag's). The first eight orders carry a multiple (6倍 to 8倍, at random, not falling) and
  are taken above 500 coins, else refreshed: free once, then 5 diamonds more a time up to 50
  (26 refreshes, 1025 diamonds on the first day); from the eighth on the orders are plain.
  The row still offers 提交 after the fifteenth: the count is what ends the step. After a 提交
  or a refresh the row is read again only once its pixels changed (`tree_next`): an order
  still drawn would be judged, and paid for, in the new one's place. An order without a
  multiple is never refreshed, also not when its 提交 brings nothing. 培育室's 确定 is tapped
  only under 需要成长值 (the kitten dialog's own words). 生产管理: a
  factory's 生产 and 领取 pictures are also inside 一键生产 and 一键领取并生产 (0.99, 0.94): they
  count only under a factory's title; the red X on a tile ends its production and the arrows
  on a timer hurry it for diamonds. 排行榜 opens on 单人榜 every time; our own pair's 参观
  shows the partner's side of the map and takes a like too. Seen on jx 2026-12-25: all of it
  by hand first, then one real run of the six steps (six minutes, all done): nine factories
  started and a product taken, 送礼物 tapped, a grown cat taken and a kitten placed, six
  tasks' 领取 taken; 圈子建设 (10/10), the shop's tiles, the fifteen orders and the five likes
  were read as done: the script's own builds, purchases, 提交, refreshes and likes were not
  seen on the phone yet. The first tap on 生产管理 right after the map opened was not taken,
  both times (the second, 12 s later, was): why is not known. 好友's 送礼: the panel has two
  rows with the same gifts, the upper for diamonds, the lower for 点券; a gift is tapped by
  its name in the upper row, and 赠送确认 is confirmed only when it names that gift and the
  icon on its button is green (`fg_confirmed`): a tap on the tile that is lost leaves the
  gift selected before. 今日限兑 0/10 under a gift is what says none was given today (1/10
  scores under 0.85 on its picture); "given" is read only with the line's first words in
  sight (`ZDtFgLimit`): a counter that is not read is no "given". 赠送确认's 赠送 goes out once
  a call, and the counter is then waited for: a second tap would be a second gift. The panel
  and the friend's page close by a tap above them, 朋友圈 by the X the boss scripts know. The
  list button's menu lies on the main page's right column, lightens the page instead of
  dimming it and is not closed by the button: a tap beside it (the page's bottom edge)
  closes it; `on_main` is false under it. Seen on jx 2026-12-25: both gifts by hand, then
  the step's real run read them as given. The chat (the line under 人口 on the main page;
  four channels, a message costs 1 diamond): red packets that are not taken stand as purple
  tiles on a strip at its right, the sender's face on each; a tile is told by the colour of
  its sides (`red_tile`), since face and picture change; in the tile's lower part only:
  a sender's frame (cat's ears, hearts) reaches over the tile's top down to its middle, and
  with the top asked too a strip of four packets read as empty (2026-12-27, two runs; the
  user saw them; the run after the fix took eight). A tile -> the packet with 领取 ->
  恭喜获得 -> its list, left by the boards' ←; a packet closes untaken by a tap under it.
  The day's first visit shows 社区规范 (我已知晓: ten diamonds). After a game started at midnight
  that dialog is there with the page and covers the 社区规范 button the chat is known by: the
  chat counts as open by either (`chat_open`; the first timed run, 2026-12-27 0:27, took the
  chat for not opened and left by the dialog's X, without the ten diamonds). 我已知晓 stands
  24 px further right while its button counts down, so the dialog's X is placed at the
  dialog's own place across the page, not from those words (`rules_x`); 我已知晓 counts as
  the chat only with the chat's input line or ← under it. 梦幻星域's board draws its rows a moment after it opens
  or a tab is tapped, and it opens on 单人榜: a look right after the tab found 双人榜 open
  without a row (the same night, the visit step ended at the first pair), so the 参观 of a
  rank is taken when two looks in a row show 双人榜 with the buttons up to that rank at the
  same places (`board_spot`; the podium's 参观 score 0.92, so they are asked from 0.85 on). Text is typed there through
  the phone's own keyboard (搜狗, nine keys): `input text` writes Latin letters only; 谢谢 is
  9-4-3-9-4-3 and a tap on that candidate (the second one on both days), and 完成 sends the
  line at once; the arrow at the keyboard's right puts it away with nothing sent (seen by
  hand); the script puts it away with the phone's back key and empties the line with its
  delete key (`AdbDevice.key`), since it gets there when the keyboard is not the one it
  knows: that path was not seen on the phone yet. A packet that opens its list at once
  hands out nothing (spent, or the day's share is full): two in a row end the step as done.
  The first
  whole run of the routine (jx, 2026-12-26: 21 steps, 29 minutes) did everything but the
  medals: one tap on a medal takes all that are earned, and the script's next tap, on one
  that was taken by then, opened 道具详情, which it did not know (fixed: one tap a look,
  `item_close`; run again from that popup). The arena cost nothing (207 points ahead from
  the start: anybody was fought, ten wins, no refresh); 生命树 took 47 refreshes (about 2075
  diamonds). The chat step then took the two packets that were left and sent its 谢谢. `cloudphone/tests/daily_pages_test.py` gives it the
  pages saved before the gifts were taken (87 readings and ways home on the Mac, 110 with the
  pages left on the phone, under the phone's Python: without a device the picture search divides by 1 on Linux, so the
  test puts a stand-in with `ref_sft` 2 in the device's place). Every drag is made only on the page it is meant for: once (2026-12-24
  13:28) the list was not on the screen after 立即前往 (the game had reloaded its main scene: the
  phone's network dropped twice in those minutes, adb with it, and the game's log shows the
  main scene loaded anew each time), and six drags meant for the list moved the main page's
  board. Seen on jx 2026-12-24: three tabs swept and bought by the script (each 2 sweeps and 1
  purchase; the four tabs took 2 min 45 s, the diamonds went down by exactly 1,800), the
  arena's counter at 0 (no refresh made). Not seen on the phone yet: a fight made by this
  script, a 每日福利 that is not taken, the 跃迁 button (tapped as "the yellow button in the
  middle that does not read 选择祝福", the page kept as `kept_*_dt_zone_jump.png` to cut its
  picture from), a fresh day's whole run. Pages: `pics/mac/zone/pages/daily/`.
- World boss (战斗 group, `boss_fight.py --adb` = world_boss.py): the boss is there 11:00-13:00
  and 19:00-21:00 phone time only (the phone's clock is the Mac's PST + 16 h), so its pages can
  be seen and tested only then; the pages are saved in `pics/mac/zone/pages/worldboss/`. Main
  page 星际玩法 -> 星际冒险 list -> 世界BOSS 立即前往 -> 挑战 -> the fight (50 dice, a tap on
  the dice button is one throw) -> with no dice the button opens 购买确认 (sells dice; one
  button; closed by a tap beside it): the end -> the gift box (one gift a tap, 恭喜获得, the
  box goes with the last) -> 回家. The strong hit's popup (美食星系的帮助) has 免费 x2, 购买 20
  x3, 购买 100 x4: default 免费, `-d` the rightmost 购买; one tap is enough (the desktop
  script's tap below the button first is not needed).
- Circle boss (圈Boss, 战斗 group, `boss_fight.py --adb --circle` = `world_boss.CircleBoss`): the
  星友圈's boss, page title 星友圈守卫战. Main page 星友圈 (top left) -> the 星友圈 page -> the
  badge over the lion's head (crossed swords on red, a fixed place: the user's words) -> the
  boss page (挑战, X) -> the fight. The boss page and the fight are the world boss's: the wb_*
  templates match as they are (0.95-1.00), the gift box is at the same place; only the way in
  and back is its own (回家 leads to the boss page, then X, then the "←" at the bottom left of
  the 星友圈 page; that step is in `WorldBoss.step_home`, so the world boss and 打死他 leave a
  game left on that page too). "星友圈" as a template also matches 星友圈排名 on the boss page
  (0.86): it counts from 0.9 and only on the main page. The 星友圈 page is known by 发送, and
  only at its picture's brightness (`circle_page`, `SEND_BRIGHT`): a template is found through
  any dimming, so under a popup 发送 would still pass for the plain page and the fixed places
  would be tapped into the popup (the boss page alone dims it past matching). "←" alone scores
  0.7-0.8 on other pages, so its place comes from 发送. The boss is there all week (结算 once a
  week, dice once a day): with the day's dice used the first tap opens 购买确认 and the run ends
  in under a minute, nothing bought. Tested on jx 2026-11-30 with no dice left: the throws, the
  strong hits and the gifts of a fresh day were not seen there yet. Pages:
  `pics/mac/zone/pages/circleboss/`.
- Dice are never bought, by a script or by hand while testing (the user's rule). A text-only
  "购买" template also matches the main page's 更多骰子 popup (0.95), and the main page's dice
  button is where the fight's is: tap a 购买 only on a page identified by something else (the
  fight's 回家, a 免费 in the same row).
- Templates with scenery behind them fail across accounts and bosses; cut the text or the
  button alone, on the phone, at the reference scale (`AdbDevice.screenshot()` saved as PNG,
  boxes in its px). A Windows template (`pics/*.png`) enlarged 1.31 times matches the
  reference screenshot (0.97-0.99): good for a first look, replaced by a real cut before a
  commit. OCR (`ocr_digits`) misreads this game's button font ("50" as "20", "20" as "90"):
  do not decide by it there.
- After a phone reboot the supervisor is gone: 浮窗 → 启动服务 starts it through the app's own
  adb client (LocalAdb.java); it resumes the script that was running (state.json).
- Timed slots (定时: the panel's second page, `cp.sh schedule`, the supervisor's `/schedule`;
  the user's design, 2026-12-25: a feature of its own, several slots, each with its own time
  and several tasks in an order they set). A slot is a time of day by Beijing's clock and a
  list of script ids; at that time they run one after the other, each when the one before has
  ended by itself. A slot may name the days of the week it runs on (`days`, 1 = Monday .. 7 by
  Beijing's calendar, the day its time falls on; none: every day; the user, 2026-12-27: 每天
  and the days picked one by one exclude each other in the editor, all seven is 每天 again):
  `cp.sh schedule days N 2,3,4,5,6,7`, `... all`; a save without days leaves a slot's days as
  they are, so an older panel does not wipe them, and a newer panel says so when an older
  supervisor dropped the days it sent. The slots are the phone's (`/ip/schedule.json`), not the repo's: an update
  leaves them, each phone has its own, and what is set on jx says nothing about gs. The script
  that ran before a slot (one that restarts) is stopped for it and comes back after its last
  task; a script that is not restarted is waited for, not cut off; 停止 and a start by hand
  give the slot up. A slot more than 2 h late (service down, busy) is left out for the day;
  one that was just saved or switched on runs from its next time on. The supervisor knows
  nothing of a script run by `cp.sh try` or `cp.sh sh`: a slot that falls due starts its tasks
  beside it, so look at `cp.sh schedule` before a long test by hand. Tests:
  `cloudphone/tests/supervisor_test.py` (its own folder and ports: runs beside a supervisor at
  work, on the Mac and on the phone).
- 重启游戏 (日常 group; `restart_game.py --adb`, on WorldBoss): `am force-stop`, the launcher's
  start, `pass_login` to the main page; exit 0 there. A visit of the dice run is waited for
  (10 min) and never cut: with one still on, nothing is done. A dice run on the main page is
  stopped first, and the game is ended only once a look shows no run. On jx (2026-12-26) the
  whole of it takes 23 s: the notice, 开始游戏, the banner, the main page. 星际探险 in the main
  page's corner carries a lock while its season is closed and its picture does not match then
  (0.77): `pass_login` knows the main page by 星际玩法 as well (`main_screen`); with 星际探险
  alone the first restart waited out the login's 120 s on the plain main page. The slot the
  user wants it for: `00:05 restart_game,daily`. A slot goes on to its next task whatever the one before
  ended with (the routine ends with 1 when a single step was not done), so the routine guards
  itself: it does not run on a game whose process began before 0:00 Beijing time of today
  (`restart_game.before_today`, from /proc; `--any-game` for a test on such a game). Without
  that, a routine after a restart that did not happen would make the two draws on yesterday's
  game and keep them as today's.
- A script that is not restarted (`"restart": false`, or `--dry` in its args) is not remembered
  in state.json either, so nothing brings it back but the user: not a supervisor started again
  (reboot, `cp.sh restart`, an update's hand-over, which stops it), not an update without a new
  supervisor.py (it runs on, on the code it was started with), not `cp.sh try` (which stops it
  and says so). /status shows it as `running` with `wanted` null. Until 2026-12-24 such a
  script was resumed from its start: with the day's routine that is a run nobody asked for,
  on the next day even, with its diamonds. The rule's test needs no game:
  `cloudphone/tests/supervisor_test.py` runs the Supervisor class in a temporary home on other
  ports (start, reexec with a file that does not load and with a hand-over that fails, main's
  startup on an old state.json); it passed on the Mac and under the phone's Python, and fails
  in five places on the supervisor from before.
- Debug shots accumulate in `/ip/app/pics/mac/zone/debug`; clear with `cp.sh sh "rm app/pics/mac/zone/debug/*"`.
- 账号在其他设备登录 (the account was logged in on another device; the user plays there, dice or
  fleets): a dialog over the dimmed zone map. Template matching does not see the dimming, so the
  page passed for the map: zoom, energies and actions unreadable ("hp unreadable", "Zoom is not
  75%", "Landed on zone None", "same shape, wrong colour"), a map that does not move, 17 min
  without an attack. The script is not to stop for it (the user's rule): `on_map`, `scan_ships`,
  the known-page checks and a `wait_seen` that ran out raise `PlayedElsewhere`, the run loops
  tap the dialog's 确定 (`take_back`; the other device is thrown out) and the pass starts anew.
  After 确定 the game is at its start: a notice (公告) over the title screen, 开始游戏, about 8 s
  of loading, an event banner over the main screen. `pass_login` (`LOGIN_PAGES`) taps through
  them wherever the scripts look for the main screen, so a game restarted for any reason gets
  in too. The notice and the banner have no close button; a tap beside them closes them. A dry
  run does neither (it ends). Taps by hand (`adb shell input tap`) on the user's phone need
  their go: without it, a new page on that way is found by letting the script wait at it
  and reading `cp.sh peek`.
- Stops are graceful: the supervisor SIGTERMs the script (not its adb children) and waits up to
  240 s; fortress_fight ends at a stop point (`stop_point`, `nap`), a gear swap in hand finished or
  abandoned (gear put back). A SIGKILL mid-swap leaves the gear loose; the next swap run sees no
  holder twice and gives 一键配队 to the last holder (`fortress_gear.json`, kept over a fresh
  clone with the other `STATE_FILES` in cp.sh) when it is in port (`recover_loose_gear`). Once
  the script has ended, the rest of its process group is killed (adb calls a script without a
  graceful stop left running). Code older than this has no stop points: restart it only while
  its log shows it waiting; `cp.sh code`/`setup` auto-restart only a supervisor whose /status
  has `stopping` (graceful), and print the manual advice otherwise. `cp.sh restart` runs the
  checkout's `phone/restart.sh` from the phone's `tmp/` (the phone's own copy stays): SIGTERM every 10 s to the
  pid in supervisor.pid if that is a supervisor still (else to a supervisor.py found by its
  command line), then `start.sh`. After 10 min it goes on
  in the background (an hour at most) and the command ends with exit 3: do not `start`/`try`
  until `cp.sh status` answers from the new supervisor.
- 更新 keeps code that came from the Mac and is newer than GitHub's main: `cp.sh code`/`setup`
  write `/ip/local_code` ("<epoch> <commit>"), and an update whose fetched commit is older
  answers 没有更新 (`cp.sh update --force` or `code --github` go back anyway). Push before
  telling the user to tap 更新. An update shows `updating` in /status (the panel: 更新中), runs
  one at a time. When git cannot reach github.com for the network (throttled from some cloud
  phones: the TLS handshake passes, then no data; `curl https://github.com/` hangs while
  `https://api.github.com/` answers in 0.3 s), the update goes through api.github.com by
  itself (`update_by_api`: newest commit, its file list, only the files whose blob sha differs,
  each checked, then moved in; `/ip/api_version` names the commit and git's HEAD of then, label
  `+api` while HEAD is still that one), and straight there for the next 6 hours
  (`/ip/git_blocked`, lifted when the API cannot do it); `cp.sh update --api` asks for it. 60 requests an hour without a
  login, 50 files an update: beyond that push from the Mac (`cp.sh code`). By git it fetches
  the commit, then the contents of the changed files by a checkout
  into a scratch index and folder under `/ip/tmp` (the clone is blob:none: this is the real
  download), then resets locally. The two downloads give up below 1 KB/s for a minute and are
  tried once more on a network error (GitHub is slow from the phone at times: one fetch takes
  4 s, the next stalls); 更新失败（手机连 GitHub 不稳）is that: tap again later. A step out of
  time gets SIGTERM first (git removes its locks), and the next update clears a cut-off one's
  scratch folders and the `*.lock` files in `.git` when no git runs on the phone (only a
  running git holds a lock; with one at work, a fetch's background maintenance included, all
  stay, and so does one that is not the file seen at the look any more). With nothing new
  (code, phone files, panel, supervisor) the answer is 已是最新 and the script is not
  restarted; a new supervisor.py that failed its load check is remembered and counts as
  nothing new until it changes. A check without a verdict (out of time, killed, out of
  memory, not started: the phone, not the file) is made again by the next update; the
  third one that ran out of time or was killed, for the same file within a day, counts as
  the verdict. When the new supervisor does not start, the running script is started again
  only if that update changed its code or a scripts list, and an automatic start that was
  refused meanwhile (after a crash) is made then. The code
  label in /status ends in ` +local` for code from the Mac and ` +?` when git status failed
  or gave no answer. `cp.sh code --github` hands over to a running supervisor (`/update?force=1`): it
  waits while that is busy (更新 under way, restarting; 15 min at most), exits 1 unless the
  answer is "updated to", and refuses when a supervisor process runs but does not answer:
  one writer of the checkout.
- An update that brings a new supervisor.py hands over to it through the phone's own shell
  (`hand_over`: by adb, `restart.sh --background` sends the old process SIGTERMs until it is
  gone, then `start.sh`); the old one ends at restart.sh's first SIGTERM, the sign that it
  waits (none in 25 s: no hand-over, the old one goes on). The service is away for a few
  seconds (the panel may show 启动服务 meanwhile; `start.sh` holds a lock, `tmp/start.lock`, so
  a tap on it then starts no second supervisor). Never an exec inside the process: under proot the exec of the threaded
  supervisor ended it with signal 11 on both phones (2026-11-30, the first update that changed
  supervisor.py; log: "supervisor.py changed: starting it again", then "proot info: vpid 1:
  terminated with signal 11"), and the user had to tap 启动服务. An update whose new
  supervisor.py does not load (a subprocess loads it as a module: syntax, imports, top level)
  does not hand over: the old supervisor goes on and only restarts the script on its new code
  (log: "does not load"); a hand-over that could not be started likewise leaves the old one
  taking starts again. The update that brings this fix is still made by the old code: a phone
  that gets it by 更新 (not from the Mac) needs 启动服务 one last time.
- `adb install` of the panel app is refused now and then with
  `INSTALL_FAILED_VERIFICATION_FAILURE: com.ip.panel is not allowed to be installed` (the cloud
  phone's install check; the next try passes): `cp.sh app` and the supervisor's own install
  try up to three times (the supervisor's install tries within 6 min, 11.5 with a reinstall
  after an uninstall, plus a few short adb calls around them: its hand-over to a new supervisor.py waits for that, so
  a `cp.sh restart` meanwhile may end with exit 3).
- Toggling USB debugging (or anything that restarts adbd) may end the supervisor too: then
  浮窗 → 启动服务, or `cp.sh up`.
- `run.sh` uses proot `--kill-on-exit`: whatever a command leaves behind ends with it. The
  supervisor keeps the Alpine adb server (started at its start), so short calls find it.
- Box search (星际探险 group, `zone_explore.py --half right|left --adb`): the central zone
  only, of its map the half on the account's side (jx near 星炽要塞: right; gs near 铸械要塞:
  left; the middle is where 暗焰要塞 stands, `CENTRAL_MAP_WIDTH` 1862 px from line to line at
  75%). What its first runs on the phone taught, valid for any script that drags the zone map:
  a drag is only as good as its measurement, so drag along one axis and at most a sweep step
  (315 across, 489 down), and measure a row step on the rows between the two blocks of the
  right-hand buttons (the usual area keeps 35 px of it); do not let icon "landmarks" overrule
  a measured drag (the map is a grid of identical teal boxes: wrong displacements win the
  vote); the game lets a frame line in by a third of the screen at most (left 154, right 341,
  bottom 696; the top one stays hidden at 141), so a line's side is never mistaken and the
  line is a free anchor; a tap on a target one of our fleets is heading to opens that fleet's
  panel with the map moved to the fleet, and nothing moves it back: compare the view with the
  one before and re-anchor at the corner when they differ (`follow_view`, `adrift`); the chat
  line covers the middle of the map's first row; 我的舰队 and 派遣舰队 close by a tap on the
  dimmed bar above their title (their close hint is cut off at the bottom of a phone screen,
  and a "calm point of the map" under 派遣舰队 is a fleet card); after an action purchase the
  dispatch list is back and the fleet is picked again; the action counter's OCR needs a box
  without the scroll icon and reads 5 as 0 now and then, so nothing is decided by it.
- Smart mode (星际探险 group, `fortress_fight.py -f xz|zx --smart right|left`): the swap mode
  and the box search in one loop. The user's rules: three fleets fight the fortress (the gear
  holder, "主船", and two more), chosen once and never changed, or a swap would hold a searching
  fleet in port; a fleet sitting in a factory (坐矿, bar status 采集中 = `building`, for hours)
  is not counted (not chosen; a team fleet the user sends there is out of the team after
  `SMART_SITTING_LOOKS` passes that saw it there, never the holder; its place goes to a fleet
  in port only, since one that is out may be on its way to a factory); the other fleets
  search; while the holder is under repair (it came back with
  0%, the only way a holder is repaired: about 45 min, the bar shows 修理中 with a countdown)
  all the others search; while the fortress has nothing to attack all fleets do. The team is
  in `fortress_gear.json` (`team`, beside `holder`); remove the file to have it chosen again.
  A team fleet is never sent to a factory. The 派遣舰队 list opened from the map shows all five
  fleets at their places, those in port with an 能量 line: a search picks its card by the
  number above that label (`number_at`, the fortress's reader, at `ENERGY_TO_NO` from the
  label; no title needed), never "the first idle card", which could be the gear holder.
  "Nothing to attack" sends every fleet searching only when the whole page had no bright
  target: a target that opened no 袭击 and is skipped for a while (`skips_active`) is not
  that, nor is a page that could not be read. A box trip is sailing -> returning -> idle (about 5 min); only a
  factory shows `building`. The bar's label there is 采集中 on both phones, with its own
  template (`ZCollecting`, `collecting.png`, cut from the phone's bar); the older 建设中 one
  (`ZBuilding`) only half matched it (0.79-0.81 against a threshold of 0.8: `building` in one
  slot, `unknown` in the next, and 空闲中 scores 0.79 on it too; its threshold is 0.85 now). A status that reads `unknown`:
  compare the label with the templates before anything else (a probe that scores every
  `SHIP_STATUS` template per slot takes a minute). The swap loop does not block on the fleet it sent any more
  (`wait_back` is the plain mode's): a pass that sees the holder out searches. After a search
  the fortress icon is out of view, and `bring_fortress_into_view` goes by our base each time.
  The base icon does not show our base at one fixed place: where the view ends up depends
  on where it was (seen on jx: the fortress icon in view, 4 s; one step right of the view,
  which the spiral of drags reaches with its seventh, 30-40 s; one step above it, the
  spiral's first). The ways that led to the icon are remembered (`icon_ways`, three at most,
  the last used first) and gone one after the other before the spiral: 10 s. The spiral
  (`spiral_for_icon`) moves one axis a step and drags to each look's place from where the
  view is (`drag_axis`), not one step on from the last: a step the zone's edge stops (the
  frame line in view, no drag) used to shift all later looks, and the icon two steps above
  a landing on the bottom row was missed (jx, 2026-11-28 13:41: "icon not found around our
  base", found on the next pass 70 s later). An edge that stopped a step is not dragged at
  again and a step that moved nothing gets no look. A step towards the top (its frame line
  is under the title bar, never seen) whose movement could not be measured counts as made;
  a search that then ends without the icon is made once more from the base with such a
  step counted as stopped. Drags that cannot be measured are 0.4% of all on jx, 6% on gs.
  The steps are three rings (48: the twelve near ones first, made for a base below and right
  of the fortresses). Beyond an edge the outer rings fall onto places looked at before: such
  a look is left out with its drags (compared within 15 px on an axis the edge holds, the
  drag slack elsewhere), and the look after it is gone to on both axes; with no look left
  out a step moves its own axis only. A view that is 15-59 px short of a known edge it is
  sent beyond gets a drag of a whole step, which the edge stops (a short drag may come out as
  a tap; what is in that strip shows only from the edge). A stop ends the search at its next
  step.
  A search that fails is tried again from the base on every pass, with neither an attack
  nor a search round between: one that kept failing would hold the whole loop. All the rings
  take minutes (twice that when a step up could not be measured), so after a search over all
  of them found nothing, only the twelve near steps are made for 30 min ("All the rings
  around our base were looked at"); finding the icon ends that. A repair takes
  minutes (from 56% about 9), and the bar shows no hp for a fleet under repair, whatever the
  reason: "the holder is under repair" is what tells a holder that came back with 0%.
- The dice board's little game (帮我整理下仓库吧: three reels, 停 under them, 酬劳 some dice): a
  throw brings it and the dice run plays it by itself. A script that ends the dice run just
  as it comes is left with it open over the main page; 星际玩法 shows through it, the dice
  button does not read 长按自动, and until 2026-12-27 `main_page` gave up there ("Not on the
  game's main page", the boss not fought, the dice run not started again). A tap on 停 stops
  one reel; after the last, 恭喜获得 (点击任意处继续), then the plain main page.
  `WorldBoss.dice_game` (pictures `dg_hint.png`, `dg_stop.png`; pages
  `pages/worldboss/dice_game*.png`), played by `main_page` and `step_home` through `play_game`.
  It covers the whole page (neither 星际玩法 nor a visit's 回家 is found under it), so the
  board seen last is kept (`ground`): one on a visit's board is never tapped. And a dice run
  that is on plays it by itself, a tap of ours could end that run unnoticed: the first tap
  comes after `GAME_WAIT` (10 s) of looking, unless this run has just ended the dice run.
- running.py is the desktop's dice runner: it throws by taps and so meets everything a throw
  can put over the main page, each with a picture and a way out (the user, 2026-12-27:
  "running 里面有很多跑的 case handling"). Its pictures (`pics/mac/*.png`) are at the phone's
  reference scale (0.95-0.99 on saved pages). `WorldBoss.board_event` has five of its cases
  with its ways out, pictures copied to `pics/mac/zone/run_*.png` (the phone has the zone
  set only): 骇客任务 (taps 50 px left and right of the dice button), 替换, 一键感谢 (the X),
  特惠礼包 (a tap 100 px under the dice button, nothing bought), 请求次数过多 (确定). One tap a
  look, only once the main page was seen (`ground`), 替换 only from 0.9 with 星际玩法 under it
  (生命树's yellow button scores 0.73 on its picture). None of them was seen on the phone yet. Look there first when the way to the main page fails on a
  page nobody knows (`kept_*_wb_not_main.png`).
- The banner of a tracked task (任务榜: 使用星际指令31次 with its count) is drawn by the map page over the
  map, under the chat line, about (138-358, 162-205) and see-through; a tap there is the banner's. The
  map's first rows cannot come lower (its top line stays at y 141.5 at 50%), so rows 1 and 2 lie under it
  in the page's middle: 彼岸06区's first row of blocks gave no 探索, block after block (jx, 2026-12-31).
  star_map tells the banner by the two bright purple lines of its outline (y 162 and 205: 119 of red over
  green whatever lies under it, 1 without it), taps and reads no cell under it, takes the first rows'
  cells left of it (x 112, `aim`), and puts off a block that stays under it wherever the map can go (the
  last three of 06's first row; log: "lies under the banner of the task that is tracked"). 彼岸06区: 45 x
  40 cells from (7001, 8645), jx's base at cell 17,13 (`--base`, in jx's list of scripts: the nearest
  blocks first). Its first real round sent five fleets (16:26 Beijing); the banner's handling had not
  run on the phone when this was written: watch its first visit for the first row's cells.
- The game moves the map for a cell's popup on three sides: the cell is kept no higher than y 347.5, no
  further right than x 362, and no further left than x 154.5 (the popup's lines stand left of the cell),
  each but at the map's end on that side. The third was not known until 彼岸06区 (2026-12-31): a cell
  tapped at x 111 stood at 154.5 with its popup, star_map looked for 探索 a cell's width around the tap,
  logged "no 探索 came" three times, was seven cells off after them ("The cell at the tap is ..., not
  ..."), and put the block off as one whose cells give none: on every visit, for the blocks left of the
  view. `near_popup`, `own_popup` and `pan_free` know PAN_LEFT now. The same hour a dispatch's list was
  never seen though the fleet went ("派遣舰队 did not open after 探索" ended the run with four fleets
  idle): `send` takes a fleet that is under way on the plain map as sent, and taps a 探索 that was not
  taken once more.
- 开图 fights the big yellow ship and repairs (the user, 2026-12-31: "开图过程本图有那种黄色的大船就打，
  是高分的，划算", "只拿最大的船打，省血", "血掉到60%以下自动修"). 满载的远航哨舰 is two cells by two, a pile
  of yellow blocks: `yellow_ships` takes clusters of strong yellow 24-38 px wide and high (the ship: 30 x
  28.5; the one-cell yellow ships 15, one half under fog 15 wide, a mine's crystals 59), `note_ships`
  keeps them by cell with every view a round picks a block on, and `hunt` sends fleet 1 only
  (`HUNT_FLEET`, jx's strongest; the others never) before it opens a block: a ship in sight inside
  `SHIP_TAP` is tapped as it stands, else its cell is brought in and the ship found by sight within
  two cells of it (`find_ship`; none there: forgotten, and a ship that rests is not taken in its
  place). `fight_ship` (not `attack`: WorldBoss keeps the dice button's place in `self.attack`, and a
  method of that name is hidden by it once the run was on the main page; the first hunt on the phone
  ended in "'Point' object is not callable"): the ship, 前往 only in a popup whose first line ends in 远航哨舰
  (`ship_popup`: our army's base has a 前往 too), 袭击 of its page, the fleet's card, and 袭击 of 战斗预估
  only under 大胜 (else 取消, and the ship rests `SHIP_OFF`, 30 min; a thing whose popup is another's
  rests 6 h; a ship the fleet is under way to rests 10 min, it stands there until the fight). After
  星际指令 were bought in the middle of it the ship is found again before the second try; after any
  try the view counts as not borne out. No fight with the fleet's energy not read. The four pages
  (我的舰队, its prompt, a ship's page, 战斗预估) are left by `DailyTasks.zs_base_way`, so a timed run
  gets home from one that 开图 was cut off on. `mend`, first thing in a round: an idle fleet under 60% (`fleet_energy`: the bar's green
  fill, 40.5 px when full, no digits read) goes to 修理舰队 (`repair`: 队伍, its tab seen chosen by the
  tab's orange rim, 修理舰队, 确认, 舰队修理中); 立即修理 and 一键配队 are never tapped. A repair costs time
  only (5 min from 79%). By hand on jx that day: one ship fought by fleet 1 (4 points, 钻石 x444, 20.8%
  of its energy), one repair. The script's own attack and repair had not run on the phone when this
  was written: watch the first ones ("A big yellow ship stands at about", "is under way to the 远航哨舰",
  "it is repaired"). A fleet under repair shows no green fill and no 空闲中: it is simply not idle.
- With fewer than 300 幻想币 开图 sends the fleets to mines only (the user, 2027-01-01: "如果币少于300，就专门
  去坐矿，不应该在开图或者打怪这种耗币的"; the night before the coins ran out at 20:24, "星际指令 could not be
  bought" ended the run, and nothing went on for seven hours). `count_coins`, once a visit of the map:
  星际背包 (38, 735), the count under `ZCoinItem` by `ZoneExplore.read_coins` (the old 仓库's reader reads
  the new page: all fifteen counts of the saved one), closed at (248, 796.5). `LOW_COINS` 300: under it
  no fog, no ship, no purchase (the prompt gets 取消, `no_actions`, `self.short`, and the next visit is
  `ACTION_NAP` 25 min later); a purchase that fails with the coins not read sets them to 0, and the run
  no longer ends on it. `mine_round`: mines are the crossed swords `ZZsMineMark` in the clear part of the
  map (`mine_marks`; noted by cell with every view, `scan_mines` walks the zone when none has a seat),
  `open_mine` taps the mark where the popup fits (`MINE_TAP`: the name begins 145 px left of the mark,
  前往 ends 167 px right of it; from elsewhere the cell is brought to the page's middle first, and a mine
  is forgotten only when no mark is there then), takes 前往 only in a popup with 河矿脉- of the name left of
  前往 and above (`mine_popup`, `popup_name`. The mine's picture lies between the two, so the bigger the mine, the farther left its
  name: 207.5 px for a 基础 and a 中型, 290 for a 超大, which the first box, from 260 on, did not reach: jx 2027-01-01, a 超大星河矿脉-原石
  beside the base in 彼岸04区, "The mine's popup is not seen after the tap" four times, and the fleets flew to another zone's mines.
  A popup without a mine's name rests the thing two hours), reads 存在时间 under the name (`mine_left`: the popup's white digits, brought to 0.85 of their size,
  by the coordinates' glyph sheet) and on the page the resource (`mine_kind`: the picture 45.5 px right
  of 点可获得; 星核 and 星域币 are known, 骰子 has no picture yet: a kept `zs_mine_kind` picture shows the
  first one met; kept only since the name is in `daily_tasks.KEPT`: the log of 2027-01-01 12:49 named a picture that was never written) and the free seats (`mine_seats`: every 可派舰队, x 170.5 / 249.5 / 328, y 498 / 577 /
  656; the plus 14 px above). Free seats and holders are listed by `back_rows`: the grid's second row and the later ones first, its
  first row last (the user, 2027-01-02: "一般如果是大矿那种5x5的，去第二排以后得"; no reason given, the sentence may be cut off, and
  "last, not never" is my reading until the user says). Only a mine of twenty-five has seats in the first row (a 大型 one of fifteen
  has its first and fifth rows barred), and none was seen from inside: the check plays a page made of the 大型 one's.
  Which holders are fought for is `fought_for` (the user, 2027-01-02: "大矿抢的打是按3排以后"): in a big mine only those from the
  grid's third row on (`FIGHT_ROW`), the holders of the first two rows never ("only" is my reading of 按; no reason given); the rows
  are the page's five with the barred ones counted, so a 大型 mine has its third and fourth rows fought for. A big mine is told by
  the page (`big_mine`), by what is seen and not by what is missing: a free seat or a holder that is known in the grid's outer ring
  (a column or row 1 or 5) is one; without one (they may all be our own army's) the crossed circle of a place that is no seat
  (`barred`, `ZZsSeatBarred` at the place's fixed spot, 14.75 px under a seat's middle: 0.81 to 1.00 where one is on the saved
  pages, 0.21 at most elsewhere) decides: at an end of the second row, a small mine; at neither end and in the first or fifth row,
  a 大型 one; nowhere on the page, nothing is known and the mine is not taken for a big one (the review's point: a circle that is
  not read must not leave a small mine's second row unfought; and a 超大 page, never seen from inside, may bar places). What `open_mine` notes as `held` is what is fought for, so a big mine whose only holders sit in its first two
  rows rests as a full one (log: "A big mine without a free seat: the N held of its first 2 rows are not fought for"). Not seen on
  the phone: the checks play the 大型 page of 2027-01-01 and one made of it with a guard in every free seat.
  `sit`: the seat, the fleet's card; the page closes by itself. The order, `MINE_RANK`
  (the user, 2027-01-01 afternoon: "坐矿工厂优先", "星域币是最高优先级的矿，但是要考虑时间"): a 船坞工坊 first (none stood on the
  battlefield or the open third of 彼岸04区 that day, and nothing tells one yet), then 星域币, 星核, 骰子, any other; a mine gone in
  under `MINE_SHORT` (30 min, my number) comes after every mine that lasts longer; one gone in under 12 min is not worth a 星际指令.
  A mine without a free seat ("如果有人抢，比我船小的直接打"): `mine_holders` (战力: under a seat a guard holds; with the capture's
  colours also the seats of another army's players, `enemy_seats`: the name under such a seat is red, 230/132/121, and its label
  names the army, 铸星 297.76万, not 战力:; some 900 red pixels in the name's line at the seat's fixed place in the grid of five by
  five, `ENEMY_NAME` 100 (the server's mark a name begins with gives 190 alone), the red told by its colours' shares (`ENEMY_RED`),
  so that a page still coming up reads as the full one. A player of our own army has a green name and 本军, our own fleets show N/分钟: neither is a holder. jx,
  2027-01-01 23:36: six seats held by 铸星's players, each smaller than any fleet of ours, passed for nobody to fight. The game
  allows 25 such attacks a day: 今日剩余主动袭击领主舰队次数 24/25 on top of a mine's page; what it says at 0 was not seen), `take_seat` (the seat, the teal 袭击 68 px under it, `seat_button`; then 抢夺采集点, whose 袭击 stands 5 px above a
  ship page's and is read as that one, and on as a ship is fought, `strike`: only on 大胜), `seat_fight` (holder after holder;
  what was found of each is kept with its time, `mine["found"]`: no 大胜 bars that fleet and the smaller ones for `MINE_FULL`, no 袭击
  bars all for as long, a fleet of ours under way bars all for `SEAT_HOLD`; `SEAT_TRIES` without 大胜 and the mine rests; a fleet that
  is not idle in the list is left out like one at a free seat). Free seats are looked for in the whole grid first.
  A cell's 探索 is see-through: over a bright thing (ice in the open cells beside the tapped one, jx 2027-01-02) it scores 0.87 to
  0.90, under a label's 0.9, and "no 探索 came" was logged for taps that brought it. It counts from `EXPLORE_TH` 0.8 on at its
  own place beside the cell (`explore_shown`) and, for everything that asks for a cell's popup (`popup_cell`), in the part of the
  page it can stand in (`EXPLORE_FROM`: x from 150, y from 125; the bar's 探索度 scores 0.75 to 0.79, 远征军's page 0.85 left of
  that part). Of the saved pages without a cell's popup the best scores 0.745 there; a check holds every saved page to that.
  `workshop_first` (the user, 2027-01-01 evening: "如果有工厂，提前排船坐"): also in a round with coins enough, before the blocks and
  the hunt, every idle fleet but `FOG_FLEETS` is offered to a known 船坞工坊 of the own map (`mine_zone(only=WORKSHOP)`: no walk; a
  noted thing without a kind is looked at once, a mine's page closed again with nobody sent; `seat_orders` buys 星际指令 for a seat
  when the coins are not few and the run is no dry one, and "again" has the thing opened anew, once). With every block open the
  run does not end while a 船坞工坊 is known (`workshops`): "nothing is left to send" is said once, and all idle fleets are offered to
  it; a 船坞工坊 is not forgotten after `MINE_KEEP` unseen, only when its mark is not where it stood. Nothing sets the kind "workshop" yet: no 船坞工坊 was
  seen, so the rule waits for its mark and page; a swords thing that is no mine is kept as `zs_not_mine` for that. Offline only so far: the pages are those of the fight by hand of 12-31.
  A gift page that the game puts over the map by itself (jx, 2027-01-02 10:34, 彼岸03区: 恭喜获得 幻想币×140 at a cell's tap; what gives it
  is not known) was no page `plain_map` knew: the map counted as gone, the visit ended with fleets idle, and `POLL` (5 min) passed on the
  main page; four visits in that hour ended so, three without a word in the log. Now `gift_over_map` (a gift page with the bar's 商店 at
  its place, as dark as a gift leaves it, and no 派遣舰队) is closed by `take_gift` wherever the map is read (`plain_map`), a cell
  asked (`read_cell`: looked for before the popup is read, whose 探索 and line are found through the dimming; the same cell is asked
  once more at once) or a fleet sent (`send`: after 探索, which is tapped again, and after the card, where a gift and a thing for sale
  are closed one after the other), its picture kept as `zs_gift`; one that does not go ends that dispatch, not the run. A visit that
  ends because the page is not the plain map says so (`say_covered`, picture `zs_odd`). When 开图 looks slow, count the gaps of five
  minutes in its log and read the line before each. A page's dimming tells what lies over the map: the bar's 商店 is 1.00 of its
  picture on the plain map, 0.40 under a cell's popup, 0.22 under a gift, a bag or a thing for sale, 0.09 under two layers.
  The ice blocks with a frozen ship are 中型星骸 since then (回收进度 3/28, 前往 opens 派遣舰队 at once, "回收中型星骸"; 2 points a
  recovery by the rules): not touched by the script, by the user's word ("不要，打黄船4分，开这个2分，没有意义，开图是为了看到东西不是
  为了积分": the points are the yellow ships', 4 each; fog is opened to see what stands on the map, not for its point). A fleet that cannot be sent (no 能量 line on its card) goes to
  `skip_fleets` and the next one is tried at the same mine; a walk that was cut short is due again in
  five minutes; with the view's origin not known the corner comes first. The own zone first, then the
  others (the user, 2027-01-01: "找矿要先本图，如果没有，看别的图"): `mine_round` = `mine_zone` for the zone
  in hand, then `far_mines` for the fleets still idle: the zones whose map is known (`other_zones`: the
  battlefield first, then numbered zones with a measured grid; a zone never opened is fog all over), each
  opened by `set_zone` + `open_zone`, with an hour asked of a mine (`MINE_FAR_LEFT`: forty minutes of
  flight between zones) and its time read for sure, at most every 20 min (`MINE_FAR_AGAIN`; 5 min after a
  look that got into no zone), and the own zone's map opened again after (its base, mines and walk time
  put back; `self.far` keeps the other zones' mines). Only when the own zone has no more to give
  (`mine_zone` says so: its corner reached, a due walk made to its end, no mine left that could open),
  not in a dry run; each zone's map is put to 50% (`zs_zoom50`) after `open_zone`; a way back that
  fails ends the visit (the round says none with the fleets counted idle). What grows back is shared out by `low_plan` (the user, 2027-01-01: "可以但是只留最小的两条船，你要算个
  动态平衡，太多船留着开图也很浪费"): the count at the page's top left is read (`read_actions`: cyan glyphs
  against `ZZsActionDigits`, a sheet made of seventeen saved pages; its 6 is the 9 turned round, none was
  seen), the mines first for every fleet but the two weakest (`FOG_FLEETS`, the last two of the list), then
  fog by both of those with 8 or more left (`FOG_TWO`), by the weaker one alone with 1 to 7 (the other
  sits in a mine too, and does not take its place when it is away), by none with 0 (`self.short`: the
  next visit 25 min later); a count not read keeps the one. Fleets that found no seat go to
  `skip_fleets` for the visit, so it waits for the fog fleets; `self.astray` (the own map did not come
  back from another zone) stops the sharing. With no block left and few coins the run says the map is
  open once and goes on for the mines; with coins enough it ends as before. No ship is hunted with few
  coins. Seen by hand on jx that night: the popup, both pages, one fleet sat. The
  script's own mining ran on the phone at 05:10 that day (coins 1004 read, the walk, fleet 5 sat in the
  中型 mine; fleet 1 fought a 远航哨舰 in the same test); the other zones' turn has not run there yet.
- The routine's base step on a map at 100% (jx 2027-01-01 00:32, after the 00:00 restart: a game
  started anew shows 100%): 前往据点 brings the base to the middle at any zoom and the tap there opens
  its popup, but 查看 stands at (392, 395), not (424.5, 426.25): "The popup of our army's base did not
  open in the map's middle", starbase NOT DONE. `zs_to_base` now sets 50% first (`zs_zoom50`,
  `zoom50_chosen` moved from StarMap to DailyTasks: the chosen zoom by the purple under its words, on
  the plain map page only); a zoom that does not change is said and the way tried as the map is.
- The world boss comes late now and then: its page said 没有任何威胁 at 19:00:39, 19:00:47 and 19:01:23
  (jx, 12-15, 12-17, 12-31), the timed run ended with exit 0 and the evening's fight was not made (on
  12-31 it was made by hand at 19:11). In the first quarter of an hour of its hours (`hours_begun`:
  `WorldBoss.HOURS` by Beijing's clock, UTC+8 whatever the zone; `ABSENT_LATE`) the run now goes home,
  naps 60 s and opens the page again, ten times at most (`ABSENT_LOOKS`); later the page means a boss
  that is gone, and the run ends as it did. The 星友圈's boss has no hours and is not waited for.
- 骇客任务 (猜引力签) on the phone (jx 12-31 18:35, the first one met): running.py's taps beside the
  dice button land on the frames of the lower two tags; one tag taken wrong leaves the page as it
  is, and the timed 燃料补给 failed with "Could not get back to the main page". The four tags'
  labels are at fixed offsets from the page's words (`WB["guess_tags"]`), tapped one a look; the
  card of what was won closes by its 点击任意处关闭. Only over a board seen to be the main page's
  (`ground`): a run that starts on that page, which covers the board whole, taps nothing.
- The day's trade in our army's base (the user, 2026-12-31: 星港合金 from opening the map becomes 星港券 at
  资源库, and 星港券 become 幻想币 in the base's shop, 300 a day): `zs_base_trade`, made by the base visit
  after the 报到 while the fleet is inside. 资源库 is the building at the lower left of the base's page as
  it opens (133, 578: its upper part shows above 停机区); its first tile's 提交 -> 提交物资 -> 最大 -> 提交,
  the dialog closing by itself with a toast (星港券 +N). A dialog that stood open for minutes takes no
  提交 (确认内容已变化，请重新预览): close and open it again. A hand tap by `adb shell input tap` showed
  nothing of that toast; the scripts' own tap, with screenshots at once, did. 据点商店 (133, 322): the tile
  幻想币x100 by its name (goods change places), its price bar -> 购买确认 -> 最大 -> the price button;
  个人已购满 on the bar afterwards. Seen on jx by hand: one piece handed in, the shop's dialog opened on
  another item and closed (幻想币 was bought out by the user that day): the purchase itself, and what it
  shows (a gift page is assumed), have not run yet. Only 星港合金 is handed in, only 幻想币 bought.
- With our own base in another zone (jx: 彼岸06区 since 2026-12-31) the way to our army's base changes: 前往据点
  is on our army's page only while the map shows the battlefield (from 06's map the page has no such
  button: `zs_battlefield` opens the battlefield by the galaxy's page first), and a fleet is forty
  minutes on its way (跨区域前往中 in the bar; 3 minutes from a base in the battlefield). The routine's
  step waits until 50 minutes after the fleet went (20 from its own start until 2027-01-02); 开图 makes the same visit between its dispatches without waiting
  (`StarMap.base_turn`: sends a fleet on a day whose 报到 is still to make, and when a fleet it noted
  shows 据点中, goes in, reports and sends it home; the note is `base_sent` in daily_tasks.json). A fleet
  on its way between two zones is drawn on the galaxy's page, on the islands it leaves and comes to: a
  tap on the island's middle opened its popup (加速, 返航) in place of the zone, no way home knew it,
  and 开图 ended twice ("彼岸06区 did not open", "Could not get back to the main page"). Islands are
  tapped on their side away from the page's middle now, a dimmed galaxy page is closed by a tap on
  its empty part (330, 590), and the next place of the island is tried (`zs_island`, `island_spots`).
- Our army's base (据点, the new 星际探险; jx's army is 归帆, its base at x7080,y8576 of 彼岸争夺战场, four
  cells wide): its buildings (商店, 委托站, 指挥所, 资源库, 军事基地) take a tap only while a fleet of ours is
  inside (查看 without one shows the page, and the taps do nothing). The way in at fixed places: the army's
  button at the map page's left side (38, 205) -> 前往据点 (407, 298), which closes that page and brings the
  base to the map's middle -> the base (248, 436) -> its popup's 查看 (424.5, 426.25; 前往 under it opens the
  list of fleets at once) -> the base's page: 派遣舰队 at its foot (248.75, 847.25), which is 返航 while a
  fleet of ours is inside; the list's cards are 13.9 px lower than those of the map's list. A fleet sent
  there costs one 星际指令 and took 3 minutes from jx's base; the bar on top then shows 据点中 under it
  and it stays until 返航 -> 确认 (free). 指挥所 (265, 492 on the page as it opens) -> 报到 (351.75, 241.5):
  幻想币 x160 and 星港券 x480 once a day, 今日已报到 in its place afterwards. `step_starbase` of the daily
  routine does this (2026-12-31); it buys no 星际指令. Run by hand on jx once (15:22-15:31 Beijing), the
  script itself not yet: watch its first run for the base's popup at its place (BASE_VIEW_SLACK) and
  the wait for 据点中. What else the base holds is in cloudphone/STAR_POINTS.md.
- The game's own dice run (自动投掷中) is started by a long press on the dice button (1.5 s;
  `AdbDevice.drag` from a point to itself) and ended by a tap on the board, on its text or on
  a button (a tap on the decoration beside the board does nothing); some moments of a throw
  take no tap, one in two was lost. Scripts end it by taps on the main page's corner button
  they press next (`ZoneExplore.stop_dice_run`: 星际探险, 星际玩法), never on the text or the
  board: when the dice run out, the 更多骰子 popup opens there, 购买 34 px from the text's
  centre, while the corners are outside it. The run visits other planets by itself (拜访: a
  page with 回家, 奖励 x5 and its own dice button): no script taps there, 回家 asks whether to
  end the visit early (取消 keeps it). The boss fights and the daily routine wait for a visit,
  30 min a run at most, and start a dice run that they ended (or that was on during the visit:
  the game ends it with the visit) again when their work is done, by a press of 1.5 s on the
  dice button (`WorldBoss.reach_main`, `wait_visit`, `resume_dice`; the user: "打完恢复骰子"). In
  a timed slot only the last such task presses: the supervisor names the next task's script in
  `IP_SLOT_NEXT`, and the dice run that is owed goes on to it (and to a start after an error)
  by a mark, `/tmp/ip_dice_run.json` inside the Alpine, good for 5 min;
  打死他, 重启游戏 and the zone scripts do not start it again. When a test on the user's phone is over and they roll dice in between, start the
  run again where it was: the main page ("<" at the bottom left of the map), or the visit.
