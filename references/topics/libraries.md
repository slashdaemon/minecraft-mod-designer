# UI libraries and the overlay ecosystem

Which config/UI library to use, how to coexist with recipe viewers and HUD mods, how to share UI code
across loaders, and how to test. **Library versions per MC line: the `references/eras/<era>-loader.md` card for your version**
(UI libraries section, re-verified 2026-11-11 against the Modrinth API, maven metadata and GitHub).
Re-verify from **maven**, not docs: several projects have stale docs and dead GitHub Releases pages.

Contents: 0 Decision table · 1 Exclusion zones (JEI / REI / EMI) · 2 Config libraries · 3 Recipe viewers, Mod Menu, HUD mods, controllers · 4 Multi-loader code sharing · 5 Mixing into vanilla screens · 6 Testing and preview · 7 Lagging and abandoned · 8 Could not verify

---

## 0. Decision table

| Need | Use | Reach | Dependency weight |
|---|---|---|---|
| Config screen, Fabric + NeoForge, one codebase | **YACL** | 1.20.1 → 26.3 (26.4 Fabric-only preview); Forge on 1.20.1 only | hard dep, **do not JiJ** (author's advice) |
| Config screen, NeoForge-only, zero deps | **NeoForge built-in `ConfigurationScreen`** | NeoForge 21.0+ (MC 1.21+) | zero, in-loader |
| Config screen, Forge 1.20.1 | **Cloth Config**, or `ForgeConfigSpec` + Configured | 1.20.1 | hard dep; LGPL-3.0 |
| Config, widest historical reach | **Cloth Config** | 1.14 → 26.3, all three loaders; no 26.4 | hard dep, **LGPL-3.0-only** |
| Config, tiny footprint | **MidnightLib** | 1.20.1 → 26.3; MIT | tiny, JiJ-able |
| Config, annotation/class-based | **Fzzy Config** | 1.20.1 → 26.3; TDL-M | hard dep; mainstream now |
| Forge-style `ModConfigSpec` on Fabric | **Forge Config API Port** | 1.20.1 → 26.3; MPL-2.0 | JiJ-able |
| Rich declarative/custom UI | **owo-ui** | Fabric/Quilt, stops at 26.2 | MIT → JiJ, or `owo-sentinel` |
| Vanilla-styled option screens | **SpruceUI** | Fabric, 1.21.8 → 26.3 | JiJ via `include()`; pulls `yumi-mc-foundation` |
| Container GUIs without pixel-aligning textures | **LibGui** | Fabric only, 1.21.5 → 26.3 (rc on 26.3); MIT | bundle it |
| Mods-list entry, Fabric | **Mod Menu** | Fabric/Quilt, all bands | optional dep + `modmenu` entrypoint |
| Mods-list entry, NeoForge/Forge | NeoForge 26.2+ built-in screen; **Catalogue** + **Configured** | end-user mods | nothing to link against |
| Multi-loader abstraction | **Architectury API** | 1.20.1 → 26.3; LGPL-3.0 | hard runtime dep (§4) |
| Recipe-viewer integration, all modern bands | **JEI** | 1.20.1 → 26.3; MIT | `compileOnly` api artifact |
| Recipe viewer, Fabric-first | **REI** | 1.20.1 → 26.3; NeoForge builds are beta | `compileOnly` api artifact |
| EMI integration | **only on 1.20.1 / 1.21.1** | frozen at MC 1.21.1 | §1, §3 |
| In-game guidebook, modern bands | **Modonomicon** | 1.21 → 26.3, all loaders; MIT | hard dep |
| In-game guidebook, NeoForge tech mods | **GuideME** (AE2's) | NeoForge/Forge; alpha on 26.x | rising |
| In-game guidebook, 1.20.1 / 1.21.1 | **Patchouli** | gap on 1.21.2+; CC-BY-NC-SA | hard dep; NC licence |
| Controller support in custom screens | **Controlify** (LGPL-3.0+) | current through 26.3 | optional soft-dep |
| Zero-dep vanilla screens | vanilla `Screen` + layouts (`references/topics/widgets-and-layout.md`) | all bands, all loaders | zero |

**Rule of thumb for a 1.20.1 → 26.x multi-loader mod:** YACL for the config screen everywhere, with
NeoForge's built-in `ConfigurationScreen` as the zero-dep fallback on NeoForge; Cloth Config only if you
must also serve Forge 1.20.1 users who already have it. On NeoForge 26.3 the config types are
`LOCAL`/`SYNCED` (`references/loaders/neoforge.md` §4). Don't make a lagging library (§7) a hard dependency on any
band you plan to carry forward. There is no 2026 breakout UI
framework; for config screens Fzzy Config has joined YACL and Cloth as a mainstream choice.

---

## 1. The exclusion-zone contract: the top UX bug

A mod with side-tabs that doesn't declare exclusion zones gets its tabs covered by the recipe viewer's
item list. **Implement all three, guard each behind a mod-loaded check, and keep the rectangle math in
one shared helper**: the APIs differ only in the rectangle type and the registration call.

API stability ★★★: JEI's `mezz.jei.api.gui.handlers` (`IGuiContainerHandler`, `IGlobalGuiHandler`,
`IScreenHandler`) and `IGuiHandlerRegistration` are byte-identical on the 26.2, 26.3 and 26.4 branches;
REI's `ExclusionZones`, `ExclusionZonesProvider`, `ScreenRegistry`, `DefaultPotionEffectExclusionZones`
and `DefaultRecipeBookExclusionZones` are identical on 26.2 and 26.3. The code below ports unchanged except for the id type.

**JEI** (per-screen or global):

```java era=1.21-1.21.10
@JeiPlugin
public class MyJeiPlugin implements IModPlugin {
    @Override public ResourceLocation getPluginUid() {
        return ResourceLocation.fromNamespaceAndPath("mymod", "jei");
    }
    @Override public void registerGuiHandlers(IGuiHandlerRegistration reg) {
        reg.addGuiContainerHandler(MyScreen.class, new IGuiContainerHandler<MyScreen>() {
            @Override public List<Rect2i> getGuiExtraAreas(MyScreen s) {
                return List.of(new Rect2i(s.getGuiLeft() - 28, s.getGuiTop(), 28, 100)); // side tabs
            }
        });
        reg.addGlobalGuiHandler(myGlobalHandler);   // for non-container screens JEI would ignore
    }
}
```

On 1.21.11+ the uid is an `Identifier`. Use `addGenericGuiContainerHandler` when your screen class uses
Java generics; the plain method hits type-inference problems. Multiple handlers per screen are allowed.

**REI** (note `me.shedaniel.math.Rectangle`, not `Rect2i`):

```java era=1.20.1-26.3
public class MyREIPlugin implements REIClientPlugin {
    @Override public void registerExclusionZones(ExclusionZones zones) {
        zones.register(MyScreen.class, screen -> List.of(
            new Rectangle(screen.getXOffset() - 28, screen.getYOffset(), 28, 100)));
    }
}
```

**EMI** (only where it has builds, 1.20.1–1.21.1):

```java era=1.20.1-1.21.1
public class MyEmiPlugin implements EmiPlugin {
    @Override public void register(EmiRegistry registry) {
        registry.addExclusionArea(MyScreen.class, (screen, consumer) ->
            consumer.accept(new Bounds(x, y, w, h)));
        // registry.addGenericExclusionArea(...) for all screens
    }
}
```

Entrypoint: `"emi"` in `fabric.mod.json` on Fabric/Quilt; `@EmiEntrypoint` on Forge/NeoForge.

> Also register a screen-bounds provider (`addScreenBoundsProvider` / `addGuiScreenHandler`) if your
> screen is **not** an `AbstractContainerScreen`, or the viewers won't know where your GUI is at all.

---

## 2. Config libraries

**YACL (YetAnotherConfigLib)**, the community default (120M downloads, LGPL-3.0-or-later). One artifact
id; the loader lives in the **version string** (`dev.isxander:yet-another-config-lib:<ver>+<mc>-fabric`
/ `-neoforge` / `-forge`, maven `https://maven.isxander.dev/releases`). For Architectury projects use the
**fabric** artifact in `common`; there is no common artifact. Forge is frozen at 1.20.1 by policy. The
docs discourage jar-in-jar ("it is likely already in the user's mod folder and will significantly
increase the size of your JAR"): treat it as a hard, user-installed dependency.

```java era=1.20.1-26.3
YetAnotherConfigLib.createBuilder()
    .title(Component.literal("My Mod"))
    .category(ConfigCategory.createBuilder()
        .name(Component.literal("Settings"))
        .group(OptionGroup.createBuilder()
            .name(Component.literal("General"))
            .option(Option.<Boolean>createBuilder()
                .name(Component.literal("Enable Feature"))
                .binding(true, () -> config.enabled, v -> config.enabled = v)
                .controller(TickBoxControllerBuilder::create)
                .build())
            .build())
        .build())
    .build()
    .generateScreen(parentScreen);
```

**NeoForge built-in `ConfigurationScreen`** largely obsoletes Cloth/YACL on NeoForge: one line, zero
dependencies (`references/loaders/neoforge.md` §4). Reach for YACL when you need custom controllers, images,
search or a designed layout.

**Cloth Config** (165M downloads). **LGPL-3.0-only** is the practical blocker on jar-in-jar for a
closed-source or commercial mod. Maven `https://maven.shedaniel.me/`, artifacts
`me.shedaniel.cloth:cloth-config-{fabric,neoforge,forge}` (exclude `net.fabricmc.fabric-api` on the
Fabric one). ⚠ The GitBook docs are stale (the version table stops at "v11 — supports 1.20.x" and the
NeoForge setup page 404s); the mod is current. Get versions from maven.

**Others, one line each** (versions in the cards):

- **Forge Config API Port** (Fabric, Forge and NeoForge; MPL-2.0) makes "write `ModConfigSpec` once,
  render with NeoForge's `ConfigurationScreen` on NeoForge and Configured/Cloth on Fabric" viable.
- **MidnightLib** (MIT): smallest option. ⚠ GitHub Releases abandoned (last tag 2023); releases go to
  Modrinth/CurseForge.
- **Fzzy Config** (TDL-M, 44M downloads): a mainstream all-loader config option now (★ judgement).
- **Resourceful Config** (MIT, a major version per MC version) and **Puzzle** (MIT).
- **MezzConfigGUI** (by mezz, MIT): "Client-side config screen for Minecraft mods"; first published
  2026-09-16, ~70k downloads. Watch rather than depend ★.
- **Configured / Catalogue** (MrCrayfish): **end-user mods, not compile-time deps**; Configured
  auto-generates a menu from any `ModConfigSpec` with no code from you. ⚠ Neither is on Modrinth (the
  slug `configured` is an unrelated mod); get them from GitHub/CurseForge. NeoForge 26.2+'s own mods
  screen reduces Catalogue's role there.
- **owo-lib / owo-ui** (MIT): `owo-sentinel` exists so you needn't bundle it; a `braid-ui` branch (new UI
  layer, KDL widgets) exists with unknown release plans.
- **SpruceUI** (Fabric): ⚠ GitHub Releases dead since 2020; maven `maven.gegy.dev` is the truth.
- **LibGui** (Fabric, MIT): 18px-grid synced container GUIs. ⚠ The README maven badge is a dead host;
  use the maven in the card.
- **MaLiLib** (Fabric, LGPL-3.0): masa's own framework for Litematica/MiniHUD/Tweakeroo, no third-party
  docs. Don't adopt it unless you're writing a masa-adjacent utility mod.
- **ModernUI-MC** (LGPL): a real UI framework and text engine, but heavy, with its own render stack.
- **MineGui** (imgui-java) is dev-tool grade; **WebGUI** is unproven.

---

## 3. Recipe viewers, Mod Menu, HUD mods, controllers

**JEI** (MIT) ships Fabric + NeoForge on modern bands, Forge only on 1.20.1 and 1.21.1; all Modrinth
channels are `beta`, which is normal for JEI. ⚠ **Trust maven over Modrinth tags** (Modrinth's filter
misses some real artifacts). Maven `https://maven.blamejared.com`; depend on the `-common-api` and
loader `-api` artifacts `compileOnly`, the loader jar `runtimeOnly`:

```groovy era=26.3
compileOnly "mezz.jei:jei-26.3-common-api:31.17.0.109"
compileOnly "mezz.jei:jei-26.3-neoforge-api:31.17.0.109"
runtimeOnly "mezz.jei:jei-26.3-neoforge:31.17.0.109"
```

JEI features worth knowing:
- **Ghost-slot drag and drop**: `IGhostIngredientHandler<T extends Screen>` via
  `addGhostIngredientHandler`. `getTargetsTyped(gui, ingredient, doStart)` is called **twice** (hover
  with `doStart=false`, pickup with `true`); `Target` = `Rect2i getArea()` + `accept(I)`.
- **Clickable areas**: `IGuiClickableArea` (gui-relative coordinates) or the one-liner
  `addRecipeClickArea(screenClass, x, y, w, h, recipeTypes...)`.
- Newer `IModPlugin` hooks and the 26.4 context-aware tooltip requirement are in the cards.

**REI** (MIT) is Fabric-first: NeoForge builds ship on the `beta` channel on every band, so **on NeoForge
JEI is the safer bet**.

**EMI.** Frozen at MC 1.21.1; you cannot compile against current EMI from its README. On 1.20.1/1.21.1
write an `EmiPlugin` (cheap, and EMI users are loyal); on later bands don't, and don't advertise EMI
support. **Why EMI's UX is praised**, worth copying even without integrating: recipe **trees** rather
than one recipe at a time; a crafting-tree flow that resolves what you can actually make from
inventory; sidebars exclusion-aware by default; strong keyboard behaviour; and JEI-plugin
compatibility. Its `EmiStack`/`EmiIngredient` model is a cleaner abstraction than JEI's
`ITypedIngredient` for "any of these, in this amount".

**Mod Menu** (Fabric/Quilt only, MIT; no Forge/NeoForge build has ever existed). Setup, badges and the
no-Java translation keys: `references/loaders/fabric.md` §4. `ModMenuApi` offers `getModConfigScreenFactory`,
`getUpdateChecker`, `getProvidedConfigScreenFactories`, `getProvidedUpdateCheckers`,
`attachModpackBadges`, `createModsScreen`, `createModsButtonText`; `parent` may also be an object:

```json era=all loader=fabric
"custom": { "modmenu": {
  "parent": { "id": "example-api", "name": "Example API", "icon": "assets/.../parent_icon.png" }
}}
```

**Coexistence with HUD mods.** Xaero's Minimap and JourneyMap are **All-Rights-Reserved** (no vendoring,
no forking) and have **no exclusion-zone equivalent**: configurable anchoring is the whole answer. Keep
out of the corners they occupy by default (Xaero top-left, JourneyMap top-right) and make your anchor
configurable to all four corners plus offsets. **BetterF3** replaces the F3 overlay wholesale: any mixin
into `DebugScreenOverlay` collides with it, so use the loader HUD events instead.

