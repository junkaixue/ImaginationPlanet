"""The arena step's lead rule of daily_tasks.py (as the first with more than --arena-lead points
over the second, anybody on the challenge list is fought and the list is not refreshed to find
him: the user's rule, and their number), without a device: the targets a look at the arena
gives, and what ArenaFight.fight_targets does with the lists under them. ArenaFight's pages are
stubs: a list is five places, a fight that is won takes the 挑战 off its place, one that is lost
leaves it there, a refresh brings the next list.

    myenv/bin/python cloudphone/tests/arena_lead_test.py"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
import daily_tasks as dt

ROW = 100       # logical px from one place of the list to the next


def rows_stub(self):
    return [(0, ROW * i, d) for i, d in enumerate(self.lists[0]) if i not in self.closed]


def fight_stub(self, x, y, score):
    place = round(y / ROW)
    self.fought.append(score)
    self.tickets_now -= 1
    if score in self.lost:
        return "over"                       # (the row keeps its 挑战)
    self.closed.add(place)
    return "win"


def refresh_stub(self, paid_left=0):
    if paid_left <= 0 or len(self.lists) < 2:
        return None
    self.lists.pop(0)
    self.closed = set()
    self.refreshes += 1
    self.paid_refreshes += 1
    return "paid"


dt.ArenaFight.challenge_rows = rows_stub
dt.ArenaFight.fight = fight_stub
dt.ArenaFight.refresh = refresh_stub


class Fake(dt.DailyTasks):
    def __init__(self, lists, lead=dt.ARENA_LEAD, lost=()):
        self.arena_lead, self.ahead, self.fought_rows = lead, None, []
        self.lists = [list(l) for l in lists]       # the scores a list shows, one list after the other
        self.closed, self.lost = set(), set(lost)   # the places without 挑战; the scores a fight is lost against
        self.stop_requested = self.no_paid_refresh = self.tickets_out = self.dry_run = False
        self.max_refreshes, self.paid_refreshes, self.refresh_fail = 60, 0, None
        self.fought, self.refreshes, self.tickets_now = [], 0, 10
        self.state = {"day": dt.game_day(), "done": {}, "arena_fights": 0}

    def read_tickets(self):
        return self.tickets_now

    def wait_list(self, seconds):
        return True

    def keep_page(self, name):
        pass

    def save_debug(self, name):
        pass

    def rounds_of(self, rank, score, top, n):
        """n rounds as ArenaFight.round makes them: the look (due, targets), then the list."""
        came = []
        for _ in range(n):
            self.due(rank, score, top)
            floor, ceiling, _ = self.targets(rank, top)
            came.append(self.fight_targets(floor, ceiling))
        return came


ok = True


def check(what, got, want):
    global ok
    good = got == want
    ok &= good
    print(("ok   " if good else "FAIL ") + what + ("" if good else f": {got!r}, not {want!r}"), flush=True)


FAR = (1, 1907, (1907, 1678, 1644))         # the first, 229 ahead: anybody
NEAR = (1, 1851, (1851, 1734, 1644))        # the first, 117 ahead: the second (rows from 1690 on)

f = Fake([[]])
for rank, score, top, want in (
        NEAR + ((1690, None),),
        (1, 1864, (1864, 1734, 1644), (1690, None)),       # 130 ahead: not more than 130
        (1, 1865, (1865, 1734, 1644), (0, None)),          # 131 ahead
        FAR + ((0, None),),
        (2, 1700, (1900, 1700, 1644), dt.second_span(2, (1900, 1700, 1644))[:2]),   # not the first: as before
        (5, 1500, (1900, 1700, 1644), dt.second_span(5, (1900, 1700, 1644))[:2])):
    f.due(rank, score, top)
    check(f"rank {rank}, {score} against {top[1]}", f.targets(rank, top)[:2], want)
f.due(*FAR)
f.due(3, 1600, (1907, 1678, 1600))
check("a lead is not kept from a look as the first to one as the third", f.targets(3, (1907, 1678, 1600))[:2],
      dt.second_span(3, (1907, 1678, 1600))[:2])
g = Fake([[]], lead=50)
g.due(*NEAR)
check("--arena-lead 50: 117 ahead is anybody", g.targets(1, NEAR[2])[:2], (0, None))

# anybody: the rows of the list, two a round (ROUND_FIGHTS), the best first; nothing is refreshed
f = Fake([["1644", "968", "987", "852"], ["1700", "900"]])
check("anybody, a list with rows: two rounds", f.rounds_of(*FAR, 2), ["fought", "fought"])
check("... its four rows, the best first", f.fought, ["1644", "987", "968", "852"])
check("... no refresh", f.refreshes, 0)
check("a list with nobody left: one refresh, then its rows", (f.rounds_of(*FAR, 1), f.fought[4:], f.refreshes),
      (["fought"], ["1700", "900"], 1))

# a fight that is lost leaves the row its 挑战: it is not fought again, the other rows are
f = Fake([["1700", "987", "968"], ["1650", "1600", "900"]], lost={"1700"})
check("a lost row is fought once", (f.rounds_of(*FAR, 2), f.fought, f.refreshes),
      (["fought", "fought"], ["1700", "987", "968"], 0))
check("... with only that row left the list is refreshed, and the new list's rows at any place are fought",
      (f.rounds_of(*FAR, 2), f.fought[3:], f.refreshes), (["fought", "fought"], ["1650", "1600", "900"], 1))

# a score that is not read: any row will do
f = Fake([["9?7", None, "852"]])
check("anybody: rows whose score is read in part or not at all are fought",
      (f.rounds_of(*FAR, 2), f.fought, f.refreshes), (["fought", "fought"], ["9?7", "852", "?"], 0))

# the second (117 ahead): as before
f = Fake([["1644", "968"], ["1001", "915"], ["852", "1734"]])
check("the second: refreshed until he is on the list", (f.rounds_of(*NEAR, 1), f.fought, f.refreshes),
      (["fought"], ["1734"], 2))
f = Fake([["1734", "968"], ["1"]], lost={"1734"})
check("the second: fought again after a fight that was lost", (f.rounds_of(*NEAR, 1), f.fought, f.refreshes),
      (["fought"], ["1734", "1734"], 0))
f = Fake([[None, "968"], ["1734"]])
check("the second: a score not read at all holds the list (it may be his): no refresh",
      (f.rounds_of(*NEAR, 1), f.fought, f.refreshes), (["blocked"], [], 0))
f = Fake([["1644", "1734", "968"], ["900"]])
f.rounds_of(*NEAR, 1)
check("from the second to anybody on the same list: the row fought before is not fought again",
      (f.rounds_of(*FAR, 1), f.fought, f.refreshes), (["fought"], ["1734", "1644", "968"], 0))

# no ticket: nothing is fought or refreshed, whatever the lead
f = Fake([["1644", "968"], ["1"]])
f.tickets_now = 0
check("no ticket left", (f.rounds_of(*FAR, 1), f.fought, f.refreshes, f.tickets_out), (["blocked"], [], 0, True))

print("all passed" if ok else "FAILED", flush=True)
sys.exit(0 if ok else 1)
