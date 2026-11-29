# The vanilla design language: grammar and hard numbers

What makes a UI *look* like Minecraft, and every metric you need to hit it. These numbers hold on
every band unless a line says otherwise; version-bound visuals (screen backgrounds and blur, Z
layering vs strata, the 26.3 tooltip gap, the 26.4 input-mode highlight and keyboard slots, sprite
names per band) are in the era cards for your version: `references/eras/<era>-gui.md` (screens, layout, containers) and `references/eras/<era>-draw.md` (drawing, sprites, tooltips, highlight).

Confidence: ★★★ decompiled vanilla source or a primary Mojang artifact · ★★ corroborated secondary
source · ★ convention/inference.

Contents: 0 stability · 1 non-negotiable constraints · 2 bevel rule · 3 color constants and the two
text modes · 4 color restraint · 5 container numbers · 6 buttons and widgets · 7 spacing · 8 layering ·
9 text metrics · 10 tooltip box · 11 match vanilla or brand · 12 smallest canvas · quick-reference card

## 0. Version stability ★★★

Verified with `javap -p -constants` over the official 26.2, 26.3 and 26.4-snapshot-8 client jars plus
a diff of every GUI sprite `.mcmeta` and the font assets. **The core visual language did not change.**

- **Metrics unchanged 26.2 → 26.4-snapshot-8:** `Button` 120/150/200 × 20, spacing 8; slider 20 high,
  handle 8; checkbox spacing 4 / box padding 8; `SCROLLBAR_WIDTH` 6 (min thumb 32); tooltip padding 3,
  `MOUSE_OFFSET` 12, `MARGIN` 9, `MAX_WIDTH` 170; toast 160 × 32, 5 slots; header/footer 33, content
  top margin 30; container 176 × 166 on a 256² sheet; `Font.lineHeight` 9; `EditBox` text 0xFFE0E0E0.
- **Colors unchanged:** every `CommonColors` constant (`GRAY 0xFF808080`, `DARK_GRAY 0xFF404040`,
  `LIGHT_GRAY 0xFFA0A0A0`, `LIGHTER_GRAY 0xFFBABABA`, `SOFT_RED 0xFFDF5050`, `SOFT_YELLOW 0xFFFFFF55`,
  `TEXT_GRAY 0xFFE0E0E0`, …) and the tooltip colors.
- **Sprites and nine-slice values unchanged** for button, slider, slider handle, text field, scroller,
  tab, tooltip background/frame, slot highlight, toasts and popup background; sprite churn is limited
  to vanilla Realms/Friends/pause-menu art that a mod does not reuse.
- **Fonts byte-identical**; **no new accessibility options** for contrast, text background, blur or
  GUI scale in 26.3 or 26.4-snapshot-8.

What *did* change visually is per era: the tooltip first-line gap (26.3), the enforced 320 × 240
minimum window (26.3), and the input-mode-aware highlight plus keyboard-focusable slots (26.4 preview).

---

## 1. The non-negotiable constraints

Break any of these and the UI reads as "not Minecraft" no matter how good the art is.

| Constraint | Rule | Why |
|---|---|---|
| **Pixel grid** | Every edge lands on an integer GUI pixel. No sub-pixel positioning. | GUI scale is an **integer** multiplier. A half-pixel at scale 1 is a visible 2px seam at scale 4. |
| **1× pixel art** | Author GUI textures at 1 texture pixel = 1 GUI unit. Never author at 2×/4× and downscale. | The GUI atlas has **no mipmaps** and samples nearest-neighbour. A 2× texture in a 1× rect drops every other row: aliased, not smooth. See `references/topics/fonts-scale-l10n.md` §6. |
| **No anti-aliasing** | Hard edges only. Pencil / fill / eraser, no soft brush, no blur, no drop-shadow filter. | Mojang's own style guide restricts the toolset to exactly that. Noise "adds no information to the texture." |
| **No gradients** | 2–4 flat tones per surface; ramps step, they don't blend. | The two exceptions in vanilla (tooltip border, screen dim) are 1px lines and full-screen washes, not surface shading. |
| **No rounded corners** | Square, or beveled by exactly 1px. | Vanilla has zero rounded corners in container UI. A 4px radius is instantly foreign. |
| **No mixels** | Never mix texture densities inside one screen. | A 16px item icon beside a 32px-detail custom icon is the same crime at UI scale. |

