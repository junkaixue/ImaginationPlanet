"""The supervisor's rule for scripts that are not restarted (a dry run, the day's routine: started
by the user and by nothing else) and its timed slots (schedule.json: tasks one after the other,
what ran before comes back), tested on a home folder of its own: no game, no adb, other
ports, so it can run beside a supervisor at work.

    on the Mac     myenv/bin/python cloudphone/tests/supervisor_test.py cloudphone/phone/supervisor.py
    on the phone   adb push both files to /data/local/tmp/ip/tmp, then
                   cloudphone/cp.sh sh "cd /ip/tmp && python3 supervisor_test.py /ip/tmp/supervisor.py"

It loads supervisor.py with HOME (and PORT) replaced, starts scripts that only sleep, and looks
at what state.json keeps and at what reexec (an update) and main's startup (a supervisor started
again) bring back. With `serve HOME PORT` after the path it is its own second process, for main."""
import importlib.util, json, os, shutil, signal, subprocess, sys, tempfile, time, types, urllib.request

SRC = sys.argv[1]


def load(home, port=None):
    src = open(SRC, encoding="utf-8").read()
    assert src.count('HOME = "/ip"') == 1
    src = src.replace('HOME = "/ip"', f"HOME = {home!r}")
    if port:
        assert src.count("PORT = 8765") == 1
        src = src.replace("PORT = 8765", f"PORT = {port}")
    mod = types.ModuleType("supervisor_under_test")
    mod.__file__ = SRC
    exec(compile(src, SRC, "exec"), mod.__dict__)
    mod.connect_adb = lambda: True
    mod.Supervisor.ensure_game = lambda self: None
    mod.RESTART_WAIT = 1
    return mod


def make_home():
    home = tempfile.mkdtemp(prefix="suptest.")
    os.makedirs(f"{home}/app")
    open(f"{home}/app/loop.py", "w").write(
        "import signal, sys, time\nsignal.signal(signal.SIGTERM, lambda *a: sys.exit(143))\ntime.sleep(600)\n")
    open(f"{home}/app/quick.py", "w").write(
        "import os, time\nopen('next.log', 'a').write(os.environ.get('IP_SLOT_NEXT', '-') + '\\n')\ntime.sleep(1.5)\n")
    open(f"{home}/app/fail.py", "w").write("import sys, time\ntime.sleep(0.5)\nsys.exit(1)\n")
    json.dump([{"group": "t", "id": "qe", "name": "quick, every half hour", "args": ["quick.py"], "restart": False, "every": 30},
               {"group": "t", "id": "qf", "name": "fails, every half hour", "args": ["fail.py"], "restart": False, "every": 30},
               {"group": "t", "id": "loop", "name": "loop", "args": ["loop.py"]},
               {"group": "t", "id": "loop2", "name": "loop two", "args": ["loop.py"]},
               {"group": "t", "id": "once", "name": "once", "args": ["loop.py"], "restart": False},
               {"group": "t", "id": "dry", "name": "dry", "args": ["loop.py", "--dry"]},
               {"group": "t", "id": "q1", "name": "quick one", "args": ["quick.py"], "restart": False},
               {"group": "t", "id": "q2", "name": "quick two", "args": ["quick.py"]}],
              open(f"{home}/scripts.json", "w"))
    return home


if len(sys.argv) > 2 and sys.argv[2] == "serve":
    mod = load(sys.argv[3], int(sys.argv[4]))
    mod.main()
    sys.exit(0)

fails = []
def check(what, ok):
    print(("ok   " if ok else "FAIL ") + what, flush=True)
    if not ok:
        fails.append(what)

home = make_home()
mod = load(home)
SUP = mod.SUP

# the panel app a phone installs: the checkout's, or its own where it has one (HOME/own/panel.apk), which an
# update then leaves alone whatever the checkout's has become
os.makedirs(f"{home}/app/cloudphone/app")
open(mod.PANEL_APK, "w").write("the repo's panel app")
sent = []
real_adb, mod.adb = mod.adb, lambda *args, timeout=None: sent.append(args) or ""
check("without an app of its own a phone installs the checkout's panel app", mod.Supervisor.panel_apk() == mod.PANEL_APK)
SUP.install_panel()
check("... and notes that one as installed",
      ("install", "-r", "-g", mod.PANEL_APK) in sent and SUP.read(mod.PANEL_SHA) == mod.sha1(mod.PANEL_APK))
