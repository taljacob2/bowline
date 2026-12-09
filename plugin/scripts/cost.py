"""What Claude Code's sessions spent, and on what: every request of a repository's sessions, read from their
transcripts and weighed by the kind of token it used.

    python -I scripts/bowline.py cost [--days <n> | --from <date> [--to <date>]] [--all] [--sessions]
                                      [--repo <path>] [--json]

Why. A session's use is mostly not what it writes. Every request sends the whole conversation again, and Claude Code's
prompt cache makes that cheap, not free: what the cache holds is read at a small price, what it does not hold is
written into it at more than the price of plain input, and a conversation that has grown long is read again at every
tool call. On the first user's machine, on 2026-12-09, 130 days of transcripts held 73,890 requests: at list prices,
53% of their weight was reading the conversation again from the cache, 28% writing into the cache, 7% thinking and 12%
every other word the models wrote. One session of five weeks, whose median request carried 538,000 tokens, weighed
56% of it all. None of that could be seen before it was counted, and the question that started the count, whether a
cheaper model for the mechanical steps would save anything, has no answer without it (plugin/docs/decisions.md,
2026-12-09). So this report says where the use went: by kind, by model and effort, by how much each request carried,
by what was written into the cache a second time and why, by week, and by the sessions that weighed most; with
--sessions by every session of that time, the heaviest first, so that what any one of them spent can be looked up
afterwards.

What is read. The transcripts in Claude Code's project folders for this repository, the main checkout's and every
worktree's, removed worktrees' too, and their subagents' (--all: every project on this machine). Of a transcript only
the lines that hold a request, a compaction's mark or the session's title are read, and only numbers and names are
taken from them: of each request its time, its model, its effort, its token counts (input, cache read, cache written
for five minutes and for an hour, output, thinking), whether it ran in fast mode, whether a subagent made it, how it
ended, and how long its text and its tool calls' arguments are, which splits its output between the two; and the
session's title, to name the sessions. Never a prompt, a reply, a tool's input or its result.
Nothing is kept and nothing is sent.

A request is counted once: a message fills several lines of a transcript, and a session that carries another
session's conversation on holds that session's requests too.

The weight. A cache read costs a fortieth to a tenth of plain input and output five times plain input, so a count of
tokens says little. Each kind is weighed at its list price in dollars per million tokens (cost.prices in
defaults.json, read from Anthropic's pricing page on the date in cost.pricesReadOn). On a subscription plan nobody
pays that sum; it shows which part is large. A model the table does not name is counted and left out of the weights,
and the report says so.

What it cannot say. Whether a cheaper model or a lower effort would have done the same work: that needs a trial, not a
count. How a subscription plan weighs each kind of token against its limits: that is not published.
"""

import argparse
import datetime
import json
import os
import re
import statistics
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402

# The kinds of use, in the order the report lists them, each in the words a person reads.
KINDS = (
    ("read", "reading the conversation again, from the cache"),
    ("write", "writing new content into the cache"),
    ("input", "input that was not cached"),
    ("thinking", "thinking"),
    ("tools", "tool calls: commands and file contents written out"),
    ("text", "text written to the person"),
    ("output", "output whose thinking was not recorded apart"),
)
# A pause after which the cache has expired: the main conversation's entries last an hour on a subscription plan and
# five minutes with an API key (Claude Code's documentation, prompt-caching.md, read 2026-12-09).
LONG_PAUSE_SECONDS = 3600
SHORT_PAUSE_SECONDS = 300
# A request whose prompt is under this share of the one before it follows a compaction, also where no mark of one
# stands between them in the transcript.
SHRUNK_SHARE = 0.6
# How many sessions, models with their efforts, and with --all repositories, the report names before it sums the rest;
# --sessions names every session.
SESSIONS_SHOWN = 5
MODELS_SHOWN = 10
REPOSITORIES_SHOWN = 10
TITLE_CHARS = 60
CAUSES = (
    ("pause", "after a pause of over an hour"),
    ("compaction", "after a compaction"),
    ("model", "after the model was changed"),
    ("effort", "after the effort was changed"),
    ("shortPause", "after a pause of over five minutes"),
    ("other", "for a cause the transcript does not show"),
)


