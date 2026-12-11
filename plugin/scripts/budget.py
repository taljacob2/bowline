"""The instruction budget: refuses an instruction file that outgrows what Claude Code reads, or that points outside the
repository.

    python -I scripts/budget.py [--repo <path>]

Checks, with the limits from defaults.json laid over by the repository's .claude/bowline.json:
- every CLAUDE.md (the root and any nested one) is under the line target;
- every rules file under .claude/rules/ is under the line target and the per-file character cutoff;
- the scoped rules that load together for one area (the first folder of a rule's `paths:` glob, or its file type for
  a glob such as **/*.ps1) stay under the area budget together, and the unscoped rules, which load in every session,
  under theirs;
- every SKILL.md is under its line target;
- no instruction file names a path outside the repository (a scratch or temp folder, a home folder, a memory note).
Exit codes: 0 within budget, 1 something is over (each problem printed), 2 the script could not run.
"""

import argparse
import concurrent.futures
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402


def outside_pattern(config):
    parts = config.get("outsidePaths") or []
    return re.compile("|".join(f"(?:{p})" for p in parts), re.IGNORECASE) if parts else None


def paths_of(text):
    """The globs in a rules file's front matter, or [] when it has none (an unscoped rule)."""
    if not text.startswith("---"):
        return []
    end = text.find("\n---", 3)
    if end < 0:
        return []
    front = text[3:end]
    globs = re.findall(r'^\s*-\s*"?([^"\n]+?)"?\s*$', front, re.MULTILINE)
    if not globs:
        inline = re.search(r"paths:\s*(.+)", front)
        if inline:
            globs = [g.strip().strip('"') for g in inline.group(1).strip("[]").split(",") if g.strip()]
    return globs


def area_of(glob):
    """The area a glob loads for: its first folder, the file type for **/*.ext, or None for everywhere."""
    parts = glob.replace("\\", "/").lstrip("./").split("/")
    first = parts[0]
    if not first.startswith("*"):
        return first
    last = parts[-1]
    if last.startswith("*.") and len(last) > 2:
        return last
    return None


def instruction_folders(root, config):
    """The rules folder and the skills folders of a repository or a folder, by their paths from its top."""
    rules_dir = config.get("rulesDir", ".claude/rules").replace("\\", "/")
    skills_dirs = config.get("skillsDir", ".claude/skills")
    if isinstance(skills_dirs, str):
        skills_dirs = [skills_dirs]
    if os.path.isdir(os.path.join(root, ".claude-plugin")) or os.path.isdir(os.path.join(root, "skills")):
        skills_dirs = list(skills_dirs) + ["skills"]       # a plugin repository's own skills count too
    return rules_dir, [folder.replace("\\", "/") for folder in skills_dirs]


def own_listing(root, config):
    """For a hook in a folder of repositories that is not a git repository itself: its root CLAUDE.md files and the
    files under its rules and skills folders, without a walk of the rest of the folder. A session started in the folder
    loads these at its start. A CLAUDE.md deeper in the folder's own subfolders is left to the doctor's report: the
    first user's folder held 13,636 subfolders outside its repositories, and walking them took six minutes on a USB
    hard disk, so its hooks after a reply and at a session's start never once finished within their 20 seconds."""
    rules_dir, skills_dirs = instruction_folders(root, config)
    files = [path for path in common.ROOT_CLAUDE_MD if os.path.isfile(os.path.join(root, path))]
    for folder in [rules_dir] + skills_dirs:
        top = os.path.join(root, *folder.strip("/").split("/"))
        if os.path.isdir(top):
            files += [folder.strip("/") + "/" + path for path in common.walk_files(top, ".")]
    return sorted(set(files))


# How long a session's start waits for the full listing of a repository's files, which walks the whole working tree for
# the ones git does not track. With the folders in memory the walk takes hundredths of a second. Cold on a USB hard disk
# it took 51.5 of the 57 seconds of a start in a repository of 4,039 files, and the start may take ten.
WALK_SECONDS = 1


