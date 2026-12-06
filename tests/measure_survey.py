"""Times the crew's measuring of the worktrees (crew.survey) on a real repository, and git in other repositories meanwhile.

    python -I tests/measure_survey.py --repo <repository> --at-once 8 --untracked all --out <file.json>
        [--evict <large file on another disk> --evict-gb 16] [--disk "3 I:"]
        [--probe-repo <repository>] [--status-repo <repository>]

This is a tool for a person or a session to run by hand, never a test: unittest does not collect it, since its name
does not begin with test_. It is how the numbers in plugin/docs/decisions.md, entry "2026-12-06: the measuring of the
worktrees on a spinning disk", were taken, kept so that the next measuring is done the same way. Run it through the
turn (`bowline crew run -- python -I tests/measure_survey.py ...`), because it holds the disk for minutes.

It measures what `crew refresh` measures, with the same functions (crew.Place, crew.survey_tree), and changes two
things only: how many worktrees are measured at a time (--at-once; crew.survey uses crew.SURVEY_AT_ONCE) and the
--untracked-files mode of git status (--untracked; crew.survey_tree asks for all). It does not measure again a
worktree that git gave no answer about, as crew.survey does, so that each git command's time is its first try's;
such a worktree is named under perTree with its "unanswered" commands. It writes nothing into the repository it
measures, not even the crew's record of the measuring.

Each run has three parts:
1. Optionally, the file cache is made cold: --evict reads that many gigabytes of a large file on another disk, so
   that Windows' file cache, which keeps what was read from every disk in the memory that is free, drops what it kept
   of the measured disk. Windows gives no way to empty it without administrator rights.
2. Fifteen seconds of quiet, while the probes run alone: their time on an idle disk.
3. The measuring, while the probes go on, and ten seconds after it.

The probes are small git commands in other repositories on the same disk, each started again two seconds after the
last one ended: `git log -1` and `git cat-file -p` of a loose object not read before in --probe-repo, and
`git status --porcelain` in --status-repo. The first two stand for a session's git that needs the disk, the last for
one whose files the cache may still hold. --disk names the disk's performance counters (Windows only, through
typeperf), sampled every second: how many requests waited in its queue, and how long a read took.
"""

import argparse
import concurrent.futures
import csv
import json
import os
import statistics
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "plugin", "scripts"))
import crew  # noqa: E402

COUNTERS = ["Current Disk Queue Length", "Avg. Disk sec/Read", "Disk Reads/sec", "% Idle Time"]


def evict(path, gigabytes):
    """Reads `gigabytes` of a file through the file cache, eight megabytes at a time, and returns the seconds taken."""
    began = time.monotonic()
    left = int(gigabytes * 1024 ** 3)
    with open(path, "rb") as handle:
        while left > 0:
            chunk = handle.read(min(left, 8 * 1024 ** 2))
            if not chunk:
                handle.seek(0)
                continue
            left -= len(chunk)
    return time.monotonic() - began


def loose_objects(repo):
    """The names of the loose objects in a repository's git folder, newest folder last."""
    code, out = crew.git(repo, "rev-parse", "--git-common-dir")
    folder = os.path.join(repo, out.strip()) if code == 0 and not os.path.isabs(out.strip()) else out.strip()
    names = []
    for sub in sorted(os.listdir(os.path.join(folder, "objects"))):
        if len(sub) == 2:
            names += [sub + rest for rest in os.listdir(os.path.join(folder, "objects", sub)) if len(rest) == 38]
    return names


class Probe(threading.Thread):
    """Runs one command again and again until stopped, two seconds after the last ended, and keeps each run's time."""

    def __init__(self, name, make, start):
        super().__init__(daemon=True)
        self.name, self.make, self.start_at, self.runs = name, make, start, []
        self.stopping = threading.Event()

    def run(self):
        while not self.stopping.is_set():
            command = self.make()
            began = time.monotonic()
            try:
                code = subprocess.run(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                      stdin=subprocess.DEVNULL, timeout=600).returncode
            except subprocess.TimeoutExpired:
                code = -1
            self.runs.append({"at": round(began - self.start_at, 2), "seconds": round(time.monotonic() - began, 3),
                              "code": code})
            self.stopping.wait(2)