**Controllers.** Vanilla has no gamepad support; controller play is a mod's job, and Controlify is the
de facto choice on 26.x. The practical design rule needs no integration: **make every custom widget a
focusable `AbstractWidget` reachable by Tab/arrows**, so vanilla keyboard navigation and controller
mods, which drive the same focus path, both work (★ for the "same focus path" claim). On SDL3 bands
Controlify loads its own natives, then LWJGL's SDL, then natives-in-jar, then system SDL3 (logging "SDL3
NATIVE LIBRARY VERSION MISMATCH" on disagreement); its documented GLFW fallback cannot apply without
GLFW (★). Button guides written for Controlify ≤ 3.4 must port to the 3.5 contextual API.

---

## 4. Multi-loader UI code sharing

**Genuinely portable:** layout math, state, `Component`/text building, widget composition against
vanilla `AbstractWidget` and the layouts, draw calls. Vanilla's screen classes are identical across
loaders at the same MC version; that's most of a UI.

**Must be per-loader:** screen-open / HUD-render event registration · config-screen factory
registration · key mappings · anything touching `Screen.addRenderableWidget` from *outside* a subclass
(it's protected: needs an access widener/transformer) · mixins (refmaps/SRG differ, Forge 1.20.1
especially).

Three structures, honestly compared:

