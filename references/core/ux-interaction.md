# UX: interaction conventions

Design rules for how a mod screen behaves: inherited slot contracts, machine/config patterns, search and keyboard, destructive actions, animation clocks. Taste and judgment, not API; judgment calls are marked **[opinion]**. Companion: `references/core/ux-hud-and-ia.md` (HUD, information architecture, microcopy, smells, case studies).

Contents: §0 thesis · §1 slot contracts, `quickMoveStack`, ghost slots, scroll-to-adjust, cycle vs list · §2 machine/config patterns · §3 search, filter, keyboard · §4 destructive actions · §6 animation and frame pacing · could not verify. (Section numbers are shared with `references/core/ux-hud-and-ia.md`, which holds §5 and §7–11.)

---

## 0. The one-paragraph thesis

Minecraft's UI is a **18px-slot-grid, 1× pixel-art, low-chroma, slot-based visual language** whose job
is to disappear so the world stays the subject. A mod UI is good when a player who has never seen it
can predict what a click does *before* clicking — at GUI Scale 1 and 4, in German, on a Steam Deck,
with a snow biome glaring behind it. Nearly every mod-UI failure is one of four things: **it fights
the grid** (HD textures, gradients, rounded corners), **it fights the scale** (hardcoded pixel
layouts), **it fights the player's attention** (HUD clutter, 40 undifferentiated slots), or **it
fights the conventions** (nonstandard shift-click, stolen keybinds, no `E`-to-close).

---

## 1. Inventory / slot semantics — contracts you inherit

Players execute these without looking. Breaking one is worse than having no UI.

| Input | Vanilla meaning | Your obligation |
|---|---|---|
| Left click | pick up / place whole stack | never repurpose on a real item slot |
| Right click | split stack in half (odd → smaller half left behind); or place **one** from held | never repurpose |
| **Shift + click** | quick-move to "the other" inventory | implement `quickMoveStack` correctly — see below |
| Left-drag across slots | distribute held stack **equally** | free if your slots are real `Slot`s |
| Right-drag across slots | place **one** per dragged slot | free |
| Double click | gather up to a full stack from the whole inventory | free |
| Number keys 1–9 | swap hovered slot with that hotbar slot | free |
| `F` | swap hovered slot with off-hand | free |
| `Q` / `Ctrl+Q` | drop one / drop whole stack | free |
| Middle click | clone full stack (creative) | don't repurpose in survival either — muscle memory |
| **Scroll over a slot** | *nothing* in vanilla — but **Mouse Tweaks** makes it move items one at a time, and it is near-universal in packs | **never bind scroll-over-slot to a mod action** — you will collide with the most-installed inventory QoL mod |


### Keyboard slot contracts (26.4 preview)

The 26.4 snapshots make every container screen keyboard-operable: each slot is a focusable `SlotWidget`, grouped into Tab stops by `Slot.Section`. The key-by-key contract (Tab/arrows/Enter/Space/Ctrl/Shift, double-press collect, spread) and your obligations are in `references/eras/26.4-preview-gui.md` (Container screens; Input and focus). The design rules that follow from it, on every band: give every slot its honest role, lay slots on the 18 px grid so arrow geometry matches what players see, make every custom control inside a container screen a real focusable widget, and never draw hover-only affordances.

### The `quickMoveStack` rule

The #1 crash/hang source in modded container screens. Requirements:

1. It **must return `ItemStack.EMPTY` when nothing moved**, or the client loops forever.
2. It must respect `Slot#mayPlace` on the destination.
3. Shift-clicking an upgrade must land in the *upgrade* slot, not slot 0.

**Write a test that shift-clicks every slot type in both directions.** A shift-click that silently
does nothing is a bug report you will receive 200 times.

### Ghost slots (filters, previews)

A ghost slot holds a *rendered* item that isn't really there.

- **Render at reduced alpha (~50%)** so it is visibly not a real item. Never render a ghost at full
  opacity — players will shift-click it and be confused. **[opinion, but universal in practice]**
- Left click with a held stack = set the filter, **without consuming it**. Left click empty = clear.
  Right click = commonly cycles count/NBT-match mode.
