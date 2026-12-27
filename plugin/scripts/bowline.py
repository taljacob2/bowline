"""bowline's one entry point. The plugin's hooks and skills run it through run.mjs beside it; so can you:

    python -I scripts/bowline.py doctor [--repo <path>] [--no-memory]
    python -I scripts/bowline.py gate [--all | --hook] [--never-commit <file>]
    python -I scripts/bowline.py budget [--repo <path>]
    python -I scripts/bowline.py memory setup|restore <remote> [--branch <name>] [--no-hook] | move <remote> [--branch <name>] | status | push [--hook] | losses [--meant <commit>]
    python -I scripts/bowline.py init [--plan | --write] [--only item,item]
    python -I scripts/bowline.py move plan --file <CLAUDE.md> | run --file <CLAUDE.md> --spec <json> [--check] | find-pointers --name <words> | pointers --spec <json> [--check] | place --spec <json> [--check]
    python -I scripts/bowline.py autosplit --hook | run --file <CLAUDE.md> | status | show --file <CLAUDE.md> | done --file <CLAUDE.md> | discard --file <CLAUDE.md>
    python -I scripts/bowline.py crew | claim <key> [--why <words>] [--new] | release <key>... | run -- <command> | after-rebase | after-push | before-edit --file <path>
    python -I scripts/bowline.py decisions find <word>... [--verbose] | records | section | after-question [--hook] | after-compact [--hook] | before-compact [--hook]
    python -I scripts/bowline.py hooks [--days <n>]
    python -I scripts/bowline.py plans [--repo <path>] | rescue [--all] [--dry-run] | shown --hook | approved --hook | written --hook
    python -I scripts/bowline.py cost [--days <n> | --from <date> [--to <date>]] [--all] [--sessions] [--repo <path>] [--json]

Each command is its own module beside this file and can be run directly with the same arguments. A hook's run, one
with --hook or the doctor's --watch, --pending or --brief, adds a line to the record of the hooks' own time when it
ends (hooktimes.py).
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

COMMANDS = {
    "doctor": ("doctor", "measure a repository and this machine against what Claude Code reads"),
    "gate": ("gate", "refuse a commit whose added lines hold what must never be committed"),
    "budget": ("budget", "refuse an instruction file over the sizes Claude Code reads"),
    "memory": ("memory", "back up the memory folder: setup <remote>, restore <remote>, move <remote>, status, push, losses"),
    "init": ("init", "scaffold the repository side: --plan to see, --write to do"),
    "move": ("move", "move an oversized CLAUDE.md into pages, rules and an index: plan, run --spec, find-pointers, pointers"),
    "autosplit": ("autosplit", "prepare the split of an oversized CLAUDE.md in the background, on a branch: --hook, run, status, show, done, discard"),
    "crew": ("crew", "work beside other sessions in one repository: who is here, claim, release, say, run -- <command>, after-rebase, after-push, before-edit"),
    "decisions": ("decisions", "where a subject was decided, before a question goes to the person: find <word>..., records, section, after-question, after-compact, before-compact"),
    "hooks": ("hooktimes", "the hooks' own time on this machine, and the slow stretches with what bowline ran beside them"),
    "plans": ("plans", "keep every plan Claude shows and the notes it writes for itself: where they are, rescue [--all], shown, approved, written"),
    "cost": ("cost", "what the sessions spent and on what, from their transcripts: --days <n>, --from <date>, --all, --sessions, --json"),
}
LATER = {}


def usage():
    print(__doc__.strip())
    print()
    for name, (_, words) in COMMANDS.items():
        print(f"  {name:9} {words}")
    return 2


def main(argv=None):
    own_process = argv is None              # not a test that calls this function, which a last moment would end
    argv = list(sys.argv[1:] if own_process else argv)
    if not argv or argv[0] in ("-h", "--help", "help"):
        return usage()
    name, rest = argv[0], argv[1:]
    if name in LATER:
        print(f"bowline: '{name}' is not here yet: {LATER[name]}.", file=sys.stderr)
        return 2
    if name not in COMMANDS:
        print(f"bowline: unknown command '{name}'.", file=sys.stderr)
        return usage()
    module = __import__(COMMANDS[name][0])
    import hooktimes
    if not hooktimes.is_hook(name, rest):
        return module.main(rest)
    hooktimes.watch_programs()
    moment = hooktimes.LastMoment([name] + rest, watched=own_process)
    code = None
    try:
        code = module.main(rest)
        return code
    finally:
        moment.over(code)


if __name__ == "__main__":
    sys.exit(main())
