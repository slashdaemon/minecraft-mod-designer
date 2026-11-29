#!/usr/bin/env python3
"""Score skill eval runs (repo-only; never shipped).

usage:
  python -I evals/score.py grade  <runs-dir>            # grade every <task>.<label>.<n>.jsonl in runs-dir
  python -I evals/score.py trig   <runs-dir>            # trigger recall / false-positive rate per label
  python -I evals/score.py one    <run.jsonl>           # dump one run's reads / skill loads / tokens

Run files are Claude Code `claude -p --output-format stream-json --verbose` output, or an OpenCode
`opencode run --format json` / `session export` dump (auto-detected per line). Names:
  tasks:    <task-id>.<label>.<n>.jsonl      (label = old | new, optionally suffixed by model, e.g. new-small)
  triggers: trig-<index>.<label>.<n>.jsonl
Output is one table on stdout; diagnostics go to stderr.
"""
import collections
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
SKILL = "minecraft-mod-designer"


def load_jsonl(path):
    out = []
    for line in pathlib.Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    if not out:  # a single JSON document (opencode session export)
        try:
            out = [json.loads(pathlib.Path(path).read_text(encoding="utf-8"))]
        except ValueError:
            pass
    return out


def walk(o):
    """Yield every dict nested anywhere in o."""
    if isinstance(o, dict):
        yield o
        for v in o.values():
            yield from walk(v)
    elif isinstance(o, list):
        for v in o:
            yield from walk(v)