def start_listing(root, config):
    """The listing for a session's start, in a git repository: the full one (common.listed_files) when it is had within
    WALK_SECONDS. Otherwise every file git tracks, from its index, with the files it does not track only where a
    session's own instructions stand: the root CLAUDE.md files, the rules and the skills; cold on the disk above, that
    took 0.4 to 3.7 seconds. What it then leaves out, a CLAUDE.md deeper down that nobody added to git yet, is found by
    the check after the first reply, which lists every file and says what the start did not."""
    def listed(*words, limit=None):
        result = subprocess.run([common.git_program(), "-C", root, *words], stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=common.timeout_for(limit))
        return {path for path in result.stdout.decode("utf-8", "replace").split("\0") if path}

    with common.part("listing"):
        try:
            return sorted(listed("ls-files", "-z", "--cached", "--others", "--exclude-standard", limit=WALK_SECONDS))
        except subprocess.TimeoutExpired:
            common.timed_out()                              # the hook's own budget: OutOfTime, as everywhere
        rules_dir, skills_dirs = instruction_folders(root, config)
        places = [path.strip("/") for path in [*common.ROOT_CLAUDE_MD, rules_dir, *skills_dirs]]
        places = [path for path in places if path and not os.path.isabs(path) and ".." not in path.split("/")]
        try:
            return sorted(listed("ls-files", "-z", "--cached")
                          | listed("--literal-pathspecs", "ls-files", "-z", "--others", "--exclude-standard", "--", *places))
        except subprocess.TimeoutExpired:
            raise common.OutOfTime()


# How many instruction files are read at a time. Each is a small file in a place of its own on the disk, so one after
# the other each waits out the disk's queue anew: cold on a USB hard disk, the 29 rules of one repository took 9.6
# seconds one by one and 0.4 eight at a time, and 9.0 and 1.4 with two other programs reading that disk.
READS_AT_ONCE = 8


def read_together(paths):
    """Reads files READS_AT_ONCE at a time and returns {path: a future}, each done. A future's result() is the text, or
    raises what the reading did: OSError for a file that cannot be read, common.OutOfTime past a hook's budget."""
    if not paths:
        return {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(READS_AT_ONCE, len(paths))) as pool:
        return {path: pool.submit(common.read_text, path) for path in paths}


