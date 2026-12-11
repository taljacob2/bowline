"""What a session leaves waiting for the person where git, processes and claims cannot see it.

The look decides a worktree's group from git, processes, claims and Claude Code's own state of a running session. A
session that ended its turn by asking the person something, or by proposing a session that nobody started, holds none
of those. On 2026-12-07 the look listed two such worktrees of the first user's repository under IDLE, HOLDING
NOTHING, and prune's only reason to keep them was "archive it first", which invited the person to archive open work.
So for every session the look lists, except one at work, this module finds whether it waits for the person, and why:

- Claude Desktop's own marks of the session's row in its sidebar. "Unread" (a turn ended that the person has not
  opened since, or one the person marked unread by hand) is kept in the app's Local Storage, a LevelDB folder beside
  its records of the sessions, under the key epitaxy-unread-v1; only that key is read. "Needs input" is standingAsk in
  the app's record of the session, which the app sets when a reply ends by asking the person something. "Failed" is
  an error that ended the session's last turn, in the same record.
- The app's one-line summary of the session's last turn, in the same record (postTurnSummary), when it says the
  session is blocked on the person and what the person must do. A model writes it from the reply, so it is said last,
  in its own words, and only when nothing firmer already says what the session asked; a summary of an earlier turn
  than the last is not read.
- The session's transcript, `<Claude Code's project folder>/<session id>.jsonl`: its last message, when no message
  from the person followed it and one of its last three lines asks a question (crew.question_in, the rule of the hook
  after a reply); a question in Claude Code's own dialog (AskUserQuestion) that was the session's last act and was
  never answered; and every session it proposed on its own initiative (start_session with initiation own_initiative)
  whose card nobody started or dismissed, while the card lasts: seven days. A card is taken up by a later start_session
  with its proposal_id, by dismiss_task with its task_id, by the app's record of the proposing session
  (resolvedBackgroundTaskSuggestions), or by a session whose record says it was started from it (spawnedFrom).

Of a transcript only these are kept, never the conversation: the question, and each proposal's title, task id and
time, in the repository's git folder (transcripts.json), by the file's size and time of writing, so that a transcript
that has not changed is not read again. crew.waitsFromTranscripts false reads no transcript; crew.desktop false reads
nothing of Claude Desktop.
"""

import datetime
import json
import os
import re
import struct
import time

PROPOSAL_DAYS = 7
# How much of a transcript's end is read for its last message. A session's last act is near the end; a tool's output
# can be large, so the reading widens when the end holds no message of the session's.
TAILS = (1024 * 1024, 8 * 1024 * 1024)
FACTS_VERSION = 1
ERROR_CHARS = 200
# A proposal's id, as start_session's result gives it: "Proposed "<title>" (task_id: task_4e3be6d0)".
TASK_ID = re.compile(r"\btask_[0-9a-f]{6,}\b")
# A link in the app's summary of a turn, "[its title](#local_...)", whose title alone is said.
LINK = re.compile(r"\[([^\]\n]*)\]\([^)\s]*\)")


# Claude Desktop's mark "unread", from its Local Storage.
#
# Electron keeps a page's localStorage in a LevelDB folder. A key is stored as "_" + the page's origin + a zero byte +
# a one byte (Latin-1 text follows) + the key; a value as a one byte and Latin-1 text, or a zero byte and UTF-16 text.
# LevelDB writes each change to a log file first and moves it into sorted tables later, whose blocks Snappy may
# compress; the newest change of a key has the highest sequence number, in whichever file it is.

UNREAD_KEY = b"\x00\x01epitaxy-unread-v1"
TABLE_MAGIC = b"\x57\xfb\x80\x8b\x24\x75\x47\xdb"
LOG_BLOCK = 32768


def storage_folder(desktop):
    """Where Claude Desktop keeps its Local Storage, beside the folder of its records of the sessions."""
    return os.path.join(os.path.dirname(desktop), "Local Storage", "leveldb")


def varint(data, pos):
    shift = result = 0
    while True:
        byte = data[pos]
        pos += 1
        result |= (byte & 0x7F) << shift
        if byte < 0x80:
            return result, pos
        shift += 7
        if shift > 63:
            raise ValueError("a number longer than LevelDB writes")


