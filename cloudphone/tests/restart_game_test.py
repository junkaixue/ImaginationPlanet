"""restart_game.py's care for the user's dice run and the order of what it sends, without a device:
the pages are told to it one look after the other, and the device only writes down its commands.

    myenv/bin/python cloudphone/tests/restart_game_test.py"""
import os
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
sys.path.insert(0, ROOT)
import click
import restart_game as rg

rg.time.sleep = lambda seconds: None        # (the waits between looks)
rg.VISIT_WAIT = 0.3                         # (seconds: a page that stays is looked at for so long)
MARK = [False]
rg.dice_mark = lambda: MARK[0]              # (the mark of the task before: none, unless a check sets it)


class Device:
    """Stands for the device: what its shell was asked, in order. `fail`: a command with this
    word in it does not get through (adb)."""
    ref_sft = 2

    def __init__(self, fail=None):
        self.cmds, self.fail = [], fail

    def shell(self, cmd, timeout=30):
        self.cmds.append(cmd)
        if self.fail and self.fail in cmd:
            return None
        return f"  mCurrentFocus=Window{{1a2b u0 {rg.GAME}/org.cocos2dx.javascript.AppActivity}}" if "dumpsys" in cmd else ""


class Restart(rg.GameRestart):
    """GameRestart on pages that are told: "visit" (the dice run on another planet), "auto" (the
    dice run on the main page), "rest" (the main page, dice at rest); the last one stays."""
    def __init__(self, pages, dry=False):
        self.pages, self.dry_run, self.stop_requested = list(pages), dry, False
        self.stops = self.looks = 0
        self.owed = self.resumed = self.handed = False
        self.dice_was_on, self.deferred = False, None

    def owe_dice(self):
        self.owed = self.dice_was_on = True

    def resume_dice(self, defer=True):
        self.resumed, self.deferred, self.dice_was_on = self.owed, defer, False

    def hand_on_dice(self):
        self.handed = True

    def invalidate_shot(self):
        pass

    def shot(self):
        self.looks += 1
        return None, self.pages.pop(0) if len(self.pages) > 1 else self.pages[0]

    def maintenance(self, gs):
        return gs in ("down", "down_rest")  # (the server's maintenance notice: over a visit, over the main page at rest)

    def dice_under(self, gs):
        return gs == "down"

    def visiting(self, gs):
        return gs in ("visit", "visit_auto", "down")    # ("visit_auto": a visit with 自动投掷中 on it)

    def visible(self, key, gs, th=None):
        return {"ZAutoThrowing": gs in ("auto", "visit_auto"), "ZMoreDice": False, "ZWbPlay": gs in ("auto", "rest"),
                "ZStarExplore": gs == "rest"}[key]

    def stop_dice_run(self, key):
        self.stops += 1
        self.owe_dice()                     # (WorldBoss's does, for a run that it ended)
        return False                        # (what it says is not gone by: the next look is)

    def pass_login(self):
        return True

    def save_debug(self, name):
        pass


fails = []


def check(what, got, want):
    good = got == want
    if not good:
        fails.append(what)
    print(("ok   " if good else "FAIL ") + what + ("" if good else f": {got!r}, not {want!r}"), flush=True)


def run(pages, dry=False, fail=None):
    """(the exit status, the commands that end and start the game, the stops of a dice run)"""
    click._device = device = Device(fail)
    task = Restart(pages, dry)
    status = task.run()
    return status, [c.split()[0] + " " + c.split()[1] for c in device.cmds if "dumpsys" not in c], task.stops


END, START = "am force-stop", "monkey -p"
check("the dice at rest on the main page: the game is ended, then started; exit 0", run(["rest"]), (0, [END, START], 0))
check("a visit of the dice run is waited for, then the game is ended", run(["visit", "visit", "rest"]), (0, [END, START], 0))
check("a dice run on the main page is stopped first, and seen to have stopped", run(["auto", "rest"]), (0, [END, START], 1))
check("a visit that began as the run was being stopped is waited for", run(["auto", "visit", "rest"]), (0, [END, START], 1))
status, cmds, stops = run(["auto"])
check("a dice run that does not stop: the game is not ended; exit 1", (status, cmds, stops > 1), (1, [], True))
check("a visit that does not end: the game is not ended; exit 1", run(["visit"]), (1, [], 0))
check("a dry run stops no dice run and ends no game", run(["auto"], dry=True), (0, [], 0))
check("a dry run on a page at rest ends no game", run(["rest"], dry=True), (0, [], 0))
check("the server's maintenance notice over a visit: the game is ended and started at once (there is no visit to wait for)",
      run(["down", "rest"]), (0, [END, START], 0))
check("the game is not started when ending it did not get through (adb); exit 1", run(["rest"], fail="force-stop"), (1, [END], 0))
def dice(pages, dry=False, fail=None):
    """(a dice run was kept as owed, it was started again by this script's own end, the mark was
    dealt with, the start was left to the slot's next task where that is one that does it)"""
    click._device = Device(fail)
    task = Restart(pages, dry)
    task.run()
    return task.owed, task.resumed, task.handed, task.deferred


check("a dice run that was on (stopped for the restart) is owed, and started again on the new game's main page "
      "(or left to the slot's next task: resume_dice's own rule)", dice(["auto", "rest"]), (True, True, True, True))
check("... also one that was on during a visit that was waited for; a visit without it owes nothing",
      (rg.GameRestart.resumes, dice(["visit_auto", "visit_auto", "rest"]), dice(["visit", "rest"])),
      (True, (True, True, True, True), (False, False, True, True)))
check("... dice at rest before the restart: nothing is owed", dice(["rest"])[0], False)
check("... a game that could not be ended: the dice run is started again by this run itself, whatever follows",
      dice(["auto", "rest"], fail="force-stop"), (True, True, True, False))
check("... a dice run that would not stop: the same", dice(["auto"]), (True, True, True, False))
MARK[0] = True
check("... a dice run that the slot's task before this one left to be started: taken over, and started after the restart",
      dice(["rest"]), (True, True, True, True))
MARK[0] = False
check("... the maintenance notice over a visit: the dice run was on, and is started again on the new game; over a page at rest nothing is owed",
      (dice(["down", "rest"])[:2], dice(["down_rest", "rest"])[:2]), ((True, True), (False, False)))
check("... a new game that shows the notice too: the maintenance is not over, exit 1 at once", run(["down", "down_rest"])[0], 1)
check("... a dry run owes nothing", dice(["auto"], dry=True)[:2], (False, False))
print("FAILED: " + "; ".join(fails) if fails else "all passed", flush=True)
sys.exit(1 if fails else 0)
