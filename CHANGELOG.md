# Changelog

Dated entries; newest first. Each entry records what was verified and against which source.

## 2026-11-29 — v1.0.0: first GitHub release

- `scripts/package.py` builds `minecraft-mod-designer.skill` (a zip of `SKILL.md`, `references/` and `LICENSE` under one
  `minecraft-mod-designer/` folder, deterministic for a given commit); `.github/workflows/release.yml` lints the tag, packages
  it and publishes the release with the `.skill` and its sha256. README covers installing from the release.
- Added `LICENSE` (MIT, The Block Academy LLC); README links it.

## Router restructure — era cards from a row store

Applies the token-efficiency audit (`skills/skill-efficiency/reports/Token efficient skill design.md`). No
new research: every fact is carried over from the previous references, re-homed and range-checked.

- **Description** cut from 2,473 to ~470 characters (OpenCode sends it in full on every request; Claude
  Code truncated it before the hand-off to `minecraft-mod-expert`). Frontmatter is `name` + `description` only.
- **SKILL.md** is a router: ten laws, the MC → era card table, a task → file table naming every file,
  universal gotchas. Body ~4.2k → ~1.2k tokens.
- **Version facts → `data/rows/*.toml`** (one fact per row, `since`/`until` per loader, ★ per row).
  `scripts/gen.py` folds them into `references/eras/<era>-<layer>.md`: 13 eras (one per expert band; band A
  split at 1.20.2) × 4 layers (`gui`, `draw`, `platform`, `loader`). Each card opens with what changed
  arriving from the previous era, silent breaks first.
