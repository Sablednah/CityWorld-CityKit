#!/usr/bin/env python3
"""From a NeoForge line of this mod to its Fabric line: run after scripts/gen_kit.py (or after a merge of the NeoForge
line's branch), in a Fabric worktree. Running it again changes nothing.

    python3 scripts/fabric.py            # converts this worktree
    python3 scripts/fabric.py --check    # changes nothing; stops with an error where something is left to convert

It does five things, and stops where one of its tables does not fit what it finds:
  * the shared classes import what they use of the loader from platform/ (IMPORTS), and the few lines of them that call
    something only NeoForge's Minecraft has are written the game's own way (LINES);
  * a data file's "neoforge:conditions" gets "fabric:load_conditions" beside it, saying the same;
  * platform/client/RenderLayers.java is written from the models: which layer a block is drawn in is said by the model
    on NeoForge ("render_type"), which the game itself does not read;
  * the access widener is written from the NeoForge line's access transformer (WIDER);
  * the tag of the mod's own liquids is written (data/<mod>/tags/fluid/chemicals.json), which the mixins swim by.
The entry points (CityKitMod, CityKitClient), client/TurnedModel, platform/ and mixin/ are the Fabric line's own and are left alone.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD = "cityworld_citykit"
PACKAGE = "com.sablednah.cityworldcitykit"
JAVA = os.path.join(ROOT, "src/main/java", *PACKAGE.split("."))
RES = os.path.join(ROOT, "src/main/resources")
CHECK = "--check" in sys.argv
OWN = ("CityKitMod.java", "CityKitClient.java", "client/TurnedModel.java", "platform/", "mixin/")

# ---- the shared classes ----------------------------------------------------------------------------------------------
P, C = PACKAGE + ".platform.", PACKAGE + ".platform.client."
IMPORTS = {
    "net.neoforged.bus.api.IEventBus": P + "IEventBus",
    "net.neoforged.fml.ModList": P + "ModList",
    "net.neoforged.fml.event.lifecycle.FMLClientSetupEvent": C + "FMLClientSetupEvent",
    "net.neoforged.fml.event.lifecycle.FMLCommonSetupEvent": P + "FMLCommonSetupEvent",
    "net.neoforged.neoforge.client.event.RegisterColorHandlersEvent": C + "RegisterColorHandlersEvent",
    "net.neoforged.neoforge.client.event.RenderLevelStageEvent": C + "RenderLevelStageEvent",
    "net.neoforged.neoforge.client.extensions.common.IClientFluidTypeExtensions": C + "IClientFluidTypeExtensions",
    "net.neoforged.neoforge.client.extensions.common.RegisterClientExtensionsEvent": C + "RegisterClientExtensionsEvent",
    "net.neoforged.neoforge.common.DeferredSpawnEggItem": P + "DeferredSpawnEggItem",
    "net.neoforged.neoforge.common.ModConfigSpec": P + "ModConfigSpec",
    "net.neoforged.neoforge.common.SoundActions": P + "SoundActions",
    "net.neoforged.neoforge.common.Tags": P + "Tags",
    "net.neoforged.neoforge.event.entity.EntityAttributeCreationEvent": P + "EntityAttributeCreationEvent",
    "net.neoforged.neoforge.fluids.BaseFlowingFluid": P + "BaseFlowingFluid",
    "net.neoforged.neoforge.fluids.FluidType": P + "FluidType",
    "net.neoforged.neoforge.network.PacketDistributor": P + "PacketDistributor",
    "net.neoforged.neoforge.network.event.RegisterPayloadHandlersEvent": P + "RegisterPayloadHandlersEvent",
    "net.neoforged.neoforge.network.handling.IPayloadContext": P + "IPayloadContext",
    "net.neoforged.neoforge.registries.DeferredBlock": P + "DeferredBlock",
    "net.neoforged.neoforge.registries.DeferredHolder": P + "DeferredHolder",
    "net.neoforged.neoforge.registries.DeferredItem": P + "DeferredItem",
    "net.neoforged.neoforge.registries.DeferredRegister": P + "DeferredRegister",
    "net.neoforged.neoforge.registries.NeoForgeRegistries": P + "NeoForgeRegistries",
}
# {file: [(NeoForge's line, or part of one, and the game's own way)]}: each must be there, once converted or not yet
LINES = {
    "block/MetalGateBlock.java": [
        ("super(Optional.empty(), properties, Optional.of(SoundEvents.IRON_TRAPDOOR_OPEN),\n"
         "                Optional.of(SoundEvents.IRON_TRAPDOOR_CLOSE));", f"super({P}MetalGates.IRON, properties);"),
    ],
    "client/ChemicalLooks.java": [
        # (the game's class has no way to add a liquid to it)
        ("import net.minecraft.client.renderer.ItemBlockRenderTypes;", f"import {C}ItemBlockRenderTypes;"),
    ],
    "client/LateGlass.java": [
        ("net.neoforged.neoforge.common.NeoForge.EVENT_BUS", f"{P}NeoForge.EVENT_BUS"),
    ],
    "compat/Registers.java": [
        # (by its name the game looks for how to read an older version's; a mod's is not among those, and it says so each time)
        (".build(name));", ".build());"),
    ],
    "client/CableRenderer.java": [
        # (NeoForge does not draw one whose box is out of sight; the game draws all there are in a section that is in sight)
        ("    @Override\n    public AABB getRenderBoundingBox(", "    public AABB getRenderBoundingBox("),
    ],
    "entity/TrainItem.java": [
        ("((BaseRailBlock) state.getBlock()).getRailDirection(state, level, pos, null)",
         "state.getValue(((BaseRailBlock) state.getBlock()).getShapeProperty())"),
    ],
    "entity/TrainEntity.java": [
        ("((BaseRailBlock) state.getBlock()).getRailDirection(state, level(), pos, this)",
         "state.getValue(((BaseRailBlock) state.getBlock()).getShapeProperty())"),
        # (the game's rails ask getMaxSpeed itself; mixin/AbstractMinecartMixin asks the second)
        ("    @Override\n    public double getMaxSpeedWithRail()", "    public double getMaxSpeedWithRail()"),
        ("    @Override\n    public boolean canBeRidden()", "    public boolean canBeRidden()"),
        ("railAt(getCurrentRailPosition())", f"railAt({P}Rails.under(this))"),
    ],
    "fluid/Chemicals.java": [
        ("bucket.emptyContents(null, source.level(), before, null, stack)", "bucket.emptyContents(null, source.level(), before, null)"),
    ],
}

# {the access transformer's line: the same for Fabric}
WIDER = {
    "public net.minecraft.world.entity.vehicle.AbstractMinecart exits(Lnet/minecraft/world/level/block/state/properties/RailShape;)Lcom/mojang/datafixers/util/Pair;":
        "accessible method net/minecraft/world/entity/vehicle/AbstractMinecart exits (Lnet/minecraft/world/level/block/state/properties/RailShape;)Lcom/mojang/datafixers/util/Pair;",
    "public net.minecraft.world.entity.LivingEntity jumping": "accessible field net/minecraft/world/entity/LivingEntity jumping Z",
}
# what NeoForge itself opens, and the mod uses
WIDER_TOO = ["extendable method net/minecraft/world/entity/vehicle/VehicleEntity getDropItem ()Lnet/minecraft/world/item/Item;"]

left = []


def put(path, text):
    old = open(path, encoding="utf-8", newline="").read() if os.path.exists(path) else None
    if old == text:
        return
    left.append(os.path.relpath(path, ROOT))
    if not CHECK:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, "w", encoding="utf-8", newline="").write(text)


def classes():
    for folder, _, names in os.walk(JAVA):
        for name in sorted(names):
            path = os.path.join(folder, name)
            rel = os.path.relpath(path, JAVA).replace(os.sep, "/")
            if not name.endswith(".java") or rel.startswith(OWN):
                continue
            text = open(path, encoding="utf-8", newline="").read()

            def swap(m):
                if m.group(1) not in IMPORTS:
                    sys.exit(f"{rel} imports {m.group(1)}, which platform/ has nothing for (IMPORTS)")
                return f"import {IMPORTS[m.group(1)]};"
            text = re.sub(r"import (net\.neoforged\.[\w.]+);", swap, text)
            for theirs, ours in LINES.get(rel, ()):
                if theirs in text:
                    text = text.replace(theirs, ours)
                elif ours not in text:
                    sys.exit(f"{rel} has neither of (LINES):\n  {theirs}\n  {ours}")
            if "net.neoforged" in text:
                sys.exit(f"{rel} still names net.neoforged")
            put(path, text)


# ---- the data --------------------------------------------------------------------------------------------------------
def condition(c):
    """A NeoForge condition, said Fabric's way."""
    kind = c["type"]
    if kind == "neoforge:not":
        return {"condition": "fabric:not", "value": condition(c["value"])}
    if kind == "neoforge:mod_loaded":
        return {"condition": "fabric:all_mods_loaded", "values": [c["modid"]]}
    sys.exit(f"a condition of type {kind}: say it Fabric's way in scripts/fabric.py")


