# Fabric client UI hooks (and Quilt)

How a Fabric mod's UI attaches to the game: HUD elements, screen events, keybinds, the config-screen
route, and the traps in each. **Per-era signatures: the `references/eras/<era>-loader.md` card for your version** (the HUD,
Screen events, Keybindings and Config sections). Cross-loader comparisons and client-only safety:
`references/loaders/common.md`. Libraries (Mod Menu versions, YACL, recipe viewers): `references/topics/libraries.md`.

Contents: 1 HUD · 2 Screen events · 3 Keybindings · 4 Config screens (Mod Menu) · 5 Quilt (pointer)

Confidence: ★★★ read from Fabric API source / javadoc · ★★ release notes or docs prose · ★ inferred.
Pins as of the 2026-11-11 refresh: Fabric API `0.166.2+26.3` and `0.166.2+26.4` (pre-release). ★★★

---

## 1. HUD

Fabric's HUD API went through five shapes, all in the era cards: `HudRenderCallback` with a `float`
partial tick (1.20.1), the same callback with `DeltaTracker`, `HudLayerRegistrationCallback` (1.21.5
only), `HudElementRegistry` (1.21.6 onward, the current API), and on 26.4 an `HudElement` that is a
pure state getter plus `update(DeltaTracker)`. Keep the registration behind a per-band adapter
(`references/core/java-architecture.md`); a lambda written for one shape doesn't compile on the next.

**The render-condition trap** ★★★. `HudElementRegistry.attachElementBefore/After` and `replaceElement`
inherit the anchor element's render condition, and every vanilla element except
`VanillaHudElements.SLEEP` hides when the player presses F1. `addFirst`/`addLast` inherit **no**
condition, so they keep drawing with the HUD hidden. If you use them, check `options.hideGui` yourself,
along with screen-open, spectator and `player == null` (`references/core/ux-hud-and-ia.md`).

**Draw order.** `VanillaHudElements` lists the vanilla elements bottom to top; the list differs by
version (26.3 adds `INFO_BAR_FOREGROUND`, 26.4 moves `HOTBAR` and `SPECTATOR_MENU` after the status
bars). Read it from the card, and on a version the card doesn't cover, from the Fabric API source on
your branch. `INFO_BAR` is the experience **or** locator **or** jump bar; `SUBTITLES` is *sound*
subtitles, while `TITLE_AND_SUBTITLE` is the title text.

**Stacked bars.** `HudStatusBarHeightRegistry` (`addLeft/addRight/getHeight`, since mid-2025 Fabric
API) registers how tall your bar is so stacked bars don't overlap: the Fabric equivalent of Forge
1.20.1's `leftHeight`/`rightHeight` (`references/loaders/forge.md`). 0.160.4 fixed bars whose height isn't 10. ★★★

**Module set.** No UI module was added, removed or renamed between the 26.2, 26.3 and 26.4 branches
(47 modules). ★★★

## 2. Screen events (`fabric-screen-api-v1`)

```java era=all loader=fabric
Event<BeforeInit> BEFORE_INIT;   // (Minecraft, Screen, int scaledW, int scaledH)
Event<AfterInit>  AFTER_INIT;
static Event<Remove> remove(Screen);
static Event<BeforeTick> beforeTick(Screen);   static Event<AfterTick> afterTick(Screen);
```

The per-screen draw hooks (`beforeRender`/`afterRender`, from 26.1 `beforeExtract` / `afterBackground`
/ `afterForeground` / `afterExtract`) and the `Screens` helper names are in the era cards.

- Use `BEFORE_INIT` only to register the per-screen sub-events; the font may not exist yet.
- The list `Screens.getWidgets` (`getButtons` before 26.1) returns is **live** and is the supported
  mutation point, preferred over adding to the screen's children directly.
- Adding a **non-button** element does not auto-render it: you must also draw it from the after-draw
  hook. ★★★ (javadoc)
- **`ScreenMouseEvents`**: 12 accessors, `allow/before/after × Click/Release/Drag/Scroll`. Order is
  Allow → Before → After; `false` from Allow suppresses both. **`ScreenKeyboardEvents`**: key press and
  release, plus char typing from 26.2. On 26.3+ compare keys against `InputConstants.*`, never GLFW ints.

Prefer these events over mixins into vanilla screens (`references/topics/libraries.md`, "Mixing into vanilla
screens").

## 3. Keybindings

```java era=all loader=fabric
ClientTickEvents.END_CLIENT_TICK.register(client -> {
    while (OPEN.consumeClick()) { /* ... */ }   // ALWAYS a while loop, never an if
});
```

- `consumeClick()` decrements a queued-press counter and returns `true` once per press. `if` instead
  of `while` makes presses accumulate and fire late. `isDown()` is the held state and doesn't consume.
- **There is no modifier-key API on Fabric.** The helper has exactly two methods and vanilla
  `KeyMapping` has no modifier concept. Test shift/control/alt inside your handler (`KeyEvent`'s
  `hasShiftDown()` etc. where you have one) or accept the conflict. `KeyConflictContext` and
  `KeyModifier` are NeoForge/Forge-only. ★★
- Registration (helper name, module, category type, input type, key constants) is per era: see the card.
  Under SDL3 (26.3+) the calls are unchanged but key ints are SDL scancodes, so a hard-coded GLFW int
  still compiles and binds a different key. Always pass `InputConstants.KEY_*` or
  `InputConstants.UNKNOWN`. Full key-code table: `minecraft-mod-expert`.

Design rule: bind a default key only for the mod's single core action; ship everything else unbound.

## 4. Config screens: Mod Menu is the only route ★★★

Vanilla Fabric has **no mods list at all**; without Mod Menu there is no pause-menu entry point to your
settings, and Fabric has no built-in config system (by convention `config/<modid>.json`; libraries in
`references/topics/libraries.md`). Mod Menu versions per MC line are in the era cards; the `custom.modmenu` keys
and `ModMenuApi` are identical on the 26.2, 26.3 and 26.4 branches.

```json era=all loader=fabric
"entrypoints": { "modmenu": [ "com.example.mod.ExampleModMenuApiImpl" ] },
"custom": {
  "modmenu": {
    "badges": [ "library" ],
    "links": { "modmenu.example_mod.discord": "https://discord.gg/..." },
    "parent": "example-mod-core",
    "update_checker": true
  }
}
```

```java era=all loader=fabric
public class ExampleModMenuApiImpl implements ModMenuApi {
    @Override public ConfigScreenFactory<?> getModConfigScreenFactory() {
        return parent -> new MyConfigScreen(parent);   // Screen create(Screen parent)
    }
}
```

- Valid badges are `library` and `deprecated` only; any key in `links` is used as a translation key.
- The mod name and description are translatable **only through Mod Menu**, with no Java:
  `modmenu.nameTranslation.<modid>`, `modmenu.summaryTranslation.<modid>` (list row),
  `modmenu.descriptionTranslation.<modid>` (detail pane). ★★
- Fabric API 0.162 renamed its resource-pack overlay metadata `OverlayConditionsMetadata` →
  `FabricOverlayMetadataSection` (moved to api). ★★

## 5. Quilt

Ship the Fabric jar; don't build a separate Quilt artifact. Depend on `fabric-api`, stay out of
`net.fabricmc.fabric.impl.*` (QFAPI reimplements only Fabric's `api` packages), and don't claim Quilt
support you can't test: there is no stable QFAPI after 1.20.1. The full status is in
`references/loaders/common.md` §4.