def measure(root, config, files=None):
    """Measures the instruction files and returns (findings, facts) where facts hold the sizes for the doctor, and the
    listing it measured as facts["files"], for the next caller in the same run. files is a listing to measure instead
    of every file of the repository or the folder (common.listed_files)."""
    limits = config["limits"]
    outside = outside_pattern(config)
    rules_dir, skills_dirs = instruction_folders(root, config)
    findings = []
    if files is None:
        files = common.listed_files(root)    # one listing for every pattern below: one git call per repository
    facts = {"claudeMd": [], "rules": [], "areas": {}, "unscoped": 0, "skills": [], "files": files}
    # Claude Code loads files named exactly CLAUDE.md; a template or a note named like one is not read.
    claude_files = [path for path in common.matching(files, "*CLAUDE.md") if os.path.basename(path) == "CLAUDE.md"]
    rule_files = [path for path in common.matching(files, rules_dir + "/*") if path.endswith(".md")]
    skill_files = sorted({path for folder in skills_dirs for path in common.matching(files, folder + "/*")
                          if path.endswith("SKILL.md")})
    texts = read_together([os.path.join(root, path) for path in dict.fromkeys(claude_files + rule_files + skill_files)])

    for path in claude_files:
        text = texts[os.path.join(root, path)].result()
        lines = common.count_lines(text)
        facts["claudeMd"].append((path, lines, len(text)))
        if lines >= limits["claudeMdLines"]:
            findings.append(common.Finding(
                "problem", f"{path} has {lines} lines; the target is under {limits['claudeMdLines']}.",
                config["limitsWhy"]["claudeMdLines"],
                "Move what is only for part of the code into scoped rules, procedures into skills, and history into docs: /bowline:split-instructions."))
        if outside and outside.search(text):
            findings.append(common.Finding(
                "problem", f"{path} names a path outside the repository.", config["outsidePathsWhy"],
                "Replace the pointer with one every contributor can follow, or remove it."))

    for path in rule_files:
        text = texts[os.path.join(root, path)].result()
        lines = common.count_lines(text)
        chars = len(text)
        globs = paths_of(text)
        facts["rules"].append((path, lines, chars, globs))
        if lines >= limits["ruleLines"]:
            findings.append(common.Finding("problem", f"{path} has {lines} lines; the target is under {limits['ruleLines']}.",
                                           config["limitsWhy"]["ruleLines"], "Split it by topic, or move its history to a docs page."))
        if chars >= limits["ruleChars"]:
            findings.append(common.Finding("problem", f"{path} has {chars:,} characters; the limit is under {limits['ruleChars']:,}.",
                                           config["limitsWhy"]["ruleChars"], "Split it by topic, or move its history to a docs page."))
        if outside and outside.search(text):
            findings.append(common.Finding("problem", f"{path} names a path outside the repository.", config["outsidePathsWhy"],
                                           "Replace the pointer with one every contributor can follow, or remove it."))
        names = {area_of(g) for g in globs}
        if not globs or None in names:
            facts["unscoped"] += chars
        else:
            for name in names:
                facts["areas"][name] = facts["areas"].get(name, 0) + chars

    for name, chars in sorted(facts["areas"].items()):
        if chars >= limits["areaChars"]:
            findings.append(common.Finding(
                "problem", f"the scoped rules for {name} load {chars:,} characters together; the limit is under {limits['areaChars']:,}.",
                config["limitsWhy"]["areaChars"], "Move the longest explanations to docs pages and keep the imperatives; drop rules a test or a lint rule already enforces."))
    if facts["unscoped"] >= limits["unscopedChars"]:
        findings.append(common.Finding(
            "problem", f"the unscoped rules load {facts['unscoped']:,} characters in every session; the limit is under {limits['unscopedChars']:,}.",
            config["limitsWhy"]["unscopedChars"], "Give a rule a paths: list when it concerns one part of the code."))

    for path in skill_files:
        text = texts[os.path.join(root, path)].result()
        lines = common.count_lines(text)
        facts["skills"].append((path, lines))
        if lines >= limits["skillLines"]:
            findings.append(common.Finding("problem", f"{path} has {lines} lines; the target is under {limits['skillLines']}.",
                                           config["limitsWhy"]["skillLines"], "Move reference material to files beside it and point to them."))
        if outside and outside.search(text):
            findings.append(common.Finding("problem", f"{path} names a path outside the repository.", config["outsidePathsWhy"],
                                           "Replace the pointer with one every contributor can follow, or remove it."))
    return findings, facts


def main(argv=None):
    parser = argparse.ArgumentParser(description="Refuses an instruction file over the sizes Claude Code reads.")
    parser.add_argument("--repo", help="a path inside the repository, or a folder of repositories (default: the current folder)")
    options = parser.parse_args(argv)
    workspace, roots = common.roots_for(options.repo)
    if not roots:
        print("bowline budget: not inside a git repository, and this folder holds none.", file=sys.stderr)
        return 2
    if workspace is None:
        config = common.load_config(roots[0])
        findings, facts = measure(roots[0], config)
        if findings:
            problems = common.print_findings(findings, "bowline budget")
            return 1 if problems else 0
        areas = ", ".join(f"{name} {chars:,}" for name, chars in sorted(facts["areas"].items())) or "none"
        print(f"bowline budget: within limits. Scoped rules per area: {areas}; unscoped, every session: {facts['unscoped']:,}; "
              f"{len(facts['claudeMd'])} CLAUDE.md file(s), {len(facts['skills'])} skill(s).")
        return 0
    findings, summaries = [], []
    for root in [workspace] + roots:
        name = os.path.basename(root)
        found, facts = measure(root, common.load_config(root))
        for finding in found:
            finding.what = f"{name}: {finding.what}"
        findings += found
        areas = ", ".join(f"{area} {chars:,}" for area, chars in sorted(facts["areas"].items())) or "none"
        summaries.append(f"  {name}: {len(facts['claudeMd'])} CLAUDE.md file(s); scoped rules per area: {areas}; unscoped: {facts['unscoped']:,}; {len(facts['skills'])} skill(s)")
    if findings:
        problems = common.print_findings(findings, "bowline budget")
        return 1 if problems else 0
    print(f"bowline budget: within limits across the folder and its {common.count(len(roots), 'repository', 'repositories')}.")
    for line in summaries:
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
