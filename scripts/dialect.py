#!/usr/bin/env python3
"""What the generated files say differently on this Minecraft line. The generators' tables stay in the form of `main`
(1.21.11) on every line, so one table serves them all and a change to one is carried by a merge; scripts/gen_kit.py calls
this at its end, and it goes over what was written and puts it in the form this line's game reads. Which line that is, it
reads from gradle.properties. Run by itself it does the same over what is on disk, and a second run changes nothing:

    python3 scripts/dialect.py
    python3 scripts/dialect.py --from <a checkout of main>   first takes every generated file from there (a change made
                                                             on main, carried here without running the generators)

1.21.1 and older:
- an item's definition (assets/<ns>/items/<id>.json, 1.21.4 and later) is the item model models/item/<id>.json: the model
  it names as a parent, or two of them drawn together (the wrecks and parked vehicles, their glass see-through) as the
  loader's "composite". A definition's fixed tint is the Java's to give (client/ChemicalLooks, the chemicals' buckets).
- a model element may turn about one axis, by 22.5 or 45 degrees: the car shells' (models/block/car) are turned freely.
  Those models keep their boxes under "turned_elements" and are read by the mod's own model loader (client/TurnedModel),
  which turns them as 1.21.11 does. Every other model of the kit is in the game's own steps already.
- an element's "light_emission" is the loader's "neoforge_data" ("forge_data" on 1.20.1).
- a multipart blockstate is not changed (its shape is the same on every line).
- a recipe's ingredient is {"item"} or {"tag"}.
- a painting has no title or author in its file: they are lines of the language file.
- pale oak (1.21.4) is not in the game, nor are the eight stairs and rails made of it: ABSENT.
- a mob that does not drown is one in the tag can_breathe_under_water (1.21.1).
- the resource pack inside the jar (steady lights) names this line's pack format.
- the generated Java: the registers of compat/Registers, the old names of a few of the game's things.

1.20.1 (MinecraftForge) besides:
- a datapack's folders have their old names (recipes, advancements, loot_tables, structures, tags/blocks ...).
- a recipe's result is {"item"}, a stonecutting one its name with "count" beside it; an advancement's items are a list.
- the loader's conditions and common tags are Forge's (forge:conditions; forge:glass for c:glass_blocks).
- a painting is no data at all: it is registered in code (KitPaintings.java, written here).
- the generated Java says Forge's names, and this line's order of a door's and a gate's arguments.
"""
import json
import os
import re
import shutil
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
MODID = "cityworld_citykit"
PACKAGE = "src/main/java/com/sablednah/cityworldcitykit"
RESOURCES = "src/main/resources"
# the resource pack format of each line
PACK_FORMAT = {(1, 21, 1): 34, (1, 20, 1): 15}
# the Java the generators write (gen_kit.py, kit_trains.py, chemicals.py, car_blocks.py)
# (1.20.1 has one more, KitPaintings.java, written here)
GENERATED_JAVA = ("KitBlocks.java", "client/CarMeshes.java", "client/TrainMeshes.java", "client/ChemicalLooks.java",
                  "fluid/Chemicals.java", "entity/TrainSizes.java", "entity/VanPaints.java")
# blocks of a thing the game does not have yet on 1.21.1 and older
ABSENT = "pale_oak_"
CAR_MODELS = f"assets/{MODID}/models/block/car/"
TURNED = f"{MODID}:turned"
# a datapack's folders as 1.20.1 names them, and Forge's names for the common tags the kit's blocks are in
OLD_FOLDERS = (("recipe", "recipes"), ("advancement", "advancements"), ("loot_table", "loot_tables"), ("structure", "structures"),
               ("tags/block", "tags/blocks"), ("tags/item", "tags/items"), ("tags/entity_type", "tags/entity_types"),
               ("tags/fluid", "tags/fluids"))
FORGE_TAGS = {"glass_blocks": "glass", "glass_panes": "glass_panes", "sands": "sand"}


def line(root):
    """This line's Minecraft version as numbers: (1, 21, 1)."""
    text = open(os.path.join(root, "gradle.properties"), encoding="utf-8").read()
    return tuple(int(n) for n in re.search(r"^minecraft_version=([\d.]+)", text, re.M).group(1).split("."))


# ---- models --------------------------------------------------------------------------------------------------------

def loader(version):
    """The mod loader's own name, as its data keys and its model loaders have it."""
    return "neoforge" if version >= (1, 21, 1) else "forge"


