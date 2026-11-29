# The deferred GUI model (1.21.6+) and how to draw on any era

How a GUI frame is put together since the 1.21.6 rewrite, how to layer and draw custom things in it, and
what to change when porting into it. Confidence: ★★★ javap / primer · ★★ blog / draft primer · ★ inferred.

**Per-era signatures** (blit, sprite, text, outline, item, tooltip, transform, PiP, pipelines): read the
`references/eras/<era>-draw.md` card for your version. This file holds the version-neutral model and the rules.

Contents: 1 Three breaks, not one · 2 Two phases · 3 Ordering and strata · 4 Custom drawables ·
5 Picture-in-Picture · 6 Deferred tooltips · 7 Blur · 8 HUD layering · 9 Port checklist 1.21.5 → 1.21.6 ·
10 Custom pipelines · 11 Stable surface (any era) · 12 Colors

---

## 1. Three breaks, not one

Almost every "how to draw a GUI" article online is 1.21.1-era and wrong for anything from 1.21.5 on.

| Break | Kind | What you do |
|---|---|---|
| **1.21.5** GPU abstraction (`GpuDevice`, `RenderPipeline`) | plumbing: no `GuiGraphics` signature change | nothing at GUI call sites; custom shaders/render types change (`references/topics/vulkan-and-performance.md`) |
| **1.21.6** deferred GUI | **behavioural**: you submit render state instead of drawing; names are kept (`render`, `renderWidget` exist verbatim through 1.21.11) | restructure: layering, custom meshes, colors (§9) |
| **26.1** `extract*` rename, `GuiGraphicsExtractor` | **nominal**: mass rename on the same architecture | shim with a rename in the per-band adapter (`references/core/java-architecture.md`) |

26.3 moves the pipeline/texture types to `com.mojang.renderpearl.api.*` (imports only). 26.4 snapshots
change a signature on every widget (`extract*` lose mouse/partialTick; `GuiPipeline` in every blit). A
multi-band mod should already have its GUI behind a per-band adapter.

## 2. Two phases

Rendering a GUI is **prepare**, then **render**.

- **Prepare** is the code you write: `Gui#render`, `Screen#render`, `AbstractContainerScreen#renderBg`
  (26.1: the `extract*` methods). These no longer draw: they **submit** element records into a
  `GuiRenderState` held on `GameRenderer` and passed to the draw context.
- **Render** is `GuiRenderer`, which reads the `GuiRenderState`, **sorts** it, and issues the draws.

Consequence: since 1.21.6 a `fill`/`blit`/text call is not a draw call. Its cost is an object allocation
plus a sort entry per frame (`references/topics/vulkan-and-performance.md` §5).

## 3. Ordering and strata: call order no longer decides layering

The sort has two levels.

1. **Strata → linear tree.** `GuiRenderState` is a doubly-linked list of nodes. Placement is automatic
   from each element's `ScreenArea#bounds()`: an element goes one node *up* if its bounds intersect any
   element already on the current node. `nextStratum()` starts a fresh tree that renders entirely after
   the previous one. **You cannot navigate back to an earlier stratum.**
2. **Comparator within a node**, in priority order:
   - scissor area: null first, then min-Y, max-Y, min-X, max-X;
   - pipeline, **in the order the pipelines were built** (classload order of the `RenderPipelines`
     constants): `ENTITY_TRANSLUCENT` draws before `GUI` on the same node and scissor;
   - `TextureSetup#getSortKey()`, currently a `hashCode()`, which NeoForged warns "may be
     non-deterministic as `GpuTextureView` does not implement `hashCode`".

Rendering starts at Z=0 and each element adds 0.01. On the 26.4 snapshots the pipeline sort key lives on
`GuiPipeline`; its semantics were not decompiled (★).

**Practical consequences**

- You cannot Z-translate to force layering any more; the pose stack has no Z. Depth comes from strata
  and bounds.
- Two overlapping elements on the same node that differ only by texture **can swap order between runs**.
  Force the order with `nextStratum()` or by separating scissor regions.
