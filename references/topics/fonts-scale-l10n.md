# Fonts, GUI scale, texture authoring, pack metadata and localization

Version-neutral rules for fonts and icon fonts, Force Unicode, the GUI-scale algorithm and how to
design for every scale, GUI texture authoring, `pack.mcmeta`, and localization. The per-era values
(`pack_format` numbers, the font `filter` and `withFont` changes, window/scale API changes, the
26.3 SDL3 minimum window, keybind-category lang keys) are in the `references/eras/<era>-platform.md` card for your version; the `resize`
override is in `references/eras/<era>-gui.md`.

Confidence: ★★★ decompiled vanilla / primary Mojang artifact · ★★ corroborated secondary · ★ inference.
`assets/minecraft/font/**` and `textures/font/**` are byte-identical on 26.2, 26.3 and
26.4-snapshot-8 ★★★, and `Window#calculateScale` is byte-identical 26.2 → 26.4-snapshot-8 ★★★.

Contents: 1 fonts · 2 custom icon fonts · 3 `default` vs `uniform` · 4 RTL · 5 GUI scale ·
6 texture authoring · 7 `pack.mcmeta` · 8 localization · 9 could not verify

---

## 1. Fonts ★★★

```text era=all
assets/<ns>/font/<name>.json         # { "providers": [ … ] }
assets/<ns>/textures/font/<x>.png    # bitmap sheets
assets/<ns>/font/<x>.zip             # unihex .hex archives
```

`minecraft:default` = the UI font. `minecraft:uniform` = fallback / Force-Unicode font.
`minecraft:alt` = Standard Galactic Alphabet. `minecraft:illageralt` = command-only.

```json era=all
// vanilla default.json
{ "providers": [
  { "type": "reference", "id": "minecraft:include/space"   },
  { "type": "reference", "id": "minecraft:include/default" },
  { "type": "reference", "id": "minecraft:include/unifont" }
]}
```

### Provider types ★★★

**`bitmap`**
```json era=all
{ "type": "bitmap", "file": "mymod:font/icons.png",
  "height": 8,       // OPTIONAL, default 8: the RENDERED px height
  "ascent": 7,       // REQUIRED: px above baseline; error if ascent > height
  "chars": [ "", "\u0000" ] }
```
The PNG is cut into an even grid (`cellW = imgW / rowLength`); non-divisible sizes are a load error.
`height` is the *drawn* height and the glyph is scaled by `height / cellH`. **This is the correct
way to ship crisp HD glyphs**: `height: 8` on a 16×16 cell renders a 2× source at 1× size.
Advance = `(int)(0.5 + measuredWidth × scale) + 1`; trailing transparent columns are trimmed.
`\u0000` marks an unused cell.

**`space`**: pure advance table, draws nothing. **Negative advances are legal**, which is the
standard trick for backing the cursor up so a bitmap glyph can be layered over text.
```json era=all
{ "type": "space", "advances": { " ": 4, "‌": 0, "": -1 } }
```

**`ttf`**: `file`, `size` (em divisor), `oversample`, `shift: [x,y]`, `skip`. Kerning and ligatures
are stripped on load. `.otf` accepted. ★★

**`unihex`**: `hex_file` (a ZIP of GNU Unifont `.hex`), `size_overrides` (force a codepoint range to
fixed `left`/`right` columns instead of auto-trimming).

**`reference`**: splices another font definition's providers in; loads once even if referenced twice.

**`filter`**: an optional per-provider client-option gate; it exists from 1.20.5 (see the era card).

**`legacy_unicode`**: removed as a provider in 23w17a / 1.20, so it does not exist anywhere in this
skill's range.

## 2. Custom icon fonts: a genuinely good UI technique ★★

The pattern used by *Icons*, *Symbol Chat* and most modern packs:

1. Draw icons into a PNG grid at 1× (8×8 or 9×9 cells), or 2× with a matching `height`.
2. Assign **Private Use Area** codepoints (`U+E000`–`U+F8FF`).
3. Ship `assets/<modid>/font/icons.json` with a `bitmap` provider + a `space` provider for kerning.
4. Render it by styling a component with your font id:
```java era=1.21-1.21.10
static final ResourceLocation ICON_FONT = ResourceLocation.fromNamespaceAndPath("mymod", "icons");
Component icon = Component.literal("").withStyle(s -> s.withFont(ICON_FONT));
Component label = Component.empty().append(icon).append(" ")
                           .append(Component.translatable("gui.mymod.power"));
```
   From 26.1, `withFont` takes a `FontDescription` instead of the id (era card).