def allowed(turn):
    return "axis" in turn and turn.get("angle", 0) in (-45, -22.5, 0, 22.5, 45)


def model(o, version, name):
    """A model: its glow, and a car's freely turned boxes."""
    data = loader(version) + "_data"
    boxes = o.get("elements", o.get("turned_elements", []))
    for box in boxes:
        if "light_emission" in box:
            glow = box.pop("light_emission")
            box[data] = {"block_light": glow, "sky_light": glow}
    if any("rotation" in box and not allowed(box["rotation"]) for box in o.get("elements", [])):
        if not name.startswith(CAR_MODELS):
            raise SystemExit(f"dialect: {name} turns a box as only a car's model may (see client/TurnedModel)")
        o = {("turned_elements" if k == "elements" else k): v for k, v in o.items()}
        o["loader"] = TURNED
    if name.endswith("models/item/glass_door.json"):  # its panes are solid in the hand and in a slot here unless it says so; 1.21.11 needs no word
        o["render_type"] = "minecraft:translucent"
    return o


def item_model(definition, version, name):
    """The item model that does what an item's definition does, or None: the item's own model is there already."""
    if set(definition) != {"model"}:
        raise SystemExit(f"dialect: {name}: an item definition with {sorted(definition)}")
    wears = definition["model"]
    if wears["type"] == "minecraft:model":
        if wears["model"] == f"{MODID}:item/{name}":
            return None
        return {"parent": wears["model"]}
    if wears["type"] == "minecraft:composite":
        parts = [part["model"] for part in wears["models"]]
        return {"parent": parts[0], "loader": loader(version) + ":composite",
                "children": {f"part{i}": {"parent": part} for i, part in enumerate(parts)}}
    raise SystemExit(f"dialect: {name}: an item definition of type {wears['type']} has no form here yet")


# ---- data ----------------------------------------------------------------------------------------------------------

def ingredient(v):
    if isinstance(v, list):
        return [ingredient(one) for one in v]
    if isinstance(v, str):
        return {"tag": v[1:]} if v.startswith("#") else {"item": v}
    return v


def recipe(o, version):
    if "key" in o:
        o["key"] = {k: ingredient(v) for k, v in o["key"].items()}
    if "ingredients" in o:
        o["ingredients"] = [ingredient(v) for v in o["ingredients"]]
    if "ingredient" in o:
        o["ingredient"] = ingredient(o["ingredient"])
    if version < (1, 21) and isinstance(o["result"], dict) and "id" in o["result"]:
        made = o["result"]
        if set(made) - {"id", "count"}:
            raise SystemExit(f"dialect: a recipe's result with {sorted(made)} has no form here yet")
        if o["type"] == "minecraft:stonecutting":
            o["result"], o["count"] = made["id"], made.get("count", 1)
        elif o["type"] in ("minecraft:crafting_shaped", "minecraft:crafting_shapeless"):
            o["result"] = {"item": made["id"], **({"count": made["count"]} if "count" in made else {})}
        else:
            raise SystemExit(f"dialect: a recipe of type {o['type']} has no form here yet")
    return o


def advancement(o):
    """1.20.1: what an item must be is a list of items, or one tag."""
    for one in o["criteria"].values():
        for wanted in one.get("conditions", {}).get("items", []):
            items = wanted.get("items")
            if isinstance(items, str):
                if items.startswith("#"):
                    del wanted["items"]
                    wanted["tag"] = items[1:]
                else:
                    wanted["items"] = [items]
    return o


def conditions(o):
    """1.20.1: the loader's conditions on a file are Forge's."""
    if isinstance(o, dict):
        return {k.replace("neoforge:conditions", "forge:conditions"): conditions(v) for k, v in o.items()}
    if isinstance(o, list):
        return [conditions(v) for v in o]
    return o.replace("neoforge:", "forge:") if isinstance(o, str) and o in ("neoforge:not", "neoforge:mod_loaded") else o


def old_folders(data):
    """1.20.1: the datapack's folders by their old names, and the common tags under Forge's."""
    moved = 0
    for space in sorted(os.listdir(data)):
        for new, old in OLD_FOLDERS:
            was, now = os.path.join(data, space, new), os.path.join(data, space, old)
            if os.path.isdir(was):
                if os.path.exists(now):
                    raise SystemExit(f"dialect: both {was} and {now} are there")
                os.rename(was, now)
                moved += 1
    common = os.path.join(data, "c/tags")
    if os.path.isdir(common):
        for path in list(files(common)):
            kind, name = os.path.split(os.path.relpath(path, common))
            put(os.path.join(data, "forge/tags", kind, FORGE_TAGS[name[:-5]] + ".json"), json.load(open(path, encoding="utf-8")))
        shutil.rmtree(os.path.join(data, "c"))
    return moved


