# MinecraftForge (LexForge) client UI hooks: 1.20.1, and why not 26.x

Forge is in scope on **MC 1.20.1 only** (47.x). This file holds the 1.20.1 how-to and the reason not
to target Forge's 26.x builds. **Per-era signatures: the `references/eras/1.20.1-loader.md` card** (HUD, Screen events,
Keybindings, Config screens). Cross-loader comparisons and client-only safety: `references/loaders/common.md`.

Contents: 0 NeoForge on 1.20.1 · 1 HUD overlays · 2 Screen events · 3 Keybindings · 4 Config screen and files · 5 Forge 26.x

Confidence: ★★★ read from the Forge `1.20.1` branch source · ★★ docs prose · ★ judgement.

---

## 0. NeoForge on 1.20.1

NeoForge's own line starts at 1.20.2. On 1.20.1, `net.neoforged:forge:1.20.1-47.1.106` is a fork of
Forge 47.1 that loads Forge jars using only the ≤47.1.3 API, so a Forge 1.20.1 jar that sticks to that
API also runs there. Target MinecraftForge 47.x and tag the file for both. ★★★

## 1. HUD overlays ★★★

All four classes (`RegisterGuiOverlaysEvent`, `IGuiOverlay`, `VanillaGuiOverlay`, `ForgeGui`) live
only on the 1.20.x branches and were deleted at 1.20.5 ("Mojang created a layered rendering system that
should make this all obsolete finally").

```java era=1.20.1 loader=forge
// net.minecraftforge.client.event.RegisterGuiOverlaysEvent: MOD bus, client only
public void registerBelowAll(@NotNull String id, @NotNull IGuiOverlay overlay);
public void registerBelow  (@NotNull ResourceLocation other, @NotNull String id, @NotNull IGuiOverlay o);
public void registerAbove  (@NotNull ResourceLocation other, @NotNull String id, @NotNull IGuiOverlay o);
public void registerAboveAll(@NotNull String id, @NotNull IGuiOverlay overlay);

// net.minecraftforge.client.gui.overlay.IGuiOverlay
void render(ForgeGui gui, GuiGraphics graphics, float partialTick, int screenWidth, int screenHeight);
```

Note the asymmetry: **your** id is a bare `String` (auto-namespaced to your modid); the **anchor** is a
`ResourceLocation` from `VanillaGuiOverlay.<X>.id()`.

**`VanillaGuiOverlay` (27 constants):** `VIGNETTE, SPYGLASS, HELMET, FROSTBITE, PORTAL, HOTBAR,
CROSSHAIR, BOSS_EVENT_PROGRESS, PLAYER_HEALTH, ARMOR_LEVEL, FOOD_LEVEL, AIR_LEVEL, MOUNT_HEALTH,
JUMP_BAR, EXPERIENCE_BAR, ITEM_NAME, SLEEP_FADE, POTION_ICONS, DEBUG_TEXT, FPS_GRAPH, NETWORK_GRAPH,
RECORD_OVERLAY, TITLE_TEXT, SUBTITLES, SCOREBOARD, CHAT_PANEL, PLAYER_LIST`.

```java era=1.20.1 loader=forge
@SubscribeEvent // game bus: compare with .type(), NOT .id()
public static void hide(RenderGuiOverlayEvent.Pre e) {
    if (e.getOverlay() == VanillaGuiOverlay.CROSSHAIR.type()) e.setCanceled(true);
}
```

**`ForgeGui extends Gui`** (the `gui` parameter): public mutable `int leftHeight` / `int rightHeight`,
**both initialised to 39**, track the stacked HUD height on each side above the hotbar. Increment them
when you draw a bar so vanilla and other mods stack instead of overlapping. Also
`setupOverlayRenderState(boolean blend, boolean depthTest)` and `shouldDrawSurvivalElements()`.

## 2. Screen events

The same `ScreenEvent` shape NeoForge inherited (`Init.Pre/Post` with `addListener`, `Render.Pre/Post`,
`BackgroundRendered`, `Opening`, `Closing`, mouse/key/char Pre/Post; `references/loaders/neoforge.md` §2), with
`@Cancelable` instead of `ICancellableEvent` and `MinecraftForge.EVENT_BUS` instead of
`NeoForge.EVENT_BUS`.

## 3. Keybindings

`RegisterKeyMappingsEvent#register(KeyMapping)` on the mod bus, physical client only, with the same
`KeyConflictContext` / `KeyModifier` model as NeoForge (`references/loaders/neoforge.md` §3). The category is a
`String`:

```java era=1.20.1 loader=forge
new KeyMapping("key.examplemod.open", KeyConflictContext.IN_GAME, KeyModifier.SHIFT,
    InputConstants.Type.KEYSYM, GLFW.GLFW_KEY_G, "key.categories.examplemod");
```

## 4. Config screen and files

```java era=1.20.1 loader=forge
ModLoadingContext.get().registerExtensionPoint(
    ConfigScreenHandler.ConfigScreenFactory.class,
    () -> new ConfigScreenHandler.ConfigScreenFactory(
        (mc, prevScreen) -> new MyConfigScreen(prevScreen)));
```

Your close button must call `Minecraft#setScreen(prevScreen)`. Forge 1.20.1 has **no built-in config
UI**: write the `Screen` yourself or depend on Configured / Catalogue / Cloth Config (their 1.20.1
support was not re-verified against their repos ★). Config files: `ForgeConfigSpec` via
`ModLoadingContext#registerConfig`, types CLIENT / COMMON / SERVER, TOML in `.minecraft/config/`
(`-client`, `-common`, `-server`); SERVER configs sync and are overridable per world at
`saves/<world>/serverconfig`. Metadata stays `META-INF/mods.toml` with `logoFile` + `logoBlur` (set
`false` for pixel art); `displayName` and `description` are literal strings (not translatable).

## 5. Forge 26.x: a third HUD API; don't target it

Forge ships 26.x builds (26.3 = **66.1.5**, also the recommended build; 26.2 = 65.1.6; 26.1.2 =
64.1.6) with a HUD API that is neither Fabric's nor NeoForge's: `AddGuiOverlayLayersEvent` over a
`ForgeLayeredDraw` (`add`, `addAbove/addBelow`, `addWithCondition`, `addConditionTo`,
`putAbove/putBelow/move`, `replace`, `locateStack`, `getChild`; named stacks such as
`HOTBAR_AND_DECOS`, `ITEM_HOTBAR`, `HEALTH_BAR`, `EXPERIENCE_LEVEL`, `CONTEXTUAL_INFO`, `CHAT_OVERLAY`,
`TAB_LIST`), on EventBus 7 with a per-event `BUS`. The 26.3 shapes of its HUD, screen-event, key,
config-screen and PiP hooks are in `references/eras/26.3-loader.md`. ★★★

**Recommendation: do not support it** (★, judgement on ★★★ data). It is a full extra platform layer
(third HUD API, separate event bus) for little reach, and almost no UI library has a Forge 26.x build
(`references/topics/libraries.md`). Keep the rule: **Forge on 1.20.1 only.**
