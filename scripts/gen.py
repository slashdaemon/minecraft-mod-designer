#!/usr/bin/env python3
"""Generate references/eras/*.md from data/eras.toml + data/rows/*.toml (repo-only tooling, stdlib only).

usage:
  python -I scripts/gen.py            write every era card
  python -I scripts/gen.py --check    exit 1 if any card on disk differs from what the rows produce

Version facts are edited in data/rows only; the cards are build output that is committed so the skill
ships as plain markdown. Schema: data/README.md.
"""
import pathlib
import sys
import tomllib

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT = ROOT / "references" / "eras"
HEADER = "<!-- GENERATED from data/rows by scripts/gen.py. Do not edit: change the rows and regenerate. -->"

# Every MC version the skill covers, in order. 26.x lines are tracked per minor (26.1.2 is 26.1).
VERSIONS = ["1.20.1", "1.20.2", "1.20.3", "1.20.4", "1.20.5", "1.20.6", "1.21", "1.21.1", "1.21.2",
            "1.21.3", "1.21.4", "1.21.5", "1.21.6", "1.21.7", "1.21.8", "1.21.9", "1.21.10", "1.21.11",
            "26.1", "26.2", "26.3", "26.4"]
IDX = {v: i for i, v in enumerate(VERSIONS)}
IDX["1.21.0"] = IDX["1.21"]

# Card section order and headings. A row's `subsystem` must be one of these keys.
SUBSYSTEMS = {
    "screen": "Screen lifecycle",
    "widget": "Widgets",
    "layout": "Layouts",
    "render": "Drawing (GuiGraphics)",
    "text": "Text and fonts",
    "item": "Items and entities in a GUI",
    "input": "Input and focus",
    "container": "Container screens and slots",
    "tooltip": "Tooltips",
    "toast": "Toasts",
    "narration": "Narration",
    "hud": "HUD",
    "screen-event": "Screen events",
    "keybind": "Keybindings",
    "config": "Config screens",
    "sprite": "GUI sprites and nine-slice",
    "asset": "Assets, pack_format, localization",
    "scale": "GUI scale and window",
    "metadata": "Mod metadata and mod lists",
    "client-safety": "Client-only safety",
    "backend": "Render backend and performance",
    "java": "Java language level",
    "library": "UI libraries",
}
# Each era is emitted as one card per layer so a task reads only the layer it needs.
LAYERS = {
    "gui": ("Screens, widgets, input, containers, tooltips",
            ["screen", "widget", "layout", "input", "container", "tooltip", "toast", "narration"]),
    "draw": ("Drawing, text, items, sprites", ["render", "text", "item", "sprite"]),
    "platform": ("Render backend, GUI scale, assets, Java level", ["backend", "scale", "asset", "java"]),
    "loader": ("Loader hooks, metadata, libraries",
               ["hud", "screen-event", "keybind", "config", "metadata", "client-safety", "library"]),
}
LAYER_OF = {sub: layer for layer, (_, subs) in LAYERS.items() for sub in subs}
assert set(LAYER_OF) == set(SUBSYSTEMS), "every subsystem needs exactly one layer"
LOADERS = ("vanilla", "fabric", "neoforge", "forge")
KINDS = ("state", "change", "gotcha", "unverified")
CONFS = ("★★★", "★★", "★")
FIELDS = {"id", "subsystem", "member", "loader", "since", "until", "kind", "value", "before", "code", "lang",
          "silent", "conf", "note", "source", "symbols"}


class RowError(Exception):
    pass


def vidx(v, where):
    v = str(v)
    if v not in IDX:
        raise RowError(f"{where}: unknown MC version {v!r} (known: {', '.join(VERSIONS)})")
    return IDX[v]


def load_eras():
    eras = tomllib.loads((DATA / "eras.toml").read_text(encoding="utf-8"))["era"]
    for e in eras:
        e["lo"] = vidx(e["since"], f"eras.toml {e['file']}")
    for i, e in enumerate(eras):
        e["hi"] = eras[i + 1]["lo"] if i + 1 < len(eras) else len(VERSIONS)
        if e["hi"] <= e["lo"]:
            raise RowError(f"eras.toml: {eras[i + 1]['file']} does not start after {e['file']}")
    return eras


