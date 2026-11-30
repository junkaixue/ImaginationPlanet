#!/system/bin/sh
# Start the supervisor (supervisor.py, http://127.0.0.1:8765) unless it is running. It is
# detached from the calling shell (adb from the Mac, or the panel app's local adb), so it lives
# on after that shell ends; a reboot of the phone ends it. supervisor.pid is written by the
# supervisor itself (its own pid, not proot's: a SIGTERM to it stops the script first).
D=/data/local/tmp/ip
mkdir -p $D/logs
running() {   # the pid in supervisor.pid is a live supervisor (not a reused pid after a reboot)
  [ -f $D/supervisor.pid ] && cat /proc/$(cat $D/supervisor.pid)/cmdline 2>/dev/null | tr '\0' ' ' | grep -q supervisor.py
}
if running; then
  echo "supervisor already running (pid $(cat $D/supervisor.pid))"
  exit 0
fi
# One start at a time: after an update's hand-over (restart.sh) the service is away for a few
# seconds, and a tap on 启动服务 in them ran a second start.sh, which took the first one's
# supervisor.pid away and started a python that failed on the port. The lock is a folder with
# the holder's pid; one left by a start.sh that is gone is taken over.
mkdir -p $D/tmp
L=$D/tmp/start.lock
i=0
while ! mkdir $L 2>/dev/null; do
  h=$(cat $L/pid 2>/dev/null)
  if [ -n "$h" ] && [ ! -d /proc/$h ]; then rm -rf $L; continue; fi
  if running; then
    echo "supervisor started by another start.sh (pid $(cat $D/supervisor.pid))"
    exit 0
  fi
  i=$((i + 1))
  if [ $i -ge 30 ]; then rm -rf $L; continue; fi    # (a holder without a pid file, or stuck)
  sleep 1
done
echo $$ > $L/pid
trap 'rm -rf $L' EXIT
if running; then    # (the other start.sh finished between the first look and the lock)
  echo "supervisor already running (pid $(cat $D/supervisor.pid))"
  exit 0
fi
rm -f $D/supervisor.pid
cd $D
setsid nohup ./run.sh /usr/bin/python3 -u /ip/supervisor.py >> $D/logs/supervisor.log 2>&1 < /dev/null &
for i in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15; do
  sleep 1
  if running; then
    echo "supervisor started (pid $(cat $D/supervisor.pid))"
    exit 0
  fi
done
echo "supervisor did not start; see $D/logs/supervisor.log"
tail -5 $D/logs/supervisor.log
exit 1