5. Or add the provider to `minecraft:default` and icons work **inside translation strings with zero
   Java**: `"gui.mymod.power": " Power"`.

Gotchas ★:
- PUA codepoints collide between mods: pick a distinct block and document it.
- Icons are invisible to anything that re-styles the component (chat filters, some HUD mods).
- `Component#getString()` leaks PUA squares into logs and command output.
- **Never use a real Unicode glyph as an icon** (`⚡`, `❤`, `⛏`): the narrator reads it as "high
  voltage sign" / "heavy black heart", and it renders differently under Force Unicode. See
  `references/core/accessibility.md`.

## 3. `default` vs `uniform`, and why Force Unicode breaks layouts ★★★

| | `default` (Mojangles) | `uniform` (GNU Unifont) |
|---|---|---|
| Source | `ascii.png` (ascent 7), `accented.png` (height 12, ascent 10), `nonlatin_european.png` (ascent 7) | `unifont.zip` / `unifont_jp.zip` |
| Advance | variable, `measured + 1` | `width/2 + 1`: **half-pixel** |
| Shadow / bold offset | 1.0 px | **0.5 px** |
| Coverage | Latin + Greek/Cyrillic/Hebrew/Armenian/Georgian | full BMP |

Why it breaks layouts:
- Half-integer advances mean a string measured at scale 1 renders at a **different pixel width**:
  every hand-tuned `x` offset drifts.
- Uniform is generally **wider** for Latin, so labels that just fit will overflow.
- **`Window#calculateScale` rounds the GUI scale UP to the next even number** when Force Unicode is
  on: `if (forceUnicodeFont && i % 2 != 0) i++;`. Scale 1→2, scale 3→4. The bump happens *after* the
  ≥320×240 loop, so it can push the logical viewport **below** the design floor: at 1280×720, auto
  gives 3 → bumped to 4 → logical **320×180**. Screens assuming 240 rows clip.

**Design rule:** measure with `font.width(...)` at draw time, never with a constant; size containers
from the measurement; test with Force Unicode ON at scale 2 and 4.

## 4. RTL / bidi ★★★

`Font#isBidirectional()` reflects the active `Language`. `Language#getVisualOrder(...)` runs bidi +
Arabic shaping and produces `FormattedCharSequence`s.

> **`Component` order ≠ glyph order.** Anything that measures or slices must operate on
> `FormattedCharSequence`, not on the raw `String`. `Font#split` already reorders.
> Right-aligning by `x - font.width(s)` is safe; slicing a `String` by index is not.

---

## 5. GUI scale ★★★

### 5.1 The algorithm (verbatim, `Window#calculateScale`)

```java era=all
public int calculateScale(int guiScale, boolean forceUnicodeFont) {
    int i = 1;
    while (i != guiScale
        && i < this.framebufferWidth && i < this.framebufferHeight
        && this.framebufferWidth  / (i + 1) >= 320
        && this.framebufferHeight / (i + 1) >= 240) { i++; }
    if (forceUnicodeFont && i % 2 != 0) i++;
    return i;
}
```

- `guiScale == 0` is **Auto** → the loop runs to the cap.
- Closed form for Auto: **`max(1, min(⌊w/320⌋, ⌊h/240⌋))`**.
- Scale *n* needs at least **320n × 240n** framebuffer pixels, else it silently clamps down.
- The framebuffer is in physical pixels on every band (GLFW, then SDL3 from 26.3), so HiDPI/Retina
  screens get a larger *auto* scale. Don't compute from window units (`getScreenWidth()`) when you
  meant framebuffer pixels: Mojang `Window#getWidth()`, which older Yarn-named guides call
  `getFramebufferWidth()` (name mapping ★).

```java era=all
// logical size is CEIL, not floor
this.guiScaledWidth  = ceil(framebufferWidth  / scale);
this.guiScaledHeight = ceil(framebufferHeight / scale);
```
**Never assume `guiWidth() * scale == framebufferWidth`**: the rightmost logical column and bottom row
can be partially off-screen. Mouse → GUI coordinates is `x * guiScaledWidth / screenWidth` on every band.

### 5.2 Scale table