def text_of(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(text_of(b) for b in content)
    if isinstance(content, dict):
        return text_of(content.get("text") or content.get("content") or "")
    return ""


def parse(path):
    """Return dict(final, reads[(path, chars)], skills[], input_tokens, cache_read, output_tokens)."""
    recs = load_jsonl(path)
    final, texts = "", []
    reads, skills = [], []
    pending = {}  # tool_use id -> (name, input)
    usage = collections.Counter()
    for r in recs:
        # ---- Claude Code stream-json ----
        if r.get("type") == "result":
            final = r.get("result") or final
            u = r.get("usage") or {}
            usage["input"] += u.get("input_tokens", 0)
            usage["cache_read"] += u.get("cache_read_input_tokens", 0)
            usage["cache_write"] += u.get("cache_creation_input_tokens", 0)
            usage["output"] += u.get("output_tokens", 0)
            continue
        if r.get("type") in ("assistant", "user") and isinstance(r.get("message"), dict):
            for b in r["message"].get("content") or []:
                if not isinstance(b, dict):
                    continue
                if b.get("type") == "tool_use":
                    pending[b.get("id")] = (b.get("name"), b.get("input") or {})
                    if b.get("name") == "Skill":
                        skills.append(str((b.get("input") or {}).get("skill")))
                elif b.get("type") == "tool_result":
                    name, inp = pending.get(b.get("tool_use_id"), (None, {}))
                    if name == "Read":
                        reads.append((str(inp.get("file_path")), len(text_of(b.get("content")))))
                elif b.get("type") == "text" and r["type"] == "assistant":
                    texts.append(b.get("text", ""))
            continue
        # ---- OpenCode (run --format json events or session export): tool parts anywhere ----
        for d in walk(r):
            tool = d.get("tool") or d.get("toolName")
            if isinstance(tool, str):
                state = d.get("state") if isinstance(d.get("state"), dict) else d
                inp = state.get("input") or d.get("input") or {}
                out = state.get("output") or d.get("output") or ""
                if tool == "skill":
                    skills.append(str(inp.get("name") or inp.get("id") or inp))
                elif tool == "read":
                    reads.append((str(inp.get("filePath") or inp.get("path") or inp), len(text_of(out))))
            elif d.get("type") == "text" and isinstance(d.get("text"), str):
                texts.append(d["text"])
            tok = d.get("tokens")
            if isinstance(tok, dict) and "input" in tok:
                usage["input"] += tok.get("input", 0) or 0
                usage["output"] += tok.get("output", 0) or 0
                c = tok.get("cache") or {}
                usage["cache_read"] += c.get("read", 0) or 0
                usage["cache_write"] += c.get("write", 0) or 0
    if not final:
        final = texts[-1] if texts else ""
    return {"final": final, "all_text": "\n".join(texts + [final]), "reads": reads,
            "skills": skills, "usage": dict(usage)}


def grade(path, task):
    p = parse(path)
    txt = p["all_text"]
    ok = all(re.search(rx, txt) for rx in task["must"]) and not any(re.search(rx, txt) for rx in task["must_not"])
    return ok, p


def cmd_grade(runs):
    tasks = {t["id"]: t for t in load_jsonl(HERE / "tasks.jsonl")}
    rows = collections.defaultdict(lambda: {"n": 0, "pass": 0, "read_chars": 0, "reads": 0, "loaded": 0, "inp": 0})
    per_task = collections.defaultdict(lambda: collections.Counter())
    for f in sorted(pathlib.Path(runs).glob("*.jsonl")):
        parts = f.name.split(".")
        if len(parts) < 4 or parts[0] not in tasks:
            continue
        tid, label = parts[0], parts[1]
        ok, p = grade(f, tasks[tid])
        r = rows[label]
        r["n"] += 1
        r["pass"] += ok
        r["reads"] += len([x for x in p["reads"] if SKILL in x[0].replace("\\", "/")])
        r["read_chars"] += sum(c for path, c in p["reads"] if SKILL in path.replace("\\", "/"))
        r["loaded"] += any(SKILL in s for s in p["skills"])
        r["inp"] += p["usage"].get("input", 0) + p["usage"].get("cache_read", 0) + p["usage"].get("cache_write", 0)
        per_task[(tid, label)]["pass" if ok else "fail"] += 1
    print(f"{'label':<14}{'runs':>5}{'pass%':>7}{'loaded%':>9}{'reads/run':>10}{'ref tok/run':>12}{'input tok/run':>14}")
    for label, r in sorted(rows.items()):
        n = r["n"] or 1
        print(f"{label:<14}{r['n']:>5}{100*r['pass']/n:>6.0f}%{100*r['loaded']/n:>8.0f}%"
              f"{r['reads']/n:>10.1f}{r['read_chars']/4/n:>12.0f}{r['inp']/n:>14.0f}")
    print()
    for (tid, label), c in sorted(per_task.items()):
        print(f"  {tid:<26}{label:<12} pass {c['pass']}/{c['pass']+c['fail']}")


def cmd_trig(runs):
    qs = load_jsonl(HERE / "triggers.jsonl")
    agg = collections.defaultdict(lambda: collections.Counter())
    for f in sorted(pathlib.Path(runs).glob("trig-*.jsonl")):
        parts = f.name.split(".")
        i, label = int(parts[0].split("-")[1]), parts[1]
        q = qs[i]
        fired = any(SKILL in s for s in parse(f)["skills"])
        key = (label, q["split"])
        if q["trigger"]:
            agg[key]["tp" if fired else "fn"] += 1
        else:
            agg[key]["fp" if fired else "tn"] += 1
    print(f"{'label':<14}{'split':<7}{'recall':>8}{'false+':>8}")
    for (label, split), c in sorted(agg.items()):
        rec = c["tp"] / max(1, c["tp"] + c["fn"])
        fp = c["fp"] / max(1, c["fp"] + c["tn"])
        print(f"{label:<14}{split:<7}{100*rec:>7.0f}%{100*fp:>7.0f}%")


def cmd_one(path):
    p = parse(path)
    print("skills:", p["skills"])
    for path_, c in p["reads"]:
        print(f"  read {c//4:>6} tok  {path_}")
    print("usage:", p["usage"])
    print("final:", p["final"][:400].replace("\n", " "))


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("grade", "trig", "one"):
        sys.exit(__doc__)
    {"grade": cmd_grade, "trig": cmd_trig, "one": cmd_one}[sys.argv[1]](sys.argv[2])
