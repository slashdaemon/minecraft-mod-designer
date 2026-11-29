# Screens, widgets and layouts: the version-neutral API

How a `Screen` is put together from widgets and layouts, with default metrics. Per-era signatures: `references/eras/<era>-gui.md` for your version ("your card" below).

Contents: 1 Screen lifecycle · 2 Widget hierarchy · 3 Widget catalogue and metrics · 4 The layout system · 5 Third-party wrappers · 6 Could not verify

Unmarked facts are ★★★ (javap over Mojang-mapped client jars, 1.20.1 → 26.4-snapshot-8); ★★ = primer/blog or single-source.
Containers and slots: `references/topics/containers.md`. Input, focus, narration, tooltips and toasts: `references/topics/input-and-feedback.md`. Visual metrics and colors: `references/core/design-language.md`.

> **Widely repeated and WRONG:** the layout package is **not** 1.20.2/1.20.3 (`GridLayout`, `LinearLayout`,
> `FrameLayout`, `LayoutSettings`, `SpacerElement` are **1.19.3**, moved into `.layouts` in 1.19.4;
> `HeaderAndFooterLayout` is **1.19.4**; all present on 1.20.1). `ForwardingSlider` is not vanilla (§3.3).
> `renderBackground` gained its parameters at 1.20.2, not 1.20.5/1.21 (`references/eras/1.20.2-1.20.4-gui.md`).

---

## 1. Screen lifecycle

### 1.1 Members that never change

Across 1.20.1 → 26.4-snapshot-8: the constructor `protected Screen(Component title)`, `getTitle()`, `getNarrationMessage()`, `protected void init()`,
`protected void rebuildWidgets()`, `tick()`, `removed()`, `added()`, `isPauseScreen()`,
`shouldCloseOnEsc()`, `onClose()`, `repositionElements()`, `children()`, `removeWidget()`,
`clearWidgets()`, `isMouseOver()`, `onFilesDrop(List<Path>)`, `insertText(String,boolean)`,
`protected final Executor screenExecutor`, `getBackgroundMusic()`.

Render, background, `init`/`resize` and field mutability change by era: your card.

### 1.2 The three add-widget methods

```java era=1.20.1-26.3
protected <T extends GuiEventListener & Renderable & NarratableEntry> T addRenderableWidget(T widget);
protected <T extends Renderable>                                      T addRenderableOnly(T renderable);
protected <T extends GuiEventListener & NarratableEntry>              T addWidget(T widget);
```

| Method | rendered | interactable | **narrated** | use |
|---|---|---|---|---|
| `addRenderableWidget` | ✔ | ✔ | ✔ | almost always this |
| `addWidget` | ✘ | ✔ | ✔ | a widget you draw yourself in a custom order |
| `addRenderableOnly` | ✔ | ✘ | **✘** | decorations only, **never content**. Removed in the 26.4 preview |

All three return their argument, so `Button b = addRenderableWidget(Button.builder(...).build());`.
Writing decorations as non-interactive widgets is forward-compatible on every band, including the 26.4 preview where `addRenderableOnly` is gone.

### 1.3 `init()` vs `rebuildWidgets()` vs `repositionElements()`

What the framework entry point does (shown with the 1.20.1–1.21.10 signature; 1.21.11+ drops the `Minecraft` parameter):

```java era=1.20.1-1.21.10
public final void init(Minecraft mc, int width, int height) {
    this.minecraft = mc; this.width = width; this.height = height;
    if (!this.initialized) { this.init(); this.setInitialFocus(); }
    else                   { this.repositionElements(); }
    this.initialized = true;
    this.triggerImmediateNarration(false);
}
protected void rebuildWidgets() {
    this.clearWidgets(); this.clearFocus(); this.init(); this.setInitialFocus();
}
```

- `init()` runs **once**. On resize vanilla calls `repositionElements()`, whose default on plain
  `Screen` *is* `rebuildWidgets()`. Layout-based screens override it to just `arrangeElements()`,
  which is much cheaper and **preserves widget identity and focus**.
- Call `rebuildWidgets()` when your screen's **content** changed (tab switched, list reloaded).
  **Never call `init()` directly.**