- **Version-neutral material** moved to `references/core/`, `topics/` and `loaders/`; the old flat files
  (`screen-widget-api.md` was 85 KB, over OpenCode's 50 KiB read cap) are gone.
- **`scripts/lint.py` + CI:** description and body budgets, ≤ 40 KB per file, every file named in the
  router, an `era=` label on every code fence, and a contamination check: a symbol may appear only in
  fences whose whole range it is valid on (valid ranges come from the rows).
- **Contamination fixed** (internal inconsistencies, not re-verified against jars):
  - "NeoForge does not exist for 1.20.1" → NeoForge's own line starts at 1.20.2; on 1.20.1 target Forge 47.x
    (`net.neoforged:forge:1.20.1-47.1.106` runs Forge jars using ≤ 47.1.3 API), matching the expert.
  - The container-screen snippet that compiled only on 1.20.5–1.21.1 is now one idiom per era.
  - Law 1's "correct from 1.20.1 to 26.2" now covers every era; the alpha gotcha's code uses `text(…)`
    from 26.1 instead of `drawString`.
  - Yarn names inside Mojang-mapped tables (`InputUtil.UNKNOWN_KEY`, `CraftingResultSlot`) replaced.
  - Doubtful boundaries found while converting are `unverified` rows (e.g. `DeltaTracker` on 1.20.5 HUD
    callbacks, NeoForge screen key events between 1.21.9 and 26.1, `Font#draw` removal).
- **Sizes:** largest shipped file 85 KB → 37 KB (the 26.4 preview gui card; every other file ≤ 30 KB). A
  1.21.1 container-screen task now reads ~1.2k (router) + ~5.1k (`eras/1.21-1.21.1-gui.md`) + ~2.4k
  (`topics/containers.md`) tokens instead of ~4.2k + ~21k. The payload on disk grows from 0.44 MB to ~1.0 MB
  because each card restates the state on its era; nothing reads more than a few files of it.
- **Evals** (`evals/`): 12 era-tagged tasks with regex-checked answers and a 20-query trigger set. Claude Code
  2.1.332 on a Linux test machine, 3 runs each, old = `v-monolith`, both with `minecraft-mod-expert` beside:
  task pass 92% → 100% (Forge 1.20.1 overlay 1/3 → 3/3, vanilla look 2/3 → 3/3; one new-tree "fail" was a
  grader false negative, regex since narrowed); trigger recall 100% train / 75% held-out for both, 0% false
  triggers; input tokens per run ~123k → ~119k. A first run cost +25% because the router's paths were
  relative to `references/` (every first read missed); all paths are now relative to the skill directory.
  The OpenCode comparison is not run yet.

## 2026-11-24 — Public release

- Removed the organisation-specific `house-patterns.md` and every pointer to private source trees.
  Its general content moved into the public references: semantic input at the seam
  (`java-patterns.md` §3.6), the 26.2 black-frame details (`render-pipeline.md` §7) and the
  `CycleButton` order-safe builder fix (`screen-widget-api.md` §3).
- History squashed to a single commit for publication.

## 2026-11-11 — 26.3 + 26.4-snapshot preview, library re-pin, Java patterns

**Sources:** `javap -p -constants` / `-protected` / bytecode over the official 26.2, 26.3 and
26.4-snapshot-8 client jars (GUI, input, render-state, sprite-metadata packages; ~900–965 classes
each) plus a diff of every GUI sprite `.mcmeta` and font asset (★★★); Mojang's patch notes JSON for 26.3
and 26.4-snapshot-1…8 (★★★); the merged NeoForge 26.3 primer and the draft 26.4 primer (PR #51, ★★);
Fabric's 26.3 blog (★★); maven metadata for Fabric/NeoForge/Forge and library mavens, the Modrinth
versions API, and loader source diffs (★★★); openjdk.org JEP pages (★★★).

**New era and preview**
- Era **G — SDL3 input** (26.3, band K) and **H — 26.4 preview** (band L, snapshot) in `SKILL.md`.
- 26.3: silent key/modifier/mouse-int changes, `InputConstants.REPEAT` 2 → −1, the text-input focus
  contract (`onTextInputFocusChange(GuiEventListener, boolean)` + `capturesInput()`; the 1-arg form
  was 26.2-only), `isInputCaptured`, `NarrationTrigger`, `textWithWordWrap` returns `int`, tooltip
  first-line gap now item-only (non-item tooltips 4 px shorter), `RenderPipeline` → `renderpearl`.
- 26.4 (snapshot-8): `extract*` lose mouse/partialTick, `Updatable.update(DeltaTracker)`, `GuiPipeline`,
  `addRenderableOnly` removed, `isHighlighted()` input-mode highlight, `SlotWidget` + `Slot.Section`
  keyboard navigation and slot narration, `MENU_SCREEN` client registry, `DynamicTexture` removed,
  F3 redesign, Vulkan default (random backend per launch in s7, not reverted in s8).
- Verified **unchanged** 26.2 → 26.4-s8: widget metrics, `CommonColors`, container geometry, core
  nine-slice values, fonts, GUI-scale math (SDL3 uses framebuffer pixels; never multiply by
  `getPixelDensity()`).

**Loaders and libraries**
- NeoForge 26.3: config types `LOCAL`/`SYNCED` (was `COMMON`/`SERVER`), mods-list `iconFile`/
  `iconBlur`/`bannerFile`, `ScreenEvent` key-getter renames, pin ≥ 26.3.0.90 for modifier keybinds;
  no NeoForge 26.4 build. Fabric API 26.4: `HudElement#update(DeltaTracker)`, `ScreenEvents` without
  mouse/tick, `fabric-screen-api-v1` 6.0.x, info-bar / status-bar / title hooks. MinecraftForge 26.x
  HUD API documented and not recommended.
- Every library pin in `libraries.md` re-verified; lagging libs flagged; Fzzy Config, MezzConfigGUI
  and a controller-support section (Controlify) added; Iris/Sodium/Sulkan/Vitrail status on Vulkan.
- **Correction:** Fabric API has a client-screen test harness (`fabric-client-gametest-api-v1`).

**New content**
- `references/java-patterns.md`: state outside the `Screen`, render-as-function-of-state, version
  seam vs loader seam (and which adapter absorbs each GUI break), GoF patterns and anti-patterns,
  Java 17/21/25 per band (JEP status checked), Mixin + Java 25, threading, testing layers.
- Accessibility, UX and review rubric updated for keyboard-navigable containers, input capture and
  SDL3 (rubric E13–E14, H6–H8).

**Repo**
- Added `CLAUDE.md`, this changelog, `.gitignore`, and `scripts/skill.{ps1,sh}` (install/link/diff/pull).

## 2026-09-09 — Initial skill

- MC 1.20.1 → 26.2, verified with `javap` over 1.20.1, 1.20.5, 1.21.1, 1.21.2, 1.21.4, 1.21.6,
  1.21.9, 1.21.11, 26.1.2 and 26.2 client jars.