def settings(config):
    return config.get("cost") or {}


def plain_model(model):
    """A model's id as the price table names it: without a provider's prefix, a date, a version or a suffix in
    brackets. us.anthropic.claude-opus-4-5-20251101-v1:0 and claude-opus-4-5@20251101 are both claude-opus-4-5."""
    text = str(model or "").lower()
    at = text.find("claude-")
    if at > 0:
        text = text[at:]
    text = re.sub(r"\[[^\]]*\]$", "", text)
    text = re.sub(r"(@\d+|-v\d+(:\d+)?)$", "", text)
    return re.sub(r"-\d{8}$", "", text)


def stamp_seconds(stamp):
    """A transcript's time, such as 2026-12-08T09:59:01.123Z, as seconds, or None."""
    try:
        return datetime.datetime.strptime(str(stamp)[:19], "%Y-%m-%dT%H:%M:%S").replace(
            tzinfo=datetime.timezone.utc).timestamp()
    except (TypeError, ValueError):
        return None


def whole(value):
    return value if isinstance(value, int) and not isinstance(value, bool) and value > 0 else 0


def numbers(usage):
    """A request's token counts from the usage Claude Code recorded. A cache write whose lifetime is not recorded
    counts as one of five minutes, the cheaper of the two; thinking is None where it was not recorded apart."""
    written = whole(usage.get("cache_creation_input_tokens"))
    lifetimes = usage.get("cache_creation") if isinstance(usage.get("cache_creation"), dict) else {}
    hour = min(written, whole(lifetimes.get("ephemeral_1h_input_tokens")))
    details = usage.get("output_tokens_details")
    thinking = details.get("thinking_tokens") if isinstance(details, dict) else None
    return {
        "input": whole(usage.get("input_tokens")), "read": whole(usage.get("cache_read_input_tokens")),
        "write5": written - hour, "write1": hour, "output": whole(usage.get("output_tokens")),
        "thinking": whole(thinking) if isinstance(thinking, int) else None,
        "fast": usage.get("speed") == "fast",
    }


def prompt_of(request):
    """How many tokens a request carried in: what was read from the cache, written into it, and neither."""
    return request["input"] + request["read"] + request["write5"] + request["write1"]


def loaded(raw):
    try:
        fact = json.loads(raw.decode("utf-8", "replace"))
    except ValueError:
        return None
    return fact if isinstance(fact, dict) else None


