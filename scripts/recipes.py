"""How everything in City Kit is made (owner, 2026-12-30: "they should have. we can get away with stonecutter [recipes] where we can for
things like cracked asphalt and potholes from regular asphalt").

A few basics are crafted: steel, asphalt, the first of each family of furniture. The rest is CUT from them in a stonecutter. `@name` is the kit's
own item, `#name` a vanilla tag, anything else a vanilla item. The trains and station markers are kit_trains.py's. Written by gen_kit.py; its
check() here stops the run if an item has no recipe, an ingredient does not exist or cannot be made, or two recipes would answer to one grid.
"""
import collections
import glob
import json
import os
import re
import zipfile

WOODS = ("oak", "spruce", "birch", "jungle", "acacia", "dark_oak", "mangrove", "cherry", "pale_oak", "bamboo", "crimson", "warped")
DYES = ("blue", "cyan", "green", "orange", "pink", "purple", "red", "yellow")

# letters used in the grids below, the same everywhere
KEY = {"S": "@ribbed_steel", "W": "@white_composite_panel", "G": "glass_pane", "I": "iron_ingot", "N": "iron_nugget", "R": "redstone",
       "C": "chest", "P": "#planks", "B": "iron_bars", "O": "gray_wool", "L": "leather", "D": "glowstone_dust", "A": "paper", "U": "bucket",
       "F": "furnace", "K": "dried_kelp_block", "E": "ice", "T": "smooth_stone_slab", "V": "gravel", "Y": "sand", "M": "minecart"}