1. **Architectury (subproject model)**: `common/` + `fabric/` + `neoforge/`, architectury-loom,
   `@ExpectPlatform`. *Pro:* mature, and its access widener exposes `addRenderableWidget` /
   `addRenderableOnly` / `narratables` / `renderables` to common code. *Con:* **Architectury API becomes a
   hard runtime dependency for your users**; architectury-**loom** alone (no runtime mod) is the usual
   compromise.
2. **Common source set + thin per-loader clients**: no runtime dependency; you write the ~5 platform
   shims yourself. **This is what JEI does** (`CommonApi/` holds the loader-agnostic API, with
   `jei-<mc>-fabric` / `-neoforge` / `-api` published off it). **For a UI-heavy mod with few loader
   touchpoints, this is the better default.**
3. **Multisource** (lukebemishprojects): models loaders as source sets/feature variants. Newer, less
   common, avoids subproject sprawl.

**Recommendation for a 1.20.1 → 26.x mod: common source set + per-loader thin clients**,
architectury-loom optional. Reserve Architectury API for when you'd otherwise reimplement 20+ of its ~90
event hooks. The adapter design itself: `references/core/java-architecture.md`.

---

## 5. Mixing into vanilla screens

**Prefer events over mixins.** Both loader families give you a supported, conflict-free way to add
widgets (`references/loaders/common.md` §1, screen-events cross-map). When you must mixin, e.g. shifting `leftPos`
for a side panel:

