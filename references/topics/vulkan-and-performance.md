# Vulkan safety, GUI performance and rendering-mod compatibility

What the GPU abstraction and the Vulkan backend mean for GUI code, the rules that keep a GUI mod working
under Vulkan, where GUI CPU time goes, how to profile it, and how to animate. Confidence: ★★★ primary
source · ★★ official blog / vendor statement · ★ community / inferred. Status of third-party mods as of
2026-11-11.

**Per-era facts** (which backend is default, what was removed when, Sodium/Iris/Sulkan builds per
version, reversed depth, `GpuSurface`, `MultiBufferSource` removal): read the `references/eras/<era>-platform.md` card for
your version. This file holds the model and the rules.

Contents: 1 The mental model · 2 What the Vulkan backend is · 3 What breaks · 4 Vulkan-safety checklist ·
5 GUI performance · 6 Profiling · 7 Rendering-mod compatibility · 8 Frame pacing

---

## 1. The mental model

**The rendering break for mods did not happen at Vulkan.** It happened in three earlier steps, and Vulkan
is the payoff:

1. **1.21.2** shader groundwork (`ShaderProgram`, `GpuBuffer`, `GpuFence`).
2. **1.21.5** the GPU abstraction: `GpuDevice` / `CommandEncoder` / `RenderPass` / `RenderPipeline`,
   core-shader JSONs eliminated, FBO-binding methods removed. Backend-swappable, still OpenGL only.
3. **1.21.6** the deferred GUI (`references/topics/gui-render-state.md`).
4. **26.2** Vulkan plugs in behind the same `GpuDevice` interface (opt-in). **26.3** moves the render
   types to `com.mojang.renderpearl.api.*` (imports only). **26.4 snapshots** make Vulkan the default
   and wrap GUI pipelines in `GuiPipeline`.

So a mod already correct on 1.21.11 is *mostly* correct on 26.2. A mod still on 1.21.4 or earlier faces
three stacked breaks.

**Mojang's message to modders (2026-02-18):** switching to Vulkan will affect mods that use OpenGL
directly; start moving away from direct OpenGL and reuse the internal rendering APIs. ★★

## 2. What the Vulkan backend is

- A parallel implementation: every class in `com.mojang.blaze3d.opengl` has a counterpart in
  `com.mojang.blaze3d.vulkan`, plus a GLSL → SPIR-V compiler. **You still author GLSL**; Minecraft
  cross-compiles your `.vsh`/`.fsh` at runtime. Do not ship SPIR-V.
- Chosen in Video Settings → **Graphics API**, never by a launch flag (`--tracy` is separate). The live
  backend is shown in the F3 `system_specs` section: **check it first on every bug report.**
- Driver-level requirements (Vulkan 1.2 + `VK_KHR_dynamic_rendering` + push descriptors), so a capable GPU
  on an old driver still falls back. macOS runs it through MoltenVK. The dedicated GPU is preferred over
  the integrated one, a behavioural change from OpenGL.
- **Reversed depth buffer.** Depth comparisons and depth-bias values are inverted relative to every
  1.21.x mod.
- Not universally faster (vendor results diverge widely), and Mojang plans to remove OpenGL eventually,
  with no date.

## 3. What breaks

| Pattern | Why it breaks | Replacement |
|---|---|---|
| `org.lwjgl.opengl.*` (`GL11`, `GL20`, …) | dead under Vulkan, but **compiles and works on your dev machine while GL is active**: that is the trap | the abstraction below |
| `GlStateManager.*` | GL-only by construction | state baked into a `RenderPipeline` at build time |
| raw GL enum ints | removed from object references at 1.21.5 | `BlendFactor`/`BlendOp`, `CompareOp`, `PolygonMode`, `LogicOp`, `AddressMode`, `FilterMode`, `GpuFormat` |
| bind an FBO, render, unbind, blit | no framebuffer id exists; under Vulkan there is no GL context | `CommandEncoder#createRenderPass(…)` in try-with-resources; in GUI code, **Picture-in-Picture** |
| `RenderSystem.enableBlend/disableDepthTest/setShaderTexture/setShaderColor/…` | mass-removed at 1.21.5, all gone by 26.1 | pipeline state; `RenderPass#bindTexture` |
| `glReadPixels` against a bound FBO | dead | copy → fence → map → `NativeImage` (`CommandEncoder#copyTextureToBuffer`, `GpuFence`) |
| `MultiBufferSource`, `Font#drawInBatch`, `RenderTarget#blitToScreen` | removed at 26.2 | the feature-render system, `prepareText`, `GpuSurface` (`references/eras/<era>-platform.md`) |
| core-shader `.json` files; overriding vanilla core shaders via resource pack | eliminated at 1.21.5; the override is unsupported and has crashed under Vulkan | GLSL referenced from a `RenderPipeline` |
| `org.lwjgl.glfw.*`, `tinyfd` | not shipped from 26.3 (SDL3): class-not-found on **every** backend | `InputConstants.*`; `Blaze3D.openUri/openPath` |