SHAPED = {  # item: (count, rows, letters of its own)
    # the basics
    "ribbed_steel": (8, (" I ", "IXI", " I "), {"X": "smooth_stone"}),
    "asphalt": (8, ("VYV", "YXY", "VYV"), {"X": "coal"}),
    "steel_post": (8, ("S", "S"), {}),
    "chainlink_fence": (12, ("SBS", "SBS"), {}),
    "wood_slat": (4, ("XX", "XX"), {"X": "#wooden_slabs"}),
    "seamless_glass_pane": (16, ("XXX", "XXX"), {"X": "@seamless_glass"}),
    "frosted_glass_pane": (16, ("XXX", "XXX"), {"X": "@frosted_glass"}),
    "glass_door": (3, ("XX", "XX", "XX"), {"X": "@seamless_glass"}),
    "cell_door": (3, ("SS", "SS", "SS"), {}),
    "white_picket_fence": (8, ("XXX", "XQX", "XXX"), {"X": "#wooden_fences", "Q": "white_dye"}),
    # the street
    "street_light": (2, ("XS", " S", " S"), {"X": "glowstone"}),
    "strip_light": (4, ("SSS", "DDD"), {}),
    "warning_light": (2, ("X", "S"), {"X": "redstone_torch"}),
    "exhaust_fan": (2, (" B ", "BSB", " B "), {}),
    "air_conditioner": (1, ("SSS", "SXS"), {"X": "@exhaust_fan"}),
    "satellite_dish": (1, ("S  ", "SS ", " RS"), {}),
    "dumpster": (1, ("S S", "SCS", "SSS"), {}),
    "garbage_can": (1, ("S S", "S S", "SSS"), {}),
    "mailbox": (1, ("SSS", "SCS"), {}),
    "atm": (1, ("SGS", "SRS", "SCS"), {}),
    "gas_pump": (1, ("SGS", "SRS", "SUS"), {}),
    "vending_machine": (1, ("SSS", "GCG", "SRS"), {}),
    "car": (1, ("SGS", "IMI", "K K"), {}),
    "cable_spool": (4, ("XYX", "YQY", "XYX"), {"X": "string", "Y": "copper_ingot", "Q": "stick"}),
    "crane_magnet": (1, ("S", "I", "R"), {}),
    # homes
    "sofa": (1, ("X  ", "XXX", "PPP"), {"X": "white_wool"}),
    "leather_sofa": (1, ("L  ", "LLL", "PPP"), {}),
    "tv": (1, ("SSS", "GGG", "SRS"), {}),
    "kitchen_unit": (2, ("TTT", "WCW", "WWW"), {}),
    "wall_unit": (2, ("WWW", "WCW"), {}),
    "fridge_freezer": (1, ("WEW", "WCW", "WWW"), {}),
    "oven": (1, ("SSS", "WFW", "WWW"), {}),
    "oven_hood": (1, (" S ", "SSS"), {}),
    "washer": (1, ("WWW", "WUW", "WSW"), {}),
    "dryer": (1, ("WWW", "WFW", "WSW"), {}),
    "kettle": (1, ("S", "R"), {}),
    "toaster": (1, ("SS", "RR"), {}),
    "blender": (1, ("G", "S", "R"), {}),
    "coffee_machine": (1, ("SSS", "SUR"), {}),
    "spice_rack": (1, ("PPP", "XXX"), {"X": "glass_bottle"}),
    "knife_rack": (1, ("NNN", "PPP"), {}),
    "jars": (2, ("P", "X"), {"X": "glass"}),
    "basin": (1, (" I ", "WWW"), {}),
    "bath": (1, ("W W", "WWW"), {}),
    "toilet": (1, ("W  ", "WWW"), {}),
    "shower": (1, ("GIG", "G G", "WWW"), {}),
    "bathroom_cabinet": (1, ("WGW", "WCW"), {}),
    "hand_dryer": (1, ("WW", "RN"), {}),
    # offices
    "desk": (2, ("PPP", "S S"), {}),
    "metal_desk": (1, ("SSS", "S S"), {}),
    "executive_desk": (1, ("XXX", "XCX"), {"X": "dark_oak_planks"}),
    "folding_table": (2, ("WWW", "N N"), {}),
    "meeting_table": (2, ("PPP", "PSP"), {}),
    "glass_table": (2, ("XXX", "S S"), {"X": "glass"}),
    "partition": (6, ("SOS", "SOS"), {}),
    "office_chair": (1, ("O ", "OO", "S "), {}),
    "kiosk_stool": (1, ("O", "S"), {}),
    "plastic_chair": (2, ("W ", "WW"), {}),
    "filing_cabinet": (1, ("SSS", "SCS", "SSS"), {}),
    "sleek_cabinet": (1, ("WWW", "WCW", "WWW"), {}),
    "pc": (1, ("SG", "SR"), {}),
    "laptop": (1, ("G", "R", "S"), {}),
    "desktop_computer": (1, ("SSS", "SGS", "SRS"), {}),
    "server_rack": (1, ("SRS", "SRS", "SRS"), {}),
    "desk_lamp": (1, ("DS", " S"), {}),
    "desk_phone": (1, ("NNN", "RSR"), {}),
    "photocopier": (1, ("SGS", "SRS", "SAS"), {}),
    "whiteboard": (2, ("WWW", "SSS"), {}),
    "water_cooler": (1, ("X", "U", "W"), {"X": "glass"}),
    # shops, stores and works
    "goods_shelf": (2, ("S S", "SSS", "S S"), {}),
    "checkout": (1, ("SSS", "WWW", "SRS"), {}),
    "till": (1, ("GR", "SS"), {}),
    "serve_over": (1, ("GGG", "WWW", "WEW"), {}),
    "fridge_cabinet": (1, ("WWW", "GCG", "WEW"), {}),
    "chest_freezer": (1, ("GGG", "WCW", "WEW"), {}),
    "cardboard_boxes": (4, ("AAA", "A A", "AAA"), {}),
    "crate_stack": (2, ("PPP", "PCP", "PPP"), {}),
    "pallet": (2, ("XXX", "X X"), {"X": "#wooden_slabs"}),
    "conveyor": (6, ("XXX", "SRS"), {"X": "dried_kelp"}),
    "factory_press": (1, ("SXS", "SRS", "SSS"), {"X": "piston"}),
    "control_desk": (1, ("GRG", "SSS"), {}),
    "control_cabinet": (1, ("SRS", "SXS", "SSS"), {"X": "lever"}),
}

SHAPELESS = {  # item: (count, ingredients)
    "stop": (4, ("@ribbed_steel", "red_dye", "white_dye")),
    "white_picket_fence_gate": (1, ("#fence_gates", "white_dye")),
    "graffiti": (4, ("red_dye", "yellow_dye", "blue_dye", "sugar")),
    "kitchen_sink": (1, ("@kitchen_unit", "bucket")),
    "workstation": (1, ("@desk", "@desktop_computer")),
    "paper_tray": (2, ("paper", "paper", "@ribbed_steel")),
    "folder_stack": (2, ("paper", "paper", "yellow_dye")),
    "desk_organiser": (2, ("stick", "paper", "feather")),
    "boxed_pallet": (1, ("@pallet", "@cardboard_boxes")),
    "drum_pallet": (1, ("@pallet", "cauldron")),
    "sack_pallet": (1, ("@pallet", "white_wool")),
    "van": (1, ("@car", "chest")),
    "parked_car": (1, ("@car",)),
    "parked_van": (1, ("@van",)),
    **{f"chemical_{c}_bucket": (1, ("bucket", "slime_ball", f"{c}_dye")) for c in DYES},
}