- Target `AbstractContainerScreen#init` with `@Inject(at = @At("TAIL"))`. **Never `@Overwrite`**, never
  a cancellable `@At("HEAD")`.
- **The `leftPos` shift is the classic multi-mod collision.** Two mods each shifting by −30 push the GUI
  60px off-centre, and JEI/REI/EMI compute exclusion zones from the *final* value, so whoever runs last
  wins. Shift in `init` TAIL so you read the post-vanilla value; **never cache `leftPos` across frames**;
  recompute exclusion rectangles from live `getGuiLeft()` on every call; expose a config to disable your
  shift.
- Use `@Inject`/`@ModifyVariable` over `@Redirect`/`@Overwrite`: `@Redirect` is exclusive, one mod per
  target. **MixinExtras** (`@WrapOperation`, `@ModifyExpressionValue`) is the compatibility-friendly
  replacement; bundled in NeoForge and available on Fabric.
- Keep screen mixins in a **client-only** mixin config.
- Name **Mixin Conflict Helper** in your issue template: it turns mixin collisions into readable errors.

---

## 6. UI testing and preview tooling (thin, be realistic)

| Tool | Reality |
|---|---|
| **owo-ui XML hot-reload** | the only first-class GUI hot-reload: the `.xml` model reloads on every screen open in dev |
| **F3+T** | reloads resource packs: textures, GUI sprites, sprite/atlas definitions and lang keys, no restart. Does **not** reload Java layout code; driving positions/sizes from a resource JSON buys most of a hot-reload loop. (26.4 snapshot caveat in the card) |
| **HotSwap / DCEVM + JetBrains Runtime** | change method bodies live and reopen the screen: the loop |
| **Fabric client game tests** | from 1.21.4 (`fabric-client-gametest-api-v1`): drive screens and compare screenshots against templates (`TestScreenshotComparisonOptions` with region, grayscale, size); run `runClientGameTest`, or `runProductionClientGameTest` in CI (Xvfb on Linux). Patterns and a worked example: `references/core/java-runtime.md` (Testing) |
| **Vanilla GameTest** | server/world-side only: useful for container-menu logic (`quickMoveStack`), not screens |
| **Screenshot diff on NeoForge / before 1.21.4** | no loader-provided client harness: a scripted dev-client task opens screens with a fixed resource pack and GUI scale, calls `Screenshot.grab`, and CI compares PNGs |