class Reading:
    """What one run read from the transcripts: the requests inside the window, each once, in the order read."""

    def __init__(self, since, until):
        self.since, self.until = since, until
        self.requests = {}          # a request's id -> the request
        self.order = []
        self.titles = {}            # (project folder, session) -> the session's title
        self.files = 0
        self.opened = set()         # the transcripts whose first request was met
        # The ids met again in another transcript: a session copied from another one, or moved to another folder,
        # holds the other's conversation, its subagents' too. Each request counts once, where it was read first.
        self.repeated = set()

    def read_file(self, path, project, session, nested):
        """Reads one transcript. Only its lines that hold a request's usage, a compaction's mark or a title are
        parsed, and of those only numbers and names are kept."""
        after_compaction = False
        try:
            handle = open(path, "rb")
        except OSError:
            return                          # a transcript removed since the folder was listed
        self.files += 1
        with handle:
            for raw in handle:
                if b'"usage"' in raw and b'"assistant"' in raw:
                    fact = loaded(raw)
                    if fact is None or fact.get("type") != "assistant":
                        continue
                    if self.request_line(fact, path, project, session, nested, after_compaction):
                        after_compaction = False
                elif b'"compactMetadata"' in raw or b'"isCompactSummary"' in raw:
                    fact = loaded(raw)
                    if fact is not None and (fact.get("compactMetadata") is not None or fact.get("isCompactSummary") is True):
                        after_compaction = True
                elif b'"custom-title"' in raw:
                    fact = loaded(raw)
                    if fact is not None and fact.get("type") == "custom-title" and isinstance(fact.get("customTitle"), str):
                        self.titles[(project, session)] = " ".join(fact["customTitle"].split())[:TITLE_CHARS]

    def request_line(self, fact, path, project, session, nested, after_compaction):
        """Takes one line of an assistant's message. A message fills several lines, one per part, each with the
        message's id and its usage; the request is counted once. True when the line began a session's own request
        inside the window, which takes the mark of a compaction before it."""
        message = fact.get("message") if isinstance(fact.get("message"), dict) else {}
        usage = message.get("usage") if isinstance(message.get("usage"), dict) else None
        model = message.get("model")
        if not usage or not isinstance(model, str) or not model or model.startswith("<"):
            return False                    # "<synthetic>" is a message Claude Code wrote itself, with no request
        key = message.get("id") or fact.get("requestId") or fact.get("uuid")
        if not key:
            return False
        began = False
        opens = path not in self.opened     # the first request of this transcript, counted here or not
        self.opened.add(path)
        request = self.requests.get(key)
        if request is not None and request["path"] != path:
            self.repeated.add(key)
            return False
        if request is None:
            at = stamp_seconds(fact.get("timestamp"))
            if at is None or not self.since <= at < self.until:
                return False
            subagent = nested or fact.get("isSidechain") is True
            effort = fact.get("perTurnEffort") or fact.get("effort")
            request = dict(numbers(usage), path=path, project=project, session=session, subagent=subagent, at=at,
                           model=plain_model(model), effort=effort if isinstance(effort, str) else None,
                           text=0, tools=0, stop=None, afterCompaction=bool(after_compaction and not subagent),
                           opens=opens and not subagent)
            self.requests[key] = request
            self.order.append(request)
            began = not subagent
        else:
            later = numbers(usage)
            if later["output"] > request["output"]:
                request.update(later)       # an earlier line of a message can hold the count as it stood then
        if isinstance(message.get("stop_reason"), str):
            request["stop"] = message["stop_reason"]
        for part in message.get("content") or []:
            if not isinstance(part, dict):
                continue
            if part.get("type") == "text" and isinstance(part.get("text"), str):
                request["text"] += len(part["text"])
            elif part.get("type") == "tool_use":
                request["tools"] += len(json.dumps(part.get("input") or {}))
        return began


def transcript_files(folder):
    """Every transcript under a project folder, as (path, session, whether it lies under a session's own folder,
    where Claude Code keeps the transcripts of the session's subagents). The memory folder is not entered."""
    found = []
    for base, dirs, names in os.walk(folder):
        dirs[:] = sorted(name for name in dirs if not (base == folder and name == "memory"))
        parts = os.path.relpath(base, folder).split(os.sep)
        for name in sorted(names):
            if not name.endswith(".jsonl"):
                continue
            nested = parts != ["."]
            found.append((os.path.join(base, name), parts[0] if nested else name[:-len(".jsonl")], nested))
    return found


def project_folders(checkout, everything):
    """The project folders to read: this repository's, the main checkout's and every worktree's, or with everything
    set every project's on this machine. Each as a dict with its name, its path, the repository the name belongs to
    (a worktree's project folder is named after its repository's), and the words that name it to a person. Claude
    Code names a project folder by the checkout's path with a dash for every other character, so a folder that is
    gone can be named only by that."""
    import plans
    projects = os.path.join(common.config_dir(), "projects")
    try:
        names = sorted(name for name in os.listdir(projects) if os.path.isdir(os.path.join(projects, name)))
    except OSError:
        names = []
    main = common.project_folder_name(checkout)
    if not everything:
        own = plans.project_names(checkout)
        names = [name for name in names if plans.same_project(name, own)]
    found = []
    for name in names:
        repository, part, worktree = name.partition(plans.WORKTREE_PART)
        if everything:
            words = repository + (f", the worktree {worktree}" if part else "")
        elif plans.same_project(name, [main]) and not part:
            words = "the main checkout"
        else:
            words = f"the worktree {worktree}" if part else f"the worktree whose project folder is {name}"
        found.append({"name": name, "path": os.path.join(projects, name), "repository": repository, "words": words})
    return found


def read(folders, since, until):
    """Reads every transcript of the folders that was written since the window began."""
    reading = Reading(since, until)
    for folder in folders:
        for path, session, nested in transcript_files(folder["path"]):
            try:
                if os.path.getmtime(path) < since:
                    continue                # last written before the window: it holds no request inside it
            except OSError:
                continue
            reading.read_file(path, folder["name"], session, nested)
    return reading


