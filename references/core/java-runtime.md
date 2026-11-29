# Java runtime for mod UI: language level, Mixin, threading, tests

The JDK features a shared tree may use, Mixin limits, which thread may touch what, and how to test UI code in layers. Which JDK a band runs and which feature set a shared tree gets is per era: see the *Java language level* section of the era's platform card (`references/eras/<era>-platform.md`). Architecture is in `references/core/java-architecture.md`.

Contents: §5 Java language level (`--release`, JEP table, Java 25) · §6 Mixin and Java 25 · §7 threading and lifecycle · §8 testing layers · §9 could not verify.

---

## 5. Java language level per band

### 5.1 Runtime and `--release` ★★★

The player's minimum JDK and the matching `--release` change at 1.20.5 and at 26.1: each platform card's
*Java language level* section states the JDK, the shared-tree `--release`, the feature set it allows
and the Mixin `compatibilityLevel`.

`--release` (not `-source/-target`) also restricts the **API**: `--release 17` rejects
`List.getFirst()`. Set `options.release` per source set; a shared tree is limited by the **oldest**
band it feeds. Toolchain coordinates: `minecraft-mod-expert`.

### 5.2 Feature table

| Feature | JEP | Final in | Needs `--release` | UI use |
|---|---|---|---|---|
| Switch expressions | 361 | 14 | 17 | enum → label/color; exhaustive over enums even on 17 |
| Text blocks | 378 | 15 | 17 | fixtures, debug dumps |
| `instanceof` patterns | 394 | 16 | 17 | reducer dispatch on 17 |
| Records | 395 | 16 | 17 | state, views, actions, `DrawOp`, `Rect` |
| Sealed types | 409 | 17 | 17 | action/effect/route hierarchies; `getPermittedSubclasses()` |
| Sequenced collections | 431 | 21 | 21 | `getFirst/getLast/reversed` for back/undo stacks |
| Record patterns | 440 | 21 | 21 | destructuring cases |
| Pattern `switch` | 441 | 21 | 21 | exhaustive reducers and interpreters |
| Virtual threads | 444 | 21 | 21 | blocking HTTP; never touch MC state; `synchronized` pins on 21–23 (fixed 24, JEP 491) |
| `Math.clamp`, `StringBuilder.repeat` | — | 21 | 21 | — |
| Unnamed `_` | 456 | 22 | 25 | `case X _ ->`, `(_, now) ->` |
| FFM API | 454 | 22 | 25 | natives without JNI (not UI) |
| Markdown doc comments `///` | 467 | 23 | 25 | — |
| Stream gatherers / Class-File API | 485 / 484 | 24 | 25 | — |

**Java 25 (LTS) — status per openjdk.org/projects/jdk/25** ★★★

| JEP | Feature | Status in 25 | Verdict |
|---|---|---|---|
| 513 | Flexible Constructor Bodies | **Final** | **Useful**: compute width/label before `super(x, y, w, h, msg)` in widget subclasses (26.x band files only) |
| 511 | Module Import Declarations | **Final** | skip: `import module` invites name ambiguity next to MC classes |
| 512 | Compact Source Files & Instance Main | **Final** | irrelevant to mods |
| 506 | Scoped Values | **Final** | possible per-frame context; a static on the single render thread is simpler |
| 519 | Compact Object Headers | **Product** (opt-in `-XX:+UseCompactObjectHeaders`) | a player JVM flag, no code impact |
| 502 | Stable Values | **Preview** | **do not use** |
| 507 | Primitive Types in Patterns | **Preview** (third) | **do not use** |
| 505 / 508 | Structured Concurrency / Vector API | preview / incubator | do not use |

**Never compile with `--enable-preview`.** Such class files carry a minor-version mark that a JVM
started without the flag refuses to load, and launchers don't pass it. ★★★