CUT = [  # from, how many, what
    # roads and paving
    ("@asphalt", 1, "asphalt_line asphalt_half_broken_line asphalt_crosswalk asphalt_stop_line asphalt_manhole asphalt_pothole "
                    "worn_asphalt worn_asphalt_crack worn_asphalt_pothole worn_asphalt_half_broken_line worn_asphalt_crosswalk "
                    "worn_asphalt_stop_line worn_asphalt_manhole"),
    ("@asphalt", 2, "asphalt_slab asphalt_slab_half_broken_line asphalt_slab_kerb worn_asphalt_slab"),
    ("@worn_asphalt", 1, "worn_asphalt_crack worn_asphalt_pothole worn_asphalt_half_broken_line worn_asphalt_crosswalk "
                         "worn_asphalt_stop_line worn_asphalt_manhole"),
    ("@worn_asphalt", 2, "worn_asphalt_slab"),
    ("smooth_stone", 1, "paving_slabs market_paving"),
    ("smooth_stone", 2, "kerb paving_slab market_paving_slab"),
    ("smooth_stone", 4, "stepping_stone"),
    ("sand", 1, "raked_sand"),
    # walls and floors
    ("light_gray_concrete", 1, "grimy_concrete stained_concrete grimy_tiles concrete_stairs"),
    ("light_gray_concrete", 2, "concrete_platform"),
    ("gray_concrete", 1, "dark_concrete"),
    ("white_concrete", 1, "white_composite_panel"),
    ("gray_wool", 1, "carpeted_stairs"), ("gray_wool", 2, "carpeted_platform"),
    ("polished_diorite", 1, "terrazzo_stairs"), ("polished_diorite", 2, "terrazzo_platform"),
    ("calcite", 1, "white_marble polished_white_marble"), ("@white_marble", 1, "polished_white_marble"),
    ("blackstone", 1, "black_marble polished_black_marble"), ("@black_marble", 1, "polished_black_marble"),
    ("dark_prismarine", 1, "green_marble"),
    ("obsidian", 4, "obsidian_panel"),
    ("glass", 1, "seamless_glass frosted_glass smoked_glass mirror_glass amber_glass corporate_glass"),
    ("deepslate_tiles", 1, "slate_tile"), ("@slate_tile", 1, "slate_tile_roof slate_tile_top_roof"),
    ("bricks", 1, "clay_tile"), ("@clay_tile", 1, "clay_tile_roof clay_tile_top_roof"),
    ("@wood_slat", 1, "wood_slat_roof wood_slat_top_roof"),
    *[(f"{w}_planks", n, " ".join(f"{w}_{s}_{p}" for s in ("open", "closed") for p in ps))
      for w in WOODS for n, ps in ((1, ("stairs",)), (2, ("platform", "balcony")), (4, ("railing",)))],
    # steel, by what it is cut from: the sheet, the post, the mesh
    ("@ribbed_steel", 1, "dark_metal_panel gunmetal_plating chrome_plating carbon_panel patched_sheet_metal rusted_panel "
                         "rusted_ribbed_steel fire_escape_stairs metal_bench"),
    ("@ribbed_steel", 2, "vent_box wall_duct junction_box fire_escape_grate"),
    ("@ribbed_steel", 4, "vent_grille vent_plate wall_pipe fire_escape_railing"),
    ("@steel_post", 1, "rusty_post steel_truss rusty_truss roadsign_rod metal_ladder rusty_metal_ladder rack_upright rack_beam banner_bracket "
                       "cable_bracket festoon_bracket whip_aerial yagi_aerial towel_rack crane_cable crane_hook crane_grab clothes_rail "
                       "round_clothes_rail shop_basket_stack"),
    ("@chainlink_fence", 1, " ".join(f"{w}{k}_fence{g}" for k in ("chainlink", "sheet", "corrugated") for w in ("", "worn_", "rusty_")
                                     for g in ("", "_gate") if w + k + g != "chainlink") + " cell_bars"),
    # one of a family from another
    ("@stop", 1, None),  # every other road sign: filled in from gen_kit's table
    ("@strip_light", 1, "flickering_strip_light"),
    ("@cable_spool", 4, "power_cable"),
    ("@mailbox", 1, "white_mailbox mailbox_bank"),
    ("@vending_machine", 1, "wall_vending_machine"),
    ("@sofa", 1, "worn_sofa"), ("@leather_sofa", 1, "black_leather_sofa"),
    ("@kitchen_unit", 1, "dark_kitchen_unit oak_kitchen_unit"), ("@kitchen_sink", 1, "dark_kitchen_sink oak_kitchen_sink"),
    ("@wall_unit", 1, "dark_wall_unit oak_wall_unit"),
    ("terracotta", 4, "mug"),
    ("@white_composite_panel", 2, "stall_panel blue_stall_panel"), ("@white_composite_panel", 1, "stall_door blue_stall_door"),
    ("@office_chair", 1, "black_office_chair"), ("@plastic_chair", 1, "red_plastic_chair"),
    ("@filing_cabinet", 1, "beige_filing_cabinet black_filing_cabinet metal_locker"),
    ("@sleek_cabinet", 1, "grey_cabinet dark_cabinet"),
    ("@desktop_computer", 1, "crt_terminal"), ("@tv", 1, "old_tv wall_screen"), ("@desk_phone", 1, "conference_phone"),
    ("@goods_shelf", 1, "peg_shelf tool_peg_shelf"),
    ("@fridge_cabinet", 1, "freezer_cabinet drinks_cooler"),
    ("@cardboard_boxes", 2, "flattened_cardboard"),
    ("black_wool", 2, "rubbish_bags"),
    ("@parked_car", 1, "wrecked_car"), ("@parked_van", 1, "wrecked_van"),
]


