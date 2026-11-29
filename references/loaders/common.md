# Cross-loader UI hooks: cross-maps, client-only safety, mod-list UX, Quilt

What is the same idea under a different name on each loader, how not to crash a dedicated server, the
mod-list metadata players see, and the honest Quilt answer. Loader how-tos: `references/loaders/fabric.md`,
`references/loaders/neoforge.md`, `references/loaders/forge.md`. **Per-era signatures: the `references/eras/<era>-loader.md` card for your version.**

Contents: 1 Cross-maps (HUD, screen events, keybinds, config screens) · 2 Client-only vs common code · 3 Mod-list metadata · 4 Quilt

---

## 1. Cross-maps

Version-qualified cells are summaries; the exact signature per era is in the card.

**HUD: "I want to draw on the HUD"**

| | Fabric | NeoForge | MinecraftForge |
|---|---|---|---|
| 1.20.1 | `HudRenderCallback` | (Forge-API runtime, use Forge) | `RegisterGuiOverlaysEvent` + `IGuiOverlay` |
| 1.20.2–1.20.4 | `HudRenderCallback` | `RegisterGuiOverlaysEvent` + `IGuiOverlay` | EOL band |
| 1.20.5–1.21.4 | `HudRenderCallback` (`DeltaTracker`) | `RegisterGuiLayersEvent` + `GuiLayer` | — |
| 1.21.5 | `HudLayerRegistrationCallback` | `RegisterGuiLayersEvent` | — |
| 1.21.6–26.3 | `HudElementRegistry` | `RegisterGuiLayersEvent` (+ `replaceLayer`/`wrapLayer`) | 26.x exists, don't target |
| 26.4 preview | `HudElementRegistry` (`update(DeltaTracker)` split) | no build | — |

Quilt uses the Fabric jar on every row (§4).

**Screen events: injecting into vanilla screens**

| Intent | Fabric ≤1.21.11 | Fabric 26.x | NeoForge / Forge |
|---|---|---|---|
| add a widget after the screen builds | `ScreenEvents.AFTER_INIT` + `Screens.getButtons` | `AFTER_INIT` + `Screens.getWidgets` | `ScreenEvent.Init.Post` + `addListener` |
| veto screen construction | (none) | (none) | `ScreenEvent.Init.Pre` (cancel) |
| swap the screen being opened | (mixin) | (mixin) | `ScreenEvent.Opening` (`setNewScreen`, cancel) |
| draw under the widgets | (none) | `afterBackground` | `BackgroundRendered` / 26.2+ `Render.Background` |
| draw over everything | `afterRender` | `afterExtract` | `Render.Post` |
| eat a click | `ScreenMouseEvents.allowMouseClick` → `false` | same | `MouseButtonPressed.Pre` (cancel) |
| screen closed | `ScreenEvents.remove(screen)` | same | `ScreenEvent.Closing` |

**Keybindings**

| Concern | Fabric ≤1.21.11 | Fabric 26.x | NeoForge / Forge |
|---|---|---|---|
| register | `KeyBindingHelper.registerKeyBinding` | `KeyMappingHelper.registerKeyMapping` | `RegisterKeyMappingsEvent#register` (mod bus) |
| category | `String`, then `KeyMapping.Category` from 1.21.9 | `KeyMapping.Category.register(id)` | same vanilla change; `registerCategory()` from 1.21.9 |
| category lang key | `key.categories.<modid>` → `key.category.<ns>.<path>` (1.21.9) | `key.category.<ns>.<path>` | identical |
| tick poll | `ClientTickEvents.END_CLIENT_TICK` | same | `ClientTickEvent.Post` |
| conflict context | none | none | `KeyConflictContext` |
| modifiers | none (roll your own) | none | `KeyModifier` |
| unbound default | `InputConstants.UNKNOWN` | same | same |
| input type / key ints | `KEYSYM` + GLFW ints until 26.2 | `KEYBOARD` + SDL `InputConstants.KEY_*` from 26.3 | same as Fabric |

Unbound default under Yarn names (pre-26.1 Fabric examples you may find): `InputUtil.UNKNOWN_KEY`.

**Config screens: how the user reaches your settings**

| | Fabric / Quilt | NeoForge 21.0+ (MC 1.21+) | Forge 1.20.1 |
|---|---|---|---|
| Mods list in vanilla UI? | **No**: needs Mod Menu | Yes (built-in) | Yes (built-in) |
| Registration | `modmenu` entrypoint → `ModMenuApi#getModConfigScreenFactory` | `container.registerExtensionPoint(IConfigScreenFactory.class, …)` | `ModLoadingContext.get().registerExtensionPoint(ConfigScreenHandler.ConfigScreenFactory.class, …)` |
| Screen auto-generated from the spec? | No | **Yes** (`ConfigurationScreen`), opt-in | No: third-party (Configured / Catalogue / Cloth) |
| Factory signature | `Screen create(Screen parent)` | `Screen createScreen(ModContainer, Screen modListScreen)` | `BiFunction<Minecraft, Screen, Screen>` |
| Built-in config files | none (convention `config/<modid>.json`) | `ModConfigSpec` TOML | `ForgeConfigSpec` TOML |

---