def rates_for(request, chosen):
    """The prices of a request's model, as (input, output, cache read) in dollars per million tokens, or None when
    the table does not name the model. A model priced by the length of the prompt has its larger prices under
    "large", from "over" tokens; a request in fast mode pays the model's "fast" times every price."""
    entry = (chosen.get("prices") or {}).get(request["model"])
    if not isinstance(entry, dict):
        return None
    large = entry.get("large")
    row = large if isinstance(large, dict) and prompt_of(request) > whole(large.get("over")) else entry
    try:
        times = float(entry.get("fast") or 1) if request["fast"] else 1.0
        return float(row["input"]) * times, float(row["output"]) * times, float(row["cacheRead"]) * times
    except (KeyError, TypeError, ValueError):
        return None


def weigh(request, rates, chosen):
    """A request's weight by kind, in dollars, and the tokens of each kind. The output that is not thinking is split
    between the tool calls' arguments and the text by their lengths in characters."""
    price_in, price_out, price_read = rates
    written = request["write5"] * float(chosen.get("cacheWrite5m", 1.25)) + request["write1"] * float(chosen.get("cacheWrite1h", 2))
    weights = {"read": request["read"] * price_read, "write": written * price_in, "input": request["input"] * price_in}
    tokens = {"read": request["read"], "write": request["write5"] + request["write1"], "input": request["input"]}
    if request["thinking"] is None:
        tokens["output"] = request["output"]
    else:
        thinking = min(request["thinking"], request["output"])
        rest = request["output"] - thinking
        chars = request["text"] + request["tools"]
        tools = rest * request["tools"] / chars if chars else 0.0
        tokens.update(thinking=thinking, tools=tools, text=rest - tools)
    for kind in ("output", "thinking", "tools", "text"):
        if kind in tokens:
            weights[kind] = tokens[kind] * price_out
    return {kind: value / 1e6 for kind, value in weights.items()}, tokens


def day(seconds):
    return datetime.date.fromtimestamp(seconds).isoformat()


def share_of(part, total):
    return part / total if total else 0.0