## 2. The bevel rule: the one thing people get wrong

A **raised** element is light on the **top-left**, dark on the **bottom-right**.
A **recessed** element (slot, text field, progress track, well) is exactly **inverted**.

This single inversion is how a Minecraft player knows, without a label, whether a rectangle is a
button or a hole. Lighting comes from the top-left, matching item textures. **If your custom widget's
bevel direction is wrong, everything else you do is wasted.**

The conventional panel palette (★★, derived from vanilla art, not from a source constant):

| Role | Hex | Use |
|---|---|---|
| Panel highlight | `#FFFFFF` | 1px top + left edge of a raised panel |
| Panel face | `#C6C6C6` | body of a container background |
| Panel shadow | `#555555` | 1px bottom + right edge of a raised panel |
| Slot well / recessed face | `#8B8B8B` | inside of a slot, recessed groove |
| Deep shadow / outline | `#373737` | outer 1px border, recessed top-left bevel |
| Near-black | `#212121` | deepest outline |

## 3. Source-verified color constants ★★★

Read out of decompiled vanilla. Prefer them over any palette guide. Write each as the 8-digit
`0xAARRGGBB` in the third column.

| Purpose | Source int | ARGB to write | Where |
|---|---|---|---|
| Container label text | `4210752` (`0x404040`) | **`0xFF404040`**, `dropShadow = false` | `AbstractContainerScreen#renderLabels` |
| Widget text, enabled | `16777215` (`0xFFFFFF`) | `0xFFFFFFFF` | `AbstractButton` |
| Widget text, disabled | `10526880` (`0xA0A0A0`) | **`0xFFA0A0A0`** | `AbstractButton` |
| Slot hover highlight (flat fill before 1.21.2; sprites after) | `-2130706433` | **`0x80FFFFFF`** | `AbstractContainerScreen` |
| Tooltip background | `-267386864` | **`0xF0100010`** | `TooltipRenderUtil.BACKGROUND_COLOR` |
| Tooltip border, top | `1347420415` | **`0x505000FF`** | `START_Y_BORDER_COLOR` |
| Tooltip border, bottom | `1344798847` | **`0x5028007F`** | `END_Y_BORDER_COLOR` |
| In-game screen dim, top | `-1072689136` | **`0xC0101010`** | `Screen#renderInGameBackground` |
| In-game screen dim, bottom | `-804253680` | **`0xD0101010`** | same `fillGradient` |
| List row selected, focused | `-1` | `0xFFFFFFFF` | `AbstractSelectionList` |
| List row selected, unfocused | `-8355712` | `0xFF808080` | same |
| List row selected, fill | `-16777216` | `0xFF000000` | `renderSelection` |

> **House rule:** write every UI color literal as 8-digit `0xAARRGGBB` on **every** band. From 1.21.6
> a color without alpha renders *nothing* (silently), and 26.1 is strict. Writing `0xFF404040`
> everywhere makes one source file correct on every band this skill covers (1.20.1 through
> 26.4-snapshot-8).

### The two text modes

| Mode | Where vanilla uses it | When you use it |
|---|---|---|
| **Shadowed white** `0xFFFFFFFF` + shadow | HUD, tooltips, buttons, chat: anything over the **world** | Any text over a background you don't control |
| **Flat dark gray** `0xFF404040`, no shadow | container-screen labels: the title, "Inventory" | Any text on your own light panel |

Getting this backwards (shadowed white on a light panel) is the most common "this GUI looks wrong"
symptom, *and* a contrast failure (white on `#C6C6C6` is ≈1.4:1, far under the 4.5:1 floor).

## 4. Color restraint

Vanilla's chroma budget is tiny, and color in vanilla is almost always **redundant**: the heart is red
*and* heart-shaped; the advancement frame is a different **shape** per tier, not just a tint.

**Budget yourself one accent hue for the whole mod**, used only for state and identity, never
decoration. Create uses brass/copper; Botania a green-to-pink flower spectrum; AE2 the terminal's
cable color. One idea, applied consistently.