## 2. Client-only vs common code

| Mechanism | Fabric / Quilt | NeoForge | Forge 1.20.1 |
|---|---|---|---|
| Declare side | `"environment": "client"` in `fabric.mod.json` | `side = "CLIENT"` dependency + `@Mod(dist = Dist.CLIENT)` | `side` in `mods.toml` |
| Client entrypoint | `"entrypoints": {"client": [...]}` → `ClientModInitializer` | separate `@Mod(dist = Dist.CLIENT)` class | separate class + `DistExecutor` |
| Physical side check | `FabricLoader.getInstance().getEnvironmentType()` | per era (`FMLEnvironment.dist`, from 1.21.9 `getDist()`) | `FMLEnvironment.dist` |
| Logical side check | `level.isClientSide` | `Level#isClientSide()` | `Level#isClientSide()` |
| Class stripping | mixin `"environment": "client"`; `src/client/java` source set | `@OnlyIn(Dist.CLIENT)` (discouraged) | `@OnlyIn` (discouraged) |
| `DistExecutor` | n/a | removed in NeoForge 21.0 (MC 1.21), no replacement | present, and the recommended tool |

### Dedicated-server safety checklist

1. **Two entrypoints, two classes.** Listing the same class as both `main` and `client` on Fabric
   means it is **loaded on a dedicated server** even though the client entrypoint never runs, and its
   field types reach `Minecraft`, crashing.
2. **Use split source sets** (`src/client/java`) so the compiler catches leaks, not the server.
3. **Never reference `Minecraft`, `Screen`, the GUI graphics class, `KeyMapping` or `RenderSystem`
   from a common class**: not in a field type, not in a method signature. Signature-level references
   resolve at verification time.
4. **Split mixin configs by environment.**
5. **Register client hooks only from client code.** The HUD registration events, key-mapping events,
   config-screen factories and `HudElementRegistry` are all physical-client only. A common
   `@EventBusSubscriber` without `value = Dist.CLIENT` is the classic crash.
6. **`displayTest`** (Forge-family `mods.toml`): a client-only UI mod should set `IGNORE_ALL_VERSION`
   so servers don't red-X it in the server browser; `IGNORE_SERVER_VERSION` for server-only;
   `MATCH_VERSION` (default) for both-sides mods.
7. **Watch static fields.** A `static final KeyMapping` on a class touched from common code loads
   `KeyMapping` on the server. No compile warning.
8. **Actually boot a dedicated server in CI.** Singleplayer runs a logical server inside a physical
   client and never reproduces this class of bug.

---

## 3. Mod-list metadata that affects UX

- **Icon.** Fabric/Quilt: `"icon": "assets/<modid>/icon.png"` or a `{"64": …, "128": …}` map; square
  PNG, 128×128 typical. Forge-family: `logoFile` plus a blur flag, which must be **off** for pixel art
  or the logo gets smeared. NeoForge 26.2+ has its own overhauled mods screen with separate square icon
  and wide banner keys; the key names per era are in the card.
- **Translating the mod name and description.** Fabric: only through Mod Menu
  (`references/loaders/fabric.md` §4). NeoForge 26.2+: the description only, via a translation key (the key per
  era is in the card); `displayName` stays a literal string. Forge: no, both are literal strings.
- `pack_format` for resource packs shipped inside your mod: `references/eras/<era>-platform.md` and
  `references/topics/fonts-scale-l10n.md`.

---

## 4. Quilt: the honest answer

Status as of the 2026-11-11 refresh ★★★:

- **Quilt Loader is alive** (stable 0.30.2, beta 0.31.0-beta.6; its meta lists 26.4 snapshots) and is
  the project's stated focus. The Quilt blog's last post is the 2026-02-03 retirement notice.
- **QSL is discontinued** (December 2025); QSL/QFAPI/CHASM/Quilt Mappings were **officially retired for
  26.1+** (2026-02-03).
- **The last stable QFAPI is 7.7.0 / QSL 6.3.0, for MC 1.20.1** (providing Fabric API 0.92.2). MC 1.21
  reached only `11.0.0-alpha.3`. **There is no QFAPI for 1.21.1+.**
- Quilt Loader loads most Fabric mods unchanged. QFAPI reimplements Fabric's `api` packages, **not** its
  `impl` packages: a mod that reaches into `net.fabricmc.fabric.impl.*`, or mixins into Fabric API
  internals, works on Fabric and breaks on Quilt.
- On 26.3, Sodium, Iris, YACL, Resourceful Config 6.x and Fzzy Config dropped the `quilt` tag; Mod
  Menu, MidnightLib, Puzzle and ImmediatelyFast still co-tag it.

> **Recommendation: do not produce a separate Quilt artifact.** Ship the Fabric jar and tag both
> loaders on the same Modrinth/CurseForge file. Depend on `fabric-api` (never `quilted_fabric_api`),
> stay out of `net.fabricmc.fabric.impl.*`, keep the Mod Menu block under `custom.modmenu`. On
> **1.20.1 only**, Quilt users have a working QFAPI, so a Fabric-API mod genuinely works. On **1.21.1+**
> treat Quilt as best-effort and untested, and say so in the description rather than claiming support
> you cannot test.