def summary(values):
    if not values:
        return None
    ordered = sorted(values)
    return {"n": len(values), "median": round(statistics.median(ordered), 3), "max": round(ordered[-1], 3),
            "p90": round(ordered[min(len(ordered) - 1, int(len(ordered) * 0.9))], 3), "first": round(values[0], 3)}


def disk_counters(path, start_wall, phases):
    """The disk's counters, per phase: the mean and the most of each, from typeperf's CSV."""
    try:
        with open(path, newline="", encoding="utf-8", errors="replace") as handle:
            rows = list(csv.reader(handle))
    except OSError:
        return None
    if len(rows) < 2:
        return None
    header = rows[0]
    found = {}
    for row in rows[1:]:
        if len(row) != len(header):
            continue
        try:
            stamp = time.mktime(time.strptime(row[0].split(".")[0], "%m/%d/%Y %H:%M:%S")) - start_wall
        except ValueError:
            continue
        phase = next((name for name, (low, high) in phases.items() if low <= stamp < high), None)
        if phase is None:
            continue
        for title, cell in zip(header[1:], row[1:]):
            counter = next((c for c in COUNTERS if title.endswith("\\" + c)), None)
            try:
                value = float(cell)
            except ValueError:
                continue
            if counter:
                found.setdefault(phase, {}).setdefault(counter, []).append(value)
    return {phase: {counter: {"mean": round(statistics.mean(values), 4), "max": round(max(values), 4),
                              "samples": len(values)} for counter, values in counters.items()}
            for phase, counters in found.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--repo", required=True)
    parser.add_argument("--at-once", type=int, default=8)
    parser.add_argument("--untracked", choices=["all", "normal", "no"], default="all")
    parser.add_argument("--evict")
    parser.add_argument("--evict-gb", type=float, default=16)
    parser.add_argument("--disk")
    parser.add_argument("--probe-repo")
    parser.add_argument("--status-repo")
    parser.add_argument("--quiet-seconds", type=float, default=15)
    parser.add_argument("--hold", action="store_true",
                        help="keep the check before an edit from starting a measuring of its own while this runs")
    parser.add_argument("--label", default="")
    parser.add_argument("--out", required=True)
    options = parser.parse_args()
    result = {"label": options.label, "repo": options.repo, "atOnce": options.at_once, "untracked": options.untracked,
              "began": time.strftime("%Y-%m-%d %H:%M:%S")}

    # While it runs, the check before an edit in the measured repository starts no measuring of its own: the marker it
    # reads (crew_edit.measuring_path) is kept younger than the five minutes after which it would start one. Any other
    # measuring, such as a session's look, still writes the crew's record, and its time tells that one ran beside.
    state = crew.state_dir(crew.common.repo_root(options.repo))
    marker, record = os.path.join(state, "changed.measuring"), os.path.join(state, "changed.json")
    mine = f"measure_survey {os.getpid()}\n"
    holding = threading.Event()

    def hold():
        while True:
            try:
                os.makedirs(state, exist_ok=True)
                with open(marker, "w", encoding="utf-8") as handle:
                    handle.write(mine)
            except OSError:
                pass
            if holding.wait(20):
                return

    if options.hold:
        threading.Thread(target=hold, daemon=True).start()

    def written(path):
        try:
            return os.path.getmtime(path)
        except OSError:
            return None

    record_before = written(record)
    objects = loose_objects(options.probe_repo) if options.probe_repo else []
    if options.evict:
        result["evictSeconds"] = round(evict(options.evict, options.evict_gb), 1)
        result["evictGb"] = options.evict_gb

    start, start_wall = time.monotonic(), time.time()
    counter_file = options.out + ".disk.csv"
    perf = None
    if options.disk and os.name == "nt":
        paths = [f"\\PhysicalDisk({options.disk})\\{name}" for name in COUNTERS]
        perf = subprocess.Popen(["typeperf", *paths, "-si", "1", "-o", counter_file, "-f", "CSV", "-y"],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)

    probes = []
    if options.probe_repo:
        probes.append(Probe("log", lambda: ["git", "-C", options.probe_repo, "log", "-1", "--format=%H"], start))
        if objects:
            pending = list(reversed(objects))
            probes.append(Probe("object", lambda: ["git", "-C", options.probe_repo, "cat-file", "-p",
                                                   pending.pop() if pending else objects[0]], start))
    if options.status_repo:
        probes.append(Probe("status", lambda: ["git", "--no-optional-locks", "-C", options.status_repo, "status",
                                               "--porcelain"], start))
    for probe in probes:
        probe.start()
    time.sleep(options.quiet_seconds if probes else 0)

    # The measuring, as crew.survey does it, with every git command timed.
    calls, lock = [], threading.Lock()
    plain_git = crew.git

    def timed_git(folder, *args):
        args = tuple(f"--untracked-files={options.untracked}" if a.startswith("--untracked-files=") else a for a in args)
        began = time.monotonic()
        code, out = plain_git(folder, *args)
        with lock:
            calls.append({"tree": os.path.basename(folder), "command": args[0], "at": round(began - start, 2),
                          "seconds": round(time.monotonic() - began, 3), "code": code})
        return code, out

    crew.git = timed_git
    survey_began = time.monotonic()
    place = crew.Place(options.repo)
    place_seconds = time.monotonic() - survey_began
    per_tree = {}

    def one(tree):
        began = time.monotonic()
        record = crew.survey_tree(tree, place.base)
        per_tree[tree["name"]] = {"seconds": round(time.monotonic() - began, 2), "uncommitted": record["uncommitted"],
                                  "untracked": record["untracked"], "dirty": record["dirty"],
                                  "unanswered": record.get("unanswered") or []}
        return record

    with concurrent.futures.ThreadPoolExecutor(max_workers=options.at_once) as pool:
        list(pool.map(one, place.trees))
    survey_ended = time.monotonic()
    crew.git = plain_git
    time.sleep(10 if probes else 0)
    for probe in probes:
        probe.stopping.set()
    for probe in probes:
        probe.join(timeout=620)
    ended = time.monotonic()
    if perf:
        perf.terminate()
        perf.wait(timeout=10)
    holding.set()
    if options.hold:
        try:
            with open(marker, encoding="utf-8") as handle:
                ours = handle.read() == mine
            if ours:
                os.remove(marker)       # the next stale record may start a measuring again, as before this run
        except OSError:
            pass
    record_after = written(record)
    result["recordWrittenBeside"] = record_after != record_before

    quiet = (0, survey_began - start)
    during = (survey_began - start, survey_ended - start)
    after = (survey_ended - start, ended - start + 1)
    result.update({
        "trees": len(place.trees), "placeSeconds": round(place_seconds, 2),
        "surveySeconds": round(survey_ended - survey_began, 1),
        "byCommand": {name: {"n": len(times), "sum": round(sum(times), 1), "median": round(statistics.median(times), 2),
                             "max": round(max(times), 2)}
                      for name in sorted({c["command"] for c in calls})
                      for times in [[c["seconds"] for c in calls if c["command"] == name]]},
        "untrackedTotal": sum(t["untracked"] for t in per_tree.values()),
        "uncommittedTotal": sum(t["uncommitted"] for t in per_tree.values()),
        "perTree": per_tree, "calls": calls,
        "probes": {probe.name: {phase: summary([r["seconds"] for r in probe.runs if low <= r["at"] < high])
                                for phase, (low, high) in (("quiet", quiet), ("during", during), ("after", after))}
                   for probe in probes},
        "probeRuns": {probe.name: probe.runs for probe in probes},
        "disk": disk_counters(counter_file, start_wall, {"quiet": quiet, "during": during, "after": after})
        if perf else None,
    })
    with open(options.out, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(result, handle, indent=1)
    brief = {key: result[key] for key in ("label", "atOnce", "untracked", "evictSeconds", "trees", "placeSeconds",
                                          "surveySeconds", "byCommand", "untrackedTotal", "uncommittedTotal",
                                          "probes", "disk", "recordWrittenBeside") if key in result}
    print(json.dumps(brief, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