| Framebuffer | Auto | Logical | Max selectable |
|---|---|---|---|
| 854 × 480 (MC default window) | 2 | 427 × 240 | 2 |
| 1280 × 720 | **3** | 427 × 240 | **3**: scale 4 clamps to 3 |
| 1366 × 768 | 3 | 456 × 256 | 3 |
| 1920 × 1080 | **4** | 480 × 270 | 4 |
| 2560 × 1440 | 6 | 427 × 240 | 6 |
| 3440 × 1440 (ultrawide) | 6 | 574 × 240 | 6 |
| 3840 × 2160 | **9** | 427 × 240 | 9 |
| 3840 × 2160 at scale 1 | — | 3840 × 2160 | a 176px container is 4.6% of screen width |
| 1280 × 720 + Force Unicode | 3 → **4** | **320 × 180** | below the 240 design floor |

### 5.3 Stable size APIs

Unchanged 1.20.1 → 26.4-snapshot-8: `Window#getGuiScaledWidth()` / `getGuiScaledHeight()`,
`Window#getWidth()`/`getHeight()` (framebuffer px), `getScreenWidth()`/`getScreenHeight()`,
`Window#calculateScale(int maxScale, boolean enforceUnicode)`, `Screen#width` / `height`,
`init()`, `rebuildWidgets()`. `ScaledResolution` has not existed since 1.13. Type and name changes
(`getGuiScale` double → int, `getWindow()` → `handle()`, `guiWidth()`, `getPixelDensity()`, the
26.3 window minimum and fullscreen API) are per era.

Treat **320 × 240 logical** as the design floor on every band: it is the smallest viewport any
supported scale produces (Force Unicode can still push below it, §3).

### 5.4 Designing for every scale

1. Anchor to `width`/`height`, never to constants: `x = this.width / 2 - w / 2`.
2. Assume **320 × 240 logical** worst case. 176×166 fits; 176×220 does not.
3. Use integer arithmetic for centring: `(width - imageWidth) / 2` truncates, exactly like vanilla.
   Matching it keeps your art pixel-aligned with vanilla's.
4. Never blit at fractional coordinates: nearest sampling gives a torn edge.
5. Content that must grow → nine-slice panels + `LinearLayout`/`GridLayout`, not a fixed background PNG.
6. A resize re-runs `init()`: rebuild widgets; don't cache absolute positions across resizes. The
   `resize` override signature is per era (`references/eras/<era>-gui.md`).
7. **Test matrix:** scale 1 @ 4K · scale 2 @ 854×480 · scale 3 @ 1280×720 · scale 4 @ 1920×1080 ·
   Auto @ 2560×1440 · ultrawide · **each of those with Force Unicode ON**.

---

## 6. Texture authoring practicalities

| Topic | Rule |
|---|---|
| Power-of-two | **Not required** for sprites: the stitcher packs arbitrary sizes. Raw blit targets are 256×256 by convention because the short `blit` form assumes it. ★★★ |
| Mipmaps | The gui atlas does **not** mip. Don't author for it. ★★★ |
| Filtering | Nearest. `blur` defaults `false`; set it only for deliberately soft art via `<file>.png.mcmeta` `{"texture":{"blur":false,"clamp":false}}`. ★★★ |
| PNG format | 32-bit RGBA8. Author straight (**non-premultiplied**) alpha; export with "no premultiply". ★★ |
| Transparent pixels | Must still carry sane RGB matching their neighbours, or atlas operations pull black/white halos. ★ |
| Atlas bleeding | Never rely on sampling outside the declared rect (padding per era). ★★★ |
| Non-integer scale | GUI scale is always an integer, so nearest is exact and pixels stay crisp, **unless you scale in your own pose**. Avoid `pose().scale(1.5f, 1.5f)`. ★★★ |
| HiDPI | macOS Retina reports a 2× framebuffer; MC's scale math uses framebuffer pixels: compute from `getWidth()` (framebuffer; Yarn `getFramebufferWidth()`), not window units. ★★ |

### Source resolution: 1× vs "HD" ★★

**Author GUI art at 1×.** Why HD GUI packs look wrong:

1. GUI scale is an integer multiplier on the *logical* grid. A 2× texture drawn into a 1×-sized rect
   is downsampled **nearest-neighbour with no mipmaps**: it drops every other row/column. There is no
   `gui_scale`-aware LOD for GUI sprites.
