# minecraft-mod-designer

An [Agent Skill](https://agentskills.io) for Claude Code and OpenCode: a UI/UX design-and-implementation
reference for **Minecraft Java mods**, covering **MC 1.20.1 → 26.3** (plus a **26.4-snapshot preview**) on
**Fabric, NeoForge and MinecraftForge (LexForge) 1.20.1**, with Quilt via the Fabric jar.

It is the design counterpart to `minecraft-mod-expert`, which owns build coordinates, mappings, packaging and
porting mechanics.

## How it is organised

The skill is a small router (`SKILL.md`) over narrow files, so a task reads only what it needs:

- **Era cards** (`references/eras/<era>-<layer>.md`): one card per MC version range (matching the expert's
  bands) and layer. The layers are `gui` (screens, widgets, input, containers, tooltips), `draw` (GuiGraphics,
  text, items, sprites), `platform` (backend, GUI scale, assets, Java level) and `loader` (HUD, events,
  keybinds, config screens, libraries). Each card lists what changed arriving from the previous era (silent
  breaks first), then the state on that era, its gotchas and what could not be verified. Every snippet on
  a card compiles on that card's versions.
- **Core** (`references/core/`): version-neutral design (visual grammar and metrics, UX patterns, HUD and
  information architecture, accessibility, the review rubric, Java architecture and runtime).
- **Topics** (`references/topics/`): version-neutral GUI API (widgets and layouts, containers, input and
  feedback, the deferred render-state model, sprites and nine-slice, fonts and GUI scale, Vulkan and
  performance, libraries).
- **Loaders** (`references/loaders/`): Fabric, NeoForge, Forge 1.20.1, and the cross-loader basics.

The era cards are generated from a version-keyed row store (`data/rows/*.toml`) by `scripts/gen.py`, and
`scripts/lint.py` checks the payload's token budgets and that no code block uses a symbol outside the
versions it is valid on. CI runs both.

## Install

**Claude apps:** download `minecraft-mod-designer.skill` from the
[latest release](https://github.com/slashdaemon/minecraft-mod-designer/releases/latest) and upload it under
Settings → Capabilities → Skills.

**Claude Code or OpenCode:** unzip the `.skill` file into your skills directory (it holds one
`minecraft-mod-designer/` folder), or clone so the skill is discovered by name:

```bash
git clone https://github.com/slashdaemon/minecraft-mod-designer.git \
  ~/.claude/skills/minecraft-mod-designer
```

Only `SKILL.md` and `references/` are the skill; `data/`, `scripts/` and `evals/` are tooling. From a
checkout, `./scripts/skill.ps1 install` (copy), `link` (symlink), `diff` (drift check) or `pull` (capture
in-place edits); Git Bash: `./scripts/skill.sh …`.

## Sourcing and confidence

Claims are marked **★★★** (primary source: decompiled vanilla, `javap` over Mojang-mapped jars, official
docs/javadoc, maven metadata), **★★** (official blog, release notes, primers) or **★** (community or
inferred). Facts that could not be verified are listed as such on each card and file.

The strongest material (widget metrics, slot math, color constants, per-version signatures) was read with
`javap -p -constants` from Mojang-mapped client jars for 1.20.1, 1.20.5, 1.21.1, 1.21.2, 1.21.4, 1.21.6,
1.21.9, 1.21.11, 26.1.2, 26.2, 26.3 and 26.4-snapshot-8, and cross-checked against mappings.dev and the
NeoForged migration primers. Minecraft's GUI API is version-volatile: re-verify version-pinned coordinates
against your own toolchain before relying on them.

## License

MIT. See [LICENSE](LICENSE).
