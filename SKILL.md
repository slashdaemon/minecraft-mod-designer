---
name: minecraft-mod-designer
description: "UI/UX design and implementation reference for Minecraft Java mod screens, HUDs, overlays, tooltips, toasts, config screens and widgets on MC 1.20.1 to 26.3 (26.4 preview), Fabric, NeoForge and Forge 1.20.1. Use when designing, building, reviewing or porting a mod GUI: Screen lifecycle, widgets, layouts, slots, GuiGraphics per version, HUD hooks, GUI sprites, fonts, accessibility, design review. Not for build, toolchain, packets or registries (use minecraft-mod-expert)."
---

# Minecraft Mod Designer

GUI design and GUI code for Java mods, per MC version and loader. Build coordinates, mappings, packaging, packets and registries belong to `minecraft-mod-expert`.

## Laws (every version)

1. Write colors as 8-digit `0xAARRGGBB`. From 1.21.6 a color without alpha draws nothing.
2. Anchor geometry to `leftPos`/`topPos`/`width`/`height`; design for a 320×240 logical screen.
3. Every control is a real widget added with `addRenderableWidget` (Tab order, narrator, controllers).
4. Bevels: raised = light top-left, dark bottom-right; recessed = inverted.
5. Text on your light panel: `0xFF404040`, no shadow. Over the world: white with shadow.
6. Color is never the only signal; add shape, icon or text.
7. HUD code checks `hideGui` (F1), open screen, spectator and a null player.
8. Animate on `Util.getMillis()`, never ticks or `partialTick`.
9. No `org.lwjgl.opengl`/`glfw` imports or `GlStateManager`; use `InputConstants.KEY_*` (26.3 changed raw key ints silently).
10. Declare JEI/REI/EMI exclusion zones for anything outside the main panel.

## 1. Read the era card for your version

Cards are `references/eras/<era>-<layer>.md`. Layers: `gui` (screens, widgets, layouts, input, containers, tooltips, toasts, narration), `draw` (GuiGraphics calls, text, items, sprites), `platform` (render backend, GUI scale, assets and `pack_format`, Java level), `loader` (HUD, screen events, keybinds, config screens, metadata, libraries). Read only the layers the task touches; to check one member, Grep the card for it instead of reading it whole. All paths here are relative to this skill's directory.

| MC | `<era>` | Expert band |
|---|---|---|
| 1.20.1 | `1.20.1` | A |
| 1.20.2–1.20.4 | `1.20.2-1.20.4` | A |
| 1.20.5–1.20.6 | `1.20.5-1.20.6` | B |
| 1.21–1.21.1 | `1.21-1.21.1` | C |
| 1.21.2–1.21.3 | `1.21.2-1.21.3` | D |
| 1.21.4–1.21.5 | `1.21.4-1.21.5` | E |
| 1.21.6–1.21.8 | `1.21.6-1.21.8` | F |
| 1.21.9–1.21.10 | `1.21.9-1.21.10` | G |
| 1.21.11 | `1.21.11` | H |
| 26.1 | `26.1` | I |
| 26.2 | `26.2` | J |
| 26.3 | `26.3` | K |
| 26.4 snapshots | `26.4-preview` | preview only |

Porting: read the target card in full, and only the "Arriving here" section of each card in between (silent breaks are listed first). Every card's code is valid on that card's versions; don't carry a snippet across cards.

## 2. Add the topic the task needs

| Task | File |
|---|---|
| Making it look vanilla: colors, bevels, slot/button/spacing metrics, brand vs match | `references/core/design-language.md` |
| Slot contracts, machine/config patterns, search, destructive actions, animation | `references/core/ux-interaction.md` |
| HUD placement and suppression, settings placement, onboarding, errors, microcopy, smells, case studies | `references/core/ux-hud-and-ia.md` |
| Narrator, contrast, colorblind, GUI scale, motion, controllers | `references/core/accessibility.md` |
| Reviewing a UI before shipping (scored rubric) | `references/core/review-checklist.md` |
| Structuring UI code: state outside the Screen, version and loader seams, patterns | `references/core/java-architecture.md` |
| Language level, Mixin, threading, testing | `references/core/java-runtime.md` |
| Widget catalogue and metrics, layouts, canonical `init()` | `references/topics/widgets-and-layout.md` |
| Container menus, slots, `quickMoveStack`, screen registration | `references/topics/containers.md` |
| Click contract, focus, narration, tooltips, toasts | `references/topics/input-and-feedback.md` |
| The 1.21.6+ deferred GUI model, strata, Picture-in-Picture | `references/topics/gui-render-state.md` |
| GUI sprites, `.mcmeta`, nine-slice | `references/topics/sprites-and-nine-slice.md` |
| Fonts, icon fonts, GUI-scale math, textures, localization | `references/topics/fonts-scale-l10n.md` |
| Vulkan safety, GUI performance, Sodium/Iris | `references/topics/vulkan-and-performance.md` |
| Config and UI libraries, JEI/REI/EMI exclusion zones, Mod Menu, multi-loader sharing | `references/topics/libraries.md` |
| Fabric hooks | `references/loaders/fabric.md` |
| NeoForge hooks | `references/loaders/neoforge.md` |
| MinecraftForge 1.20.1 (and why not Forge 26.x) | `references/loaders/forge.md` |
| Loader cross-maps, client-only safety, mod-list metadata, Quilt | `references/loaders/common.md` |

## Gotchas on every version

- `quickMoveStack` must return `ItemStack.EMPTY` when nothing moved, or the client loops.
- `inventoryLabelY` is set in the constructor as `imageHeight - 94`; recompute it if you change `imageHeight`.
- `Screen#init()` reruns on every resize: keep scroll, search text and tab state outside the widgets.
- The layout classes (`GridLayout`, `LinearLayout`, `FrameLayout`) exist on every version here; prefer them.
- Nine-slice edges and centres tile, they don't stretch (unless `stretch_inner`, 1.21.2+).
- Force Unicode rounds GUI scale up to even, so a 1280×720 window becomes 320×180.
- Quilt: ship the Fabric jar. NeoForge has no 1.20.1 line of its own; there, target Forge 47.x.

Confidence marks: ★★★ jar or javadoc, ★★ official notes, ★ community or inferred. Snapshot facts name the snapshot.