def _id(modid, name):
    return f"{modid}:{name[1:]}" if name[0] == "@" else f"#minecraft:{name[1:]}" if name[0] == "#" else f"minecraft:{name}"


def table(modid, signs):
    """{recipe name: its json}, for the recipes above."""
    out = {}
    for item, (count, rows, own) in SHAPED.items():
        key = {c: _id(modid, dict(KEY, **own)[c]) for c in sorted(set("".join(rows)) - {" "})}
        out[item] = {"type": "minecraft:crafting_shaped", "category": "misc", "pattern": list(rows), "key": key,
                     "result": {"id": f"{modid}:{item}", "count": count}}
    for item, (count, parts) in SHAPELESS.items():
        out[item] = {"type": "minecraft:crafting_shapeless", "category": "misc", "ingredients": [_id(modid, p) for p in parts],
                     "result": {"id": f"{modid}:{item}", "count": count}}
    for source, count, items in CUT:
        for item in (items.split() if items else signs):
            out[f"{item}_from_{source.lstrip('@')}_stonecutting"] = {
                "type": "minecraft:stonecutting", "ingredient": _id(modid, source), "result": {"id": f"{modid}:{item}", "count": count}}
    return out


def write_all(write, data, modid, signs):
    for name, recipe in table(modid, signs).items():
        write(os.path.join(data, modid, "recipe", name + ".json"), recipe)
        if recipe["type"] == "minecraft:stonecutting":
            continue  # (the stonecutter lists what it can cut: the recipe book has no page for it)
        first = next((i for i in list(recipe.get("key", {}).values()) + recipe.get("ingredients", []) if i.startswith(modid)),
                     (list(recipe.get("key", {}).values()) + recipe.get("ingredients", []))[0])
        have = "has_" + first.split(":")[1]
        write(os.path.join(data, modid, "advancement/recipes", name + ".json"), {
            "parent": "minecraft:recipes/root",
            "criteria": {have: {"conditions": {"items": [{"items": first}]}, "trigger": "minecraft:inventory_changed"},
                         "has_the_recipe": {"conditions": {"recipe": f"{modid}:{name}"}, "trigger": "minecraft:recipe_unlocked"}},
            "requirements": [["has_the_recipe", have]], "rewards": {"recipes": [f"{modid}:{name}"]}})