### 1.4 Opening and closing

Open with your card's entry point (`setScreen` through 1.21.11, `setScreenAndShow` on 26.2), close with `null`, `forceSetScreen(screen)` on loading paths. On NeoForge `super.onClose()` pops a GUI layer.

### 1.5 `isPauseScreen()` / `shouldCloseOnEsc()`

`Screen` returns `true` for `isPauseScreen`; **`AbstractContainerScreen` overrides it to `false`**.
`isPauseScreen() == true` pauses a singleplayer world. **Return `false` for anything HUD-like or
in-world** (a live panel, a webcam overlay, a machine screen you want to keep running). 1.21.11 adds
`isInGameUi()` and `canInterruptWithAnotherScreen()` alongside it.

---

## 2. Widget hierarchy

### 2.1 The four interfaces

`Renderable` (renamed from `Widget` in 1.19.3) has one draw method whose shape changes by era (`render` → `extractRenderState`, see your card). The other three are stable:

```java era=all
public interface NarrationSupplier { void updateNarration(NarrationElementOutput out); }
public interface NarratableEntry extends TabOrderedElement, NarrationSupplier {
    NarratableEntry.NarrationPriority narrationPriority();   // NONE < HOVERED < FOCUSED
    default boolean isActive();
}
public interface LayoutElement {
    void setX(int); void setY(int); int getX(); int getY(); int getWidth(); int getHeight();
    default ScreenRectangle getRectangle();
    default void setPosition(int x, int y);
    void visitWidgets(Consumer<AbstractWidget> consumer);
}
```

### 2.2 `AbstractWidget`

The shape through 1.21.11 (26.1 renames the draw hook; the 26.4 preview drops its mouse/tick parameters and makes `visible` protected):

```java era=1.20.1-1.21.11
public abstract class AbstractWidget
        implements Renderable, GuiEventListener, LayoutElement, NarratableEntry {
    protected int width, height;
    private   int x, y;
    private   Component message;
    protected boolean isHovered;
    public    boolean active = true, visible = true;
    protected float   alpha  = 1.0f;
    public AbstractWidget(int x, int y, int width, int height, Component message);

    protected abstract void renderWidget(GuiGraphics g, int mouseX, int mouseY, float partialTick);
    protected abstract void updateWidgetNarration(NarrationElementOutput out);
}
```

Stable through 26.3: `getMessage/setMessage`, `isHovered()`, `isActive()`, `setAlpha`,
`playDownSound(SoundManager)`, `visitWidgets`, `getTabOrderGroup()/setTabOrderGroup(int)`,
`wrapDefaultNarrationMessage`, `createNarrationMessage()`, `defaultButtonNarrationText`,
`nextFocusPath`, `getRectangle()`. The highlight query (`isHoveredOrFocused()` → `isHighlighted()`) and
the render contract (`render` final from 1.20.5, `AbstractButton#renderWidget` final from 1.21.11) are
era facts: see your card.

`AbstractButton` (the pre-1.21.9 input signatures; 1.21.9 moves input to event objects):

```java era=1.20.1-1.21.8
public abstract class AbstractButton extends AbstractWidget {
    protected static final int TEXT_MARGIN = 2;
    public abstract void onPress();
    @Override public void onClick(double mx, double my);              // -> onPress()
    @Override public boolean keyPressed(int key, int scan, int mods); // Space/Enter -> onPress()
}
```

Which widget classes exist per version: each card's "Arriving here" table.

---

## 3. Widget catalogue and metrics

Stable metrics only; version-dependent members are in your card.

### 3.1 Buttons

