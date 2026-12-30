"""重启游戏: the game ended and started anew on an Android device over adb, `restart_game.py --adb
SERIAL`, the script behind the 重启游戏 entry of the cloud phone's panel (cloudphone/).

The game's day turns at 0:00 Beijing time, but a game that was open then goes on with the day
before: what a day hands out anew comes with the game's next start (the user's word). So this is
a task of its own, to be started by hand or by a timed slot ahead of the day's routine (the
supervisor's schedule): `am force-stop`, the launcher's start, then the pages before the main
screen (ZoneExplore.pass_login: the notice, 开始游戏, the loading, the event banner). It ends on
the game's main page with exit status 0, else 1.

The game's own dice run is the user's. While it is visiting another planet (拜访) the game is not
ended: the visit is waited for (VISIT_WAIT), and with a visit still on after that nothing is done.
A run on the main page is stopped first (taps on 星际玩法, see stop_dice_run), so that no visit
begins while the game is being ended; the game is ended only once a look shows no run.
"""
import argparse
import signal
import sys
import time

from adb_device import AdbLost
from click import current_device
from log_helper import log
from world_boss import WorldBoss, dice_mark
from zone_explore import PlayedElsewhere

GAME = "com.tfgame.planet"
VISIT_WAIT = 600            # seconds a visit of the dice run is waited for before the game is ended
FRONT_WAIT = 60             # seconds the game's window gets to come to the front after its start
START_FIRST = 90            # seconds the first page of a game just started is waited for (pass_login),
START_TIMEOUT = 300         # ... and all of it, to the main page
SETTLE = 2.0                # seconds between the end of the game and its start
BEIJING = 8 * 3600          # the game's clock: UTC+8


def game_started(device):
    """When the game's process began (epoch seconds), or None: the game does not run, or the
    device does not tell. From /proc: the process's start in ticks since the boot (the 22nd
    field of its stat; Android's tick is 1/100 s) and the time since the boot."""
    out = device.shell(f"p=$(pidof {GAME} | cut -d' ' -f1) && cat /proc/$p/stat /proc/uptime")
    try:
        stat, uptime = out.strip().splitlines()[-2:]
        ticks = int(stat.rsplit(")", 1)[1].split()[19])     # (after the name, which may hold blanks)
        return time.time() - (float(uptime.split()[0]) - ticks / 100.0)
    except (AttributeError, ValueError, IndexError):
        return None


def before_today(device, now=None):
    """The game runs since before the game's day began (0:00 Beijing time): since when, as
    "MM-DD HH:MM" by Beijing's clock; None when it was started today, or when that is not
    told. Such a game still shows the day before (see the head of this file)."""
    started = game_started(device)
    now = time.time() if now is None else now
    if started is None or started >= (int(now) + BEIJING) // 86400 * 86400 - BEIJING:
        return None
    return time.strftime("%m-%d %H:%M", time.gmtime(started + BEIJING))


