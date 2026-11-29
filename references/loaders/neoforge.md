# NeoForge client UI hooks

How a NeoForge mod's UI attaches to the game: HUD layers, `ScreenEvent`, keybinds, the built-in config
screen, config files and the mods screen. **Per-era signatures: the `references/eras/<era>-loader.md` card for your version**
(HUD, Screen events, Keybindings, Config screens and Mod metadata sections). Cross-loader comparisons
and client-only safety: `references/loaders/common.md`.

Contents: 0 Which NeoForge · 1 HUD · 2 Screen events · 3 Keybindings · 4 Config screen and files · 5 Mods screen

Confidence: ★★★ read from NeoForge branch source / javadoc · ★★ primer or docs prose · ★ inferred.
Pin as of the 2026-11-11 refresh: NeoForge `26.3.0.102`; stay **≥ 26.3.0.90** (modifier keybinds,
§3). ★★★

---

## 0. Which NeoForge

- **NeoForge's own version line starts at 1.20.2.** On 1.20.1, `net.neoforged:forge:1.20.1-47.1.106`
  is a fork of Forge 47.1 that loads Forge jars using only the ≤47.1.3 API: target MinecraftForge
  (LexForge) 47.x there and treat NeoForge 1.20.1 as a Forge-API runtime (`references/loaders/forge.md`). ★★★
- **There is no NeoForge 26.4 build or branch** (the releases maven has no `26.4*`; the primer is draft
  PR neoforged/.github #51). Plan 26.4 work as Fabric-only. ★★★

## 1. HUD

Register with the HUD event of your era (`RegisterGuiOverlaysEvent` on 1.20.2–1.20.4,
`RegisterGuiLayersEvent` from 1.20.5) on the **mod bus**, client only. There is **no**
`RegisterGuiElementsEvent`: verified against branches 1.21.11, 26.2.x and 26.3.x. Do not invent it. ★★★

```java era=1.21.11-26.3 loader=neoforge
@EventBusSubscriber(modid = MOD_ID, bus = Bus.MOD, value = Dist.CLIENT)
public final class ClientGui {
    private static final Identifier MY = Identifier.fromNamespaceAndPath(MOD_ID, "my_layer");
    @SubscribeEvent static void layers(RegisterGuiLayersEvent e) {
        e.registerBelow(VanillaGuiLayers.CHAT, MY, (g, dt) -> g.fill(10, 10, 60, 40, 0xFF00FF00));
    }
}
@SubscribeEvent static void hide(RenderGuiLayerEvent.Pre e) {      // game bus
    if (e.getName().equals(VanillaGuiLayers.CROSSHAIR)) e.setCanceled(true);
}
```

(Before 1.21.11 the ids are `ResourceLocation`.)

- `RenderGuiLayerEvent` (game bus): `getGuiGraphics()`, `getPartialTick()`, `getName()`, `getLayer()`.
  `Pre` is cancellable; cancelling skips the layer **and** suppresses `Post`. You cannot force an
  inactive layer to render.
- `RenderGuiEvent.Pre/Post` brackets the whole HUD; cancelling `Pre` removes the HUD entirely.
- **`VanillaGuiLayers` drifts with vanilla.** Never hardcode a constant list across bands; read the
  file on your target branch (known lists are in the era cards). ★★★

## 2. Screen events (`ScreenEvent`, game bus, client only)

```text era=1.20.2-1.21.11 loader=neoforge
Init.Pre (cancellable) / Init.Post
    List<GuiEventListener> getListenersList(); void addListener(GuiEventListener); void removeListener(…);
Render.Pre (cancellable) / Render.Post · BackgroundRendered · RenderInventoryMobEffects (cancellable)
MouseButtonPressed / MouseButtonReleased / MouseDragged / MouseScrolled  .Pre / .Post
KeyPressed / KeyReleased / CharacterTyped  .Pre / .Post (cancellable Pre)
Opening (cancellable; getCurrentScreen / getNewScreen / setNewScreen) · Closing
```

The parameter lists of the render and input events change by era (event objects and
`Render.Background`/`Render.Foreground` on 26.2; key-getter rename on 26.3): see the card.

```java era=1.20.2-1.21.11 loader=neoforge
@SubscribeEvent // game bus
public static void onInit(ScreenEvent.Init.Post e) {
    if (e.getScreen() instanceof PauseScreen ps) {
        e.addListener(Button.builder(Component.translatable("gui.mymod.open"),
                b -> Minecraft.getInstance().setScreen(new MyScreen(ps)))
            .bounds(ps.width - 110, 6, 100, 20).build());
    }
}
```

On 26.1+ the same works with `Minecraft#setScreenAndShow` in place of `setScreen`. Use `addListener`,
not `getListenersList().add(...)`: the list is a view, and the consumer is the supported mutator.

**26.3 key getters are a silent trap** ★★★: `getKey()` is the SDL scancode (the old *key code* slot,
what `KeyMapping` binds) and `getKeycode()` the layout-dependent SDL keycode. A mechanical rename of
`getKeyCode()`/`getScanCode()` compiles and reads the wrong value.

## 3. Keybindings

`RegisterKeyMappingsEvent#register(KeyMapping)` on the **mod bus**, physical client only (plus
`registerCategory` from 1.21.9). Poll in `ClientTickEvent.Post`.

- `KeyConflictContext`: `UNIVERSAL` (default), `GUI` (only while a Screen is open), `IN_GAME` (only when
  none is). Custom via `IKeyConflictContext`.
- `KeyModifier`: `CONTROL`, `SHIFT`, `ALT`, `NONE`.
- In a GUI, match with `IForgeKeyMapping#isActiveAndMatches(InputConstants.getKey(key, scancode))`: it
  is the check that honours conflict context and modifier.
- The constructor's category, input type and key-constant arguments change by era (the card has a
  constructor snippet per era). **Pin NeoForge ≥ 26.3.0.90** on 26.3, or users' modifier rebinds of
  your key don't survive a restart.