| Class | Constants / metrics | Constructors & builders |
|---|---|---|
| `Button` | `SMALL_WIDTH=120`, `DEFAULT_WIDTH=150`, `DEFAULT_HEIGHT=20` (1.20.5 adds `BIG_WIDTH=200`, `DEFAULT_SPACING=8`) | ctor is `protected`; `static Button.Builder builder(Component, Button.OnPress)` |
| `Button.Builder` | — | `pos(int,int)`, `width(int)`, `size(int,int)`, `bounds(int,int,int,int)`, `tooltip(Tooltip)`, `createNarration(…)`, `build()` |
| `AbstractButton` | `TEXT_MARGIN=2` | `(x, y, w, h, Component)` |
| `CycleButton<T>` | overrides `mouseScrolled` to cycle | `builder(Function<T,Component>)`, `booleanBuilder(on, off)`, `onOffBuilder()`, `onOffBuilder(boolean)` |
| `PlainTextButton` | underlines on hover | `(x,y,w,h,Component,OnPress,Font)` |
| `LockIconButton` | fixed **20×20** | `(x,y,OnPress)`; `isLocked()/setLocked(boolean)` |
| `StateSwitchingButton` | raw-texture two-state toggle | `(x,y,w,h,boolean initialState)` + `initTextureValues(xTex,yTex,xDiff,yDiff,rl)` |
| `PageButton` | book page-turn arrows | lives in **`.screens.inventory`**, not `.components` |

`CycleButton` initial-value trap (≤1.21.10, first click starts from item 0): your card's gotchas.

### 3.2 Text and input

| Class | Constants | Constructors |
|---|---|---|
| `EditBox` | `DEFAULT_TEXT_COLOR=0xE0E0E0`, `CURSOR_INSERT_WIDTH=1`, `CURSOR_INSERT_COLOR=0xFFD0D0D0`, `CURSOR_APPEND_CHARACTER="_"`, `CURSOR_BLINK_INTERVAL_MS=300` | `(Font,x,y,w,h,Component)`, `(Font,w,h,Component)`, `(Font,x,y,w,h,EditBox prior,Component)`. API: `setResponder`, `setFilter`, `setFormatter`, `setMaxLength`, `setHint`, `setSuggestion`, `setBordered`, `setEditable`, `setCanLoseFocus`, `getInnerWidth()` |
| `MultiLineEditBox` | `TEXT_COLOR=-2039584`, `PLACEHOLDER_TEXT_COLOR=-857677600`, `CURSOR_BLINK_INTERVAL_MS=300` | `(Font,x,y,w,h,Component placeholder,Component message)`; `setCharacterLimit`, `setValueListener` |
| `StringWidget` | — | `(Component,Font)`, `(w,h,Component,Font)`, `(x,y,w,h,Component,Font)`; fluent `setColor`, `alignLeft/Center/Right` |
| `MultiLineTextWidget` | — | `(Component,Font)`, `(x,y,Component,Font)`; `setMaxWidth`, `setMaxRows`, `setCentered`, `setColor` |
| `ImageWidget` | — | abstract; `ImageWidget.texture(w,h,rl,texW,texH)`, `ImageWidget.sprite(w,h,rl)` |
| `LogoRenderer` | `LOGO_WIDTH=256`, `LOGO_HEIGHT=44`, `LOGO_TEXTURE_WIDTH=256`, `LOGO_TEXTURE_HEIGHT=64`, `EDITION_WIDTH=128`, `EDITION_HEIGHT=14`, `DEFAULT_HEIGHT_OFFSET=30`, `EDITION_LOGO_OVERLAP=7` | **not a widget**: a helper you call from your draw method |

`FocusableTextWidget`/`PlayerSkinWidget` (1.20.5+), `EditBox#tick()` (1.20.1 only) and 26.3 text-input capture: your card.

### 3.3 Sliders

```java era=1.20.2-1.21.11
public abstract class AbstractSliderButton extends AbstractWidget {
    protected static final int TEXT_MARGIN = 2;
    private   static final int HANDLE_WIDTH = 8, HANDLE_HALF_WIDTH = 4;
    protected double value;                        // normalised 0.0 – 1.0
    // sprites: widget/slider, widget/slider_highlighted, widget/slider_handle, widget/slider_handle_highlighted
    public AbstractSliderButton(int x, int y, int w, int h, Component msg, double value);
    protected abstract void updateMessage();
    protected abstract void applyValue();
}
```

- **Volume sliders are not a distinct class.** They're `OptionInstance$OptionInstanceSliderButton`
  from `Options#getSoundSourceOptionInstance(SoundSource)`.
