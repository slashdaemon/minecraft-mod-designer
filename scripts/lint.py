#!/usr/bin/env python3
"""Lint the skill payload against its token budgets and version honesty (repo-only, stdlib only).

usage: python -I scripts/lint.py [--quiet]
Exit 0 = clean (warnings allowed), 1 = errors. Errors and warnings go to stdout, one per line.

Checks:
  frontmatter   only `name` + `description`; name == directory; description 300-500 chars
                (hard 1,024), no angle brackets
  SKILL.md      body <= 6 KB; every references/**.md path named literally; every named path exists
  references    each file <= 40 KB (warn > 20 KB); LF only; one level of directories
  fences        every ``` block in references/ carries `era=<all|mixed|X|X-Y|X+>`; generated cards
                carry the GENERATED header and match `gen.py --check`
  symbols       a symbol listed in data/rows `symbols` may appear in a fence only if the fence's whole
                era range (and loader, when the rows restrict it) lies inside the symbol's valid set
"""
import collections
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import gen  # noqa: E402

NAME = "minecraft-mod-designer"
DESC_MIN, DESC_TARGET, DESC_HARD = 300, 500, 1024
BODY_MAX = 6 * 1024
REF_WARN, REF_MAX = 20 * 1024, 40 * 1024
MIXED_MAX = 12  # era=mixed fences allowed across the payload (old-vs-new comparisons)
FENCE = re.compile(r"^```(.*)$")

errors, warnings = [], []


def err(msg):
    errors.append(msg)


def warn(msg):
    warnings.append(msg)


def frontmatter(text):
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not m:
        return None, text
    fields, cur = {}, None
    for line in m.group(1).split("\n"):
        km = re.match(r"([A-Za-z][\w-]*):\s*(.*)$", line)
        if km:
            cur = km.group(1)
            fields[cur] = km.group(2)
        elif cur and line.startswith((" ", "\t")):
            fields[cur] += " " + line.strip()
        elif line.strip():
            err(f"SKILL.md: frontmatter line is not `key: value` or a continuation: {line!r}")
    for k, v in fields.items():
        v = v.strip()
        plain = not v.startswith((">", "|", "\"", "'"))
        if plain and (": " in v or " #" in v or v[:1] in "&*!%@`[]{},?-"):
            err(f"SKILL.md: frontmatter `{k}` is an unquoted YAML scalar containing a colon-space, ' #' "
                "or a leading indicator; strict YAML rejects it and OpenCode then skips the skill silently. Quote it")
        if v.startswith((">-", ">", "|-", "|")):
            v = v.lstrip(">|-").strip()
        elif v[:1] in "\"'" and v[-1:] == v[:1]:
            v = v[1:-1]
        fields[k] = " ".join(v.split())
    return fields, text[m.end():]


def era_set(spec, where):
    """Version indices a fence label covers, or None for `all`/`mixed`."""
    if spec in ("all", "mixed"):
        return None
    try:
        if spec.endswith("+"):
            return set(range(gen.vidx(spec[:-1], where), len(gen.VERSIONS)))
        if "-" in spec and not spec.endswith("-preview"):
            a, b = spec.split("-", 1)
            return set(range(gen.vidx(a, where), gen.vidx(b, where) + 1))
        return {gen.vidx(spec.replace("-preview", ""), where)}
    except gen.RowError as e:
        err(str(e))
        return set()


def fences(text):
    """Yield (line_no, info, body) for each fenced block."""
    lines = text.split("\n")
    i = 0
    while i < len(lines):
        m = FENCE.match(lines[i])
        if m:
            start, info, body = i + 1, m.group(1).strip(), []
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                body.append(lines[i])
                i += 1
            yield start, info, "\n".join(body)
        i += 1


def symbol_table(rows):
    valid = collections.defaultdict(set)              # symbol -> version indices
    loaders = collections.defaultdict(set)            # symbol -> loaders it was asserted for
    for r in rows:
        if r["kind"] == "unverified":
            continue
        for s in r.get("symbols", []):
            valid[s] |= set(range(r["lo"], r["hi"]))
            loaders[s].add(r["loader"])
    return valid, loaders


def sym_re(s):
    return re.compile(r"(?<![\w$])" + re.escape(s) + r"(?![\w$])")