`RenderSystem` survives as the entry point: `initRenderThread`, `isOnRenderThread`,
`assertOnRenderThread`, `getDevice`, `tryGetDevice`, `getDynamicUniforms`, `bindDefaultUniforms`,
`setProjectionMatrix(GpuBufferSlice, ProjectionType)`, `getModelViewStack`, `setShaderFog`,
`setShaderLights`, `enableScissorForRenderTypeDraws`, and the public
`outputColorTextureOverride`/`outputDepthTextureOverride` (as read on 26.2).

**For GUI, do not hand-roll render passes. Use Picture-in-Picture** (`references/topics/gui-render-state.md` §5): it
pools the intermediary texture and submits the result as a blit, covering 3D models, entities, custom
meshes and minimap-style continuous render-to-texture.

## 4. Vulkan-safety checklist

**Hard rules: a violation is a crash or corruption for Vulkan users.**

- [ ] **Never import `org.lwjgl.opengl.*`.** It compiles and works on your machine. That is the trap.
- [ ] **Never call `GlStateManager`.**
- [ ] **Never assume `RenderSystem.getDevice()` is a GL device.** Don't cast, don't branch on
      `instanceof`, don't reach for a GL texture id. Query `GpuDevice#getDeviceInfo()` /
      `DeviceFeatures` / `DeviceLimits`.
- [ ] **Don't hardcode GL enum ints.** Use the enum objects.
- [ ] **Don't assume depth conventions.** 26.2+ is reversed-Z.
- [ ] **All GPU work on the render thread.** Guard with `RenderSystem.isOnRenderThread()`;
      `assertOnRenderThread()` throws. Reload listeners, config watchers, network handlers and async I/O
      are the usual offenders.
- [ ] **Bake state into pipelines, not ambient global state.** There is no current blend mode to save and
      restore. If you are writing a save/restore pair, you are writing GL.
- [ ] **`close()` everything you create** (`GpuBuffer`, `GpuTexture`, `RenderTarget`) on `removed()` or
      shutdown, not on GC.
- [ ] **Scope every `RenderPass` in try-with-resources.**
- [ ] **Bind a sampler explicitly** (1.21.11+), from `RenderSystem#getSamplerCache()`; never create one
      per frame.
- [ ] **26.3+: never touch `org.lwjgl.glfw.*`** (or `tinyfd`).

**Soft rules: correctness, performance, and saving yourself the next port.**

- [ ] **No per-frame allocation** in render or extract code: no `new Matrix4f()`, no
      `ResourceLocation`/`Identifier` construction, no `Component.literal(…)`, no `String.format(…)`, no
      capturing lambdas. Hoist to fields; build in `init()`.
- [ ] **Never write to the GUI render state outside the submission phase**: another thread may be drawing
      frame N while you extract N+1.
- [ ] **Prefer PiP over any hand-rolled render-to-texture in GUI code.**
- [ ] **Prefer vanilla pipeline constants over custom pipelines** when you don't need custom uniforms: the
      batcher can't batch across custom-uniform pipelines.
- [ ] **Ship GLSL, not SPIR-V.** Avoid GL-only GLSL extensions and legacy `gl_` builtins.
- [ ] **Test with *Prefer Vulkan* on at least one AMD or Intel GPU before every release.** On 26.4
      snapshots also test *Prefer OpenGL* explicitly: *Default* is Vulkan or random per launch, so neither
      backend is the quiet one any more. Keep separate screenshot templates per backend if you screenshot-
      test (`references/topics/libraries.md`).

## 5. GUI performance

### 5.1 What a draw costs since 1.21.6

A `fill`/`blit`/text call appends a render-state record that is then sorted and batched, so the cost moved
from GPU submission to **CPU object construction and sorting**. Thousands of tiny `fill()` calls are
thousands of objects allocated and sorted per frame; batching does not make them free. The sort is
optimised for fewer pipeline and texture switches over determinism, so mixing many pipelines and textures
in one node defeats it, and same-node elements that differ only by texture can swap order between runs
(`references/topics/gui-render-state.md` §3).

### 5.2 The real hotspots, in order

1. **`Font#split(Component, int)` per frame.** Full text shaping plus a `List<FormattedCharSequence>`
   allocation: the classic tooltip / description-panel mistake, and it dominates GUI CPU time. Compute in
   `init()`/`resize()`, cache, invalidate on text or width change.
2. **`Component.literal(…)` / `.translatable(…)` built inside render**: an allocation plus a
   language-table lookup each frame.