- **`ForwardingSlider` is not vanilla.** NeoForge: `ExtendedSlider extends AbstractSliderButton`,
  `(x,y,w,h,Component prefix,Component suffix,double min,double max,double current,double step,int precision,boolean drawString)`
  plus a 10-arg overload; `getValue()/getValueLong()/getValueInt()/getValueString()`, `setValue(double)`.
  Forge 1.20.1: `ForgeSlider`, same shape.

### 3.4 Lists

The stable core of `AbstractSelectionList<E extends AbstractSelectionList.Entry<E>>` (ctor arity, superclass, row-height field and the `Entry` draw method are era facts):

```java era=all
public    int  getRowWidth();            // default 220 in vanilla subclasses: OVERRIDE THIS
public    int  getRowLeft(); getRowRight();
protected int  getRowTop(int index); getRowBottom(int index);
protected int  addEntry(E); clearEntries(); replaceEntries(Collection<E>);
public    void setSelected(E); public E getSelected();
protected void ensureVisible(E); centerScrollOn(E);
public    double getScrollAmount(); void setScrollAmount(double); int getMaxScroll();
protected int  getScrollbarPosition();
```

| Subclass | Entry contract |
|---|---|
| `ObjectSelectionList<E>` | `Entry implements NarrationSupplier`; must implement `public abstract Component getNarration()` |
| `ContainerObjectSelectionList<E>` | `Entry implements ContainerEventHandler`; must implement **`narratables()` and `children()`**. **Use this whenever list rows contain focusable widgets**: focus traversal and narration come free |
| `OptionsList extends ContainerObjectSelectionList` | `BIG_BUTTON_WIDTH=310`, `DEFAULT_ITEM_HEIGHT=25`; `addBig(OptionInstance)`, `addSmall(OptionInstance...)`, `addSmall(AbstractWidget, AbstractWidget)`, `findOption`, `applyUnsavedChanges()`. `getRowWidth()` → **310** |

### 3.5 Tabs: `net.minecraft.client.gui.components.tabs`, all **1.19.4**

The shape before the 26.4 preview (which moves the title onto `TabButton`) and before 1.21.9's input events:

```java era=1.20.1-1.21.8
public interface Tab {
    Component getTabTitle();
    void visitChildren(Consumer<AbstractWidget> consumer);
    void doLayout(ScreenRectangle area);
}
public class GridLayoutTab implements Tab { protected final GridLayout layout; public GridLayoutTab(Component); }
public class TabManager {
    public TabManager(Consumer<AbstractWidget> addWidget, Consumer<AbstractWidget> removeWidget);
    public void setTabArea(ScreenRectangle);
    public void setCurrentTab(Tab tab, boolean playSound);
    public Tab  getCurrentTab();
}
public class TabNavigationBar extends AbstractContainerEventHandler
        implements Renderable, NarratableEntry {
    private static final int NO_TAB = -1, MAX_WIDTH = 400, HEIGHT = 24, MARGIN = 14;
    public static Builder builder(TabManager tabManager, int width);   // .addTabs(Tab...).build()
    public void setWidth(int); public void arrangeElements();
    public void selectTab(int index, boolean playSound);
    public boolean keyPressed(int keyCode);   // Ctrl+Tab / Ctrl+Shift+Tab
}
```

**`SwitchGrid`** exists since 1.19.4 but is **package-private in `…screens.worldselection`**: it is
world-creation UI, not a public widget API. `ScrollableLayout` (1.21.6+, in `.components`, not `.layouts`) is in the card's Layouts section.

---

## 4. The layout system

### 4.1 Package inventory

| Class | 1.19.3 | 1.19.4 | 1.20.1 | 1.20.2+ |
|---|---|---|---|---|
| `GridLayout`, `LinearLayout`, `FrameLayout`, `LayoutSettings`, `SpacerElement`, `AbstractLayout` | ✔ (as `.components.*Widget`) | moved+renamed into `.layouts` | ✔ | ✔ |
| `Layout`, `LayoutElement`, `HeaderAndFooterLayout` | ✘ | **new** | ✔ | ✔ |
| `EqualSpacingLayout`, `CommonLayouts` | ✘ | ✘ | ✘ | **1.20.2** |