- A custom pipeline that classloads late sorts *after* `GUI` and draws over your widgets.
- Glyphs bypass the sort and always render after all elements of the current node.
- Each distinct scissor rectangle is a sort-partition boundary. Use scissor to clip scroll lists; don't
  wrap every widget in one.

## 4. Custom drawables (`GuiElementRenderState`)

A custom drawable is a record that implements `GuiElementRenderState` (which extends `ScreenArea`):
`pipeline()`, `scissorArea()`, `textureSetup()`, `bounds()` (drives node placement) and
`buildVertices(…)`. Vanilla ships `BlitRenderState`, `ColoredRectangleRenderState`, `GlyphRenderState`,
`GlyphEffectRenderState`, and from 1.21.9 `TiledBlitRenderState` (tiling and nine-slice).

**Snapshot the pose and the scissor at submit time.** By the time `buildVertices` runs, the prepare phase
has moved on, so read `pose()` and `peekScissorStack()` into fields when you construct the state. The
full 1.21.6 example and the 1.21.9 `buildVertices` change are on the `references/eras/<era>-draw.md` cards.

Use a custom element for flat geometry (gradients, shapes, custom quads). For anything 3D or
render-to-texture, use Picture-in-Picture.

## 5. Picture-in-Picture: the replacement for "Tesselator in the middle of a screen"

PiP is the sanctioned way to put **anything exotic** in a GUI: 3D models, entities, custom meshes,
render-to-texture effects, minimap-style views. It renders your object into an intermediary `GpuTexture`
and submits that as a `BlitRenderState`; texture pooling is the framework's job.

The pieces: a `PictureInPictureRenderState` record (position, scale, scissor, bounds, plus your data), a
`PictureInPictureRenderer<State>` that draws into the texture, a submit call from your screen, and a
**registration**, because the vanilla renderer map is immutable: NeoForge has an event, Fabric a
registry (names per era on the `references/eras/<era>-draw.md` cards). From 26.2 the renderer submits through the feature system
(`SubmitNodeCollector`) instead of a buffer source.

Vanilla PiP renderers worth copying: `GuiEntityRenderer`, `GuiSkinRenderer`, `GuiBannerResultRenderer`,
`GuiBookModelRenderer`, `GuiSignRenderer`, `GuiProfilerChartRenderer`, `OversizedItemRenderer`.

Drive entities in a GUI through this path, not by calling entity renderers from screen code: hand-driven
entity rendering interacts badly with Iris batched entity rendering ★★.

## 6. Tooltips became deferred

`render*Tooltip` became **`set*TooltipForNextFrame`**, which queues rather than submits. The queued
tooltips are added **on a new stratum** after the screen, so they land above everything without you
managing Z. The immediate form still exists but makes ordering your problem: prefer the deferred one.
Related 1.21.6 changes: `ClientTooltipComponent#renderText` takes the draw context (not pose + buffer),
`TooltipRenderUtil#renderTooltipBackground` lost its Z offset, and the `Screen#*TooltipForNextRenderPass`
helpers moved onto the draw context. Tooltip geometry and the 26.3 title-gap change:
`references/core/design-language.md`; the widget `Tooltip` API: `references/topics/input-and-feedback.md`.

## 7. Blur

`blurBeforeThisStratum()` applies the vanilla pause-menu blur between this stratum and everything rendered
before it. **Once per frame at most**: a second call throws.

## 8. HUD layering after `LayeredDraw`

1.21.6 deleted `LayeredDraw`. Vanilla HUD layering is strata plus the contextual-bar system
(`ExperienceBarRenderer`, `JumpableVehicleBarRenderer`, `LocatorBarRenderer`; `LocatorBar` from 26.2),
registered in the immutable `Gui#contextualInfoBarRenderers` with `Gui#nextContextualInfoState`. Mod HUD
elements should use the loader HUD API instead: `references/loaders/fabric.md`, `references/loaders/neoforge.md`.