def summarize(reading, chosen, scope, folders=(), now=None, every=False):
    """The report as a dict: what --json prints, and what the printed report is drawn from. With every set it
    holds every session of the window, not only the ones that weighed most."""
    requests = reading.order
    places = {folder["name"]: folder["words"] for folder in folders}
    rewrite_tokens = whole(chosen.get("rewriteTokens")) or 20000
    long_prompt = whole(chosen.get("longPromptTokens")) or 200000
    summary = {
        # The window's last day: a window given to the end of a day ends a moment before the next one begins.
        "from": day(reading.since), "to": day(min(reading.until, time.time() if now is None else now) - 1),
        "scope": scope, "where": os.path.join(common.config_dir(), "projects"), "transcripts": reading.files,
        "pricesReadOn": chosen.get("pricesReadOn"), "requests": len(requests),
        "sessions": len({(r["project"], r["session"]) for r in requests if not r["subagent"]}),
        "subagentRuns": len({r["path"] for r in requests if r["subagent"]}),
        "repeated": len(reading.repeated),
    }
    weights = {}
    by_kind = {kind: [0.0, 0.0] for kind, _ in KINDS}
    not_weighed = {}
    for request in requests:
        rates = rates_for(request, chosen)
        if rates is None:
            not_weighed[request["model"]] = not_weighed.get(request["model"], 0) + 1
            continue
        kinds, tokens = weigh(request, rates, chosen)
        weights[id(request)] = (sum(kinds.values()), kinds, rates)
        for kind, value in kinds.items():
            by_kind[kind][0] += value
            by_kind[kind][1] += tokens[kind]
    total = sum(value[0] for value in weights.values())

    def weight(request):
        return weights[id(request)][0] if id(request) in weights else 0.0

    summary["weight"] = round(total, 2)
    summary["kinds"] = [{"kind": kind, "words": words, "weight": round(by_kind[kind][0], 2),
                         "share": round(share_of(by_kind[kind][0], total), 4), "tokens": int(round(by_kind[kind][1]))}
                        for kind, words in KINDS if by_kind[kind][1] or by_kind[kind][0]]
    summary["notWeighed"] = [{"model": model, "requests": count} for model, count in sorted(not_weighed.items())]

    groups = {}
    for request in requests:
        group = groups.setdefault((request["model"], request["effort"], request["subagent"]), [0, 0.0])
        group[0] += 1
        group[1] += weight(request)
    summary["models"] = [{"model": model, "effort": effort, "subagent": subagent, "requests": count,
                          "weight": round(value, 2), "share": round(share_of(value, total), 4)}
                         for (model, effort, subagent), (count, value) in
                         sorted(groups.items(), key=lambda item: (-item[1][1], -item[1][0], str(item[0])))]

    # How much a session's own request carried, and what the long part of it weighed.
    own = {}
    for request in requests:
        if not request["subagent"]:
            own.setdefault(request["path"], []).append(request)
    prompts = sorted(prompt_of(request) for sequence in own.values() for request in sequence)
    sizes = {"requests": len(prompts), "longPrompt": long_prompt}
    if prompts:
        # What a request carries before the conversation itself is taken from the first request of each session
        # that began inside the window: a session that began earlier, or that was copied from another, shows only
        # requests that already carry a conversation.
        first = [prompt_of(request) for sequence in own.values() for request in sequence if request["opens"]]
        floor = int(statistics.median(first)) if first else None
        floor_weight = beyond = 0.0
        for sequence in own.values():
            for request in sequence:
                if id(request) in weights:
                    read_price = weights[id(request)][2][2]
                    floor_weight += min(request["read"], floor or 0) * read_price / 1e6
                    beyond += max(0, request["read"] - long_prompt) * read_price / 1e6
        sizes.update(median=int(statistics.median(prompts)), oneInTen=prompts[min(len(prompts) - 1, int(len(prompts) * 0.9))],
                     largest=prompts[-1], floor=floor, floorSessions=len(first),
                     floorWeight=round(floor_weight, 2) if first else None,
                     floorShare=round(share_of(floor_weight, total), 4) if first else None,
                     beyondWeight=round(beyond, 2), beyondShare=round(share_of(beyond, total), 4))
    summary["sizes"] = sizes

    # What was written into the cache a second time, and why.
    causes = {cause: [0, 0, 0.0] for cause, _ in CAUSES}
    changes = {"model": 0, "effort": 0, "effortKept": 0}
    for sequence in own.values():
        before = None
        for request in sequence:
            if before is not None:
                carried, written = prompt_of(before), request["write5"] + request["write1"]
                lost = written >= rewrite_tokens and request["read"] < carried / 2
                model_changed = request["model"] != before["model"]
                effort_changed = not model_changed and request["effort"] != before["effort"]
                changes["model"] += model_changed
                changes["effort"] += effort_changed
                changes["effortKept"] += effort_changed and not lost
                if lost:
                    pause = request["at"] - before["at"]
                    if model_changed:
                        cause = "model"
                    elif request["afterCompaction"] or prompt_of(request) < SHRUNK_SHARE * carried:
                        cause = "compaction"
                    elif pause > LONG_PAUSE_SECONDS:
                        cause = "pause"
                    elif effort_changed:
                        cause = "effort"
                    elif pause > SHORT_PAUSE_SECONDS:
                        cause = "shortPause"
                    else:
                        cause = "other"
                    causes[cause][0] += 1
                    causes[cause][1] += written
                    causes[cause][2] += weights[id(request)][1]["write"] if id(request) in weights else 0.0
            before = request
    summary["writtenAgain"] = {
        "overTokens": rewrite_tokens,
        "causes": [{"cause": cause, "words": words, "times": causes[cause][0], "tokens": causes[cause][1],
                    "weight": round(causes[cause][2], 2)} for cause, words in CAUSES if causes[cause][0]],
        "modelChanges": changes["model"], "effortChanges": changes["effort"], "effortChangesKept": changes["effortKept"],
    }

    weeks = {}
    for request in requests:
        date = datetime.date.fromtimestamp(request["at"])
        week = weeks.setdefault((date - datetime.timedelta(days=date.weekday())).isoformat(), [0, 0.0])
        week[0] += 1
        week[1] += weight(request)
    summary["weeks"] = [{"week": week, "requests": count, "weight": round(value, 2)}
                        for week, (count, value) in sorted(weeks.items())]

    sessions = {}
    for request in requests:
        entry = sessions.setdefault((request["project"], request["session"]), {
            "requests": 0, "weight": 0.0, "prompts": [], "notWeighed": 0, "first": request["at"], "last": request["at"]})
        entry["requests"] += 1
        entry["weight"] += weight(request)
        entry["notWeighed"] += id(request) not in weights
        entry["first"], entry["last"] = min(entry["first"], request["at"]), max(entry["last"], request["at"])
        if not request["subagent"]:
            entry["prompts"].append(prompt_of(request))
    ranked = [{"project": project, "place": places.get(project, project), "session": session,
               "title": reading.titles.get((project, session)),
               "from": day(entry["first"]), "to": day(entry["last"]), "requests": entry["requests"],
               "median": int(statistics.median(entry["prompts"])) if entry["prompts"] else None,
               "weight": round(entry["weight"], 2), "share": round(share_of(entry["weight"], total), 4),
               "notWeighed": entry["notWeighed"]}
              for (project, session), entry in sorted(sessions.items(), key=lambda item: (-item[1]["weight"], item[0]))]
    summary["heaviest"] = [entry for entry in ranked if entry["weight"] > 0][:SESSIONS_SHOWN]
    if every:
        # Every session, a subagent's requests under its session's: one whose model has no price is listed too.
        summary["everySession"] = ranked
    return summary


