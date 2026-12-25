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

    def invalidate_shot(self):
        pass

    def shot(self):
        self.looks += 1
        return None, self.pages.pop(0) if len(self.pages) > 1 else self.pages[0]

    def visiting(self, gs):
        return gs == "visit"

    def visible(self, key, gs, th=None):
        return {"ZAutoThrowing": gs == "auto", "ZMoreDice": False, "ZWbPlay": gs in ("auto", "rest"),
                "ZStarExplore": gs == "rest"}[key]

    def stop_dice_run(self, key):
        self.stops += 1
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
check("the game is not started when ending it did not get through (adb); exit 1", run(["rest"], fail="force-stop"), (1, [END], 0))
print("FAILED: " + "; ".join(fails) if fails else "all passed", flush=True)
sys.exit(1 if fails else 0)
