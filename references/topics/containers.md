# Container screens: menus, slots, quick-move, registration

The version-neutral half of container GUIs. Every signature that changes by version (render hooks,
`slotClicked`, `imageWidth`, the 26.4 `SlotWidget` model, per-loader registration code, a minimal
`MyScreen` per range) is in the `references/eras/<era>-gui.md` card for your version, under "Container screens and slots".

Contents: 1 `AbstractContainerMenu` · 2 the canonical player inventory · 3 `Slot`, `MenuType`, data
sync · 4 `AbstractContainerScreen` fields · 5 canonical `quickMoveStack` · 6 drag and quick-craft ·
7 registering the screen · 8 extra open-time data · 9 could not verify

Design rules for these screens (slot contracts, shift-click expectations): `references/core/ux-interaction.md`.
Pixel geometry and colors: `references/core/design-language.md`. Keyboard and narrator obligations:
`references/core/accessibility.md` and `references/topics/input-and-feedback.md`.

---

## 1. `AbstractContainerMenu`

```java era=all
public abstract class AbstractContainerMenu {
    public static final int SLOT_CLICKED_OUTSIDE = -999;
    public static final int QUICKCRAFT_TYPE_CHARITABLE = 0, QUICKCRAFT_TYPE_GREEDY = 1, QUICKCRAFT_TYPE_CLONE = 2;
    public final NonNullList<Slot> slots;
    public final int containerId;

    protected Slot     addSlot(Slot slot);
    protected DataSlot addDataSlot(DataSlot slot);
    protected void     addDataSlots(ContainerData data);
    protected boolean  moveItemStackTo(ItemStack stack, int start, int end, boolean reverse);
    protected static boolean stillValid(ContainerLevelAccess access, Player player, Block block);
    protected static void    checkContainerSize(Container c, int minSize);
    protected static void    checkContainerDataCount(ContainerData d, int minCount);
    public void broadcastChanges(); public void broadcastFullState();
    public ItemStack getCarried(); public void setCarried(ItemStack);

    public abstract ItemStack quickMoveStack(Player player, int index);
    public abstract boolean   stillValid(Player player);
}
```

From 1.21.2 the menu also has inventory-slot helpers (`addStandardInventorySlots` and friends); see
the era card.

## 2. The canonical player inventory

```java era=all
// 3 rows x 9 cols of main inventory   (inventory indices 9..35)
for (int row = 0; row < 3; ++row)
    for (int col = 0; col < 9; ++col)
        this.addSlot(new Slot(playerInventory, col + row * 9 + 9, 8 + col * 18, 84 + row * 18));

// hotbar                              (inventory indices 0..8)
for (int col = 0; col < 9; ++col)
    this.addSlot(new Slot(playerInventory, col, 8 + col * 18, 142));
```

(On 26.4 snapshots the `Slot` constructor also takes a `Slot.Section`; see `references/eras/26.4-preview-gui.md`.)

| Fact | Value |
|---|---|
| Slot pitch | **18** |
| Main-inventory origin | **(8, 84)** → rows at y = 84, 102, 120 |
| Hotbar y | **142** (= 84 + 58) |
| Slot texture cell | 18×18 (16×16 item + 1 px border) |
| Furnace reference offsets (1.21.1) | input **(56, 17)**, fuel **(56, 53)**, result **(116, 35)** |

## 3. `Slot`, `MenuType`, `MenuProvider`, data sync

Stable `Slot` surface (the constructor is per era):

```java era=all
public class Slot {
    public final Container container; public int index; public final int x, y;
    public boolean mayPlace(ItemStack); public boolean mayPickup(Player);
    public int  getMaxStackSize(); public int getMaxStackSize(ItemStack);
    public void setByPlayer(ItemStack); public void set(ItemStack); public void setChanged();
    public void onTake(Player, ItemStack); public void onQuickCraft(ItemStack, ItemStack);
    public boolean isActive(); isHighlightable(); isFake();
    // getNoItemIcon(): the empty-slot ghost sprite, a pair of texture ids (id type per era)
}
public interface ContainerData { int get(int i); void set(int i, int v); int getCount(); }
public abstract class DataSlot {
    public static DataSlot forContainer(ContainerData d, int i);
    public static DataSlot shared(int[] arr, int i);
    public static DataSlot standalone();
}
```

> `DataSlot` values travel as **shorts** (−32768..32767) on the wire in vanilla; **NeoForge patches
> this to full ints.** For more than one int, use `new SimpleContainerData(n)` + `addDataSlots(data)`,
> and `checkContainerDataCount(data, n)` in the server constructor.

`MenuType`'s constructor is **private in vanilla**, hence the loader-specific creation paths (§7).

## 4. `AbstractContainerScreen<T>`: fields and defaults

`AbstractContainerScreen<T extends AbstractContainerMenu> extends Screen implements MenuAccess<T>`.
Hook names (`renderBg` / `extractBackground`, labels, tooltip, `slotClicked`) and whether
`imageWidth`/`imageHeight` are mutable depend on the era.