def by_repository(summary, reading, folders, chosen):
    """Adds the weight of each repository to the summary, for a reading of every project on the machine. A worktree's
    project folder counts with its repository's; on Windows two spellings of one path are one repository."""
    fold = (lambda text: text.lower()) if os.name == "nt" else (lambda text: text)
    home = {folder["name"]: folder["repository"] for folder in folders}
    groups, spelled = {}, {}
    for request in reading.order:
        rates = rates_for(request, chosen)
        repository = home.get(request["project"], request["project"])
        group = groups.setdefault(fold(repository), [0, 0.0])
        spelled.setdefault(fold(repository), repository)
        group[0] += 1
        group[1] += sum(weigh(request, rates, chosen)[0].values()) if rates else 0.0
    total = sum(value for _, value in groups.values())
    summary["repositories"] = [{"repository": spelled[key], "requests": count, "weight": round(value, 2),
                                "share": round(share_of(value, total), 4)}
                               for key, (count, value) in sorted(groups.items(), key=lambda item: (-item[1][1], item[0]))]
    return summary


# ---------------------------------------------------------------------------------------------------------------
# The report in words


def money(value):
    return f"${value:,.2f}"


def percent(share):
    return f"{round(share * 100)}%"


def amount(tokens):
    """A count of tokens as a person reads it: 850, 223K, 761.3M, 31.7B."""
    if tokens < 1000:
        return str(int(tokens))
    if tokens < 1e6:
        return f"{tokens / 1e3:.0f}K"
    if tokens < 1e9:
        return f"{tokens / 1e6:.1f}M"
    return f"{tokens / 1e9:.1f}B"


def model_words(entry):
    words = entry["model"] + (f" at {entry['effort']}" if entry["effort"] else ", effort not recorded")
    return ("subagents: " if entry["subagent"] else "") + words


def session_lines(entry):
    """One session as the report names it: its weight and its share, its title, when it ran and where."""
    name = f'"{entry["title"]}"' if entry["title"] else f"session {entry['session'][:8]}"
    when = entry["from"] if entry["from"] == entry["to"] else f"{entry['from']} to {entry['to']}"
    carried = f", median request {amount(entry['median'])}" if entry["median"] is not None else ""
    left = f", {entry['notWeighed']:,} of them not weighed" if entry.get("notWeighed") else ""
    return [f"  {money(entry['weight']):>11}{percent(entry['share']):>5}  {name}",
            f"                    {when}, {entry['requests']:,} "
            f"{'request' if entry['requests'] == 1 else 'requests'}{left}{carried}",
            f"                    in {entry['place']}"]


