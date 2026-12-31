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
GENERATED_JAVA = ("KitBlocks.java", "client/CarMeshes.java", "client/TrainMeshes.java", "client/ChemicalLooks.java",
                  "fluid/Chemicals.java", "entity/TrainSizes.java", "entity/VanPaints.java")
# blocks of a thing the game does not have yet on 1.21.1 and older
ABSENT = "pale_oak_"
CAR_MODELS = f"assets/{MODID}/models/block/car/"
TURNED = f"{MODID}:turned"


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
    return o


def without_absent(o):
    """A tag without the blocks that are not on this line."""
    o["values"] = [v for v in o["values"] if ABSENT not in (v if isinstance(v, str) else v["id"])]
    return o


# ---- the generated Java ----------------------------------------------------------------------------------------------

def java(text, name, version):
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
            if os.path.exists(at) and json.load(open(at, encoding="utf-8")) != worn:
                raise SystemExit(f"dialect: models/item/{name}.json is there already and is another model")
            put(at, worn)
            done["item models"] += 1
        shutil.rmtree(definitions)
    done["models"] = sum(rewrite(p, lambda o, p=p: model(o, version, os.path.relpath(p, res).replace(os.sep, "/")))
                         for p in files(os.path.join(assets, "models")))

    done["recipes"] = sum(rewrite(p, lambda o: recipe(o, version)) for p in files(os.path.join(data, MODID, "recipe")))
    done["tags"] = sum(rewrite(p, without_absent) for p in files(data) if "/tags/" in p.replace(os.sep, "/"))
    names = {}
    for path in files(os.path.join(data, MODID, "painting_variant")):
        o = json.load(open(path, encoding="utf-8"))
        for said in ("title", "author"):
            if said in o:
                names[f"painting.{MODID}.{os.path.basename(path)[:-5]}.{said}"] = o.pop(said)["text"]
                put(path, o)
    done["language"] = rewrite(os.path.join(assets, "lang/en_us.json"), lambda o: dict(sorted(
        {k: v for k, v in {**o, **names}.items() if f".{ABSENT}" not in k}.items())))
    if version == (1, 21, 1):
        put(os.path.join(data, "minecraft/tags/entity_type/can_breathe_under_water.json"),
            {"replace": False, "values": [f"{MODID}:car", f"{MODID}:van"]})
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