os.makedirs(f"{home}/own")
open(mod.OWN_PANEL, "w").write("this phone's own panel app")
sent.clear()
check("a phone with an app of its own installs that one", mod.Supervisor.panel_apk() == mod.OWN_PANEL)
SUP.install_panel()
check("... notes it as installed, and never sends the checkout's",
      ("install", "-r", "-g", mod.OWN_PANEL) in sent and not any(mod.PANEL_APK in a for a in sent)
      and SUP.read(mod.PANEL_SHA) == mod.sha1(mod.OWN_PANEL))
open(mod.PANEL_APK, "w").write("the repo's panel app, changed by a later commit")
check("... and a changed app in the checkout is nothing to install there",
      mod.sha1(mod.Supervisor.panel_apk()) == SUP.read(mod.PANEL_SHA))
os.remove(mod.OWN_PANEL)
check("with its own app gone the checkout's is the one again, and is seen as not installed",
      mod.Supervisor.panel_apk() == mod.PANEL_APK and mod.sha1(mod.PANEL_APK) != SUP.read(mod.PANEL_SHA))
mod.adb = real_adb
shutil.rmtree(f"{home}/own"); shutil.rmtree(f"{home}/app/cloudphone"); os.remove(mod.PANEL_SHA)
SUP.panel_note = None
pid = lambda: SUP.proc.pid if SUP.proc is not None and SUP.proc.poll() is None else None
try:
    # 1. what is remembered
    check("a script that restarts starts", SUP.start("loop") == "ok")
    check("... and is remembered (state.json, /status wanted)", SUP.saved_running() == "loop" and SUP.status()["wanted"] == "loop")
    check("a script that is not restarted starts", SUP.start("once") == "ok" and SUP.status()["running"] == "once")
    check("... and is not remembered, nor is the one before it", SUP.saved_running() is None and SUP.status()["wanted"] is None)
    check("a dry run starts and is not remembered", SUP.start("dry") == "ok" and SUP.status()["running"] == "dry"
          and SUP.saved_running() is None)
    # 2. an update without a new supervisor.py (reexec with a file that does not load)
    SUP.load_check = lambda new: (False, "test")
    SUP.start("once")
    before = pid()
    SUP.reexec(restart=True)
    check("an update leaves a running script that is not restarted as it is", pid() == before and SUP.status()["running"] == "once")
    SUP.start("loop")
    before = pid()
    SUP.reexec(restart=True)
    check("an update starts a running script that restarts again", pid() not in (None, before) and SUP.status()["running"] == "loop"
          and SUP.saved_running() == "loop")
    # 3. a hand-over to a new supervisor.py that fails: this one goes on
    SUP.load_check = lambda new: (True, "")
    def no_hand_over():
        raise RuntimeError("test: no hand-over")
    SUP.hand_over = no_hand_over
    before = pid()
    SUP.reexec(restart=True)
    check("a failed hand-over brings a script that restarts back", pid() not in (None, before) and SUP.status()["running"] == "loop")
    SUP.start("once")
    SUP.reexec(restart=True)
    check("a failed hand-over does not bring a script that is not restarted back", pid() is None and SUP.status()["running"] is None
          and SUP.saved_running() is None)
    # 4. a manual stop, and a start by hand afterwards
    SUP.start("once"); SUP.stop()
    check("stop ends it", pid() is None and SUP.saved_running() is None)
    SUP.stop()

    # 5. timed slots
    BJ = 8 * 3600
    hhmm = lambda ago=0: time.strftime("%H:%M", time.gmtime(time.time() - ago + BJ))
    sched = lambda: json.load(open(f"{home}/schedule.json"))
    running = lambda: SUP.status()["running"]
    def until(cond, seconds=20):
        end = time.time() + seconds
        while time.time() < end:
            if cond():
                return True
            time.sleep(0.2)
        return cond()
    def due_now(tasks, ago=0):
        """A slot at the minute `ago` s back that was not dealt with: its id."""
        assert SUP.schedule_edit("save", None, hhmm(ago), tasks) == "ok"
        data = sched()
        data["slots"][-1]["fired"] = 0
        json.dump(data, open(f"{home}/schedule.json", "w"))
        return data["slots"][-1]["id"]
    def clear():
        SUP.stop()
        for x in sched()["slots"]:
            SUP.schedule_edit("delete", x["id"])

    check("a time of day is read (0:05, 23:59; not 24:00, 7:5, text)",
          [SUP.clock(t) for t in ("0:05", "23:59", "24:00", "7:5", "noon", None)] == [300, 86340, None, None, None, None])
    noon = 1798214400 - 1798214400 % 86400 + 4 * 3600      # 12:00 in Beijing of some day
    check("the newest time a slot was due: today's once it has come, else yesterday's",
          SUP.newest(12 * 3600, noon) == noon and SUP.newest(12 * 3600, noon - 1) == noon - 86400
          and SUP.newest(300, noon) == noon - 12 * 3600 + 300 and SUP.newest(23 * 3600, noon) == noon - 13 * 3600)
    check("a slot is refused without a time, without tasks, with a script that is not in the list",
          SUP.schedule_edit("save", None, "25:00", "q1") != "ok" and SUP.schedule_edit("save", None, "0:05", "") != "ok"
          and SUP.schedule_edit("save", None, "0:05", "q1,nope") != "ok" and not os.path.exists(f"{home}/schedule.json"))
    check("a slot is saved (0:05 as 00:05), listed with its tasks' names, switched off and on, changed, deleted",
          SUP.schedule_edit("save", None, "0:05", "q1,loop") == "ok"
          and [(x["time"], x["tasks"], x["names"], x["on"]) for x in SUP.schedule_view()["slots"]]
          == [("00:05", ["q1", "loop"], ["quick one", "loop"], True)]
          and SUP.schedule_edit("on", 1, on="0") == "ok" and SUP.schedule_view()["slots"][0]["on"] is False
          and SUP.schedule_edit("save", 1, "13:30", "q2", "1") == "ok"
          and [(x["id"], x["time"], x["tasks"], x["on"]) for x in SUP.schedule_view()["slots"]] == [(1, "13:30", ["q2"], True)]
          and SUP.schedule_edit("delete", 9) != "ok" and SUP.schedule_edit("delete", 1) == "ok"
          and SUP.schedule_view()["slots"] == [])
    # the days of the week a slot runs on (Beijing's calendar; 1 = Monday)
    import calendar
    sunday = calendar.timegm((2026, 12, 26, 16, 0, 0))     # 0:00 on Sunday 2026-12-27 in Beijing
    check("the day of the week by Beijing's calendar (a Sunday from 0:00 to 23:59, then Monday)",
          [SUP.weekday(sunday + d) for d in (0, 86399, 86400, -1, 3 * 86400)] == [7, 7, 1, 6, 3])
    check("days are read (2,3 sorted, all and all seven as every day; not 0, 8, text, a hole)",
          [SUP.days_of(t) for t in ("2,3,4,5,6,7", "7,1,1", "all", "", "1,2,3,4,5,6,7", "0", "8", "x", "1,,2")]
          == [[2, 3, 4, 5, 6, 7], [1, 7], [], [], [], None, None, None, None])
    check("a slot's days: saved with it, kept by a save without them, changed alone, refused when they are not days",
          SUP.schedule_edit("save", None, "0:05", "q1", None, "2,3,4,5,6,7") == "ok"
          and SUP.schedule_view()["slots"][0]["days"] == [2, 3, 4, 5, 6, 7]
          and SUP.schedule_edit("save", sched()["slots"][0]["id"], "0:10", "q2") == "ok"
          and [(x["time"], x["days"]) for x in SUP.schedule_view()["slots"]] == [("00:10", [2, 3, 4, 5, 6, 7])]
          and SUP.schedule_edit("days", sched()["slots"][0]["id"], days="9") != "ok"
          and SUP.schedule_edit("days", sched()["slots"][0]["id"]) != "ok"
          and SUP.schedule_view()["slots"][0]["days"] == [2, 3, 4, 5, 6, 7]
          and SUP.schedule_edit("days", sched()["slots"][0]["id"], days="1,5") == "ok"
          and SUP.schedule_view()["slots"][0]["days"] == [1, 5] and sched()["slots"][0]["days"] == [1, 5]
          and SUP.schedule_edit("days", sched()["slots"][0]["id"], days="all") == "ok"
          and SUP.schedule_view()["slots"][0]["days"] == [] and "days" not in sched()["slots"][0])
    clear()
    sid = due_now("q1", 60)
    today = SUP.weekday(SUP.newest(SUP.clock(hhmm(60)), time.time()))
    def with_days(days):
        data = sched()
        data["slots"][-1].update(days=days, fired=0)
        json.dump(data, open(f"{home}/schedule.json", "w"))
    with_days([d for d in range(1, 8) if d != today])
    other = SUP.due_slot()
    with_days([today])
    mine = SUP.due_slot()
    with_days("monday")                                     # (a file written by hand: not days, so every day)
    odd = SUP.due_slot()
    check("a slot is due on its days only (not on a day it leaves out; days that are no list: every day)",
          other is None and mine is not None and mine["id"] == sid and odd is not None and "days" not in odd)
    clear()
    SUP.schedule_edit("save", None, hhmm(60), "q1")
    SUP.schedule_tick()
    check("a slot saved after its time of today has passed does not run today", running() is None and SUP.chain is None)
    clear()

    SUP.start("loop")
    open(f"{home}/app/next.log", "w").close()
    due_now("q1,q2")
    SUP.schedule_tick()
    check("a slot that is due stops the script that restarts and starts its first task",
          running() == "q1" and SUP.status()["slot"] == {"time": hhmm(), "task": 1, "of": 2, "back": "loop"}
          and json.load(open(f"{home}/state.json")) == {"running": "loop"})
    check("... then its second, with what comes back kept beside it in state.json",
          until(lambda: running() == "q2") and json.load(open(f"{home}/state.json")) == {"running": "q2", "back": "loop"})
    check("... and after the last one the script that ran before is back",
          until(lambda: running() == "loop" and SUP.chain is None) and SUP.saved_running() == "loop"
          and SUP.saved_back() is None and SUP.status()["slot"] is None)
    check("... each task was told the script of the task after it (IP_SLOT_NEXT), the last one none",
          open(f"{home}/app/next.log").read().split() == ["quick.py", "-"])
    before = pid()
    SUP.schedule_tick()
    check("a slot runs once for its time", pid() == before)
    clear()

    SUP.start("once")
    due_now("q1")
    before = pid()
    SUP.schedule_tick()
    check("a slot waits for a script that is not restarted", pid() == before and running() == "once" and SUP.chain is None)
    SUP.stop()
    SUP.schedule_tick()
    check("... and runs once that has ended; with nothing before it, nothing comes back",
          running() == "q1" and until(lambda: running() is None and SUP.chain is None) and SUP.saved_running() is None)
    clear()

    SUP.start("loop")
    due_now("once,q1")
    SUP.schedule_tick()
    check("(a slot's task that does not end by itself runs)", running() == "once" and SUP.chain is not None)
    SUP.stop()
    time.sleep(2.5)
    check("停止 gives the slot up: no next task, nothing brought back",
          running() is None and SUP.chain is None and SUP.saved_running() is None)
    clear()

    SUP.start("loop")
    due_now("once,q1")
    SUP.schedule_tick()
    SUP.start("dry")
    time.sleep(2.5)
    check("a start by hand gives the slot up", running() == "dry" and SUP.chain is None)
    clear()

    SUP.start("loop")
    due_now("q1")
    data = sched()
    data["slots"][-1]["tasks"] = ["gone", "q1"]
    json.dump(data, open(f"{home}/schedule.json", "w"))
    SUP.schedule_tick()
    check("a task that is not in the list any more is left out", running() == "q1"
          and until(lambda: running() == "loop" and SUP.chain is None))
    clear()

    one = due_now("q1", ago=3 * 3600)
    SUP.schedule_tick()
    check("a slot that is due for longer than the window is left out for the day",
          running() is None and SUP.chain is None and [x["fired"] for x in sched()["slots"] if x["id"] == one][0] > 0)
    clear()

    SUP.start("loop")
    due_now("q1")
    due_now("q2")
    SUP.schedule_tick()
    check("two slots that are due run one after the other, and the script before them comes back once",
          running() in ("q1", "q2") and until(lambda: running() == "loop" and SUP.chain is None)
          and all(x["fired"] > 0 for x in sched()["slots"]))
    clear()

    SUP.start("loop")
    due_now("loop2")
    SUP.schedule_tick()
    check("a slot whose last task never ends: that task takes over, with what it stopped kept behind it",
          running() == "loop2" and json.load(open(f"{home}/state.json")) == {"running": "loop2", "back": "loop"})
    due_now("q1")
    SUP.schedule_tick()
    check("... and the next slot does not wait for it: it stops it", running() == "q1" and SUP.status()["slot"]["back"] == "loop2")
    check("... and brings it back, the first script still behind it",
          until(lambda: running() == "loop2") and json.load(open(f"{home}/state.json")) == {"running": "loop2", "back": "loop"}
          and SUP.chain is not None and SUP.chain["backs"] == ["loop"] and SUP.status()["slot"] is None)
    clear()

    SUP.start("loop")
    due_now("once")
    SUP.schedule_tick()
    before = pid()
    check("a slot's task is not replaced by an automatic start of the script the slot stopped (state.json names that one)",
          running() == "once" and SUP.saved_running() == "loop" and SUP.start("loop", manual=False) != "ok"
          and pid() == before and SUP.chain is not None)
    clear()

    SUP.start("q2")
    with SUP.lock:                          # (a slot that began as q2 was ending by itself, before its first task started)
        SUP.chain = {"slot": 9, "time": "00:00", "tasks": ["q1"], "next": 0, "backs": ["q2"], "sid": None, "gen": None}
    check("a script that ends by itself beside a slot does not move the slot on, and is not brought back",
          until(lambda: running() is None) and (time.sleep(1) or True) and SUP.chain is not None and SUP.chain["next"] == 0
          and SUP.chain["backs"] == [] and running() is None)
    with SUP.lock:
        SUP.chain = None
    clear()

    # 5b. tasks that repeat by an interval ("every" in the list: minutes)
    slot_of = lambda task: next((x for x in sched()["slots"] if task in x["tasks"]), None)
    about = lambda at, seconds: abs(at - (time.time() + seconds)) < 15
    clock_at = lambda at: time.strftime("%H:%M", time.gmtime(at + BJ))
    check("the interval of a task is read from the list (minutes; none without one, or with one that is no number of them)",
          [SUP.every_of(x) for x in ({"every": 30}, {"every": 810}, {}, {"every": "30"}, {"every": 5}, {"every": True}, None)]
          == [30, 810, 0, 0, 0, 0, 0])
    SUP.start("qe")
    check("a task with an interval that was started by hand and ended gets a slot: its next run that long after its end",
          until(lambda: running() is None and slot_of("qe") is not None)
          and slot_of("qe")["every"] == 30 and slot_of("qe")["on"] is True and about(slot_of("qe")["at"], 1800)
          and slot_of("qe")["time"] == clock_at(slot_of("qe")["at"]) and slot_of("qe")["tasks"] == ["qe"])
    view = SUP.schedule_view()["slots"][0]
    check("... the panel is told its interval and its next run beside the clock time", view["every"] == 30 and view["at"] == slot_of("qe")["at"])
    SUP.schedule_tick()
    check("... and it is not due before that", running() is None and SUP.due_slot() is None)
    data = sched()
    data["slots"][0].update(at=int(time.time()) - 7200 - 86400, days=[SUP.weekday(time.time()) % 7 + 1])
    json.dump(data, open(f"{home}/schedule.json", "w"))
    SUP.schedule_tick()
    first = slot_of("qe")["at"]
    check("an interval slot whose time has come runs, however late and whatever its days; while its task runs it is not due again",
          running() == "qe" and about(first, 1800) and SUP.due_slot() is None)
    check("... and the task's end sets its next run anew", until(lambda: running() is None and SUP.chain is None)
          and about(slot_of("qe")["at"], 1800) and slot_of("qe")["at"] >= first and len(sched()["slots"]) == 1)
    sid = slot_of("qe")["id"]
    check("an interval slot saved with a time: first then, by the interval afterwards",
          SUP.schedule_edit("save", sid, hhmm(120), "qe") == "ok" and slot_of("qe")["every"] == 30
          and 0 < slot_of("qe")["at"] - time.time() <= 86400 and clock_at(slot_of("qe")["at"]) == hhmm(120))
    data = sched()
    data["slots"][0].update(at=int(time.time()) - 600, on=False)
    json.dump(data, open(f"{home}/schedule.json", "w"))
    late = sched()["slots"][0]["at"]
    check("... saved again as it is, its next run stays (also one that is due); switched off it is not due; switched on "
          "again it is, at once (what it collects is waiting: no day's wait for its clock time to come round)",
          SUP.schedule_edit("save", sid, slot_of("qe")["time"], "qe") == "ok" and slot_of("qe")["at"] == late
          and SUP.due_slot() is None and SUP.schedule_edit("on", sid, on="1") == "ok" and slot_of("qe")["at"] == late
          and (SUP.due_slot() or {}).get("id") == sid)
    check("a task that repeats by an interval has a slot to itself: a save that puts it beside others is refused",
          SUP.schedule_edit("save", None, "0:05", "qe,q1") != "ok" and SUP.schedule_edit("save", sid, "0:05", "q1,qe") != "ok"
          and len(sched()["slots"]) == 1 and slot_of("qe")["tasks"] == ["qe"])
    SUP.schedule_tick()
    began = slot_of("qe").get("began")
    SUP.schedule_edit("delete", sid)
    check("a slot that is deleted while its task runs does not come back when the task ends",
          began is not None and running() == "qe" and until(lambda: running() is None and SUP.chain is None)
          and (time.sleep(0.5) or True) and sched()["slots"] == [])
    SUP.schedule_edit("save", None, hhmm(120), "qe")
    sid = slot_of("qe")["id"]
    data = sched()
    data["slots"][0].update(began=int(time.time()) - 60)
    json.dump(data, open(f"{home}/schedule.json", "w"))
    SUP.interval_cut(None, failed=True)
    check("an interval slot whose run was cut off by the service's own restart (it had begun, and never ended) runs again soon",
          "began" not in slot_of("qe") and about(slot_of("qe")["at"], mod.INTERVAL_RETRY))
    data = sched()
    data["slots"][0].update(began=int(time.time()) - 60, at=int(time.time()) + 40000)
    json.dump(data, open(f"{home}/schedule.json", "w"))
    SUP.interval_cut(sid, failed=False)
    check("... one that was stopped by hand does not: its next run stays an interval away",
          "began" not in slot_of("qe") and about(slot_of("qe")["at"], 40000))
    check("... saved with tasks that have no interval it is a slot by the clock again",
          SUP.schedule_edit("save", sid, "0:05", "q1") == "ok" and "every" not in sched()["slots"][0] and "at" not in sched()["slots"][0])
    clear()
    SUP.start("qf")
    check("a task with an interval that failed runs again soon (not a whole interval later), and its tries are counted",
          until(lambda: running() is None and slot_of("qf") is not None) and about(slot_of("qf")["at"], mod.INTERVAL_RETRY)
          and slot_of("qf")["tries"] == 1)
    data = sched()
    data["slots"][0]["tries"] = mod.INTERVAL_RETRIES
    json.dump(data, open(f"{home}/schedule.json", "w"))
    SUP.start("qf")
    check("... after its last try in a row, at its interval again", until(lambda: running() is None and slot_of("qf")["tries"] == 0)
          and about(slot_of("qf")["at"], 1800))
    clear()
    SUP.start("qe")
    SUP.stop()
    time.sleep(1)
    check("a task with an interval that was stopped by hand sets no next run", slot_of("qe") is None)
    clear()
