// bowline's launcher for the plugin's hooks and skills: finds Python 3 by the name this machine gives it and runs
// scripts/bowline.py with the same arguments, passing standard input, standard output and the exit code through.
//
//     node "${CLAUDE_PLUGIN_ROOT}/scripts/run.mjs" doctor --brief
//
// Claude Code starts each hook as the program `node` with this file and the command's words as its arguments, with no
// shell in between. On Windows a hook given that way must name a real program, and node.exe is one; Claude Code's
// hooks documentation gives this node-and-script form as the one that works on every system. Python has no single
// name that does: Windows usually has `python` and the `py` launcher, while macOS and Linux have `python3`. So this
// file tries the names in the order each system makes likely and uses the first one that runs.

//
// Two hooks are answered here when they can be, without Python, because each runs at every edit of every session and
// almost always has nothing to do. Starting Python for that costs a few tenths of a second per edit, and over a second
// on a machine that is busy. The crew's check before an edit has nothing to say in a repository with one worktree, so
// this file first looks whether the edited file's repository has another worktree at all. The copy of Claude's own
// notes after a Write or an Edit (scripts/plans.py) has nothing to keep unless the file is markdown in the system's
// temp folder or in Claude Code's plans folder, so this file looks at the path first.

import { spawnSync } from "node:child_process";
import { existsSync, readdirSync, readFileSync, realpathSync, statSync } from "node:fs";
import { homedir, tmpdir } from "node:os";
import { dirname, isAbsolute, join, resolve, sep } from "node:path";
import { fileURLToPath } from "node:url";

const entry = join(dirname(fileURLToPath(import.meta.url)), "bowline.py");
const words = process.argv.slice(2);
const windows = process.platform === "win32";
const candidates = windows ? [["python"], ["py", "-3"], ["python3"]] : [["python3"], ["python"]];

// On Windows, `python` and `python3` can be the Microsoft Store's placeholders, which are on the PATH even when no
// Python is installed; they exit with this code after printing a hint, which here means: try the next name.
const STORE_PLACEHOLDER = 9009;

// Whether the check before an edit has nothing to say about this tool call, told from the hook's JSON alone: no
// absolute file path, a file outside every repository, or a repository whose git folder lists no other worktree.
// A repository's main checkout keeps one folder per other worktree under .git/worktrees. A worktree's own .git is a
// file, which already means there are at least two, so Python decides.
function nothingToSayBeforeEdit(text) {
  let path;
  try {
    const input = JSON.parse(text).tool_input || {};
    path = input.file_path || input.notebook_path;
  } catch {
    return true;
  }
  if (typeof path !== "string" || !isAbsolute(path)) {
    return true;
  }
  for (let folder = dirname(path); ; folder = dirname(folder)) {
    const dot = join(folder, ".git");
    if (existsSync(dot)) {
      try {
        if (!statSync(dot).isDirectory()) {
          return false;
        }
        const others = join(dot, "worktrees");
        return !existsSync(others) || !readdirSync(others, { withFileTypes: true }).some((e) => e.isDirectory());
      } catch {
        return false;
      }
    }
    if (dirname(folder) === folder) {
      return true;
    }
  }
}

// Whether a file in a temporary place lies inside a git repository there, such as a test's scratch repository under
// /tmp: its markdown is that repository's, not a note Claude keeps for itself. path and inside are in the same form,
// inside being the place's folder with a separator at its end.
function insideRepository(path, inside) {
  for (let folder = dirname(path); (folder + sep).startsWith(inside) && folder + sep !== inside; folder = dirname(folder)) {
    if (existsSync(join(folder, ".git"))) {
      return true;
    }
    if (dirname(folder) === folder) {
      break;
    }
  }
  return false;
}

// Whether the copy after a Write or an Edit has nothing to keep, told from the hook's JSON alone: no absolute file
// path, a file that is not markdown, one outside Claude Code's plans folder and the system's temp folder, or one
// inside a git repository there. Python checks the same again.
function nothingToKeep(text) {
  let path;
  try {
    path = (JSON.parse(text).tool_input || {}).file_path;
  } catch {
    return true;
  }
  if (typeof path !== "string" || !isAbsolute(path) || !/\.(md|markdown)$/i.test(path)) {
    return true;
  }
  const config = process.env.CLAUDE_CONFIG_DIR || join(homedir(), ".claude");
  const places = [join(config, "plans"), process.env.TMPDIR, process.env.TEMP, process.env.TMP, tmpdir()];
  if (!windows) {
    places.push("/tmp");
  }
  const forms = (p) => {
    const out = [resolve(p)];
    try {
      out.push(realpathSync.native(p));
    } catch {
      // a path that does not exist has only the form it was given
    }
    return out.map((f) => (windows ? f.toLowerCase() : f));
  };
  const file = forms(path);
  for (const place of places.filter(Boolean)) {
    for (const root of forms(place)) {
      const inside = root.endsWith(sep) ? root : root + sep;
      const match = file.find((f) => f.startsWith(inside));
      if (match) {
        return insideRepository(match, inside);
      }
    }
  }
  return true;
}

// Standard input goes to Python as it is, except for the hooks answered here when they can be, which read it first.
const FAST = { "crew before-edit --hook": nothingToSayBeforeEdit, "plans written --hook": nothingToKeep };
let stdio = "inherit";
let input;
const fast = FAST[words.join(" ")];
if (fast) {
  try {
    input = readFileSync(0, "utf8");
  } catch {
    input = "";
  }
  if (fast(input)) {
    process.exit(0);
  }
  stdio = ["pipe", "inherit", "inherit"];
}

// For the record of the hooks' own time (scripts/hooktimes.py): how long node took to start, and when it started
// Python, so that Python can count its own start. Two numbers, in milliseconds; nothing else is added.
for (const [program, ...before] of candidates) {
  const env = {
    ...process.env,
    BOWLINE_NODE: String(Math.round(process.uptime() * 1000)),
    BOWLINE_LAUNCHED: String(Date.now()),
  };
  const result = spawnSync(program, [...before, "-I", entry, ...words], { stdio, input, windowsHide: true, env });
  if (result.error && result.error.code === "ENOENT") {
    continue;
  }
  if (result.error) {
    process.stderr.write(`bowline: ${program} could not be started (${result.error.message}).\n`);
    process.exit(1);
  }
  if (windows && result.status === STORE_PLACEHOLDER) {
    continue;
  }
  process.exit(result.status === null ? 1 : result.status);
}

const tried = candidates.map((c) => c.join(" ")).join(", ");
process.stderr.write(
  `bowline: Python 3 was not found on this machine (tried ${tried}).\n` +
  "bowline's tools are Python scripts, so its hooks and skills cannot run without it.\n" +
  "Install Python 3.8 or later so that one of those names is on the PATH, then start a new Claude Code session.\n"
);
// Exit 1, not 2: a hook that exits with 2 blocks what Claude was doing, and a missing Python must not block a commit.
process.exit(1);
