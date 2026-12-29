#!/usr/bin/env python3
"""format hardening audit: sizes, descriptions, links, orphans, duplicates.

Usage: python3 scripts/audit.py [--json]
Exit code 1 if any FAIL-level finding.
"""
import os, re, sys, json, hashlib, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILLS = ["backend", "backend-review", "frontend", "frontend-review", "flutter", "humanize-text", "documentation"]
LIMITS = {"skill_lines": 500, "skill_chars": 12000, "desc_chars": 1024}


def est_tokens(text):
    # rough: mixed RU/EN ~ 3 chars per token
    return round(len(text) / 3)


def frontmatter(text):
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    return m.group(1) if m else ""


def desc_of(text):
    m = re.search(r"^description:\s*(?:\"|')?(.*?)(?:\"|')?\s*$", frontmatter(text), re.M)
    return m.group(1) if m else ""


def main():
    out = {"skills": {}, "findings": []}

    def F(level, where, msg):
        out["findings"].append({"level": level, "where": where, "msg": msg})

    skill_dirs = [".", *SKILLS]
    for sk in skill_dirs:
        p = os.path.join(ROOT, sk, "SKILL.md") if sk != "." else os.path.join(ROOT, "SKILL.md")
        if not os.path.exists(p):
            F("FAIL", sk, "SKILL.md missing")
            continue
        text = open(p, encoding="utf-8").read()
        lines = text.count("\n") + 1
        d = desc_of(text)
        info = {
            "path": os.path.relpath(p, ROOT),
            "lines": lines,
            "chars": len(text),
            "est_tokens": est_tokens(text),
            "desc_chars": len(d),
            "desc_imperative": d.startswith("Use when") or d.startswith("Always-on"),
            "refs_mentioned": len(re.findall(r"references/[A-Za-z0-9_./\-]+\.md", text)),
        }
        out["skills"][sk] = info
        if lines > LIMITS["skill_lines"]:
            F("FAIL", sk, f"SKILL.md {lines} lines > {LIMITS['skill_lines']}")
        elif lines > 300:
            F("WARN", sk, f"SKILL.md {lines} lines (>300) — move depth to references")
        if len(d) > LIMITS["desc_chars"]:
            F("FAIL", sk, f"description {len(d)} chars > {LIMITS['desc_chars']}")
        if not info["desc_imperative"]:
            F("WARN", sk, "description is not imperative (Use when / Always-on)")
        if "even if" not in d and "Even if" not in d and sk != ".":
            F("INFO", sk, "description has no 'even if' clause")

        base = os.path.dirname(p)
        refdir = os.path.join(base, "references")
        if os.path.isdir(refdir):
            files = sorted(f for f in os.listdir(refdir) if f.endswith(".md"))
            missing = [m for m in re.findall(r"`(references/[A-Za-z0-9_./\-]+\.md)`", text)
                       if not os.path.exists(os.path.join(base, m))]
            for m in missing:
                F("FAIL", sk, f"broken reference link: {m}")
            orphans = [f for f in files if f not in text]
            info["refs_on_disk"] = len(files)
            for o in orphans:
                F("WARN", sk, f"reference not mentioned in SKILL.md: {o}")

    # duplicate reference basenames across skills
    seen = collections.defaultdict(list)
    for sk in SKILLS:
        rd = os.path.join(ROOT, sk, "references")
        if os.path.isdir(rd):
            for f in os.listdir(rd):
                if f.endswith(".md"):
                    seen[f].append(sk)
    for name, where in sorted(seen.items()):
        if len(where) > 1:
            F("INFO", ",".join(where), f"same reference filename in several skills: {name}")

    out["summary"] = collections.Counter(f["level"] for f in out["findings"])

    if "--json" in sys.argv:
        print(json.dumps(out, ensure_ascii=False, indent=1))
    else:
        for sk, i in out["skills"].items():
            print(f"{sk:15s} {i['lines']:4d} lines  {i['chars']:6d} chars  ~{i['est_tokens']:5d} tok  "
                  f"desc={i['desc_chars']:3d}  refs={i.get('refs_on_disk',0)}")
        print()
        for f in out["findings"]:
            print(f"[{f['level']:5s}] {f['where']}: {f['msg']}")
        print("\nSummary:", dict(out["summary"]))
    return 1 if out["summary"].get("FAIL") else 0


if __name__ == "__main__":
    sys.exit(main())
