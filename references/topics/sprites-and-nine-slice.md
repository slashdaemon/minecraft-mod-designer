# GUI sprites and nine-slice

How the GUI sprite atlas works (1.20.2+), the `.mcmeta` `gui` schema, exactly how Minecraft
nine-slices, and the authoring mistakes that break it. The draw call for your version, the 1.20.1
sheet-texture fallback, atlas padding and sprite churn per release are in the
`references/eras/<era>-draw.md` card for your version.

Confidence: ★★★ decompiled vanilla / primary Mojang artifact · ★★ corroborated secondary · ★ inference.
Sprites, nine-slice values and the atlas source are unchanged 26.2 → 26.3 → 26.4-snapshot-8 ★★★
(jar `.mcmeta` diff).

Contents: 1 layout on disk · 2 the `gui` `.mcmeta` schema · 3 vanilla values · 4 `atlases/gui.json` ·
5 atlas facts · 6 sprites vs raw blits · 7 nine-slice math · 8 authoring mistakes · 9 border values

---

## 1. Layout on disk (1.20.2+)

```text era=1.20.2+
assets/<ns>/
├── atlases/gui.json                 # usually unnecessary (§4)
└── textures/gui/
    ├── sprites/                     # → stitched into the gui atlas
    │   ├── widget/button.png  +  widget/button.png.mcmeta
    │   ├── container/… hud/… icon/… toast/…
    │   └── tooltip/background.png(.mcmeta)
    ├── container/inventory.png      # NOT a sprite: plain 256×256 blit target
    └── menu_background.png          # NOT a sprite: tiled 32×32
```

A sprite's **id** is its path under `textures/gui/sprites/` minus `.png`:
`widget/button.png` → `minecraft:widget/button`.

## 2. The `gui` `.mcmeta` schema ★★★

```jsonc era=1.20.2+
{
  "gui": {
    "scaling": {
      "type": "nine_slice",       // "stretch" (default) | "tile" | "nine_slice"
      "width":  200,              // REQUIRED for tile + nine_slice; ≥1; keep == real PNG size
      "height": 20,
      "border": 3                 // nine_slice only: positive int, OR the 4-field object
      // "border": { "left": 1, "top": 1, "right": 1, "bottom": 1 },   // 0 allowed here
    }
  }
}
```

From 1.21.2, `nine_slice` also accepts `stretch_inner` (default `false`), which makes edges and
centre stretch instead of tile:

```jsonc era=1.21.2+
{ "gui": { "scaling": { "type": "nine_slice", "width": 100, "height": 100, "border": 10, "stretch_inner": true } } }
```

Codec facts from `net.minecraft.client.renderer.texture.SpriteScaling`:

- `width`/`height` are `POSITIVE_INT` → **must be ≥ 1**.
- Uniform `border` is `POSITIVE_INT` (**≥ 1**); the four-field object form is `NONNEGATIVE_INT`
  (**0 allowed**). So `"border": 0` is a load error but `{"left":0,…}` is legal.
- Load-time validation, verbatim error strings:
  - `Nine-sliced texture has no horizontal center slice: <left> + <right> >= <width>`
  - `Nine-sliced texture has no vertical center slice: <top> + <bottom> >= <height>`
- No `.mcmeta` at all ⇒ `stretch`.

The **4/5-arg** `blitSprite` forms honour the sprite's `scaling`. The **9/10-arg** sub-region forms
**ignore scaling**: vanilla falls back to a plain stretch draw for non-stretch sprites in that path. ★★★

## 3. Real vanilla values ★★★

| Sprite | w | h | border |
|---|---|---|---|
| `widget/button` (+ `_disabled`, `_highlighted`) | 200 | 20 | **3** |
| `widget/slider`, `widget/slider_highlighted` | 200 | 20 | 1 |
| `widget/text_field`, `_highlighted` | 200 | 20 | 1 |
| `tooltip/background` | 100 | 100 | 9 |
| `container/bundle/bundle_progressbar_fill` | 6 | 6 | 2 |
| `widget/slider_handle` | 8 | 20 | {2,2,2,3} |
| `widget/scroller` | 6 | 32 | 1 |
| `widget/tab` | 130 | 24 | {2,2,2,0} |
| `tooltip/frame` | 100 | 100 | 10, `stretch_inner` (1.21.2+) |
| slot highlight (`SLOT_HIGHLIGHT_BACK/FRONT_SPRITE`, 1.21.2+) | 24 | 24 | 4 |
| `toast/system` | 160 | 64 | {17,30,4,4} |
| `popup/background` | 236 | 34 | 6 |

Vanilla-only sprite additions and removals per release (Realms, Friends, pause menu) are listed in
the era cards; don't build on them.

## 4. `atlases/gui.json`: you almost certainly don't need one ★★★

Vanilla, verbatim:

```json era=1.20.2+
{ "sources": [ { "type": "minecraft:directory", "prefix": "", "source": "gui/sprites" } ] }
```