def paintings(root, data):
    """1.20.1: the paintings registered in code, from the files the later lines read (which go)."""
    folder = os.path.join(data, MODID, "painting_variant")
    if not os.path.isdir(folder):
        return 0
    sizes = {os.path.basename(p)[:-5]: json.load(open(p, encoding="utf-8")) for p in files(folder)}
    for name, o in sizes.items():
        if o["asset_id"] != f"{MODID}:{name}":
            raise SystemExit(f"dialect: the painting {name} shows another's picture ({o['asset_id']}): not to be had here")
    lines = "".join(f'        PAINTINGS.register("{name}", () -> new PaintingVariant({o["width"] * 16}, {o["height"] * 16}));\n'
                    for name, o in sorted(sizes.items()))
    with open(os.path.join(root, PACKAGE, "KitPaintings.java"), "w", encoding="utf-8") as f:
        f.write(f"""package com.sablednah.cityworldcitykit;

import com.sablednah.cityworldcitykit.compat.DeferredRegister;

import net.minecraft.core.registries.Registries;
import net.minecraft.world.entity.decoration.PaintingVariant;

/** GENERATED by scripts/dialect.py: do not edit. The mod's paintings (1.20.1 registers them in code; later lines read data). */
public final class KitPaintings {{

    private KitPaintings() {{
    }}

    public static final DeferredRegister<PaintingVariant> PAINTINGS =
            DeferredRegister.create(Registries.PAINTING_VARIANT, CityKitMod.MODID);

    static {{
{lines}    }}
}}
""")
    shutil.rmtree(folder)
    return len(sizes)


def without_absent(o):
    """A tag without the blocks that are not on this line."""
    o["values"] = [v for v in o["values"] if ABSENT not in (v if isinstance(v, str) else v["id"])]
    return o


# ---- the generated Java ----------------------------------------------------------------------------------------------

def java(text, name, version):
    if version < (1, 21) and ("net.minecraftforge." in text or "cityworldcitykit.compat.Deferred" in text):
        return text  # (in this line's words already)
    text = re.sub(r"\bIdentifier\b", "ResourceLocation", text)
    text = text.replace(".noCollision()", ".noCollission()").replace(".useBlockDescriptionPrefix()", "")
    if name == "KitBlocks.java":
        for kind, has in (("Blocks", "BLOCKS"), ("Items", "ITEMS")):
            text = text.replace(f"DeferredRegister.{kind} {has} = DeferredRegister.create{kind}(",
                                f"com.sablednah.cityworldcitykit.compat.Registers.{kind} {has} =\n"
                                f"            new com.sablednah.cityworldcitykit.compat.Registers.{kind}(")
        text = text.replace("import net.neoforged.neoforge.registries.DeferredRegister;\n", "")
        text = re.sub(rf'^        add\("{ABSENT}.*(?:\n                .*)*\n', "", text, flags=re.M)
    if name == "client/ChemicalLooks.java":
        text = chemical_looks(text)
    return forge(text, name) if version < (1, 21) else text


def swap(text, name, pairs):
    for old, new in pairs:
        if old not in text:
            raise SystemExit(f"dialect: {name} has changed, no place for: {old.strip()[:70]}")
        text = text.replace(old, new)
    return text