2. The atlas has no mip chain, so there is no correctly-filtered smaller copy to fall back to.
3. Vanilla's layout constants (18 slot, 20 button, 9 line height, 6 scrollbar) are logical pixels. HD
   art has to land on those boundaries anyway, so the resolution buys nothing structural.
4. Nine-slice borders are in the sprite's declared space: a 4× sprite needs `border: 12` to look like
   vanilla's `3`, and the *tiled* edges then repeat at 4× the frequency.

**The one correct way to ship HD art** is a `bitmap` font provider with a large cell and a small
`height`: the font pipeline does the downscale properly. For sprites there is no equivalent.
If you must ship HD, do it as a **separate opt-in resource pack** at exactly 2× or 4× (never 3× or
1.5×), keeping 1× as the mod's built-in default.

---

## 7. `pack.mcmeta` and mod assets

The resource `pack_format` number for each release is in its era card. A version-spanning
resource pack declares a range and per-version overlays:

```json era=1.20.2+
{
  "pack": {
    "pack_format": 34,
    "supported_formats": { "min_inclusive": 18, "max_inclusive": 46 },
    "description": [{ "text": "My Mod GUI", "color": "gold" }]
  },
  "overlays": { "entries": [
    { "formats": { "min_inclusive": 42, "max_inclusive": 46 }, "directory": "post_1_21_2" }
  ]}
}
```
`supported_formats` accepts a bare int, a two-element array `[18, 46]`, or the object form.
`pack_format` stays required and must fall inside the range. Overlay directories sit beside the root
`assets/` and carry per-version variants. ★★

| | Mod jar | Resource pack |
|---|---|---|
| Location | `src/main/resources/assets/<modid>/…` | `<pack>/assets/<ns>/…` |
| `pack.mcmeta` | **required in the jar root** on NeoForge/Forge; Fabric synthesises one but ship it anyway | required |
| Version gating | loader-enforced; a mismatched number in a mod jar is generally tolerated | strict: wrong number ⇒ "Incompatible" |
| Load order | **below** user packs: any enabled pack overrides you | above mods, user-ordered |
| Atlas participation | **identical**: `textures/gui/sprites/**` in a mod jar is swept in by vanilla's `atlases/gui.json` | identical |
| `pack.png` | ignored (the loader uses the mod icon) | shown in the pack list |

---

## 8. Localization

### 8.1 File and fallback ★★★

`assets/<modid>/lang/en_us.json`: a **flat** JSON map, no nesting.
Fallback: selected language → `en_us` → **the raw key is displayed**. Always ship a complete `en_us.json`.

### 8.2 Key naming

**Enforced by the game** ★★★: `block.<modid>.<name>`, `item.`, `entity.`, `enchantment.`, `effect.`,
`biome.`, `attribute.`, `subtitles.`, `death.attack.<modid>.<id>`,
`advancements.<modid>.<path>.title`/`.description`, `stat.`.

**Conventional but expected by translators** ★:

| Kind | Key |
|---|---|
| Creative tab | `itemGroup.<modid>.<name>` |
| Key binding | `key.<modid>.<name>` |
| Key category | per era (the format changed at 1.21.9) |
| Screen / GUI strings | `gui.<modid>.<screen>.<element>` |
| Screen titles | `screen.<modid>.<name>` or `container.<modid>.<name>` |
| Tooltips | `tooltip.<modid>.<name>` or `<full item key>.desc` |
| Config | `config.<modid>.<path>`; NeoForge's config UI uses `<modid>.configuration.<path>`; Cloth uses `text.autoconfig.<modid>.option.<x>` |
| Mod description on NeoForge's mods screen | per era (26.2 overhaul, 26.3 fallback removal) |
| Commands / messages | `commands.<modid>.<cmd>.<result>`, `message.<modid>.<id>` |

**Reuse vanilla strings** for free translations in 100+ languages ★★: `gui.done`, `gui.cancel`,
`gui.back`, `gui.yes`, `gui.no`, `gui.ok`, `gui.proceed`, `gui.none`, `gui.toTitle`, `gui.all`,
`options.on`, `options.off`, `container.inventory`, `selectWorld.search`. Reuse the vanilla key
**categories** too (movement, inventory, gameplay, ui, misc) before inventing one.

### 8.3 Arguments: `%s` vs `%1$s` ★★

