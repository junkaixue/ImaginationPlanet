"""The supervisor's rule for scripts that are not restarted (a dry run, the day's routine: started
by the user and by nothing else), tested on a home folder of its own: no game, no adb, other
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
    json.dump([{"group": "t", "id": "loop", "name": "loop", "args": ["loop.py"]},
               {"group": "t", "id": "once", "name": "once", "args": ["loop.py"], "restart": False},
               {"group": "t", "id": "dry", "name": "dry", "args": ["loop.py", "--dry"]}],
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
finally:
    SUP.stop()

# 5. a supervisor started again (main: its startup) on what an older supervisor left in state.json
def serve(state, port):
    json.dump({"running": state}, open(f"{home}/state.json", "w"))
    out = open(f"{home}/serve.log", "w")
    p = subprocess.Popen([sys.executable, "-u", os.path.abspath(__file__), SRC, "serve", home, str(port)],
                         stdout=out, stderr=subprocess.STDOUT)
    status = None
    for _ in range(40):
        time.sleep(0.5)
        try:
            status = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{port}/status", timeout=3).read())
            if state != "loop" or status["running"]:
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
status, text = serve(None, 18767)
check("a supervisor started again with nothing remembered starts nothing", status.get("running") is None and "resuming" not in text)
subprocess.run(["pkill", "-f", f"{home}/app/loop.py"], capture_output=True)
shutil.rmtree(home, ignore_errors=True)
print("FAILED: " + "; ".join(fails) if fails else "all passed", flush=True)
sys.exit(1 if fails else 0)