def forge(text, name):
    """1.20.1: MinecraftForge's names for NeoForge's, and what this older game calls otherwise."""
    for old, new in (("net.neoforged.neoforge.registries.Deferred", "com.sablednah.cityworldcitykit.compat.Deferred"),
                     ("net.neoforged.neoforge.fluids.BaseFlowingFluid", "net.minecraftforge.fluids.ForgeFlowingFluid"),
                     ("BaseFlowingFluid", "ForgeFlowingFluid"), ("net.neoforged.bus.api", "net.minecraftforge.eventbus.api"),
                     ("net.neoforged.neoforge.", "net.minecraftforge."), ("net.neoforged.fml.", "net.minecraftforge.fml."),
                     ("ResourceLocation.fromNamespaceAndPath(", "new ResourceLocation(")):
        text = text.replace(old, new)
    # (a listener by its event's class: Forge's bus wants its priority said too)
    text = re.sub(r"\.addListener\(([\w.]+)\.class,", r".addListener(EventPriority.NORMAL, false, \1.class,", text)
    if "EventPriority.NORMAL" in text and "eventbus.api.EventPriority;" not in text:
        text = text.replace("import net.minecraftforge.eventbus.api.IEventBus;\n",
                            "import net.minecraftforge.eventbus.api.EventPriority;\nimport net.minecraftforge.eventbus.api.IEventBus;\n")
    if name == "KitBlocks.java":
        text = re.sub(r"new (DoorBlock|FenceGateBlock)\(([\w.]+), p\)", r"new \1(p, \2)", text)
        text = text.replace("TransparentBlock", "GlassBlock")
        # (no copper doors here: a set of the mod's own)
        text = text.replace("BlockSetType.COPPER", "com.sablednah.cityworldcitykit.compat.Doors.GLASS")
    if name == "fluid/Chemicals.java":
        text = swap(text, name, (
            ("import net.minecraft.core.dispenser.BlockSource;\n", "import net.minecraft.core.BlockSource;\n"),
            ("import net.minecraftforge.registries.NeoForgeRegistries;\n", "import net.minecraftforge.registries.ForgeRegistries;\n"),
            ("NeoForgeRegistries.Keys.FLUID_TYPES", "ForgeRegistries.Keys.FLUID_TYPES"),
            ("                .sound(SoundActions.BUCKET_EMPTY, SoundEvents.BUCKET_EMPTY)));\n",
             "                .sound(SoundActions.BUCKET_EMPTY, SoundEvents.BUCKET_EMPTY)) {\n"
             "            // 1.20.1: a fluid's kind is asked for its own looks, on a client only (no event for it)\n"
             "            @Override\n"
             "            public void initializeClient(\n"
             "                    java.util.function.Consumer<net.minecraftforge.client.extensions.common.IClientFluidTypeExtensions> looks) {\n"
             "                looks.accept(new com.sablednah.cityworldcitykit.client.ChemicalLooks(tint));\n"
             "            }\n"
             "        });\n"),
            ("        var type = TYPES.register(id,", "        DeferredHolder<FluidType, FluidType> type = TYPES.register(id,"),
            ("new LiquidBlock(made.still.get(), p)", "new LiquidBlock(made.still, p)"),
            ("new BucketItem(made.still.get(), p)", "new BucketItem(made.still, p)"),
            ("source.pos().relative(source.state().getValue(", "source.getPos().relative(source.getBlockState().getValue("),
            ("bucket.emptyContents(null, source.level(), before, null, stack)",
             "bucket.emptyContents(null, source.getLevel(), before, null, stack)"),
            ("? consumeWithRemainder(source, stack, new ItemStack(Items.BUCKET))",
             "? new ItemStack(Items.BUCKET) // (as the game's own do here: a full one never stacks)"),
            ("return Math.clamp(8 / KitOptions.chemicalFlowLoss(), 1, 4);",
             "return net.minecraft.util.Mth.clamp(8 / KitOptions.chemicalFlowLoss(), 1, 4);")))
    if name == "client/ChemicalLooks.java":
        text = swap(text, name, (
            ("import net.minecraftforge.client.extensions.common.IClientFluidTypeExtensions;\n"
             "import net.minecraftforge.client.extensions.common.RegisterClientExtensionsEvent;\n",
             "import net.minecraftforge.client.extensions.common.IClientFluidTypeExtensions; // (1.20.1: fluid/Chemicals gives it)\n"),
            ("    private ChemicalLooks(int tint) {", "    public ChemicalLooks(int tint) {"),
            ("    public static void init(IEventBus modEventBus) {\n"
             "        modEventBus.addListener(EventPriority.NORMAL, false, RegisterClientExtensionsEvent.class, event -> Chemicals.ALL\n"
             "                .forEach(one -> event.registerFluidType(new ChemicalLooks(one.tint()), one.type().get())));\n",
             "    public static void init(IEventBus modEventBus) {\n        // (1.20.1:"
             " which looks a fluid has is its kind's to say, in fluid/Chemicals)\n")))
    return text