Because `source` is `gui/sprites` and `prefix` is empty, **every namespace's**
`textures/gui/sprites/**` is swept in automatically. Dropping PNGs under
`assets/<modid>/textures/gui/sprites/` is enough: nine-slice, atlas stitching and per-sprite
resource-pack overridability all come free. Mod-jar sprites participate exactly like resource-pack
sprites.

The escape hatch, if you want to keep a legacy sheet on disk but expose named sub-regions:

```json era=1.20.2+
{ "sources": [{
    "type": "minecraft:unstitch",
    "resource": "mymod:gui/legacy_widgets",
    "divisor_x": 256, "divisor_y": 256,
    "regions": [ { "sprite": "mymod:widget/panel", "x": 0, "y": 0, "width": 64, "height": 64 } ]
}]}
```

Other source types: `minecraft:directory`, `minecraft:single`, `minecraft:filter`,
`minecraft:paletted_permutations`.

## 5. Atlas facts ★★★

| Property | Value |
|---|---|
| Dumped name | `gui.png-atlas` (via `-Dminecraft.dumpAtlas`) |
| Typical size | 1024 × 512 |
| Mipmapping | **No** |
| Padding between sprites | per era (none before 1.21.11, 1 px after): never sample outside the declared rect |
| Nine-slice `border ≥ 230` | integer overflow → samples unrelated atlas regions |
| Hot reload | F3+T re-stitches the gui atlas (26.4 snapshot regression: see `references/eras/26.4-preview-draw.md`) |

## 6. Sprites vs raw blits ★★

> **Practical rule:** *container backgrounds are still raw blits; chrome and widgets are sprites.*
> A modded container screen on 1.20.2+ still ships a 256×256 `textures/gui/container/foo.png` and
> calls `blit`, exactly as on 1.20.1.

**Stayed as single PNGs:** everything in `textures/gui/container/*.png` (anvil, beacon, furnace,
**inventory**, generic_54, hopper, loom, smithing, stonecutter, villager, …), sign edit backgrounds,
advancement background tiles, `title/*` panoramas + logo, `menu_background.png`,
`menu_list_background.png`, `book.png`, `demo_background.png`. The list of sheets that became sprites
at 1.20.2, and what a 1.20.1 modder does instead (one 256×256 sheet, hand UV math,
`blitNineSliced`), is in `references/eras/1.20.1-draw.md` and `references/eras/1.20.2-1.20.4-draw.md`.

---

## 7. Nine-slice math ★★★

Let `SW,SH` = declared size; `L,T,R,B` = border sides; `W,H` = requested draw size.

1. `W == SW && H == SH` → single 1:1 draw, no slicing.
2. `H == SH` → left cap `L×H`, **tiled** middle `(W−L−R)×H`, right cap `R×H`.
3. `W == SW` → top cap `W×T`, **tiled** middle `W×(H−T−B)`, bottom cap `W×B`.
4. Both differ → 4 corners 1:1, 4 edges **tiled** along their axis, center **tiled** both ways.

> **The edges and the center TILE, they do not stretch**, unlike CSS `border-image`, which stretches
> by default. This is the single most common authoring surprise. `stretch_inner: true` (1.21.2+)
> flips edges+center to stretch.

The tiler walks in `tileWidth`/`tileHeight` steps and **clips the final partial tile**
(`min(tile, remaining)`), so a non-multiple size cuts the last tile rather than squashing it.

## 8. Authoring mistakes, ranked by frequency

| Mistake | Symptom | Fix |
|---|---|---|
| Assuming edges stretch | repeating/stuttering seams when scaled | design edges as **tileable**, or `stretch_inner: true` (1.21.2+) |
| `width`/`height` ≠ real PNG size | wrong sub-rect; neighbouring atlas art bleeds in | keep them equal to the PNG's pixel size |
| `left + right >= width` | pack fails to load | leave ≥1px of centre on each axis |
| `"border": 0` | codec error | use the four-field object form |
| Drawing smaller than `L+R` / `T+B` | corners overlap and clip | enforce a widget minimum size in code |
| `border ≥ 230` | random atlas garbage | keep borders ≤ ~16 |
| Gradient/AA in the tiled centre | visible tiling banding | centre must be flat or a perfect tile |
| Nine-slice on a fixed-size icon | wasted atlas, added risk | use `stretch` / no `.mcmeta` |

## 9. Border values that work

| Element | Size | Border |
|---|---|---|
| Vanilla button | 200×20 | **3** (1px outline + 2px bevel) |
| Slider / text field | 200×20 | **1** |
| Tooltip background | 100×100 | **9** |
| **Mod panel** | 24×24 or 32×32 | **4–6** |
| **Mod inset / well** | 16×16 | **3** (matches vanilla slot depth) |
| **Mod button** | 200×20 | **3** (copy vanilla) |

Rule of thumb: **border = outline px + bevel px, and `2·border + 2 ≤ min(width, height)`.**

Texture authoring rules (1×, no mipmaps, straight alpha, why HD GUI art looks wrong) are in
`references/topics/fonts-scale-l10n.md` §5. Visual grammar (bevels, palette) is in `references/core/design-language.md`.