def files(under, ending):
    for folder, _, names in os.walk(os.path.join(RES, under)):
        for name in sorted(names):
            if name.endswith(ending):
                yield os.path.join(folder, name)


def data():
    for path in files("data", ".json"):
        text = open(path, encoding="utf-8").read()
        if '"neoforge:conditions"' not in text:
            if "neoforge:" in text:
                sys.exit(f"{path} says something of NeoForge's that is no condition")
            continue
        out = {}
        for key, value in json.loads(text).items():
            if key != "fabric:load_conditions":
                out[key] = value
            if key == "neoforge:conditions":
                out["fabric:load_conditions"] = [condition(c) for c in value]
        put(path, json.dumps(out, indent=2, ensure_ascii=False) + ("\n" if text.endswith("\n") else ""))
    colours = re.findall(r'^        add\("(\w+)", 0x', open(os.path.join(JAVA, "fluid/Chemicals.java"), encoding="utf-8").read(), re.M)
    if not colours:
        sys.exit("fluid/Chemicals.java: no liquids found")
    ids = [f"{MOD}:{way}chemical_{c}" for c in colours for way in ("", "flowing_")]
    put(os.path.join(RES, f"data/{MOD}/tags/fluid/chemicals.json"), json.dumps({"replace": False, "values": ids}, indent=2) + "\n")