def chemical_looks(text):
    """The murk by this line's calls, the liquid's own pass, and the tint a bucket's definition has on later lines."""
    for old, new in (
            ("import org.joml.Vector4f;\nimport org.jspecify.annotations.Nullable;\n", "import org.joml.Vector3f;\n"),
            ("import com.sablednah.cityworldcitykit.CityKitMod;\n",
             "import com.mojang.blaze3d.shaders.FogShape;\nimport com.mojang.blaze3d.systems.RenderSystem;\n"
             "import com.sablednah.cityworldcitykit.CityKitMod;\n"),
            ("import net.minecraft.client.renderer.ItemBlockRenderTypes;\n"
             "import net.minecraft.client.renderer.chunk.ChunkSectionLayer;\n"
             "import net.minecraft.client.renderer.fog.FogData;\n"
             "import net.minecraft.client.renderer.fog.environment.FogEnvironment;\n",
             "import net.minecraft.client.renderer.FogRenderer;\n"
             "import net.minecraft.client.renderer.ItemBlockRenderTypes;\n"
             "import net.minecraft.client.renderer.RenderType;\n"),
            ("import net.neoforged.neoforge.client.extensions.common.IClientFluidTypeExtensions;\n",
             "import net.neoforged.neoforge.client.event.RegisterColorHandlersEvent;\n"
             "import net.neoforged.neoforge.client.extensions.common.IClientFluidTypeExtensions;\n"),
            ("ChunkSectionLayer.TRANSLUCENT", "RenderType.translucent()"),
            ("        })));\n    }\n",
             "        })));\n"
             "        // 1.21.1: what is in a bucket is tinted here (on later lines the item's own definition says it)\n"
             "        modEventBus.addListener(RegisterColorHandlersEvent.Item.class, event -> Chemicals.ALL.forEach(one -> event\n"
             "                .register((stack, layer) -> layer == 1 ? 0xFF000000 | one.tint() : 0xFFFFFFFF, one.bucket().get())));\n"
             "    }\n"),
            ("    public Vector4f modifyFogColor(", "    public Vector3f modifyFogColor("),
            ("            Vector4f fluidFogColor) {", "            Vector3f fluidFogColor) {"),
            ("        return new Vector4f((tint", "        return new Vector3f((tint"),
            ("(tint & 255) / 255.0F * MURK, 1.0F);", "(tint & 255) / 255.0F * MURK);"),
            ("    public void modifyFogRender(Camera camera, @Nullable FogEnvironment environment, float renderDistance, float partialTick, "
             "FogData fog) {",
             "    public void modifyFogRender(Camera camera, FogRenderer.FogMode mode, float renderDistance, float partialTick,\n"
             "            float nearDistance, float farDistance, FogShape shape) {"),
            ("        fog.environmentalStart = 0.0F;\n        fog.environmentalEnd = sight;\n        fog.skyEnd = sight;\n"
             "        fog.cloudEnd = sight;\n",
             "        RenderSystem.setShaderFogStart(0.0F);\n        RenderSystem.setShaderFogEnd(sight);\n")):
        if new in text:
            continue  # (done already: some of the new hold the old within them)
        if old in text:
            text = text.replace(old, new)
        else:
            raise SystemExit(f"dialect: ChemicalLooks.java has changed, no place for: {old.strip()[:70]}")
    return text


# ---- the files -------------------------------------------------------------------------------------------------------

def files(folder, end=".json"):
    for where, _, names in os.walk(folder):
        for name in sorted(names):
            if name.endswith(end):
                yield os.path.join(where, name)


def put(path, o):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(o, f, indent=2, ensure_ascii=False)
        f.write("\n")


def rewrite(path, change):
    """Puts one JSON file through a change, and writes it only where that changed it."""
    text = open(path, encoding="utf-8").read()
    new = change(json.loads(text))
    if new == json.loads(text):
        return 0
    put(path, new)
    return 1


def take(root, main):
    """Every generated file as that checkout of main has it."""
    res = os.path.join(root, RESOURCES)
    for folder in ("assets", "data", "resourcepacks"):
        shutil.rmtree(os.path.join(res, folder), ignore_errors=True)
        shutil.copytree(os.path.join(main, RESOURCES, folder), os.path.join(res, folder))
    for name in GENERATED_JAVA:
        shutil.copyfile(os.path.join(main, PACKAGE, name), os.path.join(root, PACKAGE, name))