> **Signatures are stable 1.20.1 → 26.3**, and the 26.4 preview only *adds* to them. Layout code is by far the
> most portable part of the GUI API: even 26.1's `extract*` rename does not touch it. **Prefer layouts
> over manual coordinates on every band**, including 1.20.1.

### 4.2 Signatures

`HeaderAndFooterLayout#addTitleHeader` and `getContentHeight` are 1.20.5+; everything else in this block holds on every version:

```java era=1.20.5+
public interface Layout extends LayoutElement {
    void visitChildren(Consumer<LayoutElement> visitor);
    default void visitWidgets(Consumer<AbstractWidget> visitor);   // recurses to leaf AbstractWidgets
    default void arrangeElements();                                 // one-shot; no reflow on change
}

public interface LayoutSettings {
    LayoutSettings padding(int all); padding(int h, int v); padding(int l, int t, int r, int b);
    LayoutSettings paddingLeft/Top/Right/Bottom(int); paddingHorizontal/Vertical(int);
    LayoutSettings align(float x, float y);        // 0.0 start · 0.5 center · 1.0 end
    LayoutSettings alignHorizontally(float); alignVertically(float);
    default LayoutSettings alignHorizontallyLeft/Center/Right();
    default LayoutSettings alignVerticallyTop/Middle/Bottom();
    LayoutSettings copy();  static LayoutSettings defaults();
}

public class GridLayout extends AbstractLayout {
    public GridLayout();  public GridLayout(int x, int y);
    public <T extends LayoutElement> T addChild(T child, int row, int col
        [, int rowSpan, int colSpan][, LayoutSettings | Consumer<LayoutSettings>]);
    public GridLayout columnSpacing(int); rowSpacing(int); spacing(int);
    public LayoutSettings newCellSettings();      // fresh, independent
    public LayoutSettings defaultCellSetting();   // mutates the grid default for later children
    public GridLayout.RowHelper createRowHelper(int columns);

    public static final class RowHelper {         // auto-advancing cursor over a fixed column count
        public <T extends LayoutElement> T addChild(T[, int occupiedColumns][, LayoutSettings]);
        public GridLayout getGrid();
    }
}

public class LinearLayout implements Layout {     // thin wrapper over a 1×N / N×1 GridLayout
    public static LinearLayout vertical();  public static LinearLayout horizontal();
    public LinearLayout spacing(int);
    public <T extends LayoutElement> T addChild(T[, LayoutSettings | Consumer<LayoutSettings>]);
}

public class FrameLayout extends AbstractLayout { // z-stack / centering frame
    public FrameLayout setMinDimensions(int w, int h); setMinWidth(int); setMinHeight(int);
    public static void centerInRectangle(LayoutElement e, int x, int y, int w, int h);
    public static void centerInRectangle(LayoutElement e, ScreenRectangle r);
    public static void alignInRectangle(LayoutElement e, ScreenRectangle r, float alignX, float alignY);
    public static void alignInDimension(int start, int size, int elemSize, Consumer<Integer> setter, float align);
}

public class HeaderAndFooterLayout implements Layout {
    public static final int DEFAULT_HEADER_AND_FOOTER_HEIGHT = 33;   // content margin top is 30
    public HeaderAndFooterLayout(Screen[, int headerAndFooterHeight | int headerH, int footerH]);
    public <T extends LayoutElement> T addToHeader/addToContents/addToFooter(T[, Consumer<LayoutSettings>]);
    public void addTitleHeader(Component title, Font font);   // 1.20.5+
    public int  getContentHeight();                           // 1.20.5+
    public int  getHeaderHeight(); setHeaderHeight(int); getFooterHeight(); setFooterHeight(int);
}

public class SpacerElement implements LayoutElement {
    public SpacerElement(int w, int h);  public SpacerElement(int x, int y, int w, int h);
    public static SpacerElement width(int);  public static SpacerElement height(int);
}
```

### 4.3 The canonical `init()`

This four-step shape is exactly what vanilla's own `OptionsSubScreen#init` does. The layout calls never change across versions; the block is labelled 1.20.5–1.21.11 because of `addTitleHeader` (1.20.5+) and `setScreen` (through 1.21.11). On 1.20.1–1.20.4, replace step 1 with `this.layout.addToHeader(new StringWidget(this.title, this.font));`. On 26.x, `onClose` uses your era's open-screen call.

