#!/usr/bin/env python3
"""From a NeoForge line of this mod to its Fabric line: run after scripts/gen_kit.py (or after a merge of the NeoForge
line's branch), in a Fabric worktree. Running it again changes nothing.

    python3 scripts/fabric.py            # converts this worktree
    python3 scripts/fabric.py --check    # changes nothing; stops with an error where something is left to convert

It does four things, and stops where one of its tables does not fit what it finds:
  * the shared classes import what they use of the loader from platform/ (IMPORTS), and the few lines of them that call
    something only NeoForge's Minecraft has are written the game's own way (LINES);
  * what the NeoForge line has against its own loader's way with a mod's liquid is taken out (CUTS, GONE);
  * a data file's "neoforge:conditions" gets "fabric:load_conditions" beside it, saying the same;
  * the tag of the mod's own liquids is written (data/<mod>/tags/fluid/chemicals.json), which the mixins swim by.
The entry points (CityKitMod, CityKitClient), platform/ and mixin/ are the Fabric line's own and are left alone.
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
OWN = ("CityKitMod.java", "CityKitClient.java", "platform/", "mixin/")

# ---- the shared classes ----------------------------------------------------------------------------------------------
P, C = PACKAGE + ".platform.", PACKAGE + ".platform.client."
IMPORTS = {
    "net.neoforged.bus.api.IEventBus": P + "IEventBus",
    "net.neoforged.fml.ModList": P + "ModList",
    "net.neoforged.fml.event.lifecycle.FMLClientSetupEvent": C + "FMLClientSetupEvent",
    "net.neoforged.fml.event.lifecycle.FMLCommonSetupEvent": P + "FMLCommonSetupEvent",
    "net.neoforged.neoforge.client.event.RegisterFluidModelsEvent": C + "RegisterFluidModelsEvent",
    "net.neoforged.neoforge.client.extensions.common.IClientFluidTypeExtensions": C + "IClientFluidTypeExtensions",
    "net.neoforged.neoforge.client.extensions.common.RegisterClientExtensionsEvent": C + "RegisterClientExtensionsEvent",
    "net.neoforged.neoforge.client.fluid.FluidTintSources": "net.minecraft.client.color.block.BlockTintSources",
    "net.neoforged.neoforge.client.network.ClientPacketDistributor": C + "ClientPacketDistributor",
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
    "KitBlockEntities.java": [
        ("new BlockEntityType<>(", f"{P}BlockEntityTypes.of("),
    ],
    "block/MetalGateBlock.java": [
        ("super(Optional.empty(), properties, Optional.of(SoundEvents.IRON_TRAPDOOR_OPEN),\n"
         "                Optional.of(SoundEvents.IRON_TRAPDOOR_CLOSE));", f"super({P}MetalGates.IRON, properties);"),
    ],
    "client/ChemicalLooks.java": [
        # (the game's own tints do for a liquid: NeoForge has a kind of its own for one that differs from its block's)
        ("FluidTintSources.constant(", "BlockTintSources.constant("),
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
    ],
    "fluid/Chemicals.java": [
        ("() -> new Kind(FluidType", "() -> new FluidType(FluidType"),
        ("bucket.emptyContents(null, source.level(), before, null, stack)", "bucket.emptyContents(null, source.level(), before, null)"),
    ],
}

# NeoForge 26.x moves no body in a mod's liquid by itself, and that line has a cure for it, its own two mixins and what they call:
# here mixin/ and platform/Swimming do it. {file: [(from this, up to this; "" for that alone)]}, and whole files
CUTS = {
    "fluid/Chemicals.java": [
        ("    /**\n     * What sort of liquid they are. 26.x moves", "    /** A dispenser pours a bucket out"),
        *((line, "") for line in (f"import {PACKAGE}.mixin.LiquidMoves;\n", "import net.minecraft.world.entity.Entity;\n",
                                  "import net.minecraft.world.entity.LivingEntity;\n", "import net.minecraft.world.phys.Vec3;\n")),
    ],
}
GONE = ("mixin/LiquidFalls.java", "mixin/LiquidMoves.java")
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
    for rel in GONE:
        path = os.path.join(JAVA, rel)
        if os.path.exists(path):
            left.append(os.path.relpath(path, ROOT))
            if not CHECK:
                os.remove(path)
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
            for start, end in CUTS.get(rel, ()):
                if start in text:
                    i = text.index(start)
                    j = text.find(end, i + len(start))
                    if j < 0:
                        sys.exit(f"{rel}: no end to what is cut (CUTS): {end}")
                    text = text[:i] + text[j:]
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



classes()
data()
if CHECK and left:
    sys.exit("not converted:\n  " + "\n  ".join(left))
print(("would change" if CHECK else "changed"), len(left), "files")
