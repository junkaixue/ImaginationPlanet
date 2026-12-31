"""Runs the game scripts inside the cloud phone and is driven by the floating panel app (and by
cloudphone/cp.sh on the Mac) over http://127.0.0.1:8765 (this phone only).

    GET  /scripts         [{"id", "name", "group", "input"?, "dry"?}] from scripts.json, or from the
                          list of the phone's account (scripts.NAME.json; the panel groups them).
                          "dry": whether it is a dry run (--dry in its args): the panel lists
                          those only when 显示试跑 is ticked.
                          "input": {"kind", "value"} for a script that is started with a value
                          the user gives (the fleet order of the ordered fortress mode)
    GET  /status          what runs, since when, the last log lines, the code version
    GET  /log?n=200       the running (or last) script's log tail, text
    POST /start?id=ID     stop what runs, bring the game to the front, start ID
         [&value=VALUE]   with that input; without one, the value it was started with last
    POST /stop            stop what runs
    GET  /schedule        the timed slots: {"now": Beijing's clock, "window": minutes a slot may
                          be late, "slots": [{"id", "time", "tasks", "names", "on", "days": the days
                          of the week it runs on, 1 (Monday) to 7; [] for every day}]}
    POST /schedule        ?op=save[&id=N]&time=HH:MM&tasks=ID,ID[&on=0|1][&days=1,3,5|all] (no id:
                          a new slot; no days: every day for a new slot, as they were for an old
                          one), ?op=on&id=N&on=0|1, ?op=days&id=N&days=1,3,5|all, ?op=delete&id=N;
                          answers {"result"} and the slots
    POST /update          fetch the newest code from GitHub (a git checkout in /ip/app), copy its
                          cloudphone/phone files to /ip, start the running script again on it,
                          the supervisor itself when its code changed, and install a changed
                          panel app. Refused when the phone has newer code from the Mac
                          (cp.sh code, not pushed yet), unless ?force=1. When git cannot
                          reach github.com the files come through api.github.com; ?api=1
                          takes that way at once

One script runs at a time (one game). A script that fails (ends by itself with an error exit,
e.g. fortress_fight's "errors keep coming") is started again after RESTART_WAIT s, at most
MAX_RESTARTS times an hour; one that finishes (exit 0) is not, nor a dry run (its "restart":
false in scripts.json, the default for args with --dry). The running script is remembered in
state.json: a supervisor started again (cp.sh restart, or after a reboot by the panel app)
starts it again. A script that is not restarted is not remembered either: a dry run, and one
that is to run once when the user starts it (the day's routine, which spends diamonds), is
started by the user and by nothing else, so a supervisor started again, an update or cp.sh try
does not bring it back.

Timed slots (schedule.json, set in the panel's 定时 page): at a slot's time by Beijing's clock its
scripts run one after the other, and what ran before comes back afterwards (see the schedule
section of Supervisor).
"""
import calendar
import filecmp
import fnmatch
import hashlib
import http.client
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

HOME = "/ip"
PHONE_HOME = "/data/local/tmp/ip"   # the same folder as the phone itself sees it (outside this Linux)
APP = f"{HOME}/app"
PHONE_FILES = f"{APP}/cloudphone/phone"     # the repo's copy of the files in HOME
PANEL_APK = f"{APP}/cloudphone/app/panel.apk"
PANEL_SHA = f"{HOME}/panel.apk.sha"       # the sha1 of the panel app installed last (cp.sh app / update)
OWN_PANEL = f"{HOME}/own/panel.apk"       # this phone's own panel app, where it has one: built from its own bubble
                                          # pictures, which the scripts read from the same folder
                                          # (adb_device.OVERLAY_OWN). It is the one an update installs, in place
                                          # of the checkout's: no update writes into HOME/own, so a phone's own
                                          # bubble stays through every update
SCRATCH = "update."                       # prefix of an update's scratch folders in HOME/tmp
API_VERSION = f"{HOME}/api_version"       # json {"sha", "label", "files", "head"}: the commit the code is of
                                          # after an update through api.github.com, and git's HEAD then (it
                                          # does not move that way); it counts while HEAD is still that one
GIT_BLOCKED = f"{HOME}/git_blocked"       # epoch seconds until which updates skip git (see API_AGAIN); a
                                          # file: a restart of the supervisor keeps it
API_MAX_FILES = 50                        # files one update fetches through the API (60 requests an hour
                                          # without a login, two of them for the commit and its file list)
API_AGAIN = 6 * 3600                      # after git could not reach github.com: updates go straight to the
                                          # API for so long (each try by git costs a minute of waiting)
LOCAL_CODE = f"{HOME}/local_code"         # "<epoch> <commit>": code or phone files came from the Mac (cp.sh
                                          # code / setup) and are that new; no update to an older commit
# what of the repo the phone checks out (cp.sh code_github has the same list): the root scripts,
# the zone templates, the phone files and the panel app
SPARSE = ["/*.py", "/pics/mac/zone/*", "!/pics/mac/zone/pages/", "!/pics/mac/zone/debug/",
          "/cloudphone/phone/", "/cloudphone/app/panel.apk"]
LOGS = f"{HOME}/logs"
STATE = f"{HOME}/state.json"
INPUTS = f"{HOME}/inputs.json"      # {key: value}: what the scripts that take an input were started with last
SCRIPTS = f"{HOME}/scripts.json"
ACCOUNT = f"{HOME}/account"         # one word: this phone's game account (cp.sh -a NAME setup); its
                                    # list is scripts.NAME.json. No file: the default list, SCRIPTS
SCHEDULE = f"{HOME}/schedule.json"  # the timed slots, set from the panel (定时) or cp.sh schedule: {"next": the next
                                    # slot's id, "slots": [{"id", "time": "HH:MM" by Beijing's clock, "tasks":
                                    # [script ids, run one after the other], "on", "fired": the epoch of the
                                    # slot's newest time that was dealt with (run, or missed), "days": the days
                                    # of the week (Beijing's) it runs on, 1 = Monday .. 7; none: every day}]}
SCHEDULE_POLL = 20                  # seconds between two looks at the clock
SCHEDULE_WINDOW = 2 * 3600          # a slot whose time passed while it could not run (another slot's tasks, a
                                    # script that is not restarted at work, the service down) still runs within
                                    # so long; after that it is left out for the day
SCHEDULE_SLOTS, SCHEDULE_TASKS = 12, 8      # slots at most, and tasks in one
INTERVAL_RETRY = 15 * 60            # a task that repeats by an interval (its "every" in the list) and failed runs
INTERVAL_RETRIES = 4                # again this soon, so many times in a row; then at its interval again
CHAIN_IDLE = 1800                   # a slot whose tasks are not done but of which nothing has run for so long
                                    # is given up (it must not keep the later slots waiting for good). More
                                    # than start_retrying's waits together: a task that is being brought back
                                    # after a crash is not given up meanwhile
BEIJING = 8 * 3600                  # the game's clock: UTC+8, whatever zone the phone is set to
SUPERVISOR_PID = f"{HOME}/supervisor.pid"
SCRIPT_PID = f"{HOME}/script.pid"   # the running script's process group, for a supervisor started again
PORT = 8765
DEVICE = "127.0.0.1:5555"           # the phone itself, through its own adbd
GAME = "com.tfgame.planet"
EXTRA_ARGS = ["--adb", DEVICE, "--delay", "0"]
RESTART_WAIT = 60
MAX_RESTARTS = 5                    # per hour
HAND_OVER_WAIT = 25                 # seconds restart.sh gets to send its first SIGTERM (it sends one at once,
                                    # then every 10 s) before a hand-over to a new supervisor.py is given up
STOP_GRACE = 240                    # seconds a script gets after SIGTERM to end at a safe point (a gear
                                    # swap finished or undone, the attack in hand sent), then SIGKILL
ADB_TIMEOUT = 30


def log(msg):
    print(time.strftime("[%Y-%m-%d %H:%M:%S] ") + msg, flush=True)


_logged = set()