| Member | Value |
|---|---|
| `imageWidth`, `imageHeight` | **176, 166**, set in the constructor (26.1+: named constants and a 5-arg constructor) |
| `titleLabelX`, `titleLabelY` | 8, 6 |
| `inventoryLabelX`, `inventoryLabelY` | 8, `imageHeight - 94` (= 72 at 166) |
| `leftPos`, `topPos` | set in `init()`: `(width - imageWidth) / 2`, `(height - imageHeight) / 2` |
| `INVENTORY_LOCATION` | `textures/gui/container/inventory.png` |
| `SLOT_ITEM_BLIT_OFFSET` | 100 (public); `HOVER_ITEM_BLIT_OFFSET` 200 (private) |
| `containerTick()` | `tick()` is **final** and delegates here |
| `isHovering(x, y, w, h, mx, my)` | hit test in GUI-relative coordinates |
| `isPauseScreen()` | `false` |

The canonical "176×166 GUI drawn from a 256×256 PNG" is explicit in the 26.1 source as
`DEFAULT_IMAGE_WIDTH/HEIGHT` and `BACKGROUND_TEXTURE_WIDTH/HEIGHT`.

**`inventoryLabelY` is computed in the constructor from the default height.** If you set
`imageHeight` afterwards, recompute it yourself, or the "Inventory" label lands in the wrong place.

**The tooltip hook runs after the screen's own drawing.** Call the container tooltip method after
`super.render(...)`, not before (the per-era minimal screen shows it).

## 5. Canonical `quickMoveStack`

Layout assumed: data slot 0 = result, 1–4 = inputs, player inventory 5–31, hotbar 32–40.

```java era=all
@Override
public ItemStack quickMoveStack(Player player, int index) {
    ItemStack result = ItemStack.EMPTY;
    Slot slot = this.slots.get(index);
    if (slot != null && slot.hasItem()) {
        ItemStack raw = slot.getItem();
        result = raw.copy();
        if (index == 0) {                                       // out of the result slot
            if (!this.moveItemStackTo(raw, 5, 41, true)) return ItemStack.EMPTY;
            slot.onQuickCraft(raw, result);
        } else if (index >= 5 && index < 41) {                  // out of the player inventory
            if (!this.moveItemStackTo(raw, 1, 5, false)) {
                if (index < 32) { if (!this.moveItemStackTo(raw, 32, 41, false)) return ItemStack.EMPTY; }
                else            { if (!this.moveItemStackTo(raw,  5, 32, false)) return ItemStack.EMPTY; }
            }
        } else if (!this.moveItemStackTo(raw, 5, 41, false)) {   // out of a data slot
            return ItemStack.EMPTY;
        }
        if (raw.isEmpty()) slot.setByPlayer(ItemStack.EMPTY); else slot.setChanged();
        slot.onTake(player, raw);
    }
    return result;
}
```

> **Returning `ItemStack.EMPTY` when nothing moved is what terminates the client's shift-click loop.**
> Omit it and you get an infinite loop and a client hang.

## 6. Slot drag, quick-craft and stack splitting

All of it lives in `AbstractContainerScreen` + `AbstractContainerMenu`: `quickCraftSlots`,
`isQuickCrafting`, `quickCraftingType` (`CHARITABLE` / `GREEDY` / `CLONE`), and the statics
`getQuickcraftType`, `getQuickcraftHeader`, `getQuickcraftMask`, `canItemQuickReplace`,
`getQuickCraftPlaceCount`, `canDragTo`. **You get all of it free by using real `Slot`s.** The same
holds for keyboard navigation and slot narration on 26.4 snapshots: hand-drawn "slots" and
click-region hit-testing are invisible to both.

## 7. Registering the screen

Vanilla's `MenuScreens.register` is `private static` through 26.3, so each loader provides the route:

| Loader | MC | How |
|---|---|---|
| **Forge** | 1.20.1 | `MenuScreens.register(...)` inside `event.enqueueWork(...)` in `FMLClientSetupEvent`; **not thread-safe otherwise** |
| **NeoForge** | 1.20.2+ | `RegisterMenuScreensEvent` on the **mod** bus |
| **Fabric** | all | `MenuScreens.register(...)` directly in `ClientModInitializer#onInitializeClient` (legal through Fabric API's transitive access widener) |

`ScreenConstructor<M, U>` is `U create(M menu, Inventory inv, Component title)`, so `MyScreen::new`
matches. 26.4 snapshots move registration to the `MENU_SCREEN` client registry. Code for each loader
and era, plus the access-widener entries: the era card. Loader wiring in general (buses, client-only
entry points): `references/loaders/fabric.md`, `references/loaders/neoforge.md`, `references/loaders/forge.md`.

## 8. Extra open-time data

The loaders split here: NeoForge/Forge create the `MenuType` through a factory that reads extra data
from a buffer and open it with `serverPlayer.openMenu(provider, buf -> …)`; Fabric uses
`ExtendedScreenHandlerType`, which changed from a raw buffer to a `StreamCodec` at 1.20.5. Exact
shapes: the era card. On Fabric, `ScreenRegistry` and `ScreenHandlerRegistry` were **removed**: use
`MenuScreens.register` plus the plain `MenuType` constructor.

## 9. Could not verify

- The exact Forge 1.20.1 / NeoForge 1.20.2–1.20.4 names for the extra-data factory (recorded as
  unverified on those cards). ★
- Whether 26.x loader wrappers for screen registration survive the `MENU_SCREEN` registry (no
  NeoForge 26.4 build). ★