def report(summary):
    """The summary as the lines a person reads."""
    everything = summary["scope"] == "machine"
    out = [f"bowline cost: what Claude Code's sessions {'on this machine' if everything else 'in this repository'} spent "
           f"from {summary['from']} to {summary['to']},",
           f"read from their transcripts under {summary['where']}."]
    if not summary["requests"]:
        out.append("No request was made in that time" + ("." if everything else
                                                         ", in this repository's main checkout or in a worktree of it."))
        out.append("--days <n> reads further back" + ("." if everything else
                                                      ", and --all reads every project on this machine."))
        return out
    out.append(f"{common.count(summary['sessions'], 'session', 'sessions')} and "
               f"{common.count(summary['subagentRuns'], 'subagent run', 'subagent runs')} made "
               f"{summary['requests']:,} {'request' if summary['requests'] == 1 else 'requests'}.")
    out.append(f"Each kind of token is weighed at its list price in dollars, as read on {summary['pricesReadOn']} "
               "(cost.prices). On a")
    out.append("subscription plan that is not what you pay: it shows which part of the use is large.")
    for entry in summary["notWeighed"]:
        out.append(f"Not weighed: {common.count(entry['requests'], 'request', 'requests')} on {entry['model']}, which "
                   "cost.prices does not name; add its prices in .claude/bowline.json.")
    if summary["repeated"]:
        out.append(f"{summary['repeated']:,} {'request stands' if summary['repeated'] == 1 else 'requests stand'} in two "
                   "transcripts, as a session copied from another one holds the other's; each is counted once.")

    out += ["", "WHERE IT WENT"]
    for entry in summary["kinds"]:
        out.append(f"  {entry['words']:<52}{money(entry['weight']):>13}{percent(entry['share']):>6}"
                   f"{amount(entry['tokens']):>9} tokens")
    out.append(f"  {'all of it':<52}{money(summary['weight']):>13}")

    out += ["", "BY MODEL AND EFFORT"]
    for entry in summary["models"][:MODELS_SHOWN]:
        out.append(f"  {model_words(entry):<48}{entry['requests']:>9,} requests{money(entry['weight']):>13}"
                   f"{percent(entry['share']):>6}")
    rest = summary["models"][MODELS_SHOWN:]
    if rest:
        out.append(f"  {str(len(rest)) + ' more, together':<48}{sum(entry['requests'] for entry in rest):>9,} requests"
                   f"{money(sum(entry['weight'] for entry in rest)):>13}{percent(sum(entry['share'] for entry in rest)):>6}")

    sizes = summary["sizes"]
    if sizes["requests"]:
        out += ["", "HOW MUCH A REQUEST CARRIED",
                "  Every request sends the whole conversation again; what the cache still holds of it is read at the",
                "  cache's price, at every step of the work.",
                f"  A session's request carried {amount(sizes['median'])} tokens at the median; one in ten carried over "
                f"{amount(sizes['oneInTen'])}, and the largest {amount(sizes['largest'])}."]
        if sizes["floor"] is None:
            out.append("  No session began in that time, so what a request carries before the conversation itself was not "
                       "measured.")
        else:
            out += [f"  A session's first request carried {amount(sizes['floor'])} at the median, about what every request "
                    "carries before the",
                    "  conversation itself: the system prompt, the tools, the connectors, the skills' descriptions and the",
                    f"  instruction files. Reading that much again at every request weighed {money(sizes['floorWeight'])} "
                    f"({percent(sizes['floorShare'])})."]
        out.append(f"  Reading what lay beyond the first {amount(sizes['longPrompt'])} tokens of a request weighed "
                   f"{money(sizes['beyondWeight'])} ({percent(sizes['beyondShare'])}).")

    again = summary["writtenAgain"]
    out += ["", "WRITTEN INTO THE CACHE AGAIN"]
    if not again["causes"]:
        out.append(f"  No request wrote over {amount(again['overTokens'])} tokens again that the request before it had sent.")
    else:
        times = sum(entry["times"] for entry in again["causes"])
        out.append(f"  {common.count(times, 'request', 'requests')} wrote over {amount(again['overTokens'])} tokens into the "
                   "cache and read under half of what the request")
        out.append("  before had carried: the cache no longer held the conversation, so it was written whole again.")
        for entry in again["causes"]:
            out.append(f"    {entry['words']:<44}{common.count(entry['times'], 'time', 'times'):>10}"
                       f"{amount(entry['tokens']):>9} tokens{money(entry['weight']):>13}")
    if again["modelChanges"]:
        out.append(f"  The model was changed inside a session {common.count(again['modelChanges'], 'time', 'times')}; each "
                   "model has a cache of its own.")
    if again["effortChanges"]:
        out.append(f"  The effort was changed inside a session {common.count(again['effortChanges'], 'time', 'times')}, and "
                   f"{again['effortChangesKept']} of them kept the cache.")

    if len(summary["weeks"]) > 1:
        out += ["", "BY WEEK"]
        for entry in summary["weeks"]:
            out.append(f"  the week of {entry['week']:<36}{entry['requests']:>9,} requests{money(entry['weight']):>13}")

    listed = summary.get("everySession")
    if listed:
        out += ["", "EVERY SESSION, THE HEAVIEST FIRST"]
        for entry in listed:
            out += session_lines(entry)
    elif summary["heaviest"]:
        out += ["", "THE SESSIONS THAT WEIGHED MOST"]
        for entry in summary["heaviest"]:
            out += session_lines(entry)
        if summary["sessions"] > len(summary["heaviest"]):
            out.append("  --sessions lists every session of that time.")

    if summary.get("repositories"):
        out += ["", "BY REPOSITORY, each by the name of its project folder"]
        shown = summary["repositories"][:REPOSITORIES_SHOWN]
        for entry in shown:
            name = entry["repository"]
            if len(name) > 46:              # a long name has its own line, so that two never read as one
                out.append(f"  {name}")
                name = ""
            out.append(f"  {name:<48}{entry['requests']:>9,} requests{money(entry['weight']):>13}"
                       f"{percent(entry['share']):>6}")
        rest = summary["repositories"][REPOSITORIES_SHOWN:]
        if rest:
            out.append(f"  {common.count(len(rest), 'more repository', 'more repositories'):<48}"
                       f"{sum(entry['requests'] for entry in rest):>9,} requests"
                       f"{money(sum(entry['weight'] for entry in rest)):>13}")
    return out