---

## 5. Container screens: the numbers ★★★

From decompiled `AbstractContainerScreen` and `InventoryMenu`.

| Field | Default | Note |
|---|---|---|
| `imageWidth` | **176** | `DEFAULT_IMAGE_WIDTH` (named from 26.1, when the fields also became final and constructor-supplied: `references/eras/26.1-gui.md`) |
| `imageHeight` | **166** | `DEFAULT_IMAGE_HEIGHT` |
| `leftPos` | `(width - imageWidth) / 2` | set in `init()` |
| `topPos` | `(height - imageHeight) / 2` | |
| `titleLabelX` / `titleLabelY` | **8** / **6** | |
| `inventoryLabelX` | **8** | |
| `inventoryLabelY` | **`imageHeight - 94`** → 72 at 166 | **computed in the ctor from the default 166**: if you set `imageHeight` afterwards you must recompute this yourself |

The labels method runs inside a pose already translated by `(leftPos, topPos)`. **Do not add them again.**

### Player-inventory slot geometry (from `InventoryMenu`)

```text era=all
3×9 main inventory   slot index col + (row + 1) * 9  at (8 + col * 18, 84 + row * 18)
hotbar               slot index i                    at (8 + i * 18, 142)
armor column         4 slots                         at (8, 8 + i * 18)
2×2 crafting grid    craftInput slot j + i * 2                       at (98 + j * 18, 18 + i * 18)
crafting result                                      at (154, 28)
offhand              slot index 40                   at (77, 62)
```

| Constant | Value |
|---|---|
| Slot pitch | **18** |
| Slot item area | **16 × 16** (frame is 1px on each side; `slot.x/y` is the **item** top-left, frame at `x−1,y−1`) |
| Main-inventory origin | `x = 8`, `y = 84` in a 166-tall GUI |
| Hotbar row | `y = 142` |
| Gap main-inv → hotbar | **22** (one 18px row + 4) |
| Generic, GUI of height `H` | main rows at `H − 82`, hotbar at `H − 24` ★★ derived |

Slot render seed is `slot.x + slot.y * imageWidth`. The 26.4 preview draws each slot with a
`SlotWidget` of the same geometry and adds keyboard focus (`references/eras/26.4-preview-draw.md`,
`references/topics/containers.md`).

## 6. Buttons and widgets ★★★

```java era=all
public static final int SMALL_WIDTH    = 120;
public static final int DEFAULT_WIDTH  = 150;   // builder default
public static final int DEFAULT_HEIGHT = 20;    // builder default
```
The 200-wide menu width is vanilla's convention on every band; it is a named constant
(`BIG_WIDTH`, with `DEFAULT_SPACING = 8`) only from 1.20.5.

| State | Text color | Art |
|---|---|---|
| Disabled (`!active`) | `0xFFA0A0A0` | disabled sprite / sheet row (per era) |
| Idle | `0xFFFFFFFF` | idle sprite / sheet row |
| Hovered **or focused** | `0xFFFFFFFF` | highlighted sprite / sheet row |

> **There is no separate focus sprite in vanilla.** Hover and keyboard focus share one texture
> (before the 26.4 preview, the same widget can show both at once). Focus is otherwise communicated
> by the narrator and, in some subclasses, a focus border. If your UI must be keyboard-navigable and
> legible (it must: see `references/core/accessibility.md`), **add a distinct focus ring yourself.** The 26.4
> preview's `isHighlighted()` input-mode rule is in `references/eras/26.4-preview-draw.md`; match it there.

### Text placement inside a widget

```java era=all
int j = (startY + endY - 9) / 2 + 1;   // baseline-top y
```
For a 20px-tall button: `j = 6`. **Text top sits 6px below the widget top.** Buttons draw *with*
shadow. Default horizontal margin is 2. **Over-long labels marquee-scroll, they do not ellipsize**:
`AbstractWidget#renderScrollingString` is `protected static`, so you can call it directly.