def port_tree(root=ROOT):
    version, res = line(root), os.path.join(root, RESOURCES)
    assets, data, done = os.path.join(res, "assets", MODID), os.path.join(res, "data"), {}
    if version > (1, 21, 1):
        raise SystemExit("dialect: this file knows 1.21.1 and older (later lines: their own branches' scripts/dialect.py)")

    if version < (1, 21):
        done["folders by their old names"] = old_folders(data)
    recipes, advancements = (("recipe", "advancement") if version >= (1, 21) else ("recipes", "advancements"))

    gone = [p for end in (".json", ".nbt") for folder in (assets, data) for p in files(folder, end)
            if os.path.basename(p).startswith(ABSENT)]
    for path in gone:
        os.remove(path)
    done["files of pale oak left out"] = len(gone)

    definitions = os.path.join(assets, "items")
    if os.path.isdir(definitions):
        done["item models"] = 0
        for path in files(definitions):
            name = os.path.relpath(path, definitions)[:-len(".json")]
            worn, at = item_model(json.load(open(path, encoding="utf-8")), version, name), os.path.join(assets, "models/item", name + ".json")
            if worn is None:
                continue
            # a flat icon is drawn see-through only when its OWN file says so: these games do not take it from the parent
            flat = os.path.join(assets, "models", worn["parent"].split(":")[1] + ".json") if worn["parent"].startswith(MODID + ":") else ""
            if len(worn) == 1 and os.path.exists(flat):
                flat = json.load(open(flat, encoding="utf-8"))
                if flat.get("parent") == "minecraft:item/generated" and "render_type" in flat:
                    worn["render_type"] = flat["render_type"]
            if os.path.exists(at) and json.load(open(at, encoding="utf-8")) != worn:
                raise SystemExit(f"dialect: models/item/{name}.json is there already and is another model")
            put(at, worn)
            done["item models"] += 1
        shutil.rmtree(definitions)
    done["models"] = sum(rewrite(p, lambda o, p=p: model(o, version, os.path.relpath(p, res).replace(os.sep, "/")))
                         for p in files(os.path.join(assets, "models")))

    done["recipes"] = sum(rewrite(p, lambda o: recipe(o, version)) for p in files(os.path.join(data, MODID, recipes)))
    done["tags"] = sum(rewrite(p, without_absent) for p in files(data) if "/tags/" in p.replace(os.sep, "/"))
    names = {}
    for path in files(os.path.join(data, MODID, "painting_variant")):
        o = json.load(open(path, encoding="utf-8"))
        for said in ("title", "author"):
            if said in o:
                names[f"painting.{MODID}.{os.path.basename(path)[:-5]}.{said}"] = o.pop(said)["text"]
                put(path, o)
    english = os.path.join(assets, "lang/en_us.json")
    done["languages"] = rewrite(english, lambda o: dict(sorted(
        {k: v for k, v in {**o, **names}.items() if f".{ABSENT}" not in k}.items())))
    # (the other languages have no line for a painting: main's players all read its title and author in English)
    painted = {k: v for k, v in json.load(open(english, encoding="utf-8")).items() if k.startswith("painting.")}
    done["languages"] += sum(rewrite(p, lambda o: dict(sorted(
        {k: v for k, v in {**painted, **o}.items() if f".{ABSENT}" not in k}.items())))
        for p in files(os.path.join(assets, "lang")) if p != english)
    if version == (1, 21, 1):
        put(os.path.join(data, "minecraft/tags/entity_type/can_breathe_under_water.json"),
            {"replace": False, "values": [f"{MODID}:car", f"{MODID}:van"]})
    if version < (1, 21):
        done["advancements"] = sum(rewrite(p, advancement) for p in files(os.path.join(data, MODID, advancements)))
        done["conditions"] = sum(rewrite(p, conditions) for p in files(os.path.join(data, MODID, "cityworld")))
        done["paintings in code"] = paintings(root, data)
    done["pack format"] = rewrite(os.path.join(res, "resourcepacks/steady_lights/pack.mcmeta"), lambda o: {
        "pack": {"description": o["pack"]["description"], "pack_format": PACK_FORMAT[version]}})

    done["java"] = 0
    for name in GENERATED_JAVA:
        path = os.path.join(root, PACKAGE, name)
        text = open(path, encoding="utf-8").read()
        new = java(text, name, version)
        if new != text:
            done["java"] += 1
            open(path, "w", encoding="utf-8").write(new)

    left = [p for folder in (assets, data) for p in files(folder) if ABSENT in open(p, encoding="utf-8").read()]
    if left:
        raise SystemExit(f"dialect: pale oak is still named in {left[:5]}")
    print(f"dialect: Minecraft {'.'.join(map(str, version))}: " + ", ".join(f"{n} {what}" for what, n in done.items()))


if __name__ == "__main__":
    if sys.argv[1:2] == ["--from"]:
        take(ROOT, sys.argv[2])
    sys.exit(port_tree())