def check(bad, assets, data, modid, exempt=()):
    """Every item can be made, from things that exist and can be had; and no grid or cut has two answers, ours or vanilla's."""
    ours = {f"{modid}:{os.path.basename(f)[:-5]}" for f in glob.glob(os.path.join(assets, "items/*.json"))}
    recipes = {f"{modid}:{os.path.basename(f)[:-5]}": json.load(open(f)) for f in glob.glob(os.path.join(data, modid, "recipe/*.json"))}
    line = re.search(r"^minecraft_version=(\S+)", open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gradle.properties")).read(), re.M).group(1)
    jar = next(iter(glob.glob(os.path.expanduser(f"~/.gradle/caches/neoformruntime/artifacts/minecraft_{line}_client.jar"))), None)
    vanilla, tags, theirs = None, {}, {}
    if jar:
        z = zipfile.ZipFile(jar)
        names = z.namelist()
        vanilla = {"minecraft:" + n[len("assets/minecraft/items/"):-5] for n in names if n.startswith("assets/minecraft/items/") and n.endswith(".json")}
        for n in names:
            if n.startswith("data/minecraft/tags/item/") and n.endswith(".json"):
                tags["#minecraft:" + n[len("data/minecraft/tags/item/"):-5]] = json.loads(z.read(n))["values"]
            if n.startswith("data/minecraft/recipe/") and n.endswith(".json"):
                theirs[n] = json.loads(z.read(n))
    else:
        print("recipes: no vanilla jar here, so ingredients and clashes with vanilla's recipes were NOT checked")

    def members(i):
        if isinstance(i, list):
            return frozenset(m for one in i for m in members(one))
        return frozenset(m for one in tags.get(i, []) for m in members(one)) if i.startswith("#") else frozenset([i])

    def grid(r):
        """What the recipe answers to: comparable between two of a kind."""
        kind = r["type"].split(":")[1]
        if kind == "crafting_shaped":
            w = max(map(len, r["pattern"]))
            return kind, tuple(tuple(members(r["key"][c]) if c != " " else None for c in row.ljust(w)) for row in r["pattern"])
        if kind == "crafting_shapeless":
            return kind, tuple(sorted((members(i) for i in r["ingredients"]), key=sorted))
        return None, None

    made = collections.defaultdict(list)
    for name, r in recipes.items():
        parts = list(r.get("key", {}).values()) + r.get("ingredients", []) + ([r["ingredient"]] if "ingredient" in r else [])
        made[r["result"]["id"]].append(parts)
        if r["result"]["id"] not in ours:
            bad.append(f"recipe {name} makes {r['result']['id']}, which is no item of the kit")
        for p in parts:
            if p.startswith(modid) and p not in ours or vanilla and p.startswith("minecraft:") and p not in vanilla or p.startswith("#") and tags and not members(p):
                bad.append(f"recipe {name} asks for {p}, which there is none of")
    can, more = set(), True
    while more:  # what can be made from vanilla's things, then from those, and so on
        new = {i for i, ways in made.items() if i not in can and any(all(not p.startswith(modid) or p in can for p in w) for w in ways)}
        can |= new
        more = bool(new)
    for i in sorted(ours - can):
        if i.split(":")[1] not in exempt:
            bad.append(f"{i} cannot be made")
    seen = [(n, grid(r)) for n, r in list(recipes.items()) + list(theirs.items())]
    mine = [(n, g) for n, g in seen[:len(recipes)] if g[0]]

    def meet(a, b):
        if a[0] != b[0] or len(a[1]) != len(b[1]):
            return False
        if a[0] == "crafting_shaped":
            one = lambda x, y: x is None and y is None or bool(x and y and x & y)
            return len(a[1][0]) == len(b[1][0]) and any(all(one(x, y) for ra, rb in zip(a[1], [q[::s] for q in b[1]]) for x, y in zip(ra, rb)) for s in (1, -1))
        left = list(b[1])
        for x in a[1]:
            hit = next((y for y in left if x & y), None)
            if hit is None:
                return False
            left.remove(hit)
        return True
    for k, (n, g) in enumerate(mine):
        for m, h in mine[k + 1:] + [s for s in seen[len(recipes):] if s[1][0]]:
            if meet(g, h):
                bad.append(f"recipes {n} and {m} answer to the same grid")
    kinds = collections.Counter(r["type"].split(":")[1] for r in recipes.values())
    print(f"recipes: {len(recipes)} ({', '.join(f'{v} {k}' for k, v in sorted(kinds.items()))}) for {len(can)} of {len(ours)} items")