3. **`String.format` and number formatting per frame.** Cache the string; rebuild only when the value
   changes.
4. **Gratuitous scissoring.** Each distinct scissor rect is a sort-partition boundary.
5. **Item rendering.** Reserve item layer capacity before a layer loop (1.21.4+, see the cards); items
   have their own atlas from 1.21.11.
6. **Layout recomputation in render.** `tick()` runs at 20 Hz, render at framerate. Recompute layout in
   `init()`/`resize()` only.

### 5.3 Tooltips

From 1.21.6, prefer the deferred `set*TooltipForNextFrame(…)` over the immediate tooltip call: it lands on a
new stratum on top without you managing Z, while the immediate form makes ordering your problem.

## 6. Profiling

| Tool | How |
|---|---|
| **Built-in profiler** | `Profiler.get()` returns the `ProfilerFiller` (not `Minecraft.getInstance().getProfiler()`, the old form): `Profiler.get().push("section"); … pop();`. **F3 + L** records a 10-second session into `debug/profiling` ★★★ |
| **Tracy** | launch with `--tracy`; includes GPU timings from 26.2. Best for frame pacing and GPU-side GUI cost ★★★ |
| **spark** | sampling profiler (`spark-fabric-client` / `spark-forge-client`), flame graphs, ~1% overhead. Best for CPU hotspots in submission code (a `Font#split` in render) ★★ |
| **F3 `system_specs`** | the active graphics backend ★★★ |
| **ImmediatelyFast** | optimises immediate-mode rendering, text, HUD/GUI and maps; incompatible with OptiFabric/OptiFine. Builds per version on the `references/eras/<era>-platform.md` cards ★★★ |

## 7. Rendering-mod compatibility

The headline: **Iris shaders and the vanilla Vulkan backend are mutually exclusive.** Iris is
OpenGL-only, so Iris users force *Prefer OpenGL*, which is now the less-exercised path. With 26.4
snapshots defaulting to Vulkan, shader users split three ways: Iris (OpenGL), Sulkan (Vulkan, own pack
format) and Vitrail (Vulkan, OptiFine format). Sodium moved all rendering to Mojang's Blaze3D API at 26.2
and requires **NVIDIA driver 536.23+** or the game won't launch: put that in your troubleshooting docs,
because users will blame your mod ★★★. Builds and versions per era are on the `references/eras/<era>-platform.md` cards.

What GUI mods commonly do wrong here:

1. **Leaving GL state dirty**, historically the #1 Sodium/Iris incompatibility. Under the pipeline model
   there is no ambient state to leak, but any mod still calling `GlStateManager` or LWJGL reintroduces it,
   and now **only on the OpenGL backend**, so it is unreproducible for half the userbase.
2. **Rendering entities into a GUI by hand.** Inventory-open crashes with shaders active are a recurring
   Iris issue class. Use PiP / `GuiEntityRenderer`.
3. **Mixing custom pipelines into GUI strata without accounting for classload order.**
4. **Depending on the texture hash ordering.**
5. **Assuming `Minecraft.getInstance().screen` exists**: 26.2 moved it to `gui.screen()`.
6. **Calling into rendering off-thread.**
7. **Patching Sodium's video-settings screen.** Sodium 0.9.3 sources its options from vanilla and ships
   `breaks` metadata against known-broken mods; a mixin into its options screen is the likeliest way onto
   that list. Add options through your own config screen ★★.
8. **Assuming one backend per machine.** On 26.4-snapshot-7+ *Default* is random per launch, so a
   "can't reproduce" report is often the other backend. Ask for the F3 `system_specs` line ★★.

## 8. Frame pacing

`DeltaTracker` "keeps track of the delta ticks, both ingame and real time, and holds the current partial
tick", replacing most passing-around of partial ticks (introduced around 1.20.5; the exact version is
unverified). Key call: `getGameTimeDeltaPartialTick(boolean ignoreTickFreeze)`.

| Animating… | Use |
|---|---|
| tick-synced simulation (a progress bar from a block-entity field, entity interpolation in a PiP) | `DeltaTracker#getGameTimeDeltaPartialTick(false)` |
| **any UI animation** | **`Util.getMillis()`**: wall clock, framerate-independent, **and it keeps running while the game is paused** |
| something that must ignore `/tick freeze` | `getGameTimeDeltaPartialTick(true)` |

A `Screen`'s `partialTick` **does not advance while the game is paused** (NeoForge issue #1117), so screen
animation driven from it freezes exactly when your screen is open ★★★. **Never drive UI animation from a
frame counter**: it makes speed a function of framerate.

Not part of any era yet: Vibrant Visuals for Java is "planned… at some point in the future" and has not
appeared in any development version. The Vulkan work is the prerequisite, not the delivery.