```java era=26.1+
// JEP 513, 26.x band file only
public StatusChip(int x, int y, Font font, Status status) {
    Component label = Component.translatable(status.key());
    int w = Math.min(font.width(label) + 2 * PAD, MAX_W);
    super(x, y, w, 12, label);
}
// Java 17/21 shared code: super(x, y, widthFor(font, status), 12, labelFor(status));
```

---

## 6. Mixin and Java 25

- **Fabric's `sponge-mixin` fork** (versioned with Fabric Loader, not MC): 0.16.0+mixin.0.8.7 **added
  `JAVA_23/24/25`** (0.15.x stops at `JAVA_22`); `JAVA_25` needs ASM ≥ 9.8. Fabric Loader 0.20.1
  bundles 0.17.5+mixin.0.8.7, ASM 9.10.1. ★★★ The Mixin that NeoForge and Forge bundle on a given era
  (and whether MixinExtras is present) is in that era's platform card (*Java language level*).
- Set `"compatibilityLevel"` per band; the platform card names the level. A level the loader's Mixin
  doesn't know fails at startup. ★★★
- **Keep mixin bodies to one line** that calls a static hook in an ordinary class:

```java era=all
@Mixin(ChatScreen.class)
abstract class ChatScreenMixin {
    @Inject(method = "init", at = @At("TAIL"))
    private void mymod$init(CallbackInfo ci) { ChatHooks.afterInit((ChatScreen) (Object) this); }
}
```

  Write the logic, with whatever Java the band allows, in `ChatHooks`. This sidesteps every
  language-level caveat below.