def kill_group(pgid):
    """SIGKILL to a script's process group (it leads its own); no error when it is empty."""
    try:
        os.killpg(pgid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass


def log_once(msg):
    if msg not in _logged:
        _logged.add(msg)
        log(msg)


def sha1(path):
    try:
        with open(path, "rb") as f:
            return hashlib.sha1(f.read()).hexdigest()
    except OSError:
        return None


def blob_sha(data):
    """git's name for a file's contents, as the file list of a commit gives it."""
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def in_checkout(path):
    """A path of the repo that the phone keeps: what SPARSE says to git. A leading "/" is the
    root, a trailing "/" a folder (with all in it), "*" stays within one name, a pattern covers
    what lies below its match, "!" takes away, and the last pattern that matches decides."""
    keep, parts = False, path.split("/")
    for pattern in SPARSE:
        plain = pattern.lstrip("!").lstrip("/")
        names = plain.rstrip("/").split("/")
        if len(parts) < len(names) + plain.endswith("/"):
            continue
        if all(fnmatch.fnmatchcase(part, name) for part, name in zip(parts, names)):
            keep = not pattern.startswith("!")
    return keep


LOADED = sha1(os.path.abspath(__file__))    # the code this process runs (an update hands over when it differs)
# loads a supervisor.py as a module, main() not called (nothing bound or started): exit 0 when it loads
LOAD_CHECK = ("import importlib.util as u, sys\n"
              "s = u.spec_from_file_location('supervisor_check', sys.argv[1])\n"
              "s.loader.exec_module(u.module_from_spec(s))")


def adb(*args, timeout=ADB_TIMEOUT):
    """stdout of `adb -s DEVICE <args>`; raises when adb fails or the device is not there."""
    r = subprocess.run(["adb", "-s", DEVICE] + list(args), capture_output=True, timeout=timeout)
    if r.returncode != 0:
        raise RuntimeError(f"adb {' '.join(args[:2])}: {(r.stderr or r.stdout).decode('utf-8', 'replace').strip()}")
    return r.stdout.decode("utf-8", "replace")


def connect_adb():
    """This Linux's adb server learns the phone's adbd by `adb connect` (after a reboot it only
    knows emulator-5554 from its port scan). True when the device answers."""
    try:
        subprocess.run(["adb", "start-server"], capture_output=True, timeout=ADB_TIMEOUT)
        subprocess.run(["adb", "connect", DEVICE], capture_output=True, timeout=ADB_TIMEOUT)
        return adb("get-state").strip() == "device"
    except Exception as e:
        log(f"adb connect {DEVICE}: {e}")
        return False


def cmdline(pid):
    try:
        with open(f"/proc/{pid}/cmdline", "rb") as f:
            return f.read().replace(b"\0", b" ").decode("utf-8", "replace")
    except OSError:
        return ""


class Supervisor:
    def __init__(self):
        self.lock = threading.RLock()       # state; held only briefly
        self.start_lock = threading.Lock()  # one start at a time (it may wait for the game)
        self.proc = None
        self.script = None          # the script dict that runs (or ran last)
        self.since = None
        self.gen = 0                # counts starts: a restart only for the run that failed
        self.stopping = False
        self.stop_count = 0         # stops asked for by hand: a start waiting for the game gives way
        self.restarting = False     # the supervisor itself is going away (update / cp.sh restart)
        self.exit_instead = False   # a SIGTERM came while an update's hand-over waited: exit, no hand-over
        self.term_lock = threading.RLock()  # restarting and exit_instead change together (SIGTERM
                                            # handler and hand-over thread: no SIGTERM goes unseen)
        self.panel_note = None      # the outcome of the last panel app install (status)
        self.updating = None        # what an update under way is doing (shown in the panel), else None
        self.code_changed = False   # an update changed the code and the running script is not on it yet
        self.unloadable = None      # the sha1 of a new supervisor.py that failed its load check
        self.undecided = (None, 0, 0.0)     # (sha1, times, since): load checks of that file that
                                            # ended without a verdict (out of time, killed)
        self.refused = None         # the id of an automatic start that `restarting` refused
        self.update_lock = threading.Lock()     # one update at a time
        self.restarts = []          # times of automatic restarts this hour
        self.logfile = None
        self.last_exit = None
        self.value = None           # the input the running (or last) script was started with
        # a timed slot at work: {"slot": its id, "time", "tasks", "next": the index of the task that follows,
        # "backs": the scripts to come back to after its last task, the nearest first (the script the slot
        # stopped; behind it the one an earlier slot stopped for that one, see schedule_tick), "sid", "gen":
        # the task that runs now}. It stays while its last task runs: what it stopped comes back when that
        # ends. Also, with no slot and no tasks: a script and what comes back after it (a supervisor
        # started again while a slot's task ran; a script brought back that an earlier slot's stood behind)
        self.chain = None
        self.chain_idle = None      # monotonic time since which a chain has had nothing running
        self.sched_lock = threading.Lock()      # schedule.json: read, change, write
        self.ready = threading.Event()          # startup is over: the schedule may start scripts

    # ------------------------------------------------------------------ scripts
    @staticmethod
    def scripts_file():
        """This phone's script list: its account's own (see ACCOUNT) when there is one."""
        try:
            with open(ACCOUNT, encoding="utf-8-sig") as f:
                name = f.read().strip()
        except OSError:
            return SCRIPTS
        except ValueError:              # (not text)
            name = "?"
        if not name.isalnum():
            log_once(f"{ACCOUNT} does not hold an account name (one word of letters and digits): "
                     f"{name!r}; the default scripts.json is used")
            return SCRIPTS
        own = f"{HOME}/scripts.{name}.json"
        if os.path.exists(own):
            return own
        log_once(f"account {name}: no scripts.{name}.json here; the default scripts.json is used")
        return SCRIPTS

    @staticmethod
    def scripts():
        """The script list (scripts_file()): a list of {"group", "id", "name", "args", "restart"?};
        the panel shows one group (kind of feature) at a time. Kept a flat list so that older
        supervisors and panels read it too. Entries without an id or args, and a second use of an
        id (ids are global: state.json, logs, /start), are skipped with a log line."""
        path = Supervisor.scripts_file()
        which = os.path.basename(path)
        with open(path, encoding="utf-8-sig") as f:
            data = json.load(f)
        if isinstance(data, dict):          # (the grouped form of 847be53)
            data = [dict(s, group=g.get("name", "")) for g in data.get("groups") or []
                    if isinstance(g, dict) for s in g.get("items") or [] if isinstance(s, dict)]
        out, seen = [], set()
        for s in data if isinstance(data, list) else []:
            if not isinstance(s, dict) or not s.get("id") or not isinstance(s.get("args"), list):
                log_once(f"{which}: skipped {s!r} (needs an id and args)")
            elif s["id"] in seen:
                log_once(f"{which}: id {s['id']} used twice; the second one is skipped")
            else:
                seen.add(s["id"])
                out.append(s)
        return out

    def find(self, sid):
        return next((s for s in self.scripts() if s["id"] == sid), None)

    # A script may take one value from the user at its start: "input": {"arg": the index in args
    # the value replaces, "key": the name it is remembered under in INPUTS (scripts may share
    # one), "kind": what it is}. The value in args is the default, and what a supervisor older
    # than this starts the script with. A start without a value (an old panel, a restart after
    # an error, a resume) uses the one remembered.
    # kind "fleets": the five fleets in an order, as fortress_fight's ORDER: the digits 0-4
    # (0 = fleet 1), each once, big ship first.
    INPUT_HELP = {"fleets": "舰队顺序要 5 位，0-4 各用一次（0 = 舰队1），大船在前，例如 41032"}

    @staticmethod
    def input_ok(kind, value):
        return kind == "fleets" and isinstance(value, str) and sorted(value) == list("01234")

    @staticmethod
    def saved_inputs():
        try:
            with open(INPUTS) as f:
                data = json.load(f)
        except (OSError, ValueError):
            return {}
        return data if isinstance(data, dict) else {}

    @classmethod
    def input_of(cls, script):
        """(spec, value) of a script that takes an input: the value it was started with last, or
        else the one in its args. (None, None) for a script without one (or with a spec that
        cannot be used: it runs on its args as they are)."""
        spec, args = script.get("input"), script["args"]
        if not (isinstance(spec, dict) and type(spec.get("arg")) is int and 0 <= spec["arg"] < len(args)
                and isinstance(spec.get("key"), str) and spec.get("kind") in cls.INPUT_HELP):
            return None, None
        saved = cls.saved_inputs().get(spec["key"])
        return spec, saved if cls.input_ok(spec["kind"], saved) else args[spec["arg"]]

    @classmethod
    def save_input(cls, key, value):
        data = cls.saved_inputs()
        if data.get(key) != value:
            data[key] = value
            with open(INPUTS + ".tmp", "w") as f:
                json.dump(data, f)
            os.replace(INPUTS + ".tmp", INPUTS)

    def listing(self):
        """What /scripts answers."""
        out = []
        for s in self.scripts():
            item = {"id": s["id"], "name": s.get("name", s["id"]), "group": s.get("group", "")}
            # (the panel lists dry runs only when asked to; always sent: without the field it
            # goes by 试跑 in the name, as for a supervisor older than this)
            item["dry"] = "--dry" in s.get("args", ())
            spec, value = self.input_of(s)
            if spec is not None:
                item["input"] = {"kind": spec["kind"], "value": value}
            out.append(item)
        return out

    @staticmethod
    def restartable(script):
        return script.get("restart", "--dry" not in script["args"])

    @staticmethod
    def api_version():
        """What an update through the API wrote (API_VERSION), {} when the code is git's."""
        try:
            with open(API_VERSION, encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            return {}

    @staticmethod
    def code_version():
        if not os.path.isdir(f"{APP}/.git"):
            return "local copy"
        git = ["git", "--no-optional-locks", "-C", APP]    # (no index.lock against an update)
        head, label = "", "?"
        try:
            r = subprocess.run(git + ["log", "-1", "--format=%H %h %cd", "--date=format:%m-%d %H:%M"],
                               capture_output=True, text=True, timeout=20)
            if r.returncode == 0 and r.stdout.strip():
                head, _, label = r.stdout.strip().partition(" ")
        except subprocess.TimeoutExpired:
            pass
        api = Supervisor.api_version()
        if api.get("label") and head and api.get("head") == head and not os.path.exists(LOCAL_CODE):
            return f"{api['label']} +api"   # (the files are of a newer commit than HEAD: fetched by the API)
        try:
            r = subprocess.run(git + ["status", "--porcelain", "-uno", "--no-renames"],
                               capture_output=True, text=True, timeout=20)
            if r.returncode == 0:
                return label + (" +local" if r.stdout.strip() else "")
        except subprocess.TimeoutExpired:
            pass
        return label + " +?"                # (not known: it does not pass for GitHub's code)

    # ------------------------------------------------------------------ game
    @staticmethod
    def game_in_front():
        out = adb("shell", "dumpsys", "window")
        return any(GAME in line for line in out.splitlines() if "mCurrentFocus" in line)

    def ensure_game(self):
        """Bring the game to the front (a script started on the launcher would wait forever).
        A failure is logged; the script's own adb connects by itself."""
        try:
            if not connect_adb():
                log("the phone's adbd does not answer (USB 调试 on?)")
                return
            if self.game_in_front():
                return
            log("The game is not in front: starting it")
            adb("shell", "monkey", "-p", GAME, "-c", "android.intent.category.LAUNCHER", "1")
            for _ in range(30):
                time.sleep(2)
                if self.game_in_front():
                    time.sleep(15)      # the main screen takes a while after the window shows
                    return
            log("The game did not come to the front")
        except Exception as e:
            log(f"could not check the game: {e}")

    # ------------------------------------------------------------------ run / stop
    def start(self, sid, remember=True, manual=True, resume=False, value=None, chained=False):
        """`manual`: asked for by the user (the panel, cp.sh), else an automatic start, which
        gives way when state.json no longer names `sid`. `resume`: only bring it back, do not
        start it again when it runs (another automatic start got there first). `value`: the
        input to start it with (see input_of); refused, with nothing stopped, when it is not
        one the script takes. `chained`: a task of the timed slot at work (chain_next; an
        update that starts that task again): it gives way when the slot was given up
        meanwhile. A start by hand that is not such a task gives the slot up: the user's
        script is not replaced by the slot's next task."""
        with self.term_lock:                # (with reexec's last step: the refusal is on record
            if self.restarting:             # before `restarting` ends, or the start goes ahead)
                if not manual:
                    self.refused = sid      # (reexec brings it back if this supervisor stays)
                return "服务正在重启，稍后再试"
        script = self.find(sid)
        if script is None:
            return f"no script {sid}"
        spec = self.input_of(script)[0]
        if value is not None:
            if spec is None:
                return f"{script.get('name', sid)} 不带输入"
            if not self.input_ok(spec["kind"], value):
                return self.INPUT_HELP[spec["kind"]]
        stops = self.stop_count
        with self.start_lock:
            if not manual and self.saved_running() != sid:
                return "stopped meanwhile"  # (an automatic start no longer wanted: nothing is stopped)
            if resume:
                with self.lock:
                    if (self.proc is not None and self.proc.poll() is None and self.script is not None
                            and self.script["id"] == sid and not self.stopping):
                        return "ok"         # (it runs already)
            with self.lock:
                if chained and self.chain is None:
                    return "stopped meanwhile"      # (the slot was given up while this start waited)
                if not manual and not chained and self.chain is not None and self.chain.get("sid") != sid:
                    # (a script being brought back after a crash, while a slot runs a task that state.json
                    # does not name: the slot's task is not replaced; what the slot stopped comes back
                    # after its last task)
                    return "a timed slot is at work"
                if manual and not chained:
                    self.drop_chain(f"{sid} was started by hand")
            self.stop(remember=False)
            self.ensure_game()              # (outside self.lock: status and stop stay quick)
            with self.lock:
                with self.term_lock:        # (an update began while this waited for the game: as above)
                    refuse = self.restarting
                    if refuse and not manual:
                        self.refused = sid
                if (refuse or self.stop_count != stops or (not manual and self.saved_running() != sid)
                        or (chained and self.chain is None)):
                    return "stopped meanwhile"
                # the input: the one given, else the one kept now (read here, not before the wait
                # for the old script: another start may have set it meanwhile). Kept before the
                # script starts, and a start goes on without it when it cannot be written
                args, current = list(script["args"]), None
                if spec is not None:
                    current = value if value is not None else self.input_of(script)[1]
                    args[spec["arg"]] = current
                    try:
                        self.save_input(spec["key"], current)
                    except OSError as e:
                        log(f"could not keep the input {current} of {sid} ({e}): a restart uses the one before")
                os.makedirs(LOGS, exist_ok=True)
                self.logfile = f"{LOGS}/{sid}.log"
                with open(self.logfile, "a", encoding="utf-8") as out:
                    out.write(time.strftime(f"\n===== %Y-%m-%d %H:%M:%S start {script.get('name', sid)} "
                                            + (f"[{current}] " if spec is not None else "")
                                            + f"({self.code_version()})\n"))
                    out.flush()
                    # A slot's task is told the script of the task after it (IP_SLOT_NEXT): one that ended
                    # the user's dice run leaves starting it again to a next task that does that itself
                    # (world_boss.resume_dice), instead of starting it for the seconds in between.
                    env, chain = None, self.chain
                    if (chain is not None and (chained or chain.get("sid") == sid)
                            and chain["next"] < len(chain["tasks"])):
                        after = self.find(chain["tasks"][chain["next"]])
                        if after is not None and after.get("args"):
                            env = dict(os.environ, IP_SLOT_NEXT=os.path.basename(str(after["args"][0])))
                    self.proc = subprocess.Popen(["python3", "-u"] + args + EXTRA_ARGS, cwd=APP, env=env,
                                                 stdout=out, stderr=subprocess.STDOUT, start_new_session=True)
                self.gen += 1
                self.script, self.since, self.stopping, self.last_exit = script, time.time(), False, None
                self.value = current
                self.code_changed = False       # (it runs on the code that is there now)
                if manual:
                    self.restarts = []      # a start by hand gives the automatic restarts a new budget
                with open(SCRIPT_PID, "w") as f:
                    f.write(str(self.proc.pid))
                log(f"started {sid} (pid {self.proc.pid})")
                chain = self.chain
                if chain is not None:
                    if chained or chain.get("sid") == sid:      # (the slot's task, also when started again)
                        chain["sid"], chain["gen"] = sid, self.gen
                    else:                   # (an automatic start of another script got in between)
                        self.drop_chain(f"{sid} was started beside its tasks")
                        chain = None
                if remember and chain is not None:
                    # (a slot's task: a supervisor started again brings back the task, when it is one
                    # that restarts, and after it what ran before the slot; else that at once)
                    names = ([sid] if self.restartable(script) else []) + chain["backs"] + [None, None]
                    self.save_state(names[0], names[1])
                elif remember:
                    # (what a supervisor started again, an update and cp.sh try bring back: never
                    # a script that is not restarted, and not the one that ran before it)
                    self.save_state(sid if self.restartable(script) else None)
                threading.Thread(target=self.watch, args=(self.proc, self.gen), daemon=True).start()
        return "ok"

    def stop(self, remember=True):
        """SIGTERM to the script itself (not its adb children, whose calls must not break
        mid-step): it ends at its next safe point, a gear swap finished or undone first. SIGKILL
        to the whole group after STOP_GRACE, and once the script has ended to what is left of the
        group (a script without a graceful stop dies at once, its adb call under way does not).
        The wait holds no lock (status stays live)."""
        with self.lock:
            proc, self.stopping = self.proc, True
            sid = self.script["id"] if self.script else None
            if remember:
                self.stop_count += 1
                self.drop_chain("stopped by hand")
                self.save_state(None)
        try:
            if proc is not None and proc.poll() is None:
                log(f"stopping {sid}: it ends after the step in hand (at most {STOP_GRACE} s)")
                proc.send_signal(signal.SIGTERM)    # (no error when it has just ended by itself)
                try:
                    proc.wait(STOP_GRACE)
                except subprocess.TimeoutExpired:
                    log(f"{sid} did not end in {STOP_GRACE} s: killed")
                    kill_group(proc.pid)
                    proc.wait()
                kill_group(proc.pid)            # (usually nobody is left)
                log(f"stopped {sid}")
        finally:
            with self.lock:
                if self.proc is proc:
                    self.proc = None
                    if os.path.exists(SCRIPT_PID):
                        os.remove(SCRIPT_PID)
        return "ok"

    @staticmethod
    def stop_leftover():
        """A script started by an earlier supervisor (killed without stopping it) still runs:
        stop it, or two scripts would drive the game. The pid is checked to be a script still
        (after a reboot it may belong to anything); it gets the same graceful stop."""
        try:
            with open(SCRIPT_PID) as f:
                pid = int(f.read().strip())
            # (after a reboot the pid may be anyone's, this supervisor's own included: a script
            # leads its own process group and is not a supervisor)
            line = cmdline(pid)
            if pid != os.getpid() and os.getpgid(pid) == pid and "python3" in line and "supervisor.py" not in line:
                log(f"stopping a script left running (pid {pid})")
                os.kill(pid, signal.SIGTERM)
                for _ in range(STOP_GRACE):
                    if "python3" not in cmdline(pid):
                        break
                    time.sleep(1)
                kill_group(pid)                 # (after STOP_GRACE, or what it left behind)
        except (OSError, ValueError):
            pass
        if os.path.exists(SCRIPT_PID):
            os.remove(SCRIPT_PID)

    def watch(self, proc, gen):
        code = proc.wait()
        with self.lock:
            if gen != self.gen or self.stopping:
                return              # replaced or stopped on purpose
            self.last_exit, self.proc = code, None
            sid, script = self.script["id"], self.script
            over = code == 0 or not self.restartable(self.script)
            if over:
                log(f"{sid} ended (exit {code}); not started again")
            else:
                now = time.time()
                self.restarts = [t for t in self.restarts if now - t < 3600]
                over = len(self.restarts) >= MAX_RESTARTS
                if over:
                    log(f"{sid} failed (exit {code}); {MAX_RESTARTS} restarts this hour already: left stopped")
                else:
                    self.restarts.append(now)
            alone = over and (self.chain is None or self.chain.get("gen") != gen)
            if alone:
                if self.chain is not None:  # (not the slot's task: the script before it, which ended by itself
                    self.chain["backs"] = [b for b in self.chain["backs"] if b != sid]  # as the slot began)
                self.save_state(None)
        if over:
            try:
                self.interval_done(script, code, by_hand=alone)
            except Exception as e:  # (the schedule's file: the task's end is dealt with all the same)
                log(f"schedule: {sid}'s next time was not set ({type(e).__name__}: {e})")
        if alone:
            return
        if over:
            self.chain_next()       # (a timed slot's task: its next one, or what ran before the slot)
            return
        log(f"{sid} failed (exit {code}); starting it again in {RESTART_WAIT} s")
        time.sleep(RESTART_WAIT)
        with self.lock:
            if gen != self.gen or self.stopping:
                return              # started or stopped by hand meanwhile
        self.start_retrying(sid)

    def start_retrying(self, sid, resume=True):
        """An automatic start: an error (adb hanging, a broken scripts.json) is logged and the
        start tried again later instead of being dropped. `resume` (after a crash, a restart of
        the supervisor, a start that was refused): a script that runs already is left alone;
        False to start a running one again (on what an update changed)."""
        for wait in (30, 60, 120, 300, 600):
            try:
                res = self.start(sid, manual=False, resume=resume)
                if res != "ok":         # (not in this phone's list any more, stopped meanwhile, ...)
                    log(f"{sid} was not started: {res}")
                return
            except Exception as e:
                log(f"could not start {sid}: {e}; trying again in {wait} s")
                time.sleep(wait)
                if self.saved_running() != sid:
                    return          # stopped or replaced by hand meanwhile
        log(f"giving up starting {sid}")

    # ------------------------------------------------------------------ schedule
    # Timed slots (SCHEDULE): at a slot's time by Beijing's clock its tasks, scripts of the list,
    # run one after the other, each started when the one before it has ended by itself (exit 0,
    # or given up after its restarts). A script that never ends (the fortress, the box search)
    # is a slot's last task: it takes over. What ran before the slot (state.json's script, one
    # that restarts) is stopped for it, as by a start by hand, and started again after the last
    # task. A script that is not restarted (the day's routine, a dry run) is not cut off: the
    # slot waits for it, as it waits for another slot's tasks. A slot's last task that restarts
    # (it may run for good) is not waited for: the next slot stops it and brings it back
    # afterwards, and behind it what the slot before had stopped. 停止 and a start by hand give
    # the slot up. One slot at a time; nothing of this runs while an update is under way.
    # A task's exit status does not count: the next task runs whatever it was (the day's routine
    # ends with 1 when one step was not done); a task that must not run on what the one before it
    # left says so itself (the routine does not run on a game that was not started anew today).
    #
    # A task may repeat by an interval instead: "every": minutes in its entry of the list (星域's
    # products take 13 h 29 min: nothing at a fixed time of day fits them, the user's words: "不是
    # 固定时间点而是固定时间duration之后"). A slot with such a task is an interval slot ("every" and
    # "at", the epoch of its next run, in SCHEDULE; "time" is kept as Beijing's clock at that
    # moment, which is what the panel shows). It runs when "at" has come, on any day and however
    # late (nothing is written off), and each time its task ends by itself, started by the slot or
    # by hand, "at" becomes that moment plus the interval: after a failure (exit not 0, or a slot
    # that could not start it) INTERVAL_RETRY, INTERVAL_RETRIES times in a row at most. A start
    # by hand of a task without such a slot makes one: 开始 collects now and sets the clock for
    # the next time. A run that was stopped by hand sets nothing; one that a slot began and that
    # was cut off by nothing of the user's (the service started again: "began" was still in the
    # slot) comes again after INTERVAL_RETRY. Such a task has a slot to itself (a save that puts
    # it beside others is refused): the slot's time and its retries are this one task's.
    # Another task that collects the same products does not move the slot (the day's routine has
    # the produce step too): it can take ripe products only once the slot is due, and the slot,
    # which then runs right behind it, sets its time anew within minutes of that collection.
    @staticmethod
    def every_of(script):
        """The interval (minutes) of a script of the list that repeats by one, else 0."""
        every = script.get("every") if isinstance(script, dict) else None
        return every if isinstance(every, int) and not isinstance(every, bool) and 10 <= every <= 7 * 1440 else 0

    @staticmethod
    def set_at(slot, at):
        """An interval slot's next run: the epoch, and Beijing's clock then for the panel."""
        slot["at"] = int(at)
        slot["time"] = time.strftime("%H:%M", time.gmtime(int(at) + BEIJING))

    def next_at(self, seconds, now):
        """The next moment after `now` at which Beijing's clock reads `seconds` after 0:00."""
        return self.newest(seconds, now) + 86400

    def interval_done(self, script, code, by_hand=True):
        """A script ended by itself (exit `code`; -1: a slot could not start it): when it repeats
        by an interval, its slot's next run is that long from now (see above). `by_hand`: it
        was started by hand, which makes it a slot when it has none; a run that a slot began
        makes none (the slot was deleted while its task ran: the user's word for no more)."""
        every = self.every_of(script)
        if not every:
            return
        now = time.time()
        with self.sched_lock:
            data = self.read_schedule()
            slot = next((x for x in data["slots"] if x.get("every") and script["id"] in x["tasks"]), None)
            if slot is None and not by_hand:
                log(f"schedule: {script['id']} ended, and its slot is gone: no next run is set")
                return
            if slot is None:
                if len(data["slots"]) >= SCHEDULE_SLOTS:
                    log(f"schedule: {script['id']} repeats every {every} min, but there are {SCHEDULE_SLOTS} slots "
                        f"already: no slot was made for it")
                    return
                slot = {"id": data["next"], "on": True, "tasks": [script["id"]], "every": every}
                data["next"] += 1
                data["slots"].append(slot)
            tries = 0 if code == 0 else slot.get("tries", 0) + 1
            again = code != 0 and tries <= INTERVAL_RETRIES
            if not again:
                tries = 0
            self.set_at(slot, now + (INTERVAL_RETRY if again else slot["every"] * 60))
            slot.update(tries=tries, fired=now)
            slot.pop("began", None)
            self.write_schedule(data)
            log(f"schedule: {script['id']} ended (exit {code}): its slot {slot['id']} runs next at {slot['time']}"
                + (f" (a failure: again in {INTERVAL_RETRY // 60} min, try {tries} of {INTERVAL_RETRIES})" if again
                   else f" (in {slot['every']} min)") + ("" if slot.get("on") else "; the slot is switched off"))

    def interval_cut(self, slot_id, failed):
        """An interval slot's run did not come to its end (hold no sched_lock). `failed`: by no
        word of the user's (it could not go on, the service was started again): it runs again
        after INTERVAL_RETRY; else (停止, another start by hand) its next run stays a whole
        interval away, as it was set when the run began."""
        with self.sched_lock:
            data = self.read_schedule()
            for slot in data["slots"]:
                if slot.get("every") and "began" in slot and slot_id in (None, slot["id"]):
                    slot.pop("began")
                    if failed:
                        self.set_at(slot, time.time() + INTERVAL_RETRY)
                        log(f"schedule: the run of slot {slot['id']} ({','.join(slot['tasks'])}) did not come to "
                            f"its end: again at {slot['time']}")
                    self.write_schedule(data)

    @staticmethod
    def clock(text):
        """The seconds after 0:00 of a time of day "H:MM" or "HH:MM", or None."""
        m = re.fullmatch(r"(\d{1,2}):(\d{2})", (text or "").strip())
        if not m or int(m.group(1)) > 23 or int(m.group(2)) > 59:
            return None
        return int(m.group(1)) * 3600 + int(m.group(2)) * 60

    @staticmethod
    def newest(at, now):
        """The newest moment up to `now` (epoch) at which Beijing's clock read `at` (seconds
        after 0:00)."""
        day, since = divmod(int(now) + BEIJING, 86400)
        return (day if since >= at else day - 1) * 86400 + at - BEIJING

    @staticmethod
    def weekday(moment):
        """The day of the week of the epoch `moment` by Beijing's calendar: 1 (Monday) to 7."""
        return ((int(moment) + BEIJING) // 86400 + 3) % 7 + 1      # (1970-01-01 was a Thursday)

    @staticmethod
    def days_of(text):
        """The days "1,3,5" stands for, sorted ([]: every day, also for "all", "" and all seven),
        or None for anything else."""
        text = (text or "").strip().lower()
        if text in ("", "all"):
            return []
        parts = text.split(",")
        if not all(re.fullmatch(r"[1-7]", d) for d in parts):
            return None
        days = sorted({int(d) for d in parts})
        return [] if len(days) == 7 else days

    @staticmethod
    def days_text(days):
        return "every day" if not days else "days " + ",".join(str(d) for d in days)

    def read_schedule(self):
        """SCHEDULE's content (hold sched_lock); slots that are not whole are left out."""
        try:
            with open(SCHEDULE, encoding="utf-8") as f:
                data = json.load(f)
        except OSError:
            return {"next": 1, "slots": []}
        except ValueError:
            log_once(f"{SCHEDULE} cannot be read (not JSON): no slot runs until it is set anew")
            return {"next": 1, "slots": []}
        slots = [x for x in (data.get("slots") if isinstance(data, dict) else None) or []
                 if isinstance(x, dict) and isinstance(x.get("id"), int) and self.clock(x.get("time")) is not None
                 and isinstance(x.get("tasks"), list) and x["tasks"] and all(isinstance(t, str) for t in x["tasks"])]
        for x in slots:                     # (the days as a sorted list of 1..7; no key: every day)
            days = x.get("days")
            days = sorted({d for d in days if isinstance(d, int) and not isinstance(d, bool) and 1 <= d <= 7}) \
                if isinstance(days, list) else []
            if days and len(days) < 7:
                x["days"] = days
            else:
                x.pop("days", None)
            if not (self.every_of(x) and isinstance(x.get("at"), (int, float)) and not isinstance(x.get("at"), bool)):
                x.pop("every", None)        # (no interval slot, or not a whole one: a slot by the clock)
                x.pop("at", None)
        nxt = data.get("next") if isinstance(data, dict) else None
        return {"next": max([nxt if isinstance(nxt, int) else 1] + [x["id"] + 1 for x in slots]), "slots": slots}

    @staticmethod
    def write_schedule(data):
        tmp = f"{SCHEDULE}.{os.getpid()}.tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
        os.replace(tmp, SCHEDULE)           # (never a half-written file)

    def schedule_view(self):
        """What /schedule answers: the slots by their time, with the tasks' names."""
        try:
            names = {x["id"]: x.get("name", x["id"]) for x in self.scripts()}
        except Exception:                   # (a list that cannot be read: the ids)
            names = {}
        with self.sched_lock:
            slots = self.read_schedule()["slots"]
        return {"now": time.strftime("%H:%M", time.gmtime(time.time() + BEIJING)),
                "window": SCHEDULE_WINDOW // 60,
                "slots": [{"id": x["id"], "time": x["time"], "tasks": x["tasks"], "on": bool(x.get("on")),
                           "days": x.get("days", []), "every": x.get("every", 0), "at": x.get("at"),
                           "names": [names.get(t, f"{t}（列表里没有了）") for t in x["tasks"]]}
                          for x in sorted(slots, key=lambda x: (self.clock(x["time"]), x["id"]))]}

    def schedule_edit(self, op, slot_id=None, at=None, tasks=None, on=None, days=None):
        """/schedule?op=save[&id=N]&time=HH:MM&tasks=a,b[&on=0|1][&days=1,3,5|all] (no id: a new
        slot), op=on&id=N&on=0|1, op=days&id=N&days=1,3,5|all, op=delete&id=N. "ok", or what is
        wrong (shown in the panel). `days`: the days of the week the slot runs on, 1 (Monday)
        to 7 by Beijing's calendar; "all" (and all seven) is every day; a save without them
        leaves an old slot's days as they are. A slot that was saved, switched on or given
        other days runs from its next time on, not for a time that passed before."""
        listed = {x["id"]: x for x in self.scripts()}
        known = set(listed)
        which = None if days is None else self.days_of(days)
        if days is not None and which is None:
            return "星期要写成 1 到 7（1 是周一，7 是周日），用逗号隔开；all 是每天"
        with self.sched_lock:
            data = self.read_schedule()
            slot = None
            if slot_id is not None:
                slot = next((x for x in data["slots"] if str(x["id"]) == str(slot_id)), None)
                if slot is None:
                    return f"没有这个时段（{slot_id}）"
            if op == "delete" and slot is not None:
                data["slots"].remove(slot)
            elif op == "on" and slot is not None and on in ("0", "1"):
                slot["on"], slot["fired"] = on == "1", time.time()  # (an interval slot that is due runs now: its "at")
            elif op == "days" and slot is not None and which is not None:
                slot["fired"] = time.time()
            elif op == "save":
                seconds = self.clock(at)
                if seconds is None:
                    return "时间要写成 HH:MM（北京时间，00:00 到 23:59）"
                ids = [t for t in (tasks or "").split(",") if t]
                if not ids:
                    return "至少选一个任务"
                if len(ids) > SCHEDULE_TASKS:
                    return f"一个时段最多 {SCHEDULE_TASKS} 个任务"
                missing = [t for t in ids if t not in known]
                if missing:
                    return f"脚本列表里没有: {', '.join(missing)}"
                lone = next((t for t in ids if self.every_of(listed[t])), None)
                if lone is not None and len(ids) > 1:
                    return f"「{listed[lone].get('name', lone)}」按间隔重复，要单独放一个时段，不能和别的任务排在一起"
                if slot is None:
                    if len(data["slots"]) >= SCHEDULE_SLOTS:
                        return f"最多 {SCHEDULE_SLOTS} 个时段"
                    slot = {"id": data["next"], "on": True}
                    data["next"] += 1
                    data["slots"].append(slot)
                clock = f"{seconds // 3600:02d}:{seconds // 60 % 60:02d}"
                kept = slot.get("every") and slot.get("time") == clock and slot.get("tasks") == ids
                slot.update(time=clock, tasks=ids, fired=time.time())
                if on in ("0", "1"):
                    slot["on"] = on == "1"
                every = self.every_of(listed[ids[0]])
                if every and kept:          # (saved as it was: its next run stays, also one that is due now)
                    slot.update(every=every)
                elif every:                 # (a task that repeats by an interval: first at this time, then by it)
                    slot.update(every=every, tries=0)
                    slot.pop("began", None)
                    self.set_at(slot, self.next_at(seconds, time.time()))
                else:
                    for key in ("every", "at", "tries", "began"):
                        slot.pop(key, None)
            else:
                return "op 要是 save、on（带 id 和 on=0|1）、days（带 id 和 days）或 delete（带 id）"
            if which is not None and op != "delete":
                if which:
                    slot["days"] = which
                else:
                    slot.pop("days", None)
            self.write_schedule(data)
            log(f"schedule: {op} {slot['id']}: {slot['time']} {','.join(slot['tasks'])} "
                f"({'on' if slot.get('on') else 'off'}, "
                + (f"then every {slot['every']} min" if slot.get("every") else self.days_text(slot.get("days"))) + ")")
        return "ok"

    def due_slot(self, mark=False):
        """The slot whose time has come and that was not dealt with yet (a copy; of several the
        one due longest), or None. A slot that is due for longer than SCHEDULE_WINDOW is
        written off for the day. `mark`: the one returned is written down as dealt with."""
        now = time.time()
        with self.sched_lock:
            data = self.read_schedule()
            best, changed = None, False
            for slot in data["slots"]:
                if "fired" not in slot:     # (a file written by hand: from its next time on)
                    slot["fired"], changed = now, True
                if not slot.get("on"):
                    continue
                if slot.get("every"):       # (by its interval: due from "at" on, on any day, however late)
                    if slot["at"] <= now and (best is None or slot["at"] < best[0]):
                        best = (slot["at"], slot)
                    continue
                t = self.newest(self.clock(slot["time"]), now)
                if t <= slot["fired"]:
                    continue
                if slot.get("days") and self.weekday(t) not in slot["days"]:
                    continue                # (not one of its days: its time of today is nothing to it)
                if now - t >= SCHEDULE_WINDOW:
                    log(f"schedule: the slot of {slot['time']} could not run within {SCHEDULE_WINDOW // 60} min "
                        f"of its time (the service was down, or busy): left out today")
                    slot["fired"], changed = t, True
                elif best is None or t < best[0]:
                    best = (t, slot)
            if best is not None and mark:
                best[1]["fired"], changed = best[0], True
                if best[1].get("every"):    # (not due again while its task runs; the task's end sets the real time)
                    best = (best[0], dict(best[1]))
                    live = next(x for x in data["slots"] if x["id"] == best[1]["id"])
                    live.update(fired=now, began=now)
                    self.set_at(live, now + live["every"] * 60)
            if changed:
                self.write_schedule(data)
            return dict(best[1], due=best[0]) if best is not None else None

    def drop_chain(self, why, failed=False):
        """The slot at work is given up (hold self.lock): its tasks that are still to come do
        not run, and what ran before it is not brought back. `failed`: not by the user's word
        (for an interval slot: see interval_cut)."""
        chain, self.chain = self.chain, None
        if chain is not None and chain["slot"] is not None:
            try:
                self.interval_cut(chain["slot"], failed)
            except Exception as e:
                log(f"schedule: {type(e).__name__}: {e}")
        if chain is not None:
            rest = chain["tasks"][chain["next"]:]
            log(f"schedule: the slot{' of ' + chain['time'] if chain['time'] else ''} is given up ({why})"
                + (f"; not run: {', '.join(rest)}" if rest else "")
                + (f"; {chain['backs'][0]} is not brought back" if chain["backs"] else ""))

    def begin_slot(self, backs):
        """The slot that is due becomes the one at work; `backs`: the scripts to come back to
        after its tasks, the nearest first. False when none is due."""
        slot = self.due_slot(mark=True)
        if slot is None:
            return False
        with self.lock:
            self.chain = {"slot": slot["id"], "time": slot["time"], "tasks": list(slot["tasks"]), "next": 0,
                          "backs": list(backs), "sid": None, "gen": None}
            self.chain_idle = None
        log(f"schedule: the slot of {slot['time']}: {', '.join(slot['tasks'])}"
            + (f"; {backs[0]} comes back afterwards" if backs else ""))
        return True

    def chain_next(self):
        """The next task of the slot at work; after the last one, the slot that fell due
        meanwhile, else the script that ran before the slot. A task that cannot be started (it
        is not in the list any more) is left out."""
        while True:
            with self.lock:
                chain, stops = self.chain, self.stop_count
                if chain is None:
                    return
                sid = None
                if chain["next"] < len(chain["tasks"]):
                    sid = chain["tasks"][chain["next"]]
                    chain["next"] += 1
                else:
                    self.chain = None
            if sid is not None:
                try:
                    res = self.start(sid, chained=True)
                except Exception as e:      # (adb hanging, a list that cannot be read)
                    res = f"error: {e}"
                if res == "ok":
                    return
                log(f"schedule: {sid} was not started: {res}")
                try:                        # (one that repeats by an interval: again soon, not an interval later)
                    self.interval_done(self.find(sid), -1, by_hand=False)
                except Exception as e:
                    log(f"schedule: {sid}'s next time was not set ({type(e).__name__}: {e})")
                continue
            backs = chain["backs"]
            if self.begin_slot(backs):
                continue
            with self.lock:
                if self.stop_count != stops:        # (停止 meanwhile: nothing is brought back)
                    return
                if len(backs) > 1:                  # (behind it, what an earlier slot had stopped: see __init__)
                    self.chain = {"slot": None, "time": None, "tasks": [], "next": 0, "backs": backs[1:],
                                  "sid": backs[0], "gen": None}
                    self.chain_idle = None
                self.save_state(*(backs + [None, None])[:2])
            if backs:
                log(f"schedule: the slot's tasks are done; {backs[0]} comes back")
                self.start_retrying(backs[0])
            return

    def schedule_tick(self):
        """One look at the clock: a slot that is due begins, unless one is at work, a script
        that is not restarted runs (it is waited for), or the service is busy with itself."""
        with self.term_lock:
            if self.restarting:
                return
        if self.updating:
            return
        with self.lock:
            running = self.proc is not None and self.proc.poll() is None
            script, stopping = (self.script if running else None), self.stopping
            chain, backs = self.chain, None
            if chain is not None:
                if running or self.start_lock.locked():
                    self.chain_idle = None
                elif self.chain_idle is None:
                    self.chain_idle = time.monotonic()
                elif time.monotonic() - self.chain_idle > CHAIN_IDLE:
                    self.drop_chain(f"none of its tasks has run for {CHAIN_IDLE // 60} min", failed=True)
                if not (running and not stopping and chain["next"] >= len(chain["tasks"])
                        and script["id"] == chain.get("sid") and self.restartable(script)):
                    return                  # (its tasks are not done: a slot that is due waits)
                # its last task runs and is one that restarts, maybe one that never ends: a slot that is
                # due stops it, as it stops any such script, and brings it back; behind it, what this
                # slot had stopped (it comes back when the task does end by itself)
                backs = [script["id"]] + [b for b in chain["backs"] if b != script["id"]][:1]
        if self.start_lock.locked():
            return                          # (a start is under way: what runs after it is what the slot stops)
        slot = self.due_slot()
        if slot is None:
            return
        if script is not None and (stopping or not self.restartable(script)):
            log_once(f"schedule: the slot of {slot['time']} ({int(slot['due'])}) waits for {script['id']} to end")
            return
        if backs is None:
            # (what comes back after the slot: the script it stops, else the one state.json names, which
            # is between two of its restarts)
            one = script["id"] if script is not None else self.saved_running()
            backs = [one] if one else []
        if self.begin_slot(backs):
            self.chain_next()

    def schedule_loop(self):
        self.ready.wait()                   # (startup first: what state.json names is running again)
        while True:
            try:
                self.schedule_tick()
            except Exception as e:
                log_once(f"schedule: {type(e).__name__}: {e}")
            time.sleep(SCHEDULE_POLL)

    # ------------------------------------------------------------------ update
    def update(self, force=False, api=False):
        """The code of GitHub's main. One at a time; `updating` tells the panel what it is at (the
        fetch may take minutes). Code that came from the Mac and is newer than GitHub's commit
        (not pushed yet) is kept unless `force`: the update would put older code back. `api`:
        through api.github.com without a try by git."""
        if not os.path.isdir(f"{APP}/.git"):
            return "the code is a copy from the Mac (cp.sh code); run `cp.sh code --github` once"
        if not self.update_lock.acquire(blocking=False):
            return "已经在更新了：" + (self.updating or "")
        try:
            if self.restarting:             # (the hand-over of the last update waits for the script: a
                return "服务正在重启，稍后再点更新"     # new supervisor.py now would start unchecked)
            return self.update_locked(force, api)
        finally:
            self.updating = None
            self.update_lock.release()

    @staticmethod
    def local_code_time():
        try:
            with open(LOCAL_CODE) as f:
                return int(f.read().split()[0])
        except (OSError, ValueError, IndexError):
            return None

    # (what curl and git say when the network is the trouble; a certificate problem, which names
    # ssl too, is the phone's clock or its CA files and does not pass by itself)
    NETWORK_ERRORS = ("too slow", "timed out", "timeout", "could not resolve", "failed to connect",
                      "couldn't connect", "connection", "recv failure", "send failure", "empty reply",
                      "early eof", "rpc failed", "hung up", "unexpected disconnect", "ssl", "tls", "http/2")

    def git_step(self, args, timeout, env=None):
        """One git command of an update in the checkout: (ok, output). A download that stalls
        ends after a minute (lowSpeed) instead of holding the update. One that outlasts
        `timeout` gets SIGTERM, on which git removes its lock files itself; SIGKILL only when
        that does not end it. Both go to its whole group (its transport helper holds the output
        pipe too)."""
        git = ["git", "-C", APP, "-c", "http.lowSpeedLimit=1000", "-c", "http.lowSpeedTime=60"]
        proc = subprocess.Popen(git + args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env,
                                start_new_session=True)
        try:
            out, _ = proc.communicate(timeout=timeout)
            return proc.returncode == 0, out.strip() or f"git {args[0]}: exit {proc.returncode}"
        except subprocess.TimeoutExpired:
            for sig in (signal.SIGTERM, signal.SIGKILL):
                try:
                    os.killpg(proc.pid, sig)
                except (ProcessLookupError, PermissionError):
                    pass
                try:
                    proc.communicate(timeout=15)
                    break
                except subprocess.TimeoutExpired:
                    continue
            if sig == signal.SIGKILL:
                self.clear_locks()          # (it could not remove its own: the next try needs them gone)
            return False, f"git {args[0]}: {timeout // 60} 分钟没做完"

    def network_trouble(self, out):
        """The output of a failed download step tells of the network (or it ran out of time).
        git's error lines (fatal:, error:) decide, all lines when there is none: one about a
        certificate rules the network out (the lines after it only follow from it), a warning
        or hint that names one does not."""
        if "分钟没做完" in out:
            return True
        lines = out.lower().splitlines()
        errors = [line for line in lines if line.lstrip().startswith(("fatal:", "error:"))] or lines
        return (not any("certificate" in line for line in errors)
                and any(k in line for line in errors for k in self.NETWORK_ERRORS))

    def retried(self, what, step):
        """A download step `step() -> (ok, output)`, tried once more when the network failed it
        (GitHub is slow from the phone at times); `what` is shown in the panel meanwhile."""
        for attempt in (1, 2):
            self.updating = what + ("，第 2 次尝试" if attempt == 2 else "")
            ok, out = step()
            if ok:
                return True, out
            log(f"update: {what}: try {attempt} failed: " + out.replace("\n", " | "))
            if not self.network_trouble(out):
                break                       # (a second try would fail the same way)
        return False, out

    def download_failed(self, step, out):
        if self.network_trouble(out):
            return "更新失败（手机连 GitHub 不稳，稍后再点）: " + out
        return f"更新失败（{step}）: " + out

    def scratch_checkout(self):
        """The contents of the files that changed, downloaded by a checkout of FETCH_HEAD into a
        scratch index and folder (the checkout itself holds no contents it does not need:
        blob:none). Cut off or failed, nothing of the real checkout is half done, and the reset
        after it needs no network. A scratch of its own for every try."""
        with tempfile.TemporaryDirectory(dir=f"{HOME}/tmp", prefix=SCRATCH) as scratch:
            os.mkdir(f"{scratch}/tree")
            env = dict(os.environ, GIT_DIR=f"{APP}/.git", GIT_INDEX_FILE=f"{scratch}/index",
                       GIT_WORK_TREE=f"{scratch}/tree")
            return self.git_step(["read-tree", "--reset", "-u", "FETCH_HEAD"], 300, env)

    @staticmethod
    def git_at_work():
        """A git runs on this phone that may hold a lock: any git (cp.sh code --github by hand,
        the maintenance a fetch leaves running in the background) but the lock-free ones of
        code_version (--no-optional-locks; the panel asks for the status every few seconds)."""
        try:
            pids = [p for p in os.listdir("/proc") if p.isdigit()]
        except OSError:
            return False
        for pid in pids:
            try:
                with open(f"/proc/{pid}/cmdline", "rb") as f:
                    argv = f.read().decode("utf-8", "replace").split("\0")
            except OSError:
                continue                    # (gone meanwhile)
            name = os.path.basename(argv[0])
            if (name == "git" or name.startswith("git-")) and "--no-optional-locks" not in argv:
                return True
        return False

    def clear_locks(self):
        """The lock files a killed git left in the checkout's .git (index.lock, shallow.lock, a
        ref's, the config's, ...). Only a running git holds a lock: with none at work every lock
        there is stale and goes, whatever its age; with one at work all stay. (A git that starts
        meanwhile fails on a stale lock, it does not take it over; a lock that is not the file
        seen at the look any more is that git's and stays.)"""
        def identity(path):
            st = os.stat(path)
            return st.st_ino, st.st_mtime_ns, st.st_size

        seen = {}
        for root, _, names in os.walk(f"{APP}/.git"):
            for name in names:
                if name.endswith(".lock"):
                    try:
                        seen[os.path.join(root, name)] = identity(os.path.join(root, name))
                    except OSError:
                        pass                # (gone meanwhile)
        if not seen or self.git_at_work():
            return
        for lock, was in seen.items():
            try:
                if identity(lock) != was:
                    continue                # (another one by now: taken by a git that started since)
                os.remove(lock)
                log(f"update: removed a stale {os.path.relpath(lock, APP)}")
            except OSError:
                pass                        # (gone meanwhile)

    def clear_leftovers(self):
        """What an update that was cut off left (the supervisor killed, the phone rebooted): its
        scratch folders and git's locks."""
        tmp = f"{HOME}/tmp"
        os.makedirs(tmp, exist_ok=True)
        for name in os.listdir(tmp):
            if name.startswith(SCRATCH):
                shutil.rmtree(f"{tmp}/{name}", ignore_errors=True)
        self.clear_locks()

    def update_locked(self, force, api=False):
        """git first; through api.github.com when git cannot reach github.com (throttled from
        some phones: the handshake passes, then no data), when it could not lately, or when
        asked for (`api`). Then what both ways share."""
        began = time.monotonic()
        self.clear_leftovers()
        self.drop_api_mark(stale_only=True)
        if api or time.time() < self.git_blocked():
            how = ("network", "asked for" if api else "git could not reach github.com lately")
        else:
            how = self.update_by_git(force)
            self.block_git(time.time() + API_AGAIN if how[0] == "network" else 0)
        if how[0] == "network":
            log("update: through api.github.com (" + how[1].splitlines()[-1][:160] + ")")
            # (the panel and cp.sh wait 2100 s for all of an update: what git used up is taken off)
            budget = max(120, min(540, 1700 - (time.monotonic() - began)))
            how = self.update_by_api(force, asked=api, budget=budget)
        if how[0] != "done":
            return how[1]
        return self.finish_update(how[1])

    @staticmethod
    def git_blocked():
        """Until when (epoch s) updates skip git, 0 when they do not."""
        try:
            with open(GIT_BLOCKED) as f:
                return float(f.read().strip())
        except (OSError, ValueError):
            return 0.0

    @staticmethod
    def block_git(until):
        """Updates skip git until `until` (it could not reach github.com); 0 lifts that."""
        if until:
            with open(GIT_BLOCKED, "w") as f:
                f.write(str(int(until)))
        elif os.path.exists(GIT_BLOCKED):
            os.remove(GIT_BLOCKED)

    def git_head(self):
        r = subprocess.run(["git", "--no-optional-locks", "-C", APP, "rev-parse", "HEAD"],
                           capture_output=True, text=True, timeout=60)
        return r.stdout.strip() if r.returncode == 0 else ""

    def git_files(self):
        """What git tracks of the checkout; OSError when git does not tell."""
        try:
            r = subprocess.run(["git", "--no-optional-locks", "-C", APP, "ls-files", "-z"],
                               capture_output=True, timeout=60)
        except subprocess.TimeoutExpired:
            raise OSError("git ls-files 60 秒没答")
        if r.returncode != 0:
            raise OSError("git ls-files: " + r.stderr.decode("utf-8", "replace").strip()[:120])
        return {path for path in r.stdout.decode("utf-8", "replace").split("\0") if path}

    def drop_api_mark(self, stale_only=False):
        """API_VERSION goes once git's HEAD says what the code is (an update by git; with
        `stale_only`, a HEAD that moved since, by cp.sh code --github without a supervisor),
        and with it the files the API had added that git does not track: the commit they
        came with had them, HEAD's has not."""
        api = self.api_version()
        if not api:
            return
        try:
            if stale_only and api.get("head") == self.git_head():
                return
            tracked = self.git_files()
            for path in api.get("files", []):
                if in_checkout(path) and path not in tracked and os.path.lexists(f"{APP}/{path}"):
                    os.remove(f"{APP}/{path}")
                    log(f"update: removed {path} (it came through the API and is gone from the repo)")
            os.remove(API_VERSION)
        except (OSError, subprocess.TimeoutExpired) as e:
            log(f"update: the API mark stays for now: {e}")

    def too_old(self, fetched_time, fetched, force):
        """The answer when GitHub's commit is older than code that came from the Mac, else None."""
        local = self.local_code_time()
        if force or local is None or fetched_time is None or fetched_time >= local:
            return None
        log(f"update: GitHub's main ({fetched}) is older than the code from the Mac on this phone: kept")
        return f"没有更新：GitHub 上的代码（{fetched}）比手机上从电脑推来的代码旧，还没推送？推送后再点更新"

    def update_by_git(self, force):
        """The checkout brought to GitHub's main by git: ("done", fresh), fresh when it changed
        the code; ("answer", text) when it stops here; ("network", output) when the network
        kept git from github.com (the update then goes through the API)."""
        ok, out = self.retried("正在从 GitHub 拉代码（可能要几分钟）",
                               lambda: self.git_step(["fetch", "-q", "--depth", "1", "origin", "main"], 300))
        if not ok:
            return ("network", out) if self.network_trouble(out) else ("answer", self.download_failed("拉代码", out))
        r = subprocess.run(["git", "-C", APP, "log", "-1", "--format=%ct %h %cd", "--date=format:%m-%d %H:%M",
                            "FETCH_HEAD"], capture_output=True, text=True)
        try:
            fetched_time, fetched = int(r.stdout.split()[0]), r.stdout.split(None, 1)[1].strip()
        except (ValueError, IndexError):
            fetched_time, fetched = None, "?"
        answer = self.too_old(fetched_time, fetched, force)
        if answer:
            return "answer", answer
        r = subprocess.run(["git", "-C", APP, "rev-parse", "HEAD", "FETCH_HEAD"], capture_output=True, text=True)
        heads = r.stdout.split()
        same = r.returncode == 0 and len(heads) == 2 and heads[0] == heads[1]
        dirty = True                        # (changes from the Mac, or by the API, in the checkout)
        for attempt in (1, 2):              # (--no-renames: no file contents are fetched for it)
            try:
                r = subprocess.run(["git", "--no-optional-locks", "-C", APP, "status", "--porcelain", "-uno",
                                    "--no-renames"], capture_output=True, text=True, timeout=60)
                dirty = r.returncode != 0 or bool(r.stdout.strip())
                break
            except subprocess.TimeoutExpired:   # (twice: counted as changed, the script is restarted)
                log(f"update: git status got no answer in 60 s (try {attempt})")
        if not same:                        # (else: all is here)
            ok, out = self.retried("正在下载改动的文件", self.scratch_checkout)
            if not ok:
                return (("network", out) if self.network_trouble(out)
                        else ("answer", self.download_failed("下载文件", out)))
        fresh = not same or dirty           # (this update changes the code)
        if fresh:
            self.code_changed = True        # (until a script starts on it: also when this update fails)
        self.updating = "正在换上新代码"
        ok, out = self.git_step(["reset", "-q", "--hard", "FETCH_HEAD"], 120)
        if not ok:
            log("update failed: " + out.replace("\n", " | "))
            return "answer", "更新失败（换代码）: " + out
        ok, out = self.git_step(["sparse-checkout", "set", "--no-cone"] + SPARSE, 120)
        if not ok:                          # (the code is updated; only the file list stays as it was)
            log("update: sparse-checkout set failed: " + out.replace("\n", " | "))
        self.drop_api_mark()                # (HEAD says again what the code is)
        return "done", fresh

    # ---- through api.github.com
    def api_repo(self):
        """https://api.github.com/repos/OWNER/NAME of the checkout's origin, None when it is not
        on github.com."""
        r = subprocess.run(["git", "-C", APP, "remote", "get-url", "origin"], capture_output=True, text=True)
        m = re.search(r"github\.com[:/]+([^/\s]+)/([^/\s]+?)(?:\.git)?/?\s*$", r.stdout)
        return f"https://api.github.com/repos/{m.group(1)}/{m.group(2)}" if m else None

    @staticmethod
    def api_get(url, accept="application/vnd.github+json", limit=120):
        """(body, requests left this hour) of a GET at api.github.com, the body read within
        `limit` s; OSError with a short reason otherwise."""
        req = urllib.request.Request(url, headers={"User-Agent": "cloudphone-updater", "Accept": accept,
                                                   "X-GitHub-Api-Version": "2022-11-28"})
        end = time.monotonic() + limit
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                chunks = []
                while True:
                    if time.monotonic() > end:
                        raise OSError(f"下载 {limit} 秒没完")
                    chunk = r.read(65536)
                    if not chunk:
                        break
                    chunks.append(chunk)
                left = r.headers.get("X-RateLimit-Remaining", "")
                return b"".join(chunks), int(left) if left.isdigit() else None
        except urllib.error.HTTPError as e:
            if e.code in (403, 429) and e.headers.get("X-RateLimit-Remaining") == "0":
                raise OSError("这个小时的请求次数用完了（不登录每小时 60 次），过一会儿再点")
            raise OSError(f"HTTP {e.code} {e.reason}")
        except urllib.error.URLError as e:
            raise OSError(str(e.reason))
        except http.client.HTTPException as e:  # (the body was cut off)
            raise OSError(f"连接中断（{type(e).__name__}）")

    def api_blob(self, repo, sha):
        """A file's contents by git's name for them, checked against that name; one more try."""
        for attempt in (1, 2):
            try:
                data, _ = self.api_get(f"{repo}/git/blobs/{sha}", accept="application/vnd.github.raw")
                if blob_sha(data) != sha:
                    raise OSError("下载的内容和清单上的校验值对不上")
                return data
            except OSError as e:
                if attempt == 2:
                    raise
                log(f"update: api: {sha[:7]}: {e}; once more")

    def checkout_files(self):
        """The repo's files the phone has: what git tracks of the checkout, and what an update
        through the API added to it."""
        files = {path for path in self.git_files() if in_checkout(path)}
        files.update(path for path in self.api_version().get("files", []) if in_checkout(path))
        return files

    def update_by_api(self, force, asked=False, budget=540):
        """The update through api.github.com: the newest commit, its list of files, and the
        contents of those that differ from the phone's (by git's names for contents). They
        come down into a scratch folder, each checked, and only then go into the checkout; files
        the commit has no more are removed. git's HEAD stays where it was: API_VERSION tells
        the commit. `asked`: by cp.sh update --api, not after a failure of git. All of it ends
        within `budget` s. ("done", fresh) or ("answer", text); when the API could not do it,
        the next update tries git again."""
        way = "备用线路 api.github.com" if asked else "github.com 拉不动，备用线路 api.github.com 也不行"

        def failed(why):
            self.block_git(0)
            log(f"update: api failed: {why}")
            return "answer", f"更新失败（{way}）: {why}"

        repo = self.api_repo()
        if repo is None:
            return failed("手机上的仓库不是 github.com 的")
        end = time.monotonic() + budget
        try:
            self.updating = ("走备用线路（api.github.com）" if asked
                             else "github.com 拉不动，改走备用线路（api.github.com）")
            body, _ = self.api_get(f"{repo}/commits/main")
            head = json.loads(body)
            sha = head["sha"]
            fetched_time = calendar.timegm(time.strptime(head["commit"]["committer"]["date"], "%Y-%m-%dT%H:%M:%SZ"))
            label = sha[:7] + time.strftime(" %m-%d %H:%M", time.localtime(fetched_time))    # (the phone's time)
            answer = self.too_old(fetched_time, label, force)
            if answer:
                return "answer", answer
            self.updating = "备用线路：正在比较文件"
            body, left = self.api_get(f"{repo}/git/trees/{sha}?recursive=1")
            tree = json.loads(body)
            if tree.get("truncated"):
                return failed("文件清单太长，GitHub 没给全")
            listed = {e["path"] for e in tree["tree"]}      # (all of the commit: also what is not fetched,
            wanted = {e["path"]: (e["sha"], e["mode"])      # a link, which stays as the phone has it)
                      for e in tree["tree"]
                      if e.get("type") == "blob" and e.get("mode") in ("100644", "100755") and in_checkout(e["path"])}
            if not wanted:
                return failed("清单里没有手机要的文件")
            need = []
            for path, (name, _) in sorted(wanted.items()):
                try:
                    with open(f"{APP}/{path}", "rb") as f:
                        have = blob_sha(f.read())
                except OSError:
                    have = None
                if have != name:
                    need.append(path)
            gone = sorted(path for path in self.checkout_files()
                          if path not in listed and os.path.lexists(f"{APP}/{path}"))
            if len(need) > API_MAX_FILES:
                return failed(f"有 {len(need)} 个文件要下载，备用线路一次最多 {API_MAX_FILES} 个。"
                              "等 github.com 通了再点，或用电脑推（cp.sh code）")
            if left is not None and len(need) > left:
                return failed(f"要下载 {len(need)} 个文件，这个小时只剩 {left} 次请求"
                              "（不登录每小时 60 次），过一会儿再点")
            with tempfile.TemporaryDirectory(dir=f"{HOME}/tmp", prefix=SCRATCH) as scratch:
                for i, path in enumerate(need):
                    if time.monotonic() > end:
                        raise OSError(f"下载超过 {int(budget // 60)} 分钟")
                    self.updating = f"备用线路：正在下载改动的文件（{i + 1}/{len(need)}）"
                    with open(f"{scratch}/{i}", "wb") as f:
                        f.write(self.api_blob(repo, wanted[path][0]))
                    os.chmod(f"{scratch}/{i}", 0o755 if wanted[path][1] == "100755" else 0o644)
                self.updating = "正在换上新代码"
                fresh = bool(need or gone)
                if fresh:
                    self.code_changed = True    # (until a script starts on it: also when this fails)
                for i, path in enumerate(need):
                    os.makedirs(os.path.dirname(f"{APP}/{path}"), exist_ok=True)
                    os.replace(f"{scratch}/{i}", f"{APP}/{path}")
                for path in gone:
                    os.remove(f"{APP}/{path}")
            tmp = API_VERSION + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump({"sha": sha, "label": label, "files": sorted(wanted), "head": self.git_head()}, f)
            os.replace(tmp, API_VERSION)
            log(f"update: api: {label}: {len(need)} file(s) fetched, {len(gone)} removed")
            return "done", fresh
        except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired) as e:
            return failed(str(e))

    def finish_update(self, fresh):
        """After the code is there, by git or by the API: the phone files, the panel app, the
        supervisor itself, the running script. `fresh`: this update changed the code."""
        changed = self.copy_phone_files()
        if os.path.exists(LOCAL_CODE):      # (code and phone files are GitHub's now)
            os.remove(LOCAL_CODE)
        apk = self.panel_apk()              # (the phone's own, where it has one: the checkout's is left aside)
        panel = os.path.exists(apk) and sha1(apk) != self.read(PANEL_SHA)
        there = sha1(f"{HOME}/supervisor.py")       # (None: not readable right now, so not to be started)
        failed = there is not None and there == self.unloadable
        # (also after cp.sh code copied it; not one that failed its load check: this one goes on)
        own = there is not None and there != LOADED and not failed
        # (`fresh` by itself: a script started while the code was being changed cleared the mark)
        if not (fresh or self.code_changed or changed or panel or own):
            log(f"update: nothing new ({self.code_version()})")
            return (f"已是最新: {self.code_version()}"     # (the script goes on: no restart for nothing)
                    + ("（新的服务代码加载不了，仍用现在的）" if failed else ""))
        msg = f"updated to {self.code_version()}" + (", installing the new panel app" if panel else "")
        log(msg + (f"; phone files changed: {', '.join(changed)}" if changed else ""))
        if own:
            with self.term_lock:                # (no start slips in before the hand-over)
                if self.restarting:
                    return msg + "; the supervisor is restarting already"
                self.restarting = True
            # (what this update changed for a running script, should the new supervisor not
            # start: its code, or a list of scripts with its arguments; not the supervisor's files)
            for_script = fresh or any(name.startswith("scripts.") for name in changed)
            threading.Thread(target=self.reexec, args=(panel, for_script), daemon=True).start()
            return msg + ", restarting the supervisor"
        with self.lock:                         # (a script being stopped by hand stays stopped)
            running = self.proc is not None and self.script is not None and not self.stopping
            sid = self.script["id"] if running else None
        if running:
            result = self.start(sid, chained=self.chain is not None)   # (a slot's task stays that)
            msg += ", restarted" if result == "ok" else f"; {result}"
        else:
            self.code_changed = False           # (nothing runs on the old code)
        if panel:                               # (after the answer: the install restarts the panel)
            threading.Thread(target=lambda: (time.sleep(2), self.install_panel()), daemon=True).start()
        return msg

    @staticmethod
    def read(path):
        try:
            with open(path) as f:
                return f.read().strip()
        except OSError:
            return None

    @staticmethod
    def panel_apk():
        """The panel app this phone installs: its own (OWN_PANEL) where it has one, else the
        checkout's."""
        return OWN_PANEL if os.path.exists(OWN_PANEL) else PANEL_APK

    @staticmethod
    def adb_install(apk, deadline, *flags):
        """`adb install` of the panel app `apk`. The cloud phone's install check refuses
        one now and then (INSTALL_FAILED_VERIFICATION_FAILURE) and passes it on the next try.
        One try may take 300 s; the tries end by `deadline` (monotonic): 6 min for an install,
        and 5.5 more, counted from before the uninstall, for the one after it. A hand-over of the
        supervisor waits for install_panel: these 11.5 min at most, and the few adb calls
        around them (30 s each)."""
        for attempt in (1, 2, 3):
            left = deadline - time.monotonic()
            if left < 5:
                raise RuntimeError("panel app install: out of time")
            try:
                return adb("install", *flags, apk, timeout=min(300, left))
            except subprocess.TimeoutExpired:
                raise RuntimeError("adb install: no answer")
            except RuntimeError as e:
                if "VERIFICATION_FAILURE" not in str(e) or attempt == 3:
                    raise
                log(f"panel app: refused by the phone's install check (try {attempt}); again in 10 s")
                time.sleep(10)

    def install_panel(self):
        """Install the phone's panel app (panel_apk) through the phone's own adb (runtime
        permissions granted: no dialog over the game), then start it without opening its panel.
        One signed with another machine's key is installed afresh."""
        try:
            apk = self.panel_apk()          # (the same file for the install and for what is noted of it)
            connect_adb()
            deadline = time.monotonic() + 360
            try:
                self.adb_install(apk, deadline, "-r", "-g")
            except RuntimeError as e:
                if "UPDATE_INCOMPATIBLE" not in str(e):
                    raise
                # (the time of a whole install try after the uninstall, which may take 30 s: no
                # panel at all is worse than a late restart)
                again = max(deadline, time.monotonic() + 330)
                adb("uninstall", "com.ip.panel")
                self.adb_install(apk, again, "-g")
            with open(PANEL_SHA, "w") as f:
                f.write(sha1(apk))
            adb("shell", "appops", "set", "com.ip.panel", "SYSTEM_ALERT_WINDOW", "allow")
            adb("shell", "am", "start", "-n", "com.ip.panel/.MainActivity", "--ez", "quiet", "true")
            self.panel_note = time.strftime("panel app installed %m-%d %H:%M")
            log("panel app updated")
        except Exception as e:
            self.panel_note = f"panel app install failed: {e}"
            log(f"panel app update failed: {e}")

    @staticmethod
    def copy_phone_files():
        changed = []
        if not os.path.isdir(PHONE_FILES):
            return changed
        for name in os.listdir(PHONE_FILES):
            src, dst = f"{PHONE_FILES}/{name}", f"{HOME}/{name}"
            if os.path.isfile(src) and not (os.path.exists(dst) and filecmp.cmp(src, dst, shallow=False)):
                shutil.copyfile(src, dst)
                if name.endswith(".sh"):
                    os.chmod(dst, 0o755)
                changed.append(name)
        for name in os.listdir(HOME):   # an account's list that is gone from the repo: scripts_file()
            if (name.startswith("scripts.") and name.endswith(".json") and name != "scripts.json"
                    and not os.path.exists(f"{PHONE_FILES}/{name}")):       # would keep choosing it
                os.remove(f"{HOME}/{name}")
                changed.append(f"{name} (removed)")
        return changed

    def load_check(self, new):
        """(ok, why) for a new supervisor.py loaded as a module in a python of its own. A file
        that fails by itself (a syntax error, a failing import, an error at its top level) is
        remembered in `unloadable`: no further try, no restart for it, until it changes. A check
        that gives no verdict (out of time, killed, out of memory, not started: the phone, not
        the file) is made again by the next update. A file that hangs or dies on loading ends
        the same way as the first two, so the third such check of the same file within a day
        is the verdict."""
        checked = sha1(new)                 # (the file the check is about: it may be replaced meanwhile)
        verdict = counted = False
        try:
            r = subprocess.run([sys.executable, "-c", LOAD_CHECK, new], capture_output=True, text=True,
                               timeout=120)
            if r.returncode == 0:
                return True, ""
            why = (r.stderr.strip().splitlines() or [f"exit {r.returncode}"])[-1]
            if r.returncode < 0:
                why, counted = f"the check was killed (signal {-r.returncode})", True
            else:                           # (out of memory is the phone's trouble, in any wording)
                verdict = not any(k in r.stderr for k in ("MemoryError", "Cannot allocate memory",
                                                          "Out of memory", "Errno 12", "ENOMEM"))
        except subprocess.TimeoutExpired:
            why, counted = "the check gave no answer in 120 s", True
        except OSError as e:                # (no python was started: nothing was learnt of the file)
            why = f"the check did not start: {e}"
        if not verdict:
            why += " (no verdict)"
            if counted:                     # (what a file that hangs or dies on loading does too)
                sha, times, since = self.undecided
                if sha != checked or time.time() - since > 24 * 3600:
                    times, since = 0, time.time()
                self.undecided = (checked, times + 1, since)
                verdict = times + 1 >= 3
                why = why[:-1] + f", {times + 1} of 3 in a day)"
        if verdict:
            self.unloadable = checked
        return False, why

    def hand_over(self):
        """The new supervisor.py takes over: the phone's own shell (through adb, outside this
        Linux) runs restart.sh --background, which sends this process SIGTERMs until it is gone
        and then starts the next one (start.sh), and this one ends. Not by an exec in here: the
        exec of a process with threads under proot ended it with signal 11 on both phones
        (2026-11-30, the first update that changed supervisor.py: "proot info: vpid 1:
        terminated with signal 11"), and the service had to be started by hand.

        This process ends only once restart.sh has shown that it waits: its first SIGTERM,
        which on_term turns into exit_instead while `restarting` is set. A restart.sh that
        another cp.sh restart started meanwhile is as good: no second one is launched. Raises
        when no SIGTERM comes within HAND_OVER_WAIT (the shell was not told, or restart.sh
        did not start): nothing is ended then, though a restart.sh that starts late may still
        end this one and start the next."""
        with self.term_lock:
            waited_for = self.exit_instead
        if not waited_for:
            try:
                # (one command with its own stdin and output, put in the background: behind a
                # `cd ... &&` the shell itself waits with the adb session's output in hand, and
                # adb came back only at its timeout, 30 s later)
                adb("shell", f"setsid sh {PHONE_HOME}/restart.sh --background < /dev/null "
                             f">> {PHONE_HOME}/logs/supervisor.log 2>&1 &")
            except subprocess.TimeoutExpired:
                pass                        # (the phone may have got it all the same: the SIGTERM tells)
            end = time.monotonic() + HAND_OVER_WAIT
            while not self.exit_instead:
                if time.monotonic() >= end:
                    raise RuntimeError(f"restart.sh did not show up in {HAND_OVER_WAIT} s (no SIGTERM from it)")
                time.sleep(0.2)
        os._exit(0)                         # (the script is stopped; restart.sh starts the next supervisor)

    def reexec(self, panel=False, restart=True):
        """Start the new supervisor.py (hand_over: a new process); the running script stops and
        the new one resumes it from state.json. A changed panel app is installed first. A new
        file that does not load (it would end the service) is not started, and when the
        hand-over fails this one goes on: either way it takes starts again instead of answering
        服务正在重启 for good. `restart`: the update changed something for a running script,
        which then starts again on it although the supervisor stays."""
        time.sleep(1)                       # (the /update answer goes out first)
        new = f"{HOME}/supervisor.py"
        ok, why = self.load_check(new)
        if not ok:
            log(f"the new supervisor.py does not load ({why}): this one goes on")
        stopped = False
        try:
            if panel:
                self.install_panel()
            if ok and not connect_adb():    # (the hand-over goes through adb: no script is stopped for one
                ok = False                  # that cannot be made)
                log("this Linux's adb does not reach the phone: the new supervisor.py is not started now "
                    "(the next update tries again); this one goes on")
            if ok:
                with self.lock:
                    once = (self.script["id"] if self.proc is not None and self.proc.poll() is None
                            and self.script is not None and not self.restartable(self.script) else None)
                if once:
                    log(f"{once} is stopped for the new supervisor.py and is not started again by it "
                        f"(a script that is not restarted): start it by hand")
                self.stop(remember=False)
                stopped = True
                log("supervisor.py changed: starting it again")
                self.hand_over()            # (does not come back; cp.sh restart meanwhile: its restart.sh
                                            # starts the next one, and no other is launched)
        except Exception as e:
            log(f"restarting the supervisor failed ({e}): this one goes on")
        # (settled while `restarting` still keeps updates out: one that sets the mark comes after)
        with self.lock:
            running = self.proc is not None and self.script is not None and not self.stopping
            sid = self.script["id"] if running else None
            once = running and not self.restartable(self.script)
        again = False
        resume = None
        if stopped:                         # (stopped for the hand-over)
            resume = self.saved_running()
        elif running and once:              # (a script that is not restarted runs on as it is: nothing
            if restart or self.code_changed:    # starts it but the user)
                log(f"{sid} runs on, on the code it was started with: a script that is not restarted is not "
                    f"started again for an update")
        elif running:                       # (it runs on: started again when the update changed
            again = restart or self.code_changed    # something for it, as by an update without a
            resume = sid if again else None         # new supervisor.py; not for a check that only
                                                    # failed once more)
        with self.term_lock:                # (a SIGTERM from here on stops this one by itself; a
            if not stopped and not running:     # start is refused and on record, or goes ahead)
                # (none runs: an automatic start that was refused meanwhile, after a crash, is made
                # now; one given up earlier, or stopped by hand, is not anybody's to bring back)
                resume = self.refused if self.refused == self.saved_running() else None
            self.refused = None
            if not resume:
                self.code_changed = False   # (no script runs on older code than is there)
            self.restarting = False
            leave = self.exit_instead
        if leave:
            try:
                self.stop(remember=False)
            finally:
                os._exit(0)
        if resume:
            self.start_retrying(resume, resume=not again)

    # ------------------------------------------------------------------ state
    @staticmethod
    def save_state(sid, back=None):
        """`sid`: the script a supervisor started again resumes. `back`: the one that comes back
        when `sid`, a timed slot's task, has ended (see start)."""
        with open(STATE, "w") as f:
            json.dump({"running": sid, "back": back} if back else {"running": sid}, f)

    @staticmethod
    def saved_back():
        try:
            with open(STATE) as f:
                return json.load(f).get("back")
        except (OSError, ValueError):
            return None

    @staticmethod
    def saved_running():
        try:
            with open(STATE) as f:
                return json.load(f).get("running")
        except (OSError, ValueError):
            return None

    def status(self):
        with self.lock:
            running = self.proc is not None and self.proc.poll() is None
            script, since, last_exit, logfile, value = self.script, self.since, self.last_exit, self.logfile, self.value
            chain = dict(self.chain) if self.chain is not None and self.chain["slot"] is not None else None
        tail = self.tail(logfile, 8) if logfile and os.path.exists(logfile) else []
        return {"running": script["id"] if running else None,
                "stopping": running and self.stopping,
                "name": script.get("name", script["id"]) if script else None,
                "value": value if running else None,    # (the input it runs with, if it takes one)
                "wanted": self.saved_running(),     # (state.json: what a restart or resume brings back)
                # (a timed slot at work: its time, which of its tasks runs, what comes back after it)
                "slot": {"time": chain["time"], "task": chain["next"], "of": len(chain["tasks"]),
                         "back": chain["backs"][0] if chain["backs"] else None} if chain else None,
                "panel": self.panel_note,
                "updating": self.updating,
                "since": since if running else None,
                "last_exit": last_exit, "tail": tail, "code": self.code_version()}

    @staticmethod
    def tail(path, n):
        with open(path, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - 64 * 1024))
            return f.read().decode("utf-8", "replace").splitlines()[-n:]


SUP = Supervisor()


class Handler(BaseHTTPRequestHandler):
    def reply(self, code, body, ctype="application/json"):
        data = body.encode("utf-8") if isinstance(body, str) else json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        try:
            if u.path == "/scripts":
                return self.reply(200, SUP.listing())
            if u.path == "/status":
                return self.reply(200, SUP.status())
            if u.path == "/schedule":
                return self.reply(200, SUP.schedule_view())
            if u.path == "/log":
                n = int(q.get("n", ["200"])[0])
                path = SUP.logfile
                return self.reply(200, "\n".join(SUP.tail(path, n)) if path and os.path.exists(path) else "",
                                  "text/plain")
        except Exception as e:      # (a broken scripts.json, a bad n)
            return self.reply(500, {"error": str(e)})
        self.reply(404, {"error": "unknown"})

    def do_POST(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        try:
            if u.path == "/start":
                return self.reply(200, {"result": SUP.start(q.get("id", [""])[0], value=q.get("value", [None])[0])})
            if u.path == "/stop":
                return self.reply(200, {"result": SUP.stop()})
            if u.path == "/schedule":
                one = lambda key: q.get(key, [None])[0]
                result = SUP.schedule_edit(one("op"), one("id"), one("time"), one("tasks"), one("on"), one("days"))
                return self.reply(200, dict(SUP.schedule_view(), result=result))
            if u.path == "/update":
                return self.reply(200, {"result": SUP.update(force=q.get("force", ["0"])[0] == "1",
                                                              api=q.get("api", ["0"])[0] == "1")})
        except Exception as e:      # (shown in the panel)
            return self.reply(500, {"result": f"error: {e}"})
        self.reply(404, {"error": "unknown"})

    def log_message(self, fmt, *args):
        pass                        # (the panel polls every few seconds)


def main():
    log(f"supervisor on 127.0.0.1:{PORT}, code {SUP.code_version()}")
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)     # (fails here when one runs already)
    with open(SUPERVISOR_PID, "w") as f:
        f.write(str(os.getpid()))

    def on_term(signum, frame):
        """cp.sh restart: the script ends at its safe point (up to STOP_GRACE) on a thread, so
        the server keeps answering meanwhile; it resumes under the next supervisor."""
        with SUP.term_lock:
            if SUP.restarting:              # (an update's hand-over is under way: this is the SIGTERM of
                                            # the restart.sh it waits for, or of a cp.sh restart: either
                                            # way that restart.sh starts the next one once this one is gone)
                SUP.exit_instead = True
                return
            SUP.restarting = True

        def stop_and_exit():
            try:
                SUP.stop(remember=False)
            finally:
                os._exit(0)
        threading.Thread(target=stop_and_exit, daemon=True).start()
    signal.signal(signal.SIGTERM, on_term)

    def startup():
        try:
            try:                            # (an interval slot whose run the service's own restart cut off)
                SUP.interval_cut(None, failed=True)
            except Exception as e:
                log(f"schedule: {type(e).__name__}: {e}")
            resume_saved()
        finally:
            SUP.ready.set()                 # (the schedule: only now, not across what is resumed here)

    def resume_saved():
        with SUP.start_lock:                # (a 开始 meanwhile waits: no second script beside a leftover)
            SUP.stop_leftover()
            # the adb server lives in this long-running proot: short `run.sh` calls (peek,
            # cp.sh sh) then find it instead of forking one that would keep their proot waiting
            connect_adb()
        resume = SUP.saved_running()
        try:
            script = SUP.find(resume) if resume else None
        except Exception:                   # (a scripts list that cannot be read: start() says so, and tries again)
            script = None
        if script is not None and not SUP.restartable(script):
            # (remembered by a supervisor older than this rule: see start)
            log(f"{resume} ran when the last supervisor ended: a script that is not restarted is not started "
                f"again (start it by hand)")
            SUP.save_state(None)
            resume = None
        if resume:
            back = SUP.saved_back()
            if back and back != resume:     # (a timed slot's task ran when the last supervisor ended: the
                with SUP.lock:              # slot's other tasks are dropped, what ran before it comes back)
                    SUP.chain = {"slot": None, "time": None, "tasks": [], "next": 0, "backs": [back],
                                 "sid": resume, "gen": None}
            log(f"resuming {resume}" + (f" (a timed slot's task; {back} comes back after it)" if SUP.chain else ""))
            SUP.start_retrying(resume)
    threading.Thread(target=startup, daemon=True).start()
    threading.Thread(target=SUP.schedule_loop, daemon=True).start()
    server.serve_forever()


if __name__ == "__main__":
    main()