```java era=1.20.5-1.21.11
public class MyScreen extends Screen {
    private final Screen lastScreen;
    private final HeaderAndFooterLayout layout = new HeaderAndFooterLayout(this);

    public MyScreen(Screen lastScreen) {
        super(Component.translatable("screen.examplemod.my"));
        this.lastScreen = lastScreen;
    }

    @Override
    protected void init() {
        // 1) header
        this.layout.addTitleHeader(this.title, this.font);

        // 2) contents
        LinearLayout contents = this.layout.addToContents(LinearLayout.vertical().spacing(8));
        contents.addChild(new StringWidget(Component.literal("Hello"), this.font),
                          s -> s.alignHorizontallyCenter());
        contents.addChild(Button.builder(CommonComponents.GUI_PROCEED, b -> doThing())
                                .width(Button.DEFAULT_WIDTH)       // 150
                                .tooltip(Tooltip.create(Component.translatable("…tip")))
                                .build());
        contents.addChild(SpacerElement.height(4));

        // 3) footer: two buttons side by side
        LinearLayout footer = this.layout.addToFooter(LinearLayout.horizontal().spacing(8));
        footer.addChild(Button.builder(CommonComponents.GUI_DONE,   b -> this.onClose()).width(200).build());
        footer.addChild(Button.builder(CommonComponents.GUI_CANCEL, b -> this.onClose()).width(200).build());

        // 4) register every widget the layout owns, then place them
        this.layout.visitWidgets(this::addRenderableWidget);
        this.repositionElements();
    }

    @Override
    protected void repositionElements() {   // called on resize instead of init()
        this.layout.arrangeElements();      // cheap; preserves widget identity + focus
    }

    @Override public void onClose() { this.minecraft.setScreen(this.lastScreen); }
}
```

### 4.4 Manual positioning (if you must)

Layouts exist in 1.20.1, so this is a stylistic choice, not a necessity.

```java era=all
@Override
protected void init() {
    final int cx = this.width / 2;
    final int BTN_W = 200, BTN_H = 20, GAP = 4, STRIDE = BTN_H + GAP;   // 24px stride
    int y = this.height / 4 + 48;                                       // vanilla's first-row anchor

    this.addRenderableWidget(Button.builder(Component.translatable("…proceed"), b -> doThing())
        .bounds(cx - BTN_W / 2, y, BTN_W, BTN_H).build());
    y += STRIDE;

    // two-column row: 150-wide buttons with an 8px gutter
    this.addRenderableWidget(Button.builder(Component.literal("A"), b -> {})
        .bounds(cx - 154, y, 150, 20).build());
    this.addRenderableWidget(Button.builder(Component.literal("B"), b -> {})
        .bounds(cx + 4,   y, 150, 20).build());
}
```

Because `init()` re-runs on resize, the manual version needs no reposition code, at the cost of
destroying and rebuilding every widget (and **losing focus**) on every resize.

---

## 5. Third-party wrappers, one line each

- **Cloth Config** reimplements the list (`DynamicEntryListWidget`) for variable-height rows + smooth scrolling.
- **owo-lib** is a parallel flex/percent component tree bridged by `OwoUIAdapter`, which itself
  implements `Renderable + GuiEventListener + NarratableEntry` so it drops into any vanilla screen.
- **SpruceUI** keeps vanilla shapes but adds anchored `Position` and a deferred static tooltip queue
  (`Tooltip.queue()` / `Tooltip.renderAll(g)`) that fixes vanilla's tooltip z-order.
- **LibGui** is the only container-GUI-focused one: an 18px-grid `WGridPanel` and `WItemSlot`
  generating `ValidatedSlot` peers onto the menu.
- **YACL** is the only config lib built on vanilla `ContainerObjectSelectionList` + `TabNavigationBar`,
  so it inherits narration and focus for free.

---

## 6. Could not verify

1. **Snapshot-level precision** exists for only two items: **23w31a** (GUI sprite atlas) and
   **24w09a** (menu blur + `menu_background`). Everything else is release-granularity.
2. Version-specific gaps: *Could not verify* in the matching card.