def a_date(text):
    try:
        return datetime.datetime.strptime(text, "%Y-%m-%d")
    except ValueError:
        raise argparse.ArgumentTypeError(f"'{text}' is not a date such as 2026-11-30")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="bowline cost", description="What Claude Code's sessions spent, and on what, "
                                     "from their transcripts on this machine.")
    parser.add_argument("--days", type=int, help="how many days back to read (cost.days, 7 unless the repository says)")
    parser.add_argument("--from", dest="since", type=a_date, metavar="DATE", help="read from this day on, such as 2026-10-01")
    parser.add_argument("--to", dest="until", type=a_date, metavar="DATE", help="read up to the end of this day; with --from")
    parser.add_argument("--all", action="store_true", help="every project on this machine, not this repository's alone")
    parser.add_argument("--sessions", action="store_true", help="every session of that time, the heaviest first, not "
                        "only the ones that weighed most")
    parser.add_argument("--repo", help="a path inside the repository (default: the current folder)")
    parser.add_argument("--json", action="store_true", help="print what the report is drawn from, as JSON")
    options = parser.parse_args(argv)
    if options.until and not options.since:
        parser.error("--to needs --from")
    if options.since and options.days is not None:
        parser.error("give --days or --from, not both")
    start = options.repo or os.getcwd()
    workspace, roots = common.roots_for(start)
    chosen = settings(common.load_config(workspace or (roots[0] if roots else None)))
    now = time.time()
    if options.since:
        since = options.since.timestamp()
        until = (options.until + datetime.timedelta(days=1)).timestamp() if options.until else now
    else:
        days = options.days if options.days is not None else whole(chosen.get("days")) or 7
        since, until = now - max(1, days) * 86400, now
    folders = project_folders(common.main_checkout(start), options.all)
    reading = read(folders, since, until)
    summary = summarize(reading, chosen, "machine" if options.all else "repository", folders, now, options.sessions)
    if options.all:
        by_repository(summary, reading, folders, chosen)
    if options.json:
        print(json.dumps(summary, indent=1))
    else:
        for text in report(summary):
            print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