**The cheapest high-value practice:** test at **GUI scale 1–4 and Auto**, at 1280×720 and an ultrawide,
**with and without JEI/REI installed**, and with a long-string locale (German). Most reported UI bugs
are one of those five. On 26.x add a sixth axis, **OpenGL and Vulkan** (`references/topics/vulkan-and-performance.md`),
with screenshot templates per band group and backend.

---

## 7. Lagging and abandoned

Where each stops is in the cards; the pattern to remember:

- **EMI**: frozen at MC 1.21.1; maven stalled even earlier. **Patchouli**: gap after 1.21.1 (prefer
  Modonomicon, or GuideME on NeoForge). **Lavender**: 1.21.1 max.
- **owo-lib**, **Configured**, **ModernUI-MC**, **MidnightControls** (use Controlify), **VulkanMod**
  (superseded by vanilla Vulkan): all stop before 26.3.
- **LibGui on 26.3**: only a release-candidate build. **REI on NeoForge**: beta channel on every band.

## 8. Could not verify

- **Blur** mods: no canonical current project resolved (`blur` and `blur-fabric` both 404 on the
  Modrinth API); assume unmaintained. Background-blur mods mixin the screen's background/blur methods,
  which is the collision surface.
- **"ConfigLib"**: the main hit is a Bukkit/Paper YAML library; false lead.
- **Cloth Config's official NeoForge Gradle snippet**: the doc page 404s; coordinates come from maven.
- **Controllable's developer API surface**: existence documented, wiki not reached.
- **Xaero's / JourneyMap addon APIs**: both ARR, no public docs fetched; the coexistence guidance is
  convention-based, not contract-based.
- **NeoForge `ConfigurationScreen`'s per-type widget mapping**: documented only as "automatically parse
  and populate".
- **CurseForge-only release states**: Configured 26.3 on CurseForge, Controllable/Catalogue beyond
  GitHub tags, ModernUI 26.2/26.3. CurseForge pages were not queried.
- **owo-lib `braid-ui`**, **Mod Menu `modular-refactor`**, **MezzConfigGUI's API**: not read.
- **Accessibility libraries**: no prominent accessibility-framework mod found for 26.x (only small
  narrator toggles). Absence is ★ (search-based).
