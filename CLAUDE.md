# CLAUDE.md — minecraft-mod-designer

This repo is the **versioned source of truth for the `minecraft-mod-designer` skill**. The skill runs on
OpenCode (some distributions ship only `SKILL.md` + `references/**`) and on Claude Code.
Design for OpenCode, the stricter runtime: it sends every description in full on every request, advertises
only 10 bundled paths, caps one `read` at 50 KiB, and does not re-attach a skill after compaction.

## Layout

| Path | Shipped | What |
|---|---|---|
| `SKILL.md` | yes | Router: laws, the era table, the task → file table, universal gotchas |
| `references/eras/<era>-<layer>.md` | yes | **Generated** era cards, layers `gui`, `draw`, `platform`, `loader` |
| `references/core/` | yes | Version-neutral design: visual grammar, UX, accessibility, review rubric, Java architecture |
| `references/topics/` | yes | Version-neutral GUI API material (widgets, containers, input, render state, sprites, fonts, Vulkan, libraries) |
| `references/loaders/` | yes | Version-neutral per-loader how-to |
| `data/eras.toml`, `data/rows/*.toml` | no | The version-keyed row store: the only place a version-dependent fact lives (schema: `data/README.md`) |
| `scripts/gen.py`, `scripts/lint.py` | no | Card generator and payload lint (stdlib Python 3.11+) |
| `evals/` | no | Task + trigger eval sets, runners and scorer |
| `scripts/skill.ps1`, `scripts/skill.sh` | no | Install / link / diff / pull against `~/.claude/skills` |
| `scripts/package.py` | no | Builds `dist/minecraft-mod-designer.skill` (zip of `SKILL.md`, `references/`, `LICENSE`) from a git ref |
| `LICENSE` | in `.skill` | MIT |

## Working here

- **Version facts are rows.** Never hand-edit `references/eras/`; change `data/rows/*.toml`, then run
  `python -I scripts/gen.py` and `python -I scripts/lint.py`, and commit rows and cards together. CI
  (`.github/workflows/lint.yml`) fails on stale cards or any lint error.
- **Budgets (enforced by the lint):** description 300–500 characters, all triggers inside it, no angle
  brackets; frontmatter only `name` + `description`; SKILL.md body ≤ 6 KB; every reference ≤ 40 KB (target
  ≤ 20 KB); every shipped file named in SKILL.md (era cards via the `eras/<era>-<layer>.md` pattern plus the
  listed stems and layers); every code fence labelled `era=<all|X|X-Y|X+|mixed>`; a symbol listed in rows
  may appear only in fences whose whole range it is valid on.
- **Don't widen the description to add trigger words.** It is the always-on cost. If triggering drops, run
  the trigger eval (`evals/triggers.jsonl`) and add the fewest terms that fix the failing queries.
- **Adding a file:** put it under `core/`, `topics/` or `loaders/` (one level deep), add a row to the
  SKILL.md task table and to `README.md`. Adding a subsystem or layer is a `gen.py` change.
- **Edit the repo, not the installed copy.** Check drift with `scripts/skill.ps1 diff` (or `skill.sh diff`);
  `pull` in-place edits back before committing.
- **Confidence over invention.** ★★★ (javap / decompiled jars, official javadoc, maven metadata), ★★
  (official blog, release notes, primers), ★ (community or inferred). Unverified version facts are
  `kind = "unverified"` rows; neutral ones stay in each file's *Could not verify* list. Never fabricate a
  version or patch number; snapshot facts name the snapshot (`26.4-snapshot-N`).
- **Stay consistent with `minecraft-mod-expert`.** Band letters (A … K = 26.3, L = 26.4 preview) and
  toolchain pins come from the expert skill. This repo owns UI/UX design and GUI implementation.

## Scope

In: UI/UX design (visual grammar, metrics, interaction, HUD, accessibility, microcopy, review rubric) and
GUI implementation per version and loader. Out: build/toolchain coordinates, mappings, mixin refmaps, jar
packaging, packets, registries, gameplay.

## Refreshing for a new Minecraft version

1. Add the era to `data/eras.toml` and the version to `VERSIONS` in `scripts/gen.py`.
2. Re-verify as the 2026-11-11 refresh did: `javap -p -constants` over the official client jars for the GUI
   packages, a diff of the GUI sprite `.mcmeta` files, Mojang's patch notes, the NeoForge primer, and maven
   metadata / the Modrinth API for every library pin.
3. Close rows that stop holding (`until`), add the new ones, regenerate, lint, and record what was verified
   and against which source in `CHANGELOG.md`.
4. Re-run the evals (`evals/`) on a test machine before release.

## Releasing

1. Add the `CHANGELOG.md` entry and push main; CI must be green.
2. Tag the commit with an annotated tag whose subject is the release title and whose body is the release
   notes (Markdown): `git tag -a --cleanup=verbatim vX.Y.Z -F notes.txt && git push origin vX.Y.Z` (without
   `--cleanup=verbatim`, git drops every `#` heading as a comment).
3. `.github/workflows/release.yml` re-runs gen + lint on the tag, builds the `.skill` file with
   `scripts/package.py`, and publishes the GitHub release with the `.skill` and its `.sha256`.

Versions are semver on the payload: major = a layout change that breaks paths, minor = new eras or files,
patch = fact fixes.

## Standing rules (inherited)

- Commits carry no `Co-Authored-By: Claude` trailer.
- No time concepts in planning docs — dependency ordering and state-by-version framing.