def load_rows():
    rows, seen = [], {}
    for f in sorted((DATA / "rows").glob("*.toml")):
        doc = tomllib.loads(f.read_text(encoding="utf-8"))
        for r in doc.get("row", []):
            where = f"{f.name} id={r.get('id')!r}"
            extra = set(r) - FIELDS
            if extra:
                raise RowError(f"{where}: unknown field(s) {sorted(extra)}")
            for k in ("id", "subsystem", "member", "since", "conf"):
                if k not in r:
                    raise RowError(f"{where}: missing {k}")
            if r["id"] in seen:
                raise RowError(f"{where}: duplicate id (also in {seen[r['id']]})")
            seen[r["id"]] = f.name
            r.setdefault("loader", "vanilla")
            r.setdefault("kind", "state")
            r.setdefault("silent", False)
            if r["subsystem"] not in SUBSYSTEMS:
                raise RowError(f"{where}: subsystem {r['subsystem']!r} not in {list(SUBSYSTEMS)}")
            if r["loader"] not in LOADERS:
                raise RowError(f"{where}: loader {r['loader']!r} not in {LOADERS}")
            if r["kind"] not in KINDS:
                raise RowError(f"{where}: kind {r['kind']!r} not in {KINDS}")
            if r["conf"] not in CONFS:
                raise RowError(f"{where}: conf {r['conf']!r} not in {CONFS}")
            if "value" not in r and "code" not in r:
                raise RowError(f"{where}: needs value or code")
            r["lo"] = vidx(r["since"], where)
            r["hi"] = vidx(r["until"], where) if "until" in r else len(VERSIONS)
            if r["hi"] <= r["lo"]:
                raise RowError(f"{where}: until must be after since")
            if r["lo"] == 0 and r["hi"] == len(VERSIONS) and r["kind"] != "unverified" and r["subsystem"] != "library":
                raise RowError(f"{where}: holds on every version; version-neutral facts go in core/, topics/ or loaders/, not rows")
            r["_file"] = f.name
            rows.append(r)
    return rows


def key(r):
    return (r["subsystem"], r["member"], r["loader"])


def vrange(lo, hi):
    """Human range for version indices [lo, hi)."""
    a, b = VERSIONS[lo], VERSIONS[hi - 1]
    return a if a == b else f"{a}–{b}"


def label(lo, hi):
    a, b = VERSIONS[lo], VERSIONS[hi - 1]
    return a if a == b else f"{a}-{b}"


def cell(s):
    return str(s).replace("|", "\\|").replace("\n", " ").strip()


def span_note(r, e):
    bits = []
    if r["lo"] > e["lo"]:
        bits.append(f"from {VERSIONS[r['lo']]}")
    if r["hi"] < e["hi"]:
        bits.append(f"until {VERSIONS[r['hi'] - 1]}")
    return f" ({', '.join(bits)})" if bits else ""


def fence(r, lo, hi):
    lang = r.get("lang", "java")
    lab = f"{lang} era={label(lo, hi)}"
    if r["loader"] != "vanilla":
        lab += f" loader={r['loader']}"
    body = r["code"].strip("\n")
    return f"```{lab}\n{body}\n```"


def card_name(e, layer):
    return f"{e['file']}-{layer}"