def widener():
    asked = [line.strip() for line in open(os.path.join(RES, "META-INF/accesstransformer.cfg"), encoding="utf-8")]
    asked = [line for line in asked if line and not line.startswith("#")]
    if set(asked) != set(WIDER):
        sys.exit(f"META-INF/accesstransformer.cfg and WIDER differ: {set(asked) ^ set(WIDER)}")
    put(os.path.join(RES, f"{MOD}.accesswidener"), "\n".join(["accessWidener v2 named",
        "# GENERATED by scripts/fabric.py from META-INF/accesstransformer.cfg, where it says why.", *(WIDER[line] for line in asked),
        "# (NeoForge opens this by itself: what a train leaves when it is broken)", *WIDER_TOO]) + "\n")


# ---- which layer a block is drawn in ---------------------------------------------------------------------------------
def models_of(node):
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "model" and isinstance(value, str):
                yield value
            else:
                yield from models_of(value)
    elif isinstance(node, list):
        for value in node:
            yield from models_of(value)


def model(ref):
    path = os.path.join(RES, "assets", *(ref.split(":")[0], "models", ref.split(":")[1] + ".json"))
    return json.load(open(path, encoding="utf-8")) if ref.startswith(MOD + ":") else None


def layer(ref):
    """What the model or the nearest of its parents says; the game's own models say nothing: solid."""
    m = model(ref)
    if m is None:
        return "solid"
    return m["render_type"].removeprefix("minecraft:") if "render_type" in m else layer(m["parent"]) if "parent" in m else "solid"