finally:
    SUP.stop()

# 6. a supervisor started again (main: its startup) on what an older supervisor left in state.json
def serve(state, port, back=None, want=None):
    json.dump({"running": state, "back": back} if back else {"running": state}, open(f"{home}/state.json", "w"))
    out = open(f"{home}/serve.log", "w")
    p = subprocess.Popen([sys.executable, "-u", os.path.abspath(__file__), SRC, "serve", home, str(port)],
                         stdout=out, stderr=subprocess.STDOUT)
    status = None
    for _ in range(40):
        time.sleep(0.5)
        try:
            status = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{port}/status", timeout=3).read())
            if (status["running"] == want) if want else (state != "loop" or status["running"]):
                break
        except Exception:
            pass
    time.sleep(1.5)
    try:
        status = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{port}/status", timeout=3).read())
    except Exception as e:
        status = {"error": str(e)}
    p.send_signal(signal.SIGTERM)
    try:
        p.wait(30)
    except subprocess.TimeoutExpired:
        p.kill()
    return status, open(f"{home}/serve.log").read()

status, text = serve("once", 18765)
check("a supervisor started again does not start a remembered script that is not restarted",
      status.get("running") is None and status.get("wanted") is None and "is not started" in text and "resuming" not in text)
status, text = serve("loop", 18766)
check("a supervisor started again resumes a script that restarts", status.get("running") == "loop" and "resuming loop" in text)
status, text = serve("q2", 18768, back="loop", want="loop")
check("a supervisor started again while a slot's task ran resumes the task, then what ran before the slot",
      status.get("running") == "loop" and status.get("wanted") == "loop" and "resuming q2" in text and "loop comes back" in text)
status, text = serve(None, 18767)
check("a supervisor started again with nothing remembered starts nothing", status.get("running") is None and "resuming" not in text)
subprocess.run(["pkill", "-f", f"{home}/app/loop.py"], capture_output=True)
shutil.rmtree(home, ignore_errors=True)
print("FAILED: " + "; ".join(fails) if fails else "all passed", flush=True)
sys.exit(1 if fails else 0)