def render_card(e, eras, rows, layer):
    lo, hi = e["lo"], e["hi"]
    rows = [r for r in rows if LAYER_OF[r["subsystem"]] == layer]
    live = [r for r in rows if r["lo"] < hi and r["hi"] > lo]
    order = {s: i for i, s in enumerate(SUBSYSTEMS)}
    loader_order = {l: i for i, l in enumerate(LOADERS)}
    out = [HEADER, "", f"# UI era {e['title']}: {LAYERS[layer][0].lower()}", ""]
    rng = vrange(lo, hi)
    out.append(f"**MC {rng}** · expert band {e['bands']}" + (" · **snapshot preview, subject to change**" if e.get("preview") else ""))
    out.append("")
    out.append(e["summary"])
    out.append("")
    idx = eras.index(e)
    nav = []
    if idx > 0:
        nav.append(f"previous `references/eras/{card_name(eras[idx - 1], layer)}.md`")
    if idx + 1 < len(eras):
        nav.append(f"next `references/eras/{card_name(eras[idx + 1], layer)}.md`")
    others = ", ".join(f"`references/eras/{card_name(e, l)}.md` ({LAYERS[l][0].split(',')[0].lower()})" for l in LAYERS if l != layer)
    out.append("Every fact below holds on this whole era unless marked *(from X)* or *(until X)*. "
               f"Other layers of this era: {others}. "
               + ("Same layer, neighbouring eras: " + ", ".join(nav) + ". " if nav else "")
               + "Version-neutral material lives in `references/core/`, `references/topics/` and `references/loaders/`.")
    out.append("")

    # ---- Arriving here ----
    if idx > 0:
        arriving = [r for r in rows if lo <= r["lo"] < hi and r["kind"] in ("state", "change")]
        prev_by_key = {}
        for r in rows:
            if r["kind"] == "state":
                prev_by_key.setdefault(key(r), []).append(r)
        lines = []
        for r in sorted(arriving, key=lambda r: (not r["silent"], r["lo"], order[r["subsystem"]],
                                                   loader_order[r["loader"]], r["member"])):
            if r["kind"] == "state":
                before = r.get("before")
                if before is None:
                    pred = [p for p in prev_by_key.get(key(r), []) if p["hi"] == r["lo"]]
                    before = pred[0].get("value", "previous idiom") if pred else "—"
                change = f"{cell(before)} → {cell(r.get('value', 'new idiom, code under State below'))}"
            else:
                change = cell(r["value"])
            at = VERSIONS[r["lo"]]
            loader = "" if r["loader"] == "vanilla" else f" [{r['loader']}]"
            silent = "**SILENT** · " if r["silent"] else ""
            lines.append(f"| {at} | {silent}{cell(r['member'])}{loader} | {change} | {r['conf']} |")
        out.append(f"## Arriving here from `references/eras/{card_name(eras[idx - 1], layer)}.md`")
        out.append("")
        if lines:
            out.append("Silent breaks (compile fine, behave wrong) first.")
            out.append("")
            out.append("| MC | What | Change | Conf |")
            out.append("|---|---|---|---|")
            out.extend(lines)
        else:
            out.append("No GUI-relevant changes recorded.")
        out.append("")

    # ---- State ----
    # A state row that arrives on this era's first version is already shown (with its value) in the
    # arriving table, so the state section lists only what carries over or starts mid-era.
    arrived = {r["id"] for r in rows if r["lo"] == lo and r["kind"] == "state" and idx > 0 and "code" not in r}
    out.append("## State on this era" + (" (carried over or starting mid-era; arrivals above)" if idx > 0 else ""))
    out.append("")
    states = [r for r in live if r["kind"] == "state" and r["id"] not in arrived]
    for sub, title in SUBSYSTEMS.items():
        group = sorted((r for r in states if r["subsystem"] == sub),
                       key=lambda r: (loader_order[r["loader"]], r["lo"], r["member"]))
        if not group:
            continue
        out.append(f"### {title}")
        out.append("")
        tab = [r for r in group if "value" in r]
        if tab:
            with_loader = any(r["loader"] != "vanilla" for r in tab)
            out.append("| Loader | Member | On this era | Conf |" if with_loader else "| Member | On this era | Conf |")
            out.append("|---|---|---|---|" if with_loader else "|---|---|---|")
            for r in tab:
                note = f" *({cell(r['note'])})*" if r.get("note") else ""
                lead = f"| {r['loader']} " if with_loader else ""
                out.append(f"{lead}| {cell(r['member'])} | {cell(r['value'])}{span_note(r, e)}{note} | {r['conf']} |")
            out.append("")
        for r in group:
            if "code" in r:
                clo, chi = max(lo, r["lo"]), min(hi, r["hi"])
                cap = f"**{r['member']}**" + (f" ({r['loader']})" if r["loader"] != "vanilla" else "") + span_note(r, e)
                if "value" not in r and r.get("note"):
                    cap += f": {r['note']}"
                out.append(cap)
                out.append("")
                out.append(fence(r, clo, chi))
                out.append("")

    # ---- Gotchas / unverified ----
    for kind, title in (("gotcha", "Gotchas on this era"), ("unverified", "Could not verify")):
        group = sorted((r for r in live if r["kind"] == kind),
                       key=lambda r: (not r["silent"], order[r["subsystem"]], r["member"]))
        if not group:
            continue
        out.append(f"## {title}")
        out.append("")
        for r in group:
            loader = "" if r["loader"] == "vanilla" else f" [{r['loader']}]"
            out.append(f"- **{r['member']}**{loader}{span_note(r, e)}: {cell(r['value'])} {r['conf']}")
            if "code" in r:
                out.append("")
                out.append(fence(r, max(lo, r["lo"]), min(hi, r["hi"])))
        out.append("")
    return "\n".join(out).rstrip("\n") + "\n"


def build():
    eras, rows = load_eras(), load_rows()
    return {OUT / f"{card_name(e, layer)}.md": render_card(e, eras, rows, layer) for e in eras for layer in LAYERS}


def main(argv):
    check = "--check" in argv
    try:
        cards = build()
    except RowError as err:
        print(f"gen: {err}", file=sys.stderr)
        return 2
    stale = []
    if not check:
        OUT.mkdir(parents=True, exist_ok=True)
    existing = set(OUT.glob("*.md")) if OUT.exists() else set()
    for path, text in cards.items():
        old = path.read_bytes().decode("utf-8") if path.exists() else None
        if old != text:
            stale.append(path)
            if not check:
                path.write_bytes(text.encode("utf-8"))
    orphans = sorted(existing - set(cards))
    for p in orphans:
        stale.append(p)
        if not check:
            p.unlink()
    for path, text in cards.items():
        size = len(text.encode("utf-8"))
        print(f"{size:>7} B  ~{size // 4:>5} tok  {path.relative_to(ROOT).as_posix()}", file=sys.stderr)
    if check and stale:
        for p in stale:
            print(f"gen --check: stale {p.relative_to(ROOT).as_posix()}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