def snappy(data):
    """A block that Snappy compressed, as it was: a length, then pieces that are either bytes as they are or a copy of
    bytes already written, from an offset back."""
    length, pos = varint(data, 0)
    out = bytearray()
    while pos < len(data):
        tag = data[pos]
        pos += 1
        kind = tag & 3
        if kind == 0:
            size = tag >> 2
            if size >= 60:
                extra = size - 59
                size = int.from_bytes(data[pos:pos + extra], "little")
                pos += extra
            size += 1
            out += data[pos:pos + size]
            pos += size
            continue
        if kind == 1:
            size, offset = ((tag >> 2) & 7) + 4, ((tag >> 5) << 8) | data[pos]
            pos += 1
        elif kind == 2:
            size, offset = (tag >> 2) + 1, int.from_bytes(data[pos:pos + 2], "little")
            pos += 2
        else:
            size, offset = (tag >> 2) + 1, int.from_bytes(data[pos:pos + 4], "little")
            pos += 4
        if not 0 < offset <= len(out):
            raise ValueError("a copy from before the start")
        piece = bytes(out[len(out) - offset:])
        out += (piece * (size // offset + 1))[:size]            # a copy that overlaps itself repeats what it copies
    if len(out) != length:
        raise ValueError("a block of another length than it says")
    return bytes(out)


def table_block(data, handle):
    offset, pos = varint(handle, 0)
    size, pos = varint(handle, pos)
    raw, kind = data[offset:offset + size], data[offset + size]
    if kind == 0:
        return raw
    if kind == 1:
        return snappy(raw)
    raise ValueError("a block compressed some other way")


def block_entries(block):
    """A table block's (key, value) pairs; each key keeps the start it shares with the one before."""
    restarts = struct.unpack_from("<I", block, len(block) - 4)[0]
    end = len(block) - 4 - 4 * restarts
    pos, key = 0, b""
    while pos < end:
        shared, pos = varint(block, pos)
        unshared, pos = varint(block, pos)
        size, pos = varint(block, pos)
        key = key[:shared] + block[pos:pos + unshared]
        pos += unshared
        yield key, block[pos:pos + size]
        pos += size


def table_values(path, suffix):
    """(sequence, value, or None where the key was deleted) of each entry of a LevelDB table whose key ends with
    suffix. A table ends with a footer that leads to its index, and the index to its blocks."""
    with open(path, "rb") as handle:
        data = handle.read()
    if len(data) < 48 or data[-8:] != TABLE_MAGIC:
        return
    footer = data[-48:]
    _, pos = varint(footer, 0)
    _, pos = varint(footer, pos)                                # the meta index, which this does not need
    for _, handle in block_entries(table_block(data, footer[pos:])):
        for key, value in block_entries(table_block(data, handle)):
            if len(key) > 8 and key[:-8].endswith(suffix):
                tag = int.from_bytes(key[-8:], "little")
                yield tag >> 8, value if tag & 0xFF == 1 else None


def log_values(path, suffix):
    """The same of a LevelDB log: blocks of 32 KB that hold records, a record maybe in pieces, each record a batch of
    changes numbered from its first sequence."""
    with open(path, "rb") as handle:
        data = handle.read()
    pos, record = 0, b""
    while pos + 7 <= len(data):
        left = LOG_BLOCK - pos % LOG_BLOCK
        if left < 7:
            pos += left
            continue
        size, kind = int.from_bytes(data[pos + 4:pos + 6], "little"), data[pos + 6]
        piece = data[pos + 7:pos + 7 + size]
        pos += 7 + size
        if kind in (1, 2):                                      # a whole record, or its first piece
            record = piece
        elif kind in (3, 4):                                    # a middle piece, or the last
            record += piece
        else:
            continue
        if kind in (2, 3):
            continue
        if len(record) >= 12:
            sequence, count = int.from_bytes(record[:8], "little"), int.from_bytes(record[8:12], "little")
            at = 12
            for index in range(count):
                change = record[at]
                size, at = varint(record, at + 1)
                key = record[at:at + size]
                at += size
                value = None
                if change == 1:
                    size, at = varint(record, at)
                    value = record[at:at + size]
                    at += size
                if key.endswith(suffix):
                    yield sequence + index, value
        record = b""


def local_storage(folder, suffix):
    """The newest value of a Local Storage key, as text: None when no file holds the key or it cannot be read, and ""
    when it was deleted. A file the app is writing at that moment may end in a piece of a record; what it held before
    that piece still counts."""
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        return None
    newest = None
    for name in names:
        reader = table_values if name.endswith((".ldb", ".sst")) else log_values if name.endswith(".log") else None
        if reader is None:
            continue
        try:
            for sequence, value in reader(os.path.join(folder, name), suffix):
                if newest is None or sequence > newest[0]:
                    newest = (sequence, value)
        except (OSError, ValueError, IndexError, struct.error):
            continue
    if newest is None:
        return None
    value = newest[1]
    if value is None:
        return ""
    if value[:1] == b"\x01":
        return value[1:].decode("latin-1")
    if value[:1] == b"\x00":
        return value[1:].decode("utf-16-le", "replace")
    return None


def unread_marks(desktop):
    """The sessions Claude Desktop marks unread in its sidebar, as {its id in the app: "turn" or "hand"}: "hand" when
    the person marked it unread by hand. None when the mark cannot be read, which says nothing either way."""
    if not desktop:
        return None
    text = local_storage(storage_folder(desktop), UNREAD_KEY)
    if text is None:
        return None
    if not text:
        return {}
    try:
        state = json.loads(text)["state"]
    except (ValueError, KeyError, TypeError):
        return None
    if not isinstance(state, dict):
        return None
    marks = {}
    for key, how in (("unreadIds", "turn"), ("explicitUnreadIds", "hand")):
        for sid in state.get(key) or []:
            if isinstance(sid, str):
                marks[sid] = how
    return marks


# A session's transcript.

def seconds(stamp):
    """A transcript's time, "2026-12-01T10:04:42.793Z", as seconds; None when it is not one."""
    try:
        return datetime.datetime.strptime(str(stamp)[:19], "%Y-%m-%dT%H:%M:%S").replace(
            tzinfo=datetime.timezone.utc).timestamp()
    except ValueError:
        return None


def items_of(row):
    content = (row.get("message") or {}).get("content")
    if isinstance(content, str):
        return [{"type": "text", "text": content}]
    return [item for item in content if isinstance(item, dict)] if isinstance(content, list) else []


def result_text(item):
    body = item.get("content")
    if isinstance(body, list):
        body = " ".join(str(part.get("text") or "") for part in body if isinstance(part, dict))
    return str(body or "")


def from_person(row):
    """Whether a user record is a message from the person: not a tool's result, not a note Claude Code adds, not a
    summary of the conversation, and not what another session, a background task or the app sent. A record that says
    nothing of where it came from counts as the person's."""
    if row.get("isMeta") or row.get("isCompactSummary") or row.get("isVisibleInTranscriptOnly"):
        return False
    origin = row.get("origin")
    if isinstance(origin, dict) and origin.get("kind") not in (None, "human"):
        return False
    items = items_of(row)
    if any(item.get("type") == "tool_result" for item in items):
        return False
    return any(str(item.get("text") or "").strip() for item in items if item.get("type") == "text")


def ask_words(data):
    questions = data.get("questions") if isinstance(data, dict) else None
    words = " ".join(" ".join(str(q.get("question") or "").split()) for q in questions or [] if isinstance(q, dict))
    return words or None


class Late(Exception):
    """The time a reading may take has passed: what was read so far says nothing, since the end was not reached."""


def check_late(late):
    if late is not None and late():
        raise Late()


def rows_of(data, late=None):
    rows = []
    for line in data.split(b"\n"):
        check_late(late)
        if b'"assistant"' not in line and b'"user"' not in line:
            continue
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict) and row.get("type") in ("assistant", "user") and not row.get("isSidechain"):
            rows.append(row)
    return rows


def last_turn(path, size, question_in, late=None):
    """What the end of a transcript says: {"question": what the last message asks, "dialog": a question in Claude
    Code's dialog that was the session's last act and has no answer, "at": when}. The end is read, wider when it holds
    no message of the session's; a message from the person after it means it was answered."""
    for tail in TAILS + (size,):
        check_late(late)
        start = max(0, size - tail)
        with open(path, "rb") as handle:
            handle.seek(start)
            data = handle.read()
        rows = rows_of(data if start == 0 else data[data.find(b"\n") + 1:], late)
        last = next((index for index in range(len(rows) - 1, -1, -1)
                     if rows[index]["type"] == "assistant" and items_of(rows[index])), None)
        if last is None and start > 0:
            continue
        if last is None:
            return {}
        after = rows[last + 1:]
        if any(row["type"] == "user" and from_person(row) for row in after):
            return {}
        row, at = rows[last], seconds(rows[last].get("timestamp"))
        final = items_of(row)[-1]
        if final.get("type") == "tool_use" and final.get("name") == "AskUserQuestion":
            answered = any(item.get("type") == "tool_result" and item.get("tool_use_id") == final.get("id")
                           for later in after for item in items_of(later))
            words = ask_words(final.get("input"))
            return {"dialog": words, "at": at} if words and not answered else {}
        text = "\n".join(str(item.get("text") or "") for item in items_of(row) if item.get("type") == "text")
        words = question_in(text) if text.strip() else None
        return {"question": words, "at": at} if words else {}
    return {}


def proposals_in(path, late=None):
    """The sessions a transcript proposed on its own initiative, as [{"task", "title", "at"}], and the task ids it took
    up itself (a start_session with a proposal_id, a dismiss_task), as a list. Only the records that name start_session,
    dismiss_task or the result of a proposal are parsed; a transcript reaches tens of megabytes."""
    waiting, proposed, taken = {}, [], set()
    with open(path, "rb") as handle:
        for line in handle:
            check_late(late)
            if line.startswith(b'{"type":"') and not line.startswith((b'{"type":"assistant"', b'{"type":"user"')):
                continue                                        # the app's bookkeeping, which repeats the requests
            if b'"tool_use"' in line and (b"start_session" in line or b"dismiss_task" in line):
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                if not isinstance(row, dict) or row.get("type") != "assistant" or row.get("isSidechain"):
                    continue
                for item in items_of(row):
                    if item.get("type") != "tool_use":
                        continue
                    name, data = str(item.get("name") or ""), item.get("input") or {}
                    if not isinstance(data, dict):
                        continue
                    if name.endswith("start_session") and data.get("proposal_id"):
                        taken.add(str(data["proposal_id"]))
                    elif name.endswith("start_session") and data.get("initiation") == "own_initiative" and item.get("id"):
                        waiting[str(item["id"])] = {"title": " ".join(str(data.get("title") or "").split()) or None,
                                                    "at": seconds(row.get("timestamp"))}
                    elif name.endswith("dismiss_task") and data.get("task_id"):
                        taken.add(str(data["task_id"]))
            elif waiting and b'"tool_result"' in line and any(key.encode() in line for key in waiting):
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                if not isinstance(row, dict) or row.get("type") != "user":
                    continue
                for item in items_of(row):
                    asked = waiting.pop(str(item.get("tool_use_id") or ""), None) if item.get("type") == "tool_result" else None
                    found = TASK_ID.search(result_text(item)) if asked and not item.get("is_error") else None
                    if found:
                        proposed.append(dict(asked, task=found.group(0)))
    return proposed, sorted(taken)


def transcript_facts(path, question_in, cache, late=None):
    """What a session's transcript says that the person may be waited on for: {"question", "dialog", "at", "proposals",
    "taken"}, or None when the file cannot be read. cache is {path: {"size", "mtime", "facts"}}, kept between looks: a
    transcript whose size and time of writing are the same is not read again. late, for a hook, says whether the time
    for reading has passed; it is asked at every line, and a reading it stops gives None and keeps nothing."""
    try:
        stat = os.stat(path)
    except OSError:
        return None
    kept = cache.get(path)
    if kept and kept.get("size") == stat.st_size and kept.get("mtime") == stat.st_mtime_ns:
        return kept.get("facts")
    try:
        facts = dict(last_turn(path, stat.st_size, question_in, late))
        facts["proposals"], facts["taken"] = proposals_in(path, late)
    except (OSError, Late):
        return None
    cache[path] = {"size": stat.st_size, "mtime": stat.st_mtime_ns, "facts": facts}
    return facts


def kept_facts(path, cache):
    """Whether what the cache keeps of a transcript is still its present state, so that it is had without a reading."""
    kept = cache.get(path)
    try:
        stat = os.stat(path)
    except OSError:
        return False
    return bool(kept) and kept.get("size") == stat.st_size and kept.get("mtime") == stat.st_mtime_ns


def load_cache(path):
    try:
        with open(path, encoding="utf-8") as handle:
            kept = json.load(handle)
    except (OSError, ValueError):
        return {}
    if not isinstance(kept, dict) or kept.get("version") != FACTS_VERSION or not isinstance(kept.get("files"), dict):
        return {}
    return kept["files"]


# What waits, in words.

def until_words(stamp, now, months):
    """When a card runs out, as the person reads it: "until today at 12:04", "until 8 December at 12:04"."""
    day, today = time.localtime(stamp), time.localtime(now)
    hour = time.strftime("%H:%M", day)
    if day[:3] == today[:3]:
        return "until today at " + hour
    return (f"until {day.tm_mday} {months[day.tm_mon - 1]}" + (f" {day.tm_year}" if day.tm_year != today.tm_year else "")
            + f" at {hour}")


def short_error(error):
    words = " ".join(str(error or "").split())
    return words if len(words) <= ERROR_CHARS else words[:ERROR_CHARS - 3].rstrip() + "..."


def summary_words(text):
    """The app's summary as plain words: a link to a session, "[its title](#local_...)", becomes its title."""
    return short_error(LINK.sub(r"\1", str(text or "")))


def waits_of(session, record, facts, marks, taken, now, months, quoted):
    """Why a session waits for the person, as [{"kind", "short", "words", "at"}], the firmest first; empty when it does
    not. record is Claude Desktop's record of the session, or None; facts what its transcript says (transcript_facts),
    or None; marks the app's unread marks (unread_marks), or None; taken the task ids of the proposals that some session
    of the app's took up, started or dismissed. A question that the hook after a reply already recorded, and a dialog
    Claude Code itself says the session waits in, are not said twice. The app's summary of the last turn comes last, as
    the least firm, and only when nothing else already says what the session asked."""
    found = []
    record = record or {}
    facts = facts or {}
    summary = record.get("summary") if session.get("status") != "waiting" else None
    said = bool(session.get("asks") or facts.get("dialog"))
    mark = (marks or {}).get(session.get("desktop") or "")
    error_at, ended = record.get("errorAt"), record.get("turnEnded")
    failed = bool(record.get("error") and error_at and (ended is None or error_at >= ended - 1)
                  and (mark if marks is not None else error_at > (record.get("focused") or 0)))
    if failed:
        found.append({"kind": "failed", "short": "its last turn failed",
                      "words": "its last turn failed, and you have not opened it since: " + short_error(record["error"]),
                      "at": error_at})
    if facts.get("dialog") and session.get("status") != "waiting":
        found.append({"kind": "dialog", "short": "it asked you in a dialog",
                      "words": "it asked you in Claude Code's dialog, and the answer never came: " + quoted(facts["dialog"]),
                      "at": facts.get("at")})
    if facts.get("question") and not session.get("asks"):
        found.append({"kind": "question", "short": "its last message asks you",
                      "words": "its last message asks: " + quoted(facts["question"]), "at": facts.get("at")})
        said = True
    elif record.get("ask") and not said:
        found.append({"kind": "needs-input", "short": "Claude Desktop marks it as needing your answer",
                      "words": "Claude Desktop marks it as needing your answer"
                               + (": " + quoted(summary_words(summary)) if summary else ""), "at": record["ask"]})
        said = True
    gone = set(taken) | set(facts.get("taken") or []) | set(record.get("resolved") or [])
    for proposal in facts.get("proposals") or []:
        at = proposal.get("at")
        if proposal["task"] in gone or not at or now - at >= PROPOSAL_DAYS * 86400:
            continue
        title = quoted(proposal["title"]) if proposal.get("title") else "a session with no title"
        found.append({"kind": "proposal", "short": "it proposed a session you have not started", "task": proposal["task"],
                      "words": f"it proposed a session you have not started: {title}, "
                               + until_words(at + PROPOSAL_DAYS * 86400, now, months),
                      "at": at})
    if mark and not failed:
        found.append({"kind": "unread", "short": "unread in the sidebar",
                      "words": "you marked it unread in the sidebar" if mark == "hand" else "unread in Claude Desktop's sidebar",
                      "at": record.get("turnEnded") or record.get("at")})
    if summary and not said:
        found.append({"kind": "summary", "short": "Claude Desktop's summary of its last turn says so",
                      "summary": summary_words(summary),
                      "words": "Claude Desktop's summary of its last turn says it is blocked on you: "
                               + quoted(summary_words(summary)),
                      "at": record.get("turnEnded") or record.get("at")})
    return found