def layers():
    whole = {"cutout": [], "translucent": []}
    panes = []
    for path in files(f"assets/{MOD}/blockstates", ".json"):
        block = os.path.basename(path)[:-5]
        refs = {ref: layer(ref) for ref in models_of(json.load(open(path, encoding="utf-8")))}
        kinds = set(refs.values())
        if not kinds <= {"solid", "cutout", "translucent"}:
            sys.exit(f"{block}: drawn in {kinds}")
        if kinds == {"solid"}:
            continue
        if kinds == {"solid", "translucent"}:
            # a car and its windows: the block is solid, and the panes alone are drawn see-through, each a model of its own
            for ref in sorted(r for r in refs if refs[r] == "translucent"):
                panes.append(ref.split(":")[1])
        elif "translucent" in kinds and len(kinds) > 1:
            sys.exit(f"{block}: drawn in {kinds}")
        else:
            # (a picture with no holes looks the same in the layer of those with)
            whole["translucent" if "translucent" in kinds else "cutout"].append(block)

    # an item is drawn as its block is; where it is glass and its block is not (or not all), it is told the same way
    together = {}
    for path in files(f"assets/{MOD}/models/item", ".json"):
        name = os.path.basename(path)[:-5]
        o = json.load(open(path, encoding="utf-8"))
        if o.get("loader") == "neoforge:composite":
            together[f"item/{name}"] = [part["parent"] for part in o["children"].values()]
            panes.extend(ref.split(":")[1] for ref in together[f"item/{name}"] if layer(ref) == "translucent")
        elif "loader" in o:
            sys.exit(f"{path}: an item by the loader {o['loader']}")
        elif layer(f"{MOD}:item/{name}") == "translucent" and name not in whole["translucent"]:
            panes.append(f"item/{name}")

    def rows(names, indent):
        out, line = [], indent
        for n, name in enumerate(names):
            piece = f'"{name}"' + ("" if n == len(names) - 1 else ",")
            if len(line) + len(piece) > 122:
                out.append(line.rstrip())
                line = indent
            line += piece + " "
        return "\n".join(out + [line.rstrip()])
    pairs = ",\n".join(f'            Map.entry("{item}", List.of(' + ", ".join(f'"{ref.split(":")[1]}"' for ref in refs) + "))"
                       for item, refs in together.items())
    put(os.path.join(JAVA, "platform/client/RenderLayers.java"), f'''package {PACKAGE}.platform.client;

import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * GENERATED by scripts/fabric.py from the models: do not edit, run it again. Which layer of the world each block is drawn
 * in, where that is not the solid one. A model says so itself on NeoForge ("render_type"); the game does not read that.
 */
final class RenderLayers {{

    private RenderLayers() {{
    }}

    /** Blocks drawn with holes where their picture has none of itself. */
    static final Set<String> CUTOUT = Set.of(
{rows(whole["cutout"], "            ")});

    /** Blocks seen through. */
    static final Set<String> TRANSLUCENT = Set.of(
{rows(whole["translucent"], "            ")});

    /** The panes of a block that is otherwise solid (a car's windows, a counter's glass), each a model of its own. */
    static final Set<String> PANES = Set.of(
{rows(panes, "            ")});

    /** Items drawn as several models together ("neoforge:composite"): their body and their glass. */
    static final Map<String, List<String>> TOGETHER = Map.ofEntries(
{pairs});
}}
''')


classes()
data()
widener()
layers()
if CHECK and left:
    sys.exit("not converted:\n  " + "\n  ".join(left))
print(("would change" if CHECK else "changed"), len(left), "files")