- **Support drag-in from JEI/EMI.** A ghost slot that doesn't accept a JEI drag reads as broken.
- If your crafting area is ghost slots or storage-backed, implement **`IRecipeTransferHandler`** —
  without it JEI's `[+]` button is dead and players assume you're JEI-incompatible.

### Scroll-to-adjust

Legitimate on a *value widget* (Create's scrollable value boxes are canonical), **never on a slot**.
Requirements: shift = coarse step, ctrl = fine step, live value shown as text, clamped with a visible
min/max so scrolling never silently saturates.

### Cycle button vs list

Vanilla uses cycle buttons throughout Options for good reasons: one click switches, no popup, no
focus trap, clean narration. The cost is many clicks for many values.

**≤4 values → cycle button. 5–12 → cycle button with right-click to go backwards. >12 → a scrollable
list with a search field, never a floating dropdown.** Floating dropdowns are the worst option in
Minecraft specifically: they overflow the 176px panel, clip at the screen edge, and break controller
focus order. **[opinion]**

---

## 2. Machine / config screen patterns

### Side configuration

Mekanism is the reference implementation and worth copying wholesale: a **fixed upper-left** button
opens side config; inside, one button per relative side (Top/Bottom/Front/Back/Left/Right) shows the
assigned data type **and its color**; clicking cycles; there's an auto-eject toggle and an
"apply to all sides" with shift-click to clear. Transmission types (energy / fluid / gas) are **tabs**,
not a mode dropdown.

Two transferable rules:

1. **Side config must be relative to the block's facing** — Front/Back/Left/Right, not north/south.
   Absolute compass directions force mental rotation at the machine.
2. **Color-coding sides is only acceptable because the type name is shown too.** Color alone fails
   colorblind players (see `references/core/accessibility.md` §4).

### Tabs

Vanilla's idiom is the creative-inventory strip: tabs sit *outside* the panel edge, the active tab is
visually attached to the panel, inactive tabs are pushed back. **Keep tabs ≤6** — past that you need
a scroll or a second row, and both are worse than splitting the machine. **[opinion]**

### Upgrade slots

Put them in a visually distinct, separated cluster. Give each a **background sprite** hinting what
goes there. An empty unlabeled slot next to 27 storage slots teaches the player nothing.

### Energy / fluid / gas bars

- Vertical bar on the right edge for energy; vertical for fluids/gas. Bars fill **bottom-up**;
  progress arrows fill **left-to-right in the direction of item flow**.
- **The tooltip must show absolute value, unit, and capacity**: `12,400 / 100,000 FE`. A bare
  percentage is useless for debugging a base; a bare absolute is useless for reading fullness at a
  glance. Show both.
- **Never encode a fault state as bar color alone.** "Bar turns red = no power" fails colorblind
  players *and* is invisible when the bar is empty anyway. Use an explicit message (`references/core/ux-hud-and-ia.md` §7.4).

### Progress arrows

The vanilla furnace arrow is the template: a dark track sprite plus a bright fill sprite clipped to
`progress/total` width. Two rules: **clip in integer pixels** (a sub-pixel-clipped arrow shimmers),
and **animate against the right clock** (§6).

---

## 3. Search, filter, keyboard

### JEI's search grammar is the lingua franca — adopt it verbatim

In any item-list UI you build (storage terminals, backpack search, pickers):

| Token | Means | Default mode |
|---|---|---|
| `@mod` | mod name | `REQUIRE_PREFIX` |
| `#text` | tooltip text | `ENABLED` (no prefix needed) |
| `$tag` | tag name | `REQUIRE_PREFIX` |
| *space* | AND | — |
| `\|` | OR | — |
| `-term` | exclude | — |
| `"two words"` | phrase | — |

### Reserved keys

**`R` = show recipe, `U` = show uses, `A` = bookmark.** These three are reserved by JEI/EMI/REI —
do not bind a mod action to them that fires while a container screen is open. Also spoken for by
convention: `B` (Sophisticated Backpacks), `M` (Xaero's world map), `J` (JourneyMap), and all of
vanilla's WASD / space / shift / ctrl / E / Q / F / F1–F5 / F11 / T / `/` / Tab / Esc / 1–9.

### `E` and `Esc`

Both must close a container screen; `Esc` must close **any** screen. In a sub-screen (side config,
upgrade detail) `Esc` should go **back one level**, not all the way out, and there must be a visible
Back affordance. In a *linear* list, focus should wrap last→first; in a 2D grid it should not.

### Search-field focus

If your screen's primary job is finding an item, focus the search box on open — **but only if `E`
still closes**. A search field that eats `E` and forces two Esc presses is a small, permanent
irritation. Standard resolution: the box is focused, but the inventory-close key still closes the
screen unless the box has text in it. **[opinion]**

### Keyboard-first is not optional

Register controls with `addRenderableWidget` (interactable + narrated + rendered), not
`addRenderableOnly` + a hand-rolled `mouseClicked`. That second pattern is **the most common way mod
screens become mouse-only** — it silently removes the control from Tab order, from the narrator, and
from every controller mod. Tab order follows registration order; **register in reading order**.
The 26.4 preview deletes `addRenderableOnly` and makes vanilla screens keyboard-navigable
(`references/eras/26.4-preview-gui.md`), so a mouse-only mod screen stands out even more there.

### Typing must not trigger hotkeys

A screen-level single-key shortcut that fires while the player is typing in a search box is a bug on
every band. Gate every screen hotkey on "no text field is capturing input". From 26.3 vanilla has an
explicit contract for this (`capturesInput()` on the widget, `Screen#isInputCaptured()` on the
screen): see `references/eras/26.3-gui.md` (Input and focus). On earlier eras, check the focused widget yourself.

---

## 4. Destructive actions in a game with no undo

An item deleted in your GUI is gone from the save. Vanilla is conservative here — world deletion
demands a typed confirmation — and the community shipped Confirm Disconnect and QuitConfirm because
even *disconnecting* is felt as destructive.

In priority order:

1. **Prefer designs where nothing is destroyed.** A "clear filter" that returns the item beats one
   that deletes it.
2. **Never put a destructive control adjacent to a frequent one.** A "Void contents" button 18px from
   "Sort" *will* be misclicked. Separate by ≥18px, or put it behind a tab.
3. **Confirm only when you cannot make it reversible.** Confirmation dialogs are cheap to add and
   expensive to live with; a confirm on every action trains players to click through them. Reserve
   `ConfirmScreen` for irreversible, high-magnitude, low-frequency actions.
4. **Never require a *hold* as the only confirmation** — holding is a documented motor-accessibility
   barrier. Hold-to-confirm is fine as an accelerator beside a click path.
5. **Voiding upgrades / trash slots must be unmistakable** — distinct sprite, distinct color, distinct
   position, and a tooltip that uses the word "destroyed."
6. **Server-side authority.** Client UI must never be the only guard on a destructive action.

---

## 6. Animation and frame pacing

| Animating… | Use | Why |
|---|---|---|
| Something synced to a 20 Hz tick (progress bar backed by a BE field, entity interpolation in a PiP) | `DeltaTracker#getGameTimeDeltaPartialTick(false)` | matches the simulation; correctly freezes when the game freezes |
| **Any UI animation** — hover fades, slide-ins, spinners, scroll easing | **`Util.getMillis()`** | wall clock; framerate-independent, **and it keeps running while the game is paused** — which is exactly when your screen is open |
| Something that must ignore `/tick freeze` | `getGameTimeDeltaPartialTick(true)` | |

**Never drive UI animation from a frame counter** (`ticks++` in `render()`) — it makes animation speed
a function of framerate. This is the single most common UI-smoothness bug in Minecraft mods.

Note a documented NeoForge issue: a `Screen`'s `partialTick` **does not advance while the game is
paused**, so any screen animation driven from it freezes. Another reason UI animation belongs on the
wall clock.

```java era=all
private long animStartMs;                     // set in init(), never in render()

@Override protected void init() {
    this.animStartMs = Util.getMillis();
    // …precompute layout, Font#split results, cached Components here…
}

// in render/extract — no allocation, no Font#split, no new Component
float t = Mth.clamp((Util.getMillis() - animStartMs) / 250f, 0f, 1f);
float eased = t * t * (3f - 2f * t);          // smoothstep
```

Keep UI transitions **≤200 ms** and ship an off switch. **[opinion]**

---

---

## Could not verify

- **26.4 keyboard slot contracts** are from 26.4-snapshot-7/8 jars and patch notes; see the
  *Could not verify* section of `references/eras/26.4-preview-gui.md`.