- Enum `switch` inside a mixin method emits a synthetic `$SwitchMap` class; pattern `switch` emits
  `invokedynamic` to `SwitchBootstraps`; string concat emits indy `StringConcatFactory`. Modern
  Mixin handles these; an older bundled Mixin (Forge 1.20.1's 0.8.5) is where such things break. ★
- Targeting vanilla **records** (26.x: `KeyEvent`, `MouseButtonEvent`, render states): `@Inject` into
  their methods works; added fields are not record components (`equals`/`toString` ignore them).
  Use accessor methods, not the private final fields. ★★

---

## 7. Threading and lifecycle

### 7.1 Threads ★★★

| Thread | Runs | You may |
|---|---|---|
| Client main = render thread | client tick (20 Hz), frames (`render`/`extract`, 26.4 `update`), input, `setScreen` | everything client-side |
| Netty I/O | packet decode | nothing with game state. Whether a payload handler already runs on the main thread depends on loader and era (`references/eras/<era>-platform.md`, *Java language level*); where it runs on Netty, hop with the loader's execute/enqueue call first |
| Integrated server | server tick | never reach in from GUI code; send a packet even in SP |
| `Util.backgroundExecutor()`/`ioPool()` | vanilla pools | prefer your own (`Util` moved at 1.21.11; don't starve chunk work) |
| Your executor / virtual threads | HTTP, file I/O, image decode, JSON | pure work only |

### 7.2 Async → GUI ★★★

```java era=all
private static final ExecutorService IO = Executors.newFixedThreadPool(2, r -> {
    Thread t = new Thread(r, "mymod-io"); t.setDaemon(true); return t; });   // Java 17-safe

@Override public void accept(HubEffect e) {
    if (e instanceof HubEffect.FetchServers f) {
        CompletableFuture.supplyAsync(() -> api.servers(f.query()), IO)
            .orTimeout(10, TimeUnit.SECONDS)
            .handleAsync((rows, err) -> {                       // Minecraft is a BlockableEventLoop = Executor
                store.dispatch(err == null ? new HubAction.ServersLoaded(f.reqId(), rows)
                                           : new HubAction.ServersFailed(f.reqId(), "hub.error.network"));
                return null;
            }, Minecraft.getInstance());
    }
}
```

- **Request ids in state** make late responses harmless after refresh, tab switch or close;
  `future.cancel` is best-effort, the id check is the guarantee.
- **Never `join()`/`get()` on the render thread** — a network stall becomes "not responding".
- Errors carry a **lang key**; build `Component`s on the client thread.

### 7.3 Textures from async data ★★★ rules / ★ 26.4 shape

1. Off-thread: download, decode to `NativeImage` (CPU memory), resize.
2. Hop to the client thread; create/upload the GPU texture there. Since 1.21.5 `GpuDevice`/
   `CommandEncoder` calls are render-thread-only; under 26.2+ Vulkan an off-thread call is undefined
   behaviour, not "works on my machine".
3. Register the new texture, then close the old one; close the `NativeImage` once uploaded
   (`DynamicTexture` takes ownership on ≤26.3).
4. Release in `removed()` or on cache eviction, never in a finalizer.
5. Put creation behind a band seam (`TextureSink.upload(id, NativeImage)`): 26.4 removes
   `DynamicTexture`/`AbstractTexture` for `TextureHandle` + `TextureManager.register(Identifier,
   TextureResources)`. ★
6. Per-frame streams: drain decoded frames at the **start** of the HUD pass (`addFirst` /
   `registerBelowAll`, `references/loaders/fabric.md` / `references/loaders/neoforge.md`) so every later sampler sees the same frame.

### 7.4 Lifecycle hooks ★★★

| Hook | Use |
|---|---|
| `init()` / your `buildBase()` | build widgets from state; subscribe |
| `repositionElements()` | layout-only resize, keeps widget identity and focus |
| `tick()` (20 Hz) | timers, cursor blink. 26.4 adds `update(DeltaTracker)` before every extract: per-frame time/hover logic goes there ★★ |
| `removed()` | unsubscribe, cancel futures, release textures, persist dirty config. Fires on close **and** on replacement |
| `onClose()` | navigation only (NeoForge patches it to `popGuiLayer()`); not the only cleanup point |
| disconnect event | clear per-world stores and caches |
| client reload listener | bump cache generations (fonts, sprites, language). Fabric `ResourceManagerHelper…registerReloadListener` on older bands; NeoForge `RegisterClientReloadListenersEvent` / `AddClientReloadListenersEvent` (name varies by version) ★ |

---

## 8. Testing layers

| Layer | Tool | What goes here | Bands | ★ |
|---|---|---|---|---|
| 1 | plain JUnit 5 | reducers, view builders, layout math, scroll/popover models, text fitting (with a `TextMeasure` stub), undo stacks, routes | all | ★★★ |
| 1½ | golden-text `DrawOp` snapshots | layout regressions, missing alpha | all | ★★ |
| 2 | `fabric-loader-junit` | `Component` building, codec round-trips, anything needing MC classes (call `SharedConstants.tryDetectVersion(); Bootstrap.bootStrap();` in `@BeforeAll`) | Fabric, all | ★★★ |
| 2 (NeoForge) | MDG `neoForge { unitTest { enable(); testedMod = mods.<id> } }` (junit-fml) | same, in an FML environment | NeoForge | ★ |
| 3 | **Fabric client game tests** (`fabric-client-gametest-api-v1`) | real screens, clicks, screenshots | 1.21.4+ | ★★★ |
| 3 (fallback) | scripted dev client + `Screenshot.grab` + CI diff | the same, by hand | pre-1.21.4, NeoForge | ★★★ |
| server | vanilla GameTest | menu / `quickMoveStack` logic | all | ★★ |

(`references/topics/libraries.md` covers preview/hot-reload tooling.)

### 8.1 Pure JUnit ★★★

```java era=all
@Test void staleResponseIsDropped() {
    Next r1 = step(HubState.initial(), new HubAction.Refresh());          // req 1
    Next r2 = step(r1.state(), new HubAction.Refresh());                  // req 2
    Next late = step(r2.state(), new HubAction.ServersLoaded(1, List.of(ROW)));
    assertInstanceOf(Load.Loading.class, late.state().servers());        // req 1 ignored
}
@Test void everyActionIsHandled() {                                      // Java 17 exhaustiveness backstop
    for (Class<?> c : HubAction.class.getPermittedSubclasses())
        assertDoesNotThrow(() -> step(HubState.initial(), sample(c)), c.getSimpleName());
}
```

### 8.2 Fabric client game tests ★★★

- Entrypoint `fabric-client-gametest` (in `src/gametest/resources/fabric.mod.json`); class implements
  `FabricClientGameTest#runTest(ClientGameTestContext)`.
- Gradle: `fabricApi { configureTests { createSourceSet = true; modId = "…"; enableClientGameTests =
  true; eula = true } }`; run `runClientGameTest`; CI `runProductionClientGameTest` (remapped jar,
  catches refmap bugs).
- `ClientGameTestContext`: `waitTick(s)`, `waitFor`, `waitForScreen`, `setScreen`,
  `clickScreenButton(key)`, `takeScreenshot`, **`assertScreenshotEquals`**, `assertScreenshotContains`,
  `getInput()`, `worldBuilder()`, `restoreDefaultGameOptions()`, `runOnClient`/`computeOnClient`.

```java era=1.21.4-1.21.11 loader=fabric
public final class HubScreenClientTest implements FabricClientGameTest {
    @Override public void runTest(ClientGameTestContext ctx) {
        ctx.restoreDefaultGameOptions();
        ctx.computeOnClient(mc -> { mc.options.guiScale().set(2); return null; });
        ctx.setScreen(() -> new HubScreen(null, TestStores.hubWith(FIXTURE)));
        ctx.waitForScreen(HubScreen.class);
        ctx.assertScreenshotEquals(TestScreenshotComparisonOptions.of("hub_discover").withSize(854, 480));
        ctx.clickScreenButton("hub.tab.friends");
        ctx.waitTicks(2);
        ctx.assertScreenshotContains("friends_empty_state");
    }
}
```

On 26.x, check the `ClientGameTestContext` method names against your Fabric API version.

Determinism: fixed GUI scale and window size, default options, no network (fake store/effects),
an injectable clock (a `KitClock`), and **one template set per band group** — 1.21.6's
renderer, 26.2's Vulkan backend and 26.3's tooltip-gap change all differ pixel-wise. On 26.x test
both Vulkan and OpenGL. CI: Xvfb on Linux; the known GitHub Actions flake needs
`-Dfabric.client.gametest.disableNetworkSynchronizer=true`; upload
`build/run/clientGameTest/screenshots`.

---

## 9. Could not verify

- **NeoForge ModDevGradle `unitTest { … }` block** (name, `testedMod` property, junit-fml artifact)
  — recalled, not checked against a current MDG release. ★
- **Client reload-listener registration names per band**: Fabric's resource-loader API surface on
  26.x, and NeoForge `RegisterClientReloadListenersEvent` vs `AddClientReloadListenersEvent` — which
  version renamed which. ★
- **Mixin and javac synthetics**: whether Forge 1.20.1's Mixin 0.8.5 actually mis-handles enum
  `$SwitchMap` classes, `SwitchBootstraps` indy or `StringConcatFactory` indy inside mixin method
  bodies. Recalled as a risk class, not reproduced. The one-line-hook rule (§6) makes it moot.
- **Netty vs main-thread payload handling defaults** per loader version (§7.1 ★★ rows).
- **26.4 shapes** (`GuiPipeline` mapping from `RenderPipelines`, `TextureHandle`/`TextureResources`,
  `MenuScreens` client registry, Fabric/NeoForge 26.4 hooks): read from the s7/s8 jars and draft
  primers; no 26.4 release, NeoForge 26.4 build or Fabric 26.4 post exists yet.
- **Stonecutter 0.10 directive edge cases** (nested conditions, replacement ordering) — syntax read
  from the README only.
- **JDK 26 "Lazy Constants"** as the continuation of JEP 502 — still preview; not re-checked.