`Component.translatable(key, Object... args)` formats with `%s` semantics. **There is no `%d`/`%f`**:
non-`Component` args go through `toString()`.

- One argument → `%s` is fine.
- **Two or more → always positional (`%1$s`, `%2$s`).** `%s` consumes left-to-right and cannot be
  reordered; German and Japanese frequently need a different order, and a translator who reorders an
  `%s`-only string silently swaps the values. Positional args can also be **repeated**, which bare
  `%s` cannot.
- `%%` is a literal `%`. An index beyond the supplied args throws `TranslatableFormatException` **at
  resolve time on the client**: validate lang files in CI.

### 8.4 Pluralization ★★

Minecraft's lang format has **no ICU plural support**: no `{count, plural, …}`, no `_one`/`_other`.
Options, best first:

1. **Avoid grammatical number.** `"Items: %s"` not `"%s item(s)"`. This is what vanilla does almost
   everywhere.
2. Key per form, selected in Java: works for 2-form languages, breaks for Russian/Polish (3) and
   Arabic (6).
3. Full CLDR category selection in Java, with `.one`/`.few`/`.many`/`.other` keys and a `.other`
   fallback. Correct but heavyweight.
4. **Icon + `"×%s"`**: sidestep the noun entirely. The vanilla item-count pattern.

### 8.5 Overflow and truncation

Expansion budget ★★: **German ~30–40% longer than English; Russian ~20–35%;** Finnish and Hungarian
worse; CJK ~50% shorter but taller.

In order of preference:

1. **Measure and size.** Compute the widest label in `init()` and size the container to it.
   ```java era=all
   int w = 0;
   for (Component c : labels) w = Math.max(w, font.width(c));
   this.panelWidth = Math.max(MIN_W, w + 2 * PADDING);
   ```
2. **Marquee-scroll like vanilla.** `AbstractWidget#renderScrollingString` is `protected static`:
   call it. It scissors and oscillates, so nothing is permanently hidden.
3. **Wrap.** `font.split(component, maxWidth)` (or the era's word-wrap draw call); grow the panel by
   `9 × lines.size()`.
4. **Ellipsize + tooltip.** No built-in helper; write one, and **always** pair truncation with
   `setTooltip(Tooltip.create(full))` so the full text stays reachable.
   ```java era=all
   static FormattedCharSequence ellipsize(Font font, Component c, int max) {
       if (font.width(c) <= max) return c.getVisualOrderText();
       int e = font.width("...");
       return Component.literal(font.plainSubstrByWidth(c.getString(), max - e) + "...")
                       .setStyle(c.getStyle()).getVisualOrderText();
   }
   ```
5. **Never shrink the font.** There is no sub-9px font; scaling the pose gives blurred,
   non-pixel-aligned text.

### 8.6 Testing with long strings

1. **Actually switch language:** German, Russian, Finnish, **Turkish** (catches the dotted-ı
   `toLowerCase` bug), Japanese, and an RTL language for bidi.
2. **Pseudolocalization: the highest-value l10n test.** Ship a dev-only lang file generated from
   `en_us.json`: `"Reactor Control"` → `"[!!! Ŗèäçţöŕ Çöñţŕöļ ~~~~~~~~ !!!]"`. Brackets catch
   clipping, accents catch font-coverage gaps, the +40% tail catches overflow, and any *unbracketed*
   on-screen text is a hard-coded string you forgot to translate.
3. **Matrix it with GUI scale.** Long-German × scale 4 × 1280×720 is the worst realistic case;
   long-German × Force Unicode is worse.
4. **CI validation:** keys used in code ⊆ `en_us.json`; format-specifier count and indices match
   between `en_us` and every translation; no `%` that isn't `%s` / `%n$s` / `%%`.

---

## 9. Could not verify

1. **Font provider precedence direction.** Vanilla lists `include/unifont` last in `default.json`,
   which under naive "last wins" would make unifont override Mojangles; it visibly does not. Either
   precedence is first-wins for `reference`-spliced providers, or unifont's `.hex` lacks ASCII in
   practice. **Test in-game before relying on it** when overriding a vanilla glyph.
2. **PNG bit-depth normalisation** through `NativeImage` is inferred, not source-read.

Version-specific open items (26.3 release `pack_format`, SDL3 HiDPI per OS, the 26.4 debug Auto
scale, 1.20.1 sheet details) are listed under *Could not verify* in the relevant era card.