class GameRestart(WorldBoss):
    # The dice run that was on before the game was ended is the user's as after any task (their
    # rule: "打完恢复骰子"; 2026-12-30: "失败为什么骰子停止了", the night's slot 重启游戏 -> 每日任务 left the
    # dice at rest every night): it is kept as owed, and started again on the new game's main
    # page, by this script when it runs alone, else by the slot's next task when that is done
    # (resume_dice, hand_on_dice: the routine reads the mark as it begins). A run of this script
    # that does not come to its end (the dice run would not stop, the game could not be ended,
    # its main page did not come) starts it again itself, whatever follows: the routine does not
    # run on a game that was not started anew, and would never read the mark.
    resumes = True

    def at_rest(self):
        """Nothing of the user's is cut by ending the game now: no visit of the dice run is on
        (one is waited for) and no dice run on the main page (one is stopped, and seen to have
        stopped). False when that did not come about in VISIT_WAIT, or on a stop: the game is
        not ended then."""
        end = time.monotonic() + VISIT_WAIT
        said = False
        why = "a visit is still on"
        while not self.stop_requested:
            self.invalidate_shot()
            gs = self.shot()[1]
            if self.maintenance(gs):
                log("服务器维护中 is on the screen: the game as it stands is dead, nothing of the user's is cut by ending it")
                if self.dice_under(gs) and not self.dry_run:
                    self.owe_dice()         # (a dice run was on when it came: started again on the new game)
                return True
            if self.visiting(gs):
                why, wait = "a visit is still on", 5.0
                if self.visible("ZAutoThrowing", gs) and not self.visible("ZMoreDice", gs) and not self.dry_run:
                    self.owe_dice()         # (the game ends the dice run with the visit)
                if not said:
                    log(f"The dice run is visiting another planet: the game is ended once the visit is over "
                        f"(waiting up to {VISIT_WAIT // 60} min)")
                    said = True
            elif self.visible("ZAutoThrowing", gs) and not self.visible("ZMoreDice", gs):
                # (the dice are being thrown: on the main page the run is stopped; the next look tells
                # whether it did stop, or whether a visit began meanwhile)
                if self.dry_run:
                    log("[DRY] the dice run would be stopped here")
                    return True
                why, wait = "the dice run did not stop", 1.0
                if self.visible("ZWbPlay", gs):
                    self.stop_dice_run("ZWbPlay")   # (WorldBoss's: a run that it ended is kept as owed, one that
                                                    # ran out of dice by itself is not)
            else:
                return True
            if time.monotonic() >= end:
                log(f"After {VISIT_WAIT // 60} min {why}: the game is not restarted (the user's dice run is not "
                    f"cut off); start 重启游戏 again once the dice are at rest on the main page")
                return False
            time.sleep(wait)
        return False

    def in_front(self):
        out = current_device().shell("dumpsys window | grep mCurrentFocus")
        return out is not None and GAME in out

    def to_main(self):
        """The game was started: its window, then its pages up to the main one. True when the
        main page shows."""
        end = time.monotonic() + START_TIMEOUT
        front_by = time.monotonic() + FRONT_WAIT
        front = False
        while time.monotonic() < end and not self.stop_requested:
            if not front:
                front = self.in_front()
                if not front:
                    if time.monotonic() >= front_by:
                        log(f"The game's window did not come to the front in {FRONT_WAIT} s")
                        return False
                    time.sleep(2)
                    continue
            try:
                self.invalidate_shot()
                if self.maintenance(self.shot()[1]):
                    log("服务器维护中: the new game shows the server's notice too; the maintenance is not over")
                    return False
                self.login_due = time.monotonic() + min(START_FIRST, max(1.0, end - time.monotonic()))
                if self.pass_login():
                    return True
                self.invalidate_shot()
                gs = self.shot()[1]
                if self.visible("ZStarExplore", gs) or self.visible("ZWbPlay", gs):
                    log("The game is on its main page (none of the login pages came)")
                    return True
            except PlayedElsewhere:
                # (the account was logged in on another device meanwhile: 确定, and its pages again)
                if not self.answer_elsewhere():
                    return False
            except AdbLost as e:
                log(f"adb: a tap may not have reached the device ({e}); looking again")
            time.sleep(2)
        return False

    def run(self):
        status = 1
        try:
            status = self.restart()
            return status
        finally:
            try:
                if status != 0 and self.dice_was_on and not self.dry_run and not self.stop_requested:
                    log("重启游戏 did not come to its end: the dice run that was stopped for it is started again")
                    self.resume_dice(defer=False)
            finally:
                self.hand_on_dice()         # (a dice run that is still owed: the next task's)

    def restart(self):
        signal.signal(signal.SIGTERM, self.on_term)
        if dice_mark() and not self.dry_run:
            self.owe_dice()                 # (the slot's task before this one left a dice run to be started again)
        if not self.at_rest():
            return 1
        if self.dry_run:
            log("[DRY] the game would be ended and started anew here")
            return 0
        device = current_device()
        log(f"Ending the game ({GAME})")
        if device.shell(f"am force-stop {GAME}") is None:
            log("The game could not be ended (adb): nothing is started")
            return 1
        time.sleep(SETTLE)
        log("Starting the game")
        if device.shell(f"monkey -p {GAME} -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1") is None:
            log("The game's start may not have reached the device (adb); its window is looked for all the same")
        if self.to_main():
            log("重启游戏: the game is on its main page again")
            self.resume_dice()              # (the dice run that was on before: now, or after the slot's next task)
            return 0
        log("重启游戏: the main page did not come" + (" (a stop)" if self.stop_requested else f" in {START_TIMEOUT} s"))
        self.save_debug("not_main")
        return 1


def main(args):
    import os
    import world_boss
    from adb_device import AdbDevice
    from click import use_device
    from common import single_find_map
    if args.debug_shots:
        world_boss.DEBUG_DIR = os.path.join(os.path.dirname(single_find_map["ZBase"]), "debug")
        os.makedirs(world_boss.DEBUG_DIR, exist_ok=True)
    device = AdbDevice(args.adb)
    use_device(device)                      # before the class: it keeps pyautogui.screenshot
    time.sleep(args.delay)
    task = GameRestart(dry_run=args.dry)
    try:
        status = task.run()
    finally:
        device.show_overlay()               # (the panel app's bubble: back at once, not when its hide runs out)
    return 143 if task.stop_requested else status   # (ended by a SIGTERM, as a kill would)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="重启游戏: end the game and start it anew, up to its main page "
                                                 "(the day's refresh after 0:00 Beijing time needs it)")
    parser.add_argument("--adb", metavar="SERIAL",
                        help="the Android device, e.g. 127.0.0.1:5555 inside the cloud phone")
    parser.add_argument("--delay", type=int, default=0, help="seconds to wait before starting")
    parser.add_argument("--dry", action="store_true",
                        help="wait for a visit as usual, then say what would be done: no dice run is stopped, "
                             "the game is not ended")
    parser.add_argument("--debug-shots", action="store_true", help="save pages to pics/<platform>/zone/debug/")
    args = parser.parse_args()
    if not args.adb:
        parser.error("--adb SERIAL is needed (the script runs on a device)")
    sys.exit(main(args))