def main(argv):
    quiet = "--quiet" in argv
    skill = ROOT / "SKILL.md"
    raw = skill.read_bytes()
    if b"\r\n" in raw:
        err("SKILL.md: CRLF line endings")
    text = raw.decode("utf-8").replace("\r\n", "\n")
    fm, body = frontmatter(text)
    if fm is None:
        err("SKILL.md: no frontmatter")
        fm = {}
    extra = set(fm) - {"name", "description"}
    if extra:
        err(f"SKILL.md: frontmatter keys {sorted(extra)} (OpenCode reads only name + description; keep it to those)")
    if fm.get("name") != NAME:
        err(f"SKILL.md: name must be {NAME!r}, got {fm.get('name')!r}")
    d = fm.get("description", "")
    if not d:
        err("SKILL.md: no description")
    elif len(d) > DESC_HARD:
        err(f"SKILL.md: description {len(d)} chars, over the {DESC_HARD} hard limit")
    elif len(d) > DESC_TARGET or len(d) < DESC_MIN:
        err(f"SKILL.md: description {len(d)} chars, outside the {DESC_MIN}-{DESC_TARGET} target")
    if "<" in d or ">" in d:
        err("SKILL.md: description contains angle brackets")
    blen = len(body.encode("utf-8"))
    if blen > BODY_MAX:
        err(f"SKILL.md: body {blen} B, over {BODY_MAX} B (~1.5k tokens)")

    refs = sorted((ROOT / "references").rglob("*"))
    files = [p for p in refs if p.is_file()]
    named = {m[len("references/"):] for m in re.findall(r"`(references/(?:core|topics|loaders|eras)/[\w.+-]+\.md)`", body)}
    # Era cards are named by pattern: the router must state `references/eras/<era>-<layer>.md`, name every
    # layer in backticks and list every era stem in backticks, so each path is fully determined.
    if "`references/eras/<era>-<layer>.md`" in body:
        stems = set(re.findall(r"`([0-9][\w.-]*)`", body))
        layers = [l for l in gen.LAYERS if f"`{l}`" in body]
        for l in gen.LAYERS:
            if l not in layers:
                err(f"SKILL.md: era layer `{l}` is not named")
        try:
            for e in gen.load_eras():
                if e["file"] in stems:
                    named |= {f"eras/{e['file']}-{l}.md" for l in layers}
                else:
                    err(f"SKILL.md: era stem `{e['file']}` is not listed")
        except gen.RowError as e:
            err(str(e))
    rels = []
    for p in files:
        rel = p.relative_to(ROOT / "references").as_posix()
        rels.append(rel)
        if p.suffix != ".md":
            err(f"references/{rel}: only .md files belong in references/")
            continue
        if rel.count("/") > 1:
            err(f"references/{rel}: nested more than one directory deep")
        if rel not in named:
            err(f"references/{rel}: not named in SKILL.md (OpenCode advertises only 10 sampled paths)")
        b = p.read_bytes()
        if b"\r\n" in b:
            err(f"references/{rel}: CRLF line endings")
        if len(b) > REF_MAX:
            err(f"references/{rel}: {len(b)} B, over {REF_MAX} B (one OpenCode read)")
        elif len(b) > REF_WARN:
            warn(f"references/{rel}: {len(b)} B, over the {REF_WARN} B target")
    for n in sorted(named - set(rels)):
        err(f"SKILL.md names `{n}`, which does not exist")

    try:
        rows = gen.load_rows()
        cards = gen.build()
    except gen.RowError as e:
        err(f"rows: {e}")
        rows, cards = [], {}
    for path, want in cards.items():
        rel = path.relative_to(ROOT).as_posix()
        if not path.exists() or path.read_bytes().decode("utf-8") != want:
            err(f"{rel}: stale or missing; run python -I scripts/gen.py")
    for p in (ROOT / "references" / "eras").glob("*.md"):
        if p not in cards:
            err(f"{p.relative_to(ROOT).as_posix()}: no era in data/eras.toml produces it")

    valid, sym_loaders = symbol_table(rows)
    patterns = {s: sym_re(s) for s in valid}
    mixed = 0
    for p in files:
        if p.suffix != ".md":
            continue
        rel = "references/" + p.relative_to(ROOT / "references").as_posix()
        t = p.read_text(encoding="utf-8")
        if rel.startswith("references/eras/") and not t.startswith(gen.HEADER):
            err(f"{rel}: missing the GENERATED header")
        for ln, info, block in fences(t):
            m = re.search(r"\bera=(\S+)", info)
            if not m:
                err(f"{rel}:{ln}: fence without era= label ({info or 'no info string'})")
                continue
            spec = m.group(1)
            if spec == "mixed":
                mixed += 1
                continue
            es = era_set(spec, f"{rel}:{ln}")
            lm = re.search(r"\bloader=(\w+)", info)
            loader = lm.group(1) if lm else None
            for s, rx in patterns.items():
                if not rx.search(block):
                    continue
                if es is None:
                    if valid[s] != set(range(len(gen.VERSIONS))):
                        err(f"{rel}:{ln}: era=all block uses `{s}`, valid only on "
                            f"{fmt(valid[s])}; label the block with its real range")
                    continue
                bad = es - valid[s]
                if bad:
                    err(f"{rel}:{ln}: `{s}` is not valid on {fmt(bad)} (valid {fmt(valid[s])}); block era={spec}")
                if loader and "vanilla" not in sym_loaders[s] and loader not in sym_loaders[s]:
                    err(f"{rel}:{ln}: `{s}` is {'/'.join(sorted(sym_loaders[s]))}-only; block loader={loader}")
    if mixed > MIXED_MAX:
        err(f"{mixed} era=mixed fences, over the cap of {MIXED_MAX}; split them by era")
    elif mixed:
        warn(f"{mixed} era=mixed fence(s) (unchecked for symbols)")

    for e in errors:
        print(f"ERROR {e}")
    if not quiet:
        for w in warnings:
            print(f"warn  {w}")
    print(f"lint: {len(errors)} error(s), {len(warnings)} warning(s)")
    return 1 if errors else 0


def fmt(idxs):
    """Compress a set of version indices to ranges."""
    idxs = sorted(idxs)
    out, start, prev = [], None, None
    for i in idxs:
        if start is None:
            start = prev = i
        elif i == prev + 1:
            prev = i
        else:
            out.append((start, prev))
            start = prev = i
    if start is not None:
        out.append((start, prev))
    return ", ".join(gen.VERSIONS[a] if a == b else f"{gen.VERSIONS[a]}–{gen.VERSIONS[b]}" for a, b in out)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