## 9. Port checklist: 1.21.5 → 1.21.6

1. `pose()` is a `Matrix3x2fStack`: `pushPose`/`popPose` → `pushMatrix`/`popMatrix`; **drop every Z
   translate**.
2. Every `blit`/`blitSprite`/`fill` with `RenderType::guiTextured` → `RenderPipelines.GUI_TEXTURED`
   (`RenderPipelines.GUI` for untextured).
3. Every text color: **OR it with `0xFF000000`** or it renders nothing; stop using `drawString`'s return
   value.
4. `bufferSource()` / `drawSpecial(…)` / `flush()` are gone. Mid-screen `Tesselator`/`BufferBuilder` →
   a PiP renderer or a custom `GuiElementRenderState`.
5. `renderTooltip` → `setTooltipForNextFrame`.
6. The `renderItem(stack, x, y, seed, guiOffset)` overload is gone (the Z hack no longer exists).
7. `LayeredDraw` HUD layers → the loader HUD API or contextual bars.
8. Anything that relied on **draw order** for layering → `nextStratum()` or correct `bounds()`.

## 10. Custom pipelines and render types

- Prefer the vanilla `RenderPipelines` constants (26.4: `GuiPipeline`) whenever you don't need custom
  uniforms: the batcher can't batch across custom-uniform pipelines.
- `RenderPipelines#register` is not public in vanilla: access-widen on Fabric, or use NeoForge's
  `RegisterRenderPipelinesEvent` (with `RegisterRenderBuffersEvent` and
  `RegisterPictureInPictureRenderersEvent`).
- Mind the classload-order sort (§3) when mixing a custom pipeline into GUI strata; prefer a loader
  with dynamic pipeline ordering.
- The custom `RenderType` shape changed three times (`RenderStateShard` composite → pipeline-carried
  state at 1.21.5 → `RenderSetup` + `RenderTypes` at 1.21.11) and samplers/uniforms move into
  `BindGroupLayout` at 26.2. Snippets per range are on the `references/eras/<era>-draw.md` cards.

## 11. Stable surface (any era)

These hold on every era from 1.20.1 to 26.4-snapshot-8 and are safe in shared code:

- `fill(x0, y0, x1, y1, argb)` (only the explicit-pipeline overload changes), `fillGradient`,
  `enableScissor(x0, y0, x1, y1)` / `disableScissor()`.
- Screen size: `Minecraft.getInstance().getWindow().getGuiScaledWidth()` / `getGuiScaledHeight()`
  everywhere (including 26.3 SDL); inside a `Screen`, `this.width` / `this.height` are already gui-space.
- `Font`: `int width(…)`, `List<FormattedCharSequence> split(FormattedText, int maxWidth)`,
  `int lineHeight` (**9**), `getSplitter()`, `plainSubstrByWidth`, `substrByWidth`,
  `wordWrapHeight(FormattedText, int)`.
- **There is no `Font` scale API on any era.** Scale the pose around the draw call (from 1.21.6 that is
  `pose().scale(sx, sy)`).

```java era=all
g.fill(x0, y0, x1, y1, 0x80000000);
g.enableScissor(left, top, right, bottom);
// … draw the list rows …
g.disableScissor();
int w = Minecraft.getInstance().getWindow().getGuiScaledWidth();
```

History, for reading old code: `GuiGraphics` replaced `GuiComponent` at 1.20 (`drawTexturedModalRect` →
`blit`, `drawGradientRect` → `fillGradient`, `Screen#render(PoseStack, …)` → `render(GuiGraphics, …)`).

## 12. Colors

From 1.21.6 a color without an alpha channel renders **nothing**, silently. That is the single most
common 1.21.5 → 1.21.6 port bug. House rule: **write every UI color literal as 8-digit `0xAARRGGBB` on
every era** (or wrap it in `ARGB.opaque(…)`), so one source file renders identically from 1.20.1 to
26.4-snapshot-8. The vanilla palette itself is in `references/core/design-language.md`.
