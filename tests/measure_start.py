"""Times the hook at a session's start (doctor --brief) on a real repository, step by step, and git in another meanwhile.

    python -I tests/measure_start.py --repo <repository> [--scripts <a plugin's scripts folder>]
        [--evict <large file on another disk> --evict-gb 16] [--probe-repo <repository>]

This is a tool for a person or a session to run by hand, never a test: unittest does not collect it, since its name
does not begin with test_. The numbers in plugin/docs/decisions.md, entry "2026-12-11: what a session's start reads",
were taken this way. --scripts measures another version of bowline, such as one written out by `git archive`, so that
two versions can be run in turns. It runs the hook's own code under the hook's own budget, and keeps it from writing
its records, so nothing changes in the repository. --evict first reads that many gigabytes of a file on another disk,
so that Windows' file cache drops what it kept of the measured one (see measure_survey.py). --probe-repo names a
repository on the same disk whose loose objects are asked for one after another while the hook runs, as another
session's git would. Prints one line: the seconds, whether the budget cut the start short, the seconds of each step,
and the probes' median and longest.
"""

import argparse
import collections
import contextlib
import io
import os
import subprocess
import sys
import threading
import time
import types

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from measure_survey import evict, loose_objects  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--repo", required=True)
    parser.add_argument("--scripts")
    parser.add_argument("--evict")
    parser.add_argument("--evict-gb", type=float, default=16)
    parser.add_argument("--probe-repo")
    options = parser.parse_args()
    if options.scripts:
        for name in [name for name, module in sys.modules.items() if os.path.basename(
                os.path.dirname(getattr(module, "__file__", None) or "")) == "scripts"]:
            del sys.modules[name]                           # this repository's own, which measure_survey imports
        sys.path.insert(0, os.path.abspath(options.scripts))
    import budget
    import common
    import crew
    import decisions
    import doctor
    if options.scripts and not os.path.samefile(os.path.dirname(doctor.__file__), options.scripts):
        raise SystemExit(f"measured {doctor.__file__}, not {options.scripts}")

    objects = loose_objects(options.probe_repo)[::-1] if options.probe_repo else []
    if options.evict:
        evict(options.evict, options.evict_gb)
    seconds, probes, done = collections.Counter(), [], threading.Event()

    def stepped(module, name, label):
        function = getattr(module, name)

        def timed(*args, **kwargs):
            began = time.perf_counter()
            try:
                return function(*args, **kwargs)
            finally:
                seconds[label] += time.perf_counter() - began
        setattr(module, name, timed)

    stepped(doctor, "others_line", "others")
    stepped(crew, "waiting_line", "waiting")
    stepped(decisions, "start_line", "sentence")
    stepped(crew, "link_findings", "links")
    if hasattr(budget, "start_listing"):
        stepped(budget, "start_listing", "listing")
    else:
        stepped(common, "listed_files", "listing")
    doctor.save_watch = lambda *args: None
    crew.Waiting.keep = lambda self: None
    doctor.hook_facts = lambda: {}

    def probe():
        for name in objects:
            if done.is_set():
                return
            began = time.perf_counter()
            subprocess.run(["git", "-C", options.probe_repo, "cat-file", "-s", name], stdin=subprocess.DEVNULL,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            probes.append(time.perf_counter() - began)
            done.wait(0.3)

    other = threading.Thread(target=probe)
    other.start()
    out, began = io.StringIO(), time.monotonic()
    with common.budget(doctor.START_BUDGET_SECONDS, began), contextlib.redirect_stdout(out):
        try:
            doctor.do_brief(types.SimpleNamespace(repo=options.repo, no_memory=False))
        except common.OutOfTime:
            print("did not finish")
    total = time.monotonic() - began
    done.set()
    other.join()
    words = f"{total:5.1f} s, {'cut short' if 'did not finish' in out.getvalue() else 'complete'}; "
    words += ", ".join(f"{label} {spent:.1f}" for label, spent in seconds.items())
    if probes:
        probes.sort()
        words += f"; git elsewhere: median {probes[len(probes) // 2]:.2f}, longest {probes[-1]:.2f} of {len(probes)}"
    print(words)
    return 0


if __name__ == "__main__":
    sys.exit(main())