Design rule: bind a default key only for the mod's single core action; everything else ships unbound
(`InputConstants#UNKNOWN`). An unbound mapping can never conflict.

## 4. Config screen and config files

The built-in `ConfigurationScreen` (NeoForge 21.0 / MC 1.21 onward) **auto-generates the screen
contents** from your registered `ModConfigSpec`s, but does **not** auto-register the extension point.
It is opt-in; there is nothing to opt out of. ★★★

```java era=1.21-26.3 loader=neoforge
@Mod(value = "examplemod", dist = Dist.CLIENT)
public class ExampleModClient {
    public ExampleModClient(ModContainer container) {
        container.registerExtensionPoint(IConfigScreenFactory.class, ConfigurationScreen::new);
    }
}
```

Customisation ladder (26.2 constructors, unchanged on 26.3):

```java era=26.2-26.3 loader=neoforge
ConfigurationScreen(ModContainer mod, Screen parent)
ConfigurationScreen(ModContainer mod, Screen parent, ConfigurationSectionScreen.Filter filter)
ConfigurationScreen(ModContainer mod, Screen parent,
    Function4<ConfigurationScreen, ModConfig.Type, ModConfig, Component, Screen> sectionScreen)
```

- Translation keys via `ModConfigSpec.Builder#translation`, convention `<modid>.configuration.<path>`.
  **Walk every config page and back out: untranslated entries are printed to the console**, a free lint
  pass. Which config types are editable when, and the 26.3 `LOCAL`/`SYNCED` rename, are in the card.
- NeoForge's own docs concede the built-in screen "isn't quite as capable or pretty" as the libraries,
  "but it is built-in and available for all mods all the time". If you're NeoForge-only, use it; reach
  for YACL for custom controllers, images, search or a designed layout (`references/topics/libraries.md`).

**Config files.** TOML in `.minecraft/config/`. Server-synced configs (SERVER, 26.3+ SYNCED) sync to
clients and are overridable per world. STARTUP is NeoForge-only, loads immediately on both sides, and
the docs warn it can desync client and server if used to toggle content. Values are cached:
`ConfigValue#get()` does not re-read the file. `ModConfigEvent.Loading/.Reloading/.Unloading` are on
the **mod bus** and fire for every config the mod owns, so branch on the passed `ModConfig`.

## 5. Mods screen and metadata

The metadata file name, the icon/banner keys (overhauled mods screen on 26.2+, where `logoBlur` is no
longer read) and the translatable-description key are per era: see the card's Mod metadata section.
The config button on the mods screen resolves `IConfigScreenFactory`. The 26.2+ screen also adds a
changelog view and an update indicator; `ModDisplayInfo` components may carry click/hover events,
except `displayName`. ★★★
