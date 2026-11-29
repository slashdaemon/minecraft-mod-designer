# Input, focus, narration, tooltips and toasts

The version-neutral contracts of how a screen receives input and gives feedback. Per-era
signatures (event objects at 1.21.9, SDL3 ints at 26.3, tooltip and toast APIs, `NarrationTrigger`)
are in the `references/eras/<era>-gui.md` card for your version, under "Input and focus", "Tooltips", "Toasts" and
"Narration".

Contents: 1 dispatch and the click contract · 2 focus and tab order · 3 portable key handling ·
4 narration · 5 tooltips · 6 toasts · 7 could not verify

Why these matter for players: `references/core/accessibility.md` (keyboard, narrator, controller) and
`references/core/ux-interaction.md` (reserved keys, search focus, typing must not trigger hotkeys). Widget
classes and metrics: `references/topics/widgets-and-layout.md`. Tooltip box geometry: `references/core/design-language.md`.

---

## 1. Dispatch and the click contract

`ContainerEventHandler#mouseClicked` walks `children()` in order and gives the event to the first child
whose `isMouseOver` is true; a `true` return sets `setDragging(true)` and `setFocused(child)`.
**Registration order via `addRenderableWidget` / `addWidget` is z-order for input.**

`AbstractWidget`'s click path, shown with the raw-int signatures used through 1.21.8 (1.21.9+ passes
a `MouseButtonEvent` and a `doubleClick` flag instead; the structure is the same):

```java era=1.20.1-1.21.8
public boolean mouseClicked(double mx, double my, int button) {
    if (this.active && this.visible && this.isValidClickButton(button) && this.clicked(mx, my)) {
        this.playDownSound(Minecraft.getInstance().getSoundManager());
        this.onClick(mx, my);
        return true;
    }
    return false;
}
protected boolean isValidClickButton(int button);   // default: left button only
public    void    onClick(double mx, double my);    // <- OVERRIDE THIS
public    void    onRelease(double mx, double my);
protected void    onDrag(double mx, double my, double dragX, double dragY);
public    void    playDownSound(SoundManager sm);   // SoundEvents.UI_BUTTON_CLICK @ 1.0f
```

- **Override `onClick` / `onRelease` / `onDrag`, not the `mouse*` methods**: you get the click sound,
  the `active`/`visible` guard and the button filter for free.
- `playDownSound` fires on **press**, before `onClick`.
- `AbstractButton#keyPressed` maps Space/Enter to `onPress()`, so keyboard activation is free.
- **Never compare a mouse button against a literal** (`0` = left only until 26.3; SDL numbers left
  as 1). Use the `InputConstants` constants or the event helpers of your era.
- **The vanilla recipe for a non-interactive widget** (used by `ImageWidget`, `StringWidget`,
  `LoadingDotsWidget`, `PlayerSkinWidget`, `FocusableTextWidget`): override `isActive()` → `false`,
  `nextFocusPath(...)` → `null`, `playDownSound(...)` → `{}`.

## 2. Focus and tab order

- `FocusNavigationEvent` has two record subtypes: `TabNavigation(boolean forward)` and
  `ArrowNavigation(ScreenDirection direction)`; `Screen` builds them in `createTabEvent()` /
  `createArrowEvent(ScreenDirection)`.
- Every listener has `mouseMoved(double, double)` (no return value, never consumes), `isMouseOver`,
  `setFocused` / `isFocused`, `getCurrentFocusPath()` and `getRectangle()`; only the click, key and
  char signatures change by era.
- `ComponentPath` is a linked path from the screen to the focused leaf (`ComponentPath.leaf(...)`,
  `ComponentPath.path(...)`), applied via `Screen#changeFocus(ComponentPath)`.
- **Tab order** = `TabOrderedElement#getTabOrderGroup()` (default `0`): lower groups first; within a
  group, `children()` order. Set it with `AbstractWidget#setTabOrderGroup(int)`.
- `getRectangle()` drives spatial arrow navigation (with a per-direction border hook from 1.21.4).
- A widget the player can reach with the keyboard must also show focus; see `references/core/accessibility.md`.

## 3. Portable key handling

Keep key, modifier and mouse-button constants behind the per-band version adapter rather than a
shared `static final int`. The same symbol name (`InputConstants.KEY_ESCAPE`) compiles on both the
GLFW bands and the SDL3 bands (26.3+), but a literal baked into shared code does not mean the same key
(ESC is 256 under GLFW, 41 under SDL). Adapter shape: `references/core/java-architecture.md`. Full key and
modifier tables: `minecraft-mod-expert` → `api-migration-deltas.md`, "Input / windowing (26.3 SDL3)".

Any widget that takes typed text must stop screen hotkeys while it has focus; from 26.3 that is an
explicit API contract (`capturesInput`), and on SDL it also has to start text input or it never
receives characters. The 26.3 card has the minimal code.

## 4. Narration

```java era=all
public interface NarrationElementOutput {
    default void add(NarratedElementType type, Component msg);
    default void add(NarratedElementType type, String msg);
    default void add(NarratedElementType type, Component... msgs);
    void         add(NarratedElementType type, NarrationThunk<?> thunk);
    NarrationElementOutput nest();
}
public enum NarratedElementType { TITLE, POSITION, HINT, USAGE }
```

`AbstractWidget` supplies the plumbing, so you fill in exactly one method:

```java era=1.20.5-26.3
public final void updateNarration(NarrationElementOutput out) {      // final since 1.20.1
    this.updateWidgetNarration(out);
    this.tooltip.updateNarration(out);                                // tooltip text narrates free
}
protected abstract void updateWidgetNarration(NarrationElementOutput out);

protected void defaultButtonNarrationText(NarrationElementOutput out) {
    out.add(NarratedElementType.TITLE, this.createNarrationMessage());
    if (this.active) {
        out.add(NarratedElementType.USAGE, Component.translatable(
            this.isFocused() ? "narration.button.usage.focused" : "narration.button.usage.hovered"));
    }
}
public NarratableEntry.NarrationPriority narrationPriority() {
    return this.isFocused() ? FOCUSED : (this.isHovered ? HOVERED : NONE);
}
```

**What a well-behaved custom widget must do:**

1. **Extend `AbstractWidget`** (or `AbstractButton`): that satisfies
   `Renderable + GuiEventListener + LayoutElement + NarratableEntry` in one move.
2. **Implement `updateWidgetNarration`.** Minimum: `this.defaultButtonNarrationText(out);`. Add `HINT`
   for context, `USAGE` for interaction instructions, `POSITION` for list rows.
3. **Register with `addRenderableWidget`**, never `addRenderableOnly`.
4. **If non-interactive:** `isActive()` → `false`, `nextFocusPath(...)` → `null`,
   `playDownSound(...)` → `{}`, and emit only a `TITLE`.
5. **Attach a `Tooltip`**: from 1.20.5 its narration merges automatically.
6. **If it's a list row with children:** extend `ContainerObjectSelectionList.Entry` and implement
   both `narratables()` and `children()`.

Screen level: `updateNarrationState`, `updateNarratedWidget` (override to control which widget is
described; helper `Screen.findNarratableWidget(...)`), `getUsageNarration()` (defaults to
`narrator.screen.usage`), `shouldNarrateNavigation()`, `triggerImmediateNarration(boolean)`,
`handleDelayedNarration()`. Pacing constants: `NARRATE_DELAY_MOUSE_MOVE = 750L`,
`NARRATE_DELAY_MOUSE_ACTION = 200L`, `NARRATE_DELAY_KEYBOARD_ACTION = 200L`.

## 5. Tooltips

```java era=all
public class Tooltip implements NarrationSupplier {
    private static final int MAX_WIDTH = 170;                 // wrap width in px
    public static Tooltip create(Component message);
    public static Tooltip create(Component message, @Nullable Component narration);
    public static List<FormattedCharSequence> splitTooltip(Minecraft mc, Component msg);
}
```

```java era=all
widget.setTooltip(Tooltip.create(Component.translatable("tooltip.examplemod.thing")));
Button.builder(msg, onPress).tooltip(Tooltip.create(msg2)).build();
```

- **Widget tooltips** (`setTooltip`) are the cheap path: positioned, delayed and narrated for you.
  The delay setter's argument type changed at 1.20.5 (ticks → `Duration`).
- **Draw-call tooltips** (hovered item, custom area) go through the graphics object. Up to 1.21.5
  they draw immediately, so call them after `super.render`; from 1.21.6 they are deferred to the next
  frame on their own stratum. Per-era method names: the era card.
- **Positioning:** `ClientTooltipPositioner#positionTooltip(screenW, screenH, mouseX, mouseY, tipW, tipH)`.
  Implementations: `DefaultTooltipPositioner` (mouse-follow), `BelowOrAboveWidgetTooltipPositioner`,
  `MenuTooltipPositioner`.
- **Custom tooltip content:** `TooltipComponent` (common half, `net.minecraft.world.inventory.tooltip`)
  + `ClientTooltipComponent` (client half). Registering the mapping is loader-specific (NeoForge/Forge
  mod-bus event, Fabric callback); see the era card.
- Tooltips are the primary teaching surface; what to write in them: `references/core/ux-hud-and-ia.md`.

## 6. Toasts

Stable metrics: `Toast.DEFAULT_WIDTH 160` (an implicit `width()` default before 1.21.2),
`SLOT_HEIGHT 32`, `ToastManager.SLOT_COUNT 5`. The `Toast` interface shape, the manager class and
accessor, and a custom-toast template per era are on the era cards (1.21.2 rebuilt the interface;
26.1 renamed `render` to `extractRenderState`).

**Built-ins:** `SystemToast` (`MAX_LINE_SIZE = 200`, `LINE_SPACING = 12`, `MARGIN = 10`; statics `add`,
`addOrUpdate`, `multiline`, `forceHide`), `TutorialToast` (`PROGRESS_BAR_WIDTH = 154`,
`PROGRESS_BAR_HEIGHT = 1`, `PROGRESS_BAR_X = 3`, `PROGRESS_BAR_Y = 28`; `updateProgress(float)`,
`hide()`), `AdvancementToast`, `RecipeToast`.

> **Respect the player's Notification Time setting**: multiply your display duration by the toast
> manager's `getNotificationDisplayTimeMultiplier()`, as the era templates do.

## 7. Could not verify

- `Toast.Visibility` constant names (`SHOW` / `HIDE`) are inferred from usage. ★★
- Fabric's tooltip-component callback name on 26.1 (verified ≤1.21.x and 26.2+ only). ★