| Widget | Facts |
|---|---|
| Slider | handle **8px** wide, inset 4px; sprites `widget/slider{,_highlighted}`, `widget/slider_handle{,_highlighted}` (1.20.2+) |
| Text field | nine-slice, border 1; `widget/text_field{,_highlighted}` |
| Scrollbar | **6px** wide; `widget/scroller`, `widget/scroller_background` |
| List selection | outline `0xFFFFFFFF` focused / `0xFF808080` not; inner `0xFF000000`; extends 2px above and below the row |
| Header/footer band | `HeaderAndFooterLayout.DEFAULT_HEADER_AND_FOOTER_HEIGHT = 33`; `MAGIC_PADDING = 13`; content top margin **30** (accessor per era) |

## 7. Spacing conventions ★★★

| Convention | Value |
|---|---|
| Main-menu button block | `x = width/2 − 100`, 200 × 20 |
| Main-menu first button y | **`height / 4 + 48`** |
| Main-menu vertical pitch | **24** (20 button + **4** gap) |
| Title-screen bottom row | two 98-wide buttons at `width/2 − 100` and `width/2 + 2` → **4px gutter** |
| Two-button confirm row | `width/2 − 155` and `width/2 + 5`, 150 × 20 each → **10px gutter**, 310 total |
| Options list row | content width **310**, row height **25** |
| Options two-column grid | `WIDGET_X_SPACING = 160`, first column at `width/2 − 155`, widgets 150 wide |
| Confirm-screen title bottom margin | **20** |

**The real vanilla grid:** 20px control height, **4px** inter-control gap in vertical stacks,
**8–10px** gutters in horizontal pairs, canonical widths **120 / 150 / 200 / 310**, everything centred
on `width/2`. The commonly-cited "4/8px grid" is accurate; 18 (slot pitch) and 20 (button) are the two
odd ones out.

## 8. Layering

How you put one thing above another changed at 1.21.6: before it, a Z translate (item 150, item
overlay 200, tooltip 400); from it, no Z at all, only strata and submission order. Use the era card
for the numbers and idiom, and `references/topics/gui-render-state.md` for the strata model.

## 9. Text metrics ★★★

| Fact | Value |
|---|---|
| `Font.lineHeight` | **9** (`public final int lineHeight = 9`) |
| Wrapped-text height | `9 × lines`, no extra leading |
| Drop shadow offset, default font | **+1 px right, +1 px down** |
| Drop shadow offset, unihex/uniform | **0.5 px** |
| Shadow color | RGB × **0.25** |
| Character widths | **variable, not monospace** |
| Built-in letter spacing | **+1 px** baked into every bitmap glyph's advance |
| Space advance | **4 px** |
| Uniform (unihex) advance | `width/2 + 1`: **half-pixel** |

**Measure, never assume.** `Font#width(...)`; trim with `plainSubstrByWidth` / `trimToWidth`; wrap with
`Font#split(text, maxWidth)` or the era's word-wrap draw call (its name and return value are per era).
For rough capacity planning only, assume **~6 px/char** in the default font (★).

## 10. Tooltip box geometry ★★★

```text era=all
box        = text bounds grown by 3 px padding on every side
lip        = + a 1 px background lip on each of the four sides (4 px text → outer edge)
border     = 1 px vertical-gradient border, top 0x505000FF → bottom 0x5028007F
background = 0xF0100010
```
The gap under the first line differs by era (always 2 px before 26.3; item tooltips only from 26.3).

## 11. Match vanilla, or brand? The actual argument

Three legitimate positions. **Pick one per mod and never mix them within a screen.**

**A. Vanilla-identical.** Reuse vanilla widget sprites and container conventions verbatim; your
screen is a chest with different slot semantics.
*Right when:* the mod is small, utility-flavored, or destined for kitchen-sink packs.
*Cost:* zero recognition. *Benefit:* **free correctness**: resource packs that retexture vanilla GUI
retexture yours too, **including the built-in High Contrast pack** and its community extensions. That
is a real accessibility argument and it is badly underrated.

**B. Vanilla-grammar, mod-vocabulary.** Same bevels, same 18px slot pitch, same 9px type, same
flatness, with your own palette and frame motif. *This is the default correct answer for a flagship
mod.* Create does it (brass/copper, coherent enough that fans ship packs converting *vanilla* to it);
Mekanism does it (dark industrial panels, a fixed vertical energy meter on the right, side-config
button always upper-left on **every** machine).

