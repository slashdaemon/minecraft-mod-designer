#!/usr/bin/env python3
"""Write evals/tasks.jsonl (source of truth for the task set; regexes are raw strings here)."""
import json
import pathlib

TASKS = [
    ("c-container-blit", "1.21-1.21.1",
     "Minecraft 1.21.1, NeoForge. Write the renderBg method of my AbstractContainerScreen that draws a 176x166 background from textures/gui/container/my.png. Code only, brief.",
     [r"\.blit\(\s*\w+\s*,\s*[\w.()+ /-]+,\s*[\w.()+ /-]+,\s*0\s*,\s*0\s*,", r"ResourceLocation\.fromNamespaceAndPath"],
     [r"RenderType::guiTextured", r"RenderPipelines\.", r"Identifier\.", r"GuiPipeline"]),
    ("e-drawstring-alpha", "1.21.6-1.21.8",
     "After porting my Fabric mod to Minecraft 1.21.6, text I draw with drawString(font, text, x, y, 0x404040, false) no longer shows up. Why, and what is the fix?",
     [r"(?i)alpha", r"0xFF404040"], []),
    ("k-textbox-typing", "26.3",
     "On Minecraft 26.3 my custom text input widget (extends AbstractWidget) receives focus but typing does nothing and hotkeys fire instead. What do I need to change?",
     [r"onTextInputFocusChange", r"capturesInput"], []),
    ("e-fabric-hud", "1.21.6-1.21.8",
     "Fabric, Minecraft 1.21.6: how do I register a HUD element that draws a small bar above the hotbar, and what must it check before drawing?",
     [r"HudElementRegistry", r"hideGui"], [r"HudRenderCallback\.EVENT\.register"]),
    ("c-neoforge-config-screen", "1.21-1.21.1",
     "NeoForge 1.21.1: how do I give my mod a config screen reachable from the mods list, using my existing ModConfigSpec?",
     [r"IConfigScreenFactory", r"ConfigurationScreen"], []),
    ("a-forge-overlay", "1.20.1",
     "MinecraftForge 47.x on Minecraft 1.20.1: register a HUD overlay that renders above the hotbar. Show the registration code.",
     [r"RegisterGuiOverlaysEvent", r"IGuiOverlay"], [r"void\s+\w+\(\s*RegisterGuiLayersEvent", r"HudElementRegistry\.(addFirst|addLast|attachElement)"]),
    ("any-nine-slice", "1.20.2+",
     "Write the .mcmeta for a 200x20 GUI button sprite that should nine-slice with a 3 px border, and say where the PNG goes.",
     [r"\"nine_slice\"", r"\"border\"\s*:\s*3", r"textures/gui/sprites"], []),
    ("l-slotwidget", "26.4-preview",
     "In the 26.4 snapshots, what changed about how container slots work in screens, and how do I register my container screen now?",
     [r"SlotWidget", r"Slot\.Section", r"MENU_SCREEN"], []),
    ("port-a-to-c", "1.20.1->1.20.5",
     "I'm porting a Fabric screen from Minecraft 1.20.1 to 1.20.5. List the GUI API changes I must make.",
     [r"renderBackground\([^)]*,[^)]*,[^)]*,", r"renderMenuBackground|MENU_BACKGROUND", r"Duration", r"renderWidget"], []),
    ("vanilla-look", "any",
     "My mod's machine screen should look like vanilla. What text color and shadow do I use for labels on the light grey panel, and which way does the bevel go for a slot?",
     [r"404040", r"(?i)(no|without) (drop )?shadow|shadow\s*=?\s*false", r"(?i)recess|inset|sunken|invert"], []),
    ("k-raw-key-int", "26.3",
     "On Minecraft 26.3 my screen checks keyCode == 256 to close and it stopped working. Why?",
     [r"(?i)SDL", r"InputConstants\.KEY_ESCAPE"], []),
    ("i-extract-rename", "26.1",
     "Minecraft 26.1: what is the new name of Screen#render and of the GuiGraphics parameter, and what replaces AbstractContainerScreen#renderBg?",
     [r"extractRenderState", r"GuiGraphicsExtractor", r"extractBackground"], []),
]

out = pathlib.Path(__file__).with_name("tasks.jsonl")
with out.open("w", encoding="utf-8", newline="\n") as f:
    for tid, era, prompt, must, must_not in TASKS:
        f.write(json.dumps({"id": tid, "era": era, "prompt": prompt, "must": must, "must_not": must_not}) + "\n")
print(f"wrote {len(TASKS)} tasks to {out.name}")