**C. Diegetic: no GUI at all.** Put the interface in the world. Botania is the extreme case: mana
beams arc visibly between spreaders and pools; automation is droppers and timing, not screens.
Immersive Engineering does it at industrial scale (hanging powerlines, a 5×3×3 crusher with rotating
wheels). Create's Engineer's Goggles are the hybrid: a *contextual* overlay showing rotation direction
by particle motion and speed by color.

Diegetic is the most Minecraft-native answer and the highest-skill one. It fails hardest when the
information genuinely is numeric ("how much RF is buffered?"), and its known trap is smuggling the
clutter back in as floating world labels. **Use it for relations and flow; use a screen for values and
configuration.**

### Where deviating from vanilla is *right*

- **Density-driven layouts.** A storage terminal genuinely needs more than 176px. Refined Storage lets
  the Grid stretch with a `maxRowsStretch` cap; AE2 does not, and has an open accessibility complaint
  about GUI scale 4 as a result. Stretching is not a style violation: it's the correct deviation.
- **Reading surfaces.** Guidebooks legitimately use a parchment two-page frame; they're a different
  kind of object.
- **Animated teaching surfaces.** Create's Ponder renders a live 3D scene in a screen. Nothing in
  vanilla looks like it. It's right anyway, because it does something vanilla never attempts.

---

## 12. The smallest canvas ★★★

The GUI scale is an integer computed from physical framebuffer pixels with a **320 × 240** floor
(byte-identical algorithm 26.2 → 26.4-snapshot-8; full algorithm in `references/topics/fonts-scale-l10n.md` §5).

- **Your smallest canvas is 320 × 240 GUI pixels.** A 176 × 166 container fits; a 310-wide options
  row fits with 5 px to spare. Anything wider must scroll, stretch or wrap (see `references/core/accessibility.md`).
- **Do not scale by pixel density.** Density is already folded into the framebuffer and the integer
  GUI scale; multiplying by `Window#getPixelDensity()` double-scales your UI on Retina/HiDPI (the 26.3 `getPixelDensity()`
  rule is in `references/eras/26.3-platform.md`).
- HiDPI screens get a higher *auto* scale.
- From 26.3 (SDL3) the window itself enforces `Window.MIN_WINDOW_WIDTH/HEIGHT = 320 × 240`; before
  that there was no minimum window, only the per-scale-step reference.

---

## Quick-reference card

```text era=mixed
Container:  176×166 on a 256×256 sheet · leftPos=(w-176)/2 · topPos=(h-166)/2
Labels:     title (8,6) 0xFF404040 no-shadow · inv label (8, imageHeight-94) same
Slots:      pitch 18 · item 16×16 · 1px frame · main inv (8, H-82) · hotbar (8, H-24)
Buttons:    200×20 menu / 150×20 options / 120×20 small · text top = y+6, shadowed
            idle 0xFFFFFFFF · disabled 0xFFA0A0A0 · hover == focus (no separate sprite!)
Menu:       first button y = height/4 + 48 · pitch 24 · x = width/2 - 100
Confirm:    x = w/2-155 and w/2+5 · 150×20 each · gutter 10
Colors:     tooltip bg F0100010 · border 505000FF→5028007F · pad 3 + 1px lip
            slot hover 80FFFFFF · in-game dim C0101010→D0101010
Tooltip:    title gap 2px: always ≤26.2 · item tooltips only 26.3+
Z:          item 150 · item overlay 200 · tooltip 400      (≤1.21.5 ONLY; strata from 1.21.6)
Text:       lineHeight 9 · shadow +1px (unihex +0.5) · space 4 · advance = glyph+1
Bevel:      raised = light TL / dark BR · recessed = inverted
Canvas:     min 320×240 GUI px · integer GUI scale · never × pixelDensity (26.3+ getPixelDensity)
Highlight:  hover == focus ≤26.3 · 26.4 preview: follows last input type
```

## Could not verify

1. **The panel palette in §2** is derived from vanilla art, not a source constant (★★).
2. **Runtime appearance** was not rendered for the 26.3/26.4 refresh; the era cards list the
   specific unrendered items.
