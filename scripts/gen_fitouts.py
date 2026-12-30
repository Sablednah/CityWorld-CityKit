#!/usr/bin/env python3
"""Refits CityWorld's old hand-built schematics with the City Kit's blocks (cityworld:schematic_fitout files).

    gen_fitouts.py [--write] [--maps] [name ...]

The builds are from Minecraft 1.8 and 1.12: a school desk there is a fence with a pressure plate on it, a lavatory a
cauldron, a locker three crafting tables. Each cell that stands for something is told by what is round it and becomes
the kit's block for it; the build itself is not touched, so a world without the kit has it as it was built (the owner,
2026-12-30: "some of the schematics could do with city kit upgrading them ... or upgrade them like the gas pumps").
Needs CityWorld's repo beside this one (or CITYWORLD=<its folder>). Without --write it only counts.
"""
import collections, gzip, json, os, re, struct, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CITY = os.environ.get('CITYWORLD', os.path.join(os.path.dirname(HERE), 'CityWorld-ReForged'))
SCHEMATICS = os.path.join(CITY, 'src/main/resources/cityworld/schematics')
OUT = os.path.join(HERE, 'src/main/resources/data/cityworld_citykit/cityworld/schematic_fitout')
WAYS = {'north': (0, -1), 'south': (0, 1), 'west': (-1, 0), 'east': (1, 0)}
BACK = {'north': 'south', 'south': 'north', 'west': 'east', 'east': 'west'}
K = 'cityworld_citykit:'


def nbt(b):
    i = 0

    def rd(f, n):
        nonlocal i
        v = struct.unpack_from('>' + f, b, i)[0]
        i += n
        return v

    def text():
        nonlocal i
        n = rd('H', 2)
        i += n
        return b[i - n:i].decode('utf8', 'replace')

    def val(t):
        nonlocal i
        if t in (1, 2, 3, 4, 5, 6):
            return rd(' bhiqfd'[t], (0, 1, 2, 4, 8, 4, 8)[t])
        if t == 7:
            n = rd('i', 4)
            i += n
            return b[i - n:i]
        if t == 8:
            return text()
        if t == 9:
            k, n = rd('b', 1), rd('i', 4)
            return [val(k) for _ in range(n)]
        if t == 10:
            out = {}
            while True:
                k = rd('b', 1)
                if k == 0:
                    return out
                name = text()
                out[name] = val(k)
        n = rd('i', 4)
        return [rd('i' if t == 11 else 'q', 4 if t == 11 else 8) for _ in range(n)]

    t = rd('b', 1)
    text()
    return val(t)


class Build:
    """A .schem: {(x, y, z): 'name[props]'} without air."""

    def __init__(self, path):
        raw = open(path, 'rb').read()
        d = nbt(gzip.decompress(raw) if raw[:2] == b'\x1f\x8b' else raw)
        d = d.get('Schematic', d)
        self.w, self.h, self.l = (d[k] & 0xffff for k in ('Width', 'Height', 'Length'))
        self.at, self.new = {}, {}
        if isinstance(d.get('Blocks'), bytes):      # an old .schematic: 'id:data' for each cell
            for n, (k, v) in enumerate(zip(d['Blocks'], d['Data'])):
                if k:
                    self.at[(n % self.w, n // (self.w * self.l), n // self.w % self.l)] = '%d:%d' % (k & 255, v & 15)
            return
        c = d.get('Blocks', d)
        names = {v: k for k, v in c['Palette'].items()}
        data, at, n = c.get('Data', c.get('BlockData')), 0, 0
        while at < len(data):
            v = shift = 0
            while True:
                q = data[at]
                at += 1
                v |= (q & 127) << shift
                shift += 7
                if q < 128:
                    break
            k = names[v].replace('minecraft:', '')
            if k != 'air':
                self.at[(n % self.w, n // (self.w * self.l), n // self.w % self.l)] = k
            n += 1

    def name(self, x, y, z):
        return self.at.get((x, y, z), 'air').split('[')[0]

    def prop(self, x, y, z, key):
        m = re.search(r'[\[,]%s=([^,\]]+)' % key, self.at.get((x, y, z), ''))
        return m and m.group(1)

    def open(self, x, y, z):
        return self.name(x, y, z) == 'air'

    def set(self, x, y, z, block):
        self.new.setdefault((x, y, z), block)

    def tie(self, x, y, z):
        h = (x * 7919 + y * 104729 + z * 1299709 + 12345) & 0xffffffff
        h = (h ^ (h >> 15)) * 0x2c1b3c6d & 0xffffffff
        h = (h ^ (h >> 12)) * 0x297a2d39 & 0xffffffff
        return ((h ^ (h >> 15)) & 0xffff) / 65536


def kit(name, **props):
    return K + name + ('[%s]' % ','.join('%s=%s' % (k, str(v).lower()) for k, v in props.items()) if props else '')


def seats(b, kind='spruce_stairs', chair='plastic_chair', other='red_plastic_chair', floors=()):
    """A desk made of a fence with a plate on it, and the stair somebody sits on at it."""
    sat = {}
    for (x, y, z), s in b.at.items():
        if y not in floors or b.name(x, y, z) != 'oak_fence' or not ('pressure_plate' in b.name(x, y + 1, z) or b.open(x, y + 1, z)):
            continue            # (a few have lost their plate)
        # the side it is sat at: a chair beside it with its back away from it
        for way, (a, c) in WAYS.items():
            if b.name(x + a, y, z + c) == kind and b.prop(x + a, y, z + c, 'facing') == way \
                    and b.prop(x + a, y, z + c, 'half') == 'bottom':
                sat[(x, y, z)] = way
                break
    return sat


def desk_top(b, x, y, z, side):
    t = b.tie(x, y, z)
    if t < 0.22:
        return kit('folder_stack', facing=side, style=int(t * 100) % 4)
    if t < 0.30:
        return kit('laptop', facing=side)
    return 'minecraft:air'


def out_of_wall(b, x, y, z):
    """The way a thing against a wall looks: from a full wall behind it to open floor before it."""
    best = None
    for way, (a, c) in WAYS.items():
        if b.open(x + a, y, z + c) and b.open(x + a, y + 1, z + c):
            solid = b.name(x - a, y, z - c) in ('clay', 'stone_bricks')
            if best is None or solid and not best[1]:
                best = (way, solid)
    return best and best[0]


def midwich():
    b = Build(os.path.join(SCHEMATICS, 'Municipal/midwich.schem'))
    floors = (8, 13)
    # the washrooms, by the north east stairs: three cubicles a room, two rooms a floor. The third is made the basin
    for y in floors:
        for back in (12, 16):
            assert b.name(52, y, back) == 'cauldron' and b.name(52, y, back + 1) == 'oak_door', 'the washrooms have moved'
            for x in (51, 53, 55):
                for z in (back, back + 1):
                    for up, half in ((0, 'lower'), (1, 'upper')):
                        assert b.name(x, y + up, z) == 'clay'
                        b.set(x, y + up, z, kit('stall_panel', facing='south', front=z != back, half=half))
            for x in (52, 54):
                b.set(x, y, back, kit('toilet', facing='south'))
                for up, half in ((0, 'lower'), (1, 'upper')):
                    b.set(x, y + up, back + 1, kit('stall_door', facing='north', half=half, hinge='left', open=False))
            b.set(56, y, back, kit('basin', facing='south'))
            for up in (0, 1):
                b.set(56, y + up, back + 1, 'minecraft:air')
            b.set(53, y + 1, back + 2, kit('hand_dryer', facing='north'))
    # the desks of the classes, and whatever else is a fence with a plate on it
    sat = seats(b, floors=floors)
    for (x, y, z), side in sat.items():
        b.set(x, y, z, kit('desk', facing=side))
        b.set(x, y + 1, z, desk_top(b, x, y, z, side))
    for (x, y, z), s in list(b.at.items()):
        if y not in floors:
            continue
        n = b.name(x, y, z)
        if n == 'spruce_slab' and b.prop(x, y, z, 'type') == 'top':
            # the teacher's desk: a top slab between two stairs upside down, the chair behind the middle of it
            for way, (a, c) in WAYS.items():
                if b.name(x + a, y, z + c) == 'spruce_stairs' and b.prop(x + a, y, z + c, 'half') == 'bottom':
                    side = way
                    b.set(x + a, y, z + c, kit('office_chair', facing=BACK[way]))
            for a, c in WAYS.values():
                if b.name(x + a, y, z + c) == 'spruce_stairs' and b.prop(x + a, y, z + c, 'half') == 'top':
                    b.set(x + a, y, z + c, kit('metal_desk', facing=side))
            b.set(x, y, z, kit('metal_desk', facing=side))
            if b.open(x, y + 1, z):
                b.set(x, y + 1, z, kit('crt_terminal', facing=side))
            # the board on the wall behind the chair, at head height and over it
            a, c = WAYS[side]
            far = next((k for k in range(1, 6) if not b.open(x + a * k, y + 2, z + c * k)), None)
            if far and far > 1:
                for i in range(-2, 3):
                    bx, bz = x + a * (far - 1) + (i if a == 0 else 0), z + c * (far - 1) + (i if c == 0 else 0)
                    if b.open(bx, y + 1, bz) and not b.open(bx + a, y + 1, bz + c) and (b.open(bx, y, bz) or i != 0):
                        turned = i if side in ('south', 'west') else -i
                        b.set(bx, y + 1, bz, kit('whiteboard', facing=BACK[side], style=int(b.tie(bx, y, bz) * 4),
                                                 left=turned > -2, right=turned < 2))
    for (x, y, z), s in list(b.at.items()):
        if y not in floors:
            continue
        n = b.name(x, y, z)
        if n in ('spruce_stairs', 'birch_stairs') and b.prop(x, y, z, 'half') == 'bottom' and (x, y, z) not in b.new:
            # the stairs of the building go on up; a chair has nothing over it
            back = b.prop(x, y, z, 'facing')
            a, c = WAYS[back]
            if 'stairs' in b.name(x + a, y + 1, z + c) or 'stairs' in b.name(x - a, y - 1, z - c) \
                    or not b.open(x, y + 1, z) or 'stairs' in b.name(x + a, y, z + c) and n == 'spruce_stairs' and z in (46, 47, 48) and x > 48:
                continue
            chair = 'black_office_chair' if n == 'birch_stairs' else 'red_plastic_chair' if (x // 16 + y) % 2 else 'plastic_chair'
            b.set(x, y, z, kit(chair, facing=BACK[back]))
        elif n == 'oak_fence' and 'pressure_plate' in b.name(x, y + 1, z) and (x, y, z) not in b.new:
            walls = [w for w, (a, c) in WAYS.items() if b.name(x + a, y, z + c) in ('clay', 'stone_bricks')]
            side = out_of_wall(b, x, y, z)
            if walls and side:      # against a wall with nobody at it: a cupboard, books on some
                b.set(x, y, z, kit('grey_cabinet', facing=BACK[walls[0]], open=False))
                b.set(x, y + 1, z, desk_top(b, x, y, z, BACK[walls[0]]))
            else:                   # the canteen's tables, the library's
                b.set(x, y, z, kit('folding_table', facing='north' if b.name(x, y, z + 1) == 'oak_fence' or b.name(x, y, z - 1) == 'oak_fence' else 'east'))
                b.set(x, y + 1, z, 'minecraft:air')
        elif n == 'crafting_table':
            # cupboards: lockers along the corridors, cabinets in the rooms
            side = out_of_wall(b, x, y, z)
            corridor = 16 <= x <= 19 or 45 <= x <= 48
            up = y
            while side and b.name(x, up, z) == 'crafting_table':
                t = b.tie(x, up, z)
                if x == 26 and y == 8 and z >= 47:
                    b.set(x, up, z, kit('kitchen_unit', facing='west', shape='straight'))
                elif corridor:
                    b.set(x, up, z, kit('sleek_cabinet' if t < 0.06 else 'metal_locker', facing=side, open=False))
                else:
                    b.set(x, up, z, kit('sleek_cabinet' if t < 0.12 else 'grey_cabinet', facing=side, open=False))
                up += 1
        elif n == 'smooth_stone_slab' and (16 <= x <= 19 or 45 <= x <= 48):
            walls = [w for w, (a, c) in WAYS.items() if b.name(x + a, y, z + c) == 'clay']
            if walls:
                b.set(x, y, z, kit('metal_bench', facing=walls[0], half='bottom', shape='straight'))
        elif n == 'furnace' and b.prop(x, y, z, 'facing'):
            side = out_of_wall(b, x, y, z)
            if side:
                b.set(x, y, z, kit('oven', facing=side, lit=False))
                if b.name(x, y + 1, z) == 'dispenser':
                    b.set(x, y + 1, z, 'minecraft:air')
                    if b.name(x, y + 2, z) != 'air':
                        b.set(x, y + 1, z, kit('oven_hood', facing=side))
    return b


def condo():
    """The flats of the Condo: a kitchen of iron blocks with cauldrons for sinks, a lavatory that is one, a sofa of stairs with
    signs for arms. The east flat of a storey is the west one the other way round."""
    b = Build(os.path.join(SCHEMATICS, 'Midrise/Condo.schematic'))
    wide = b.w - 1

    def both(x, y, z, name, facing, **props):
        b.set(x, y, z, kit(name, facing=facing, **props))
        turned = {'east': 'west', 'west': 'east'}.get(facing, facing)
        hand = {k: v.replace('left', '#').replace('right', 'left').replace('#', 'right') if isinstance(v, str) else v for k, v in props.items()}
        b.set(wide - x, y, z, kit(name, facing=turned, **hand))

    # kitchens, two to a storey: the worktop under its iron, a bar across the room from it, the fridge at the end of the worktop
    for y, z in ((3, 13), (10, 5)):
        assert [b.name(x, y, z) for x in (8, 9, 10)] == ['61:%s' % b.at[(8, y, z)][3:], '118:3', '118:3'], 'the kitchens have moved'
        both(8, y, z, 'oven', 'south', lit=False)
        both(9, y, z, 'kitchen_sink', 'south', shape='straight')
        both(10, y, z, 'kitchen_unit', 'south', shape='straight')
        for x in (8, 9, 10):
            assert b.name(x, y, z + 3) == '42:0' and b.name(x, y + 1, z + 3) == 'air'
            both(x, y, z + 3, 'kitchen_unit', 'north', shape='straight')
        both(8, y + 1, z + 3, 'toaster', 'north')
        both(10, y + 1, z + 3, 'kettle', 'north')
        assert b.open(8, y, z + 1) and b.open(8, y + 1, z + 1)
        both(8, y, z + 1, 'fridge_freezer', 'east', half='lower')
        both(8, y + 1, z + 1, 'fridge_freezer', 'east', half='upper')
        # the lounge: the end of the sofa beside its corner, the corner, and three along the wall
        end = z + 11 if y == 3 else z + 18
        assert b.at[(12, y, end)] == '53:3' and b.at[(13, y, end + 1)][:3] == '53:', 'the lounges have moved'
        both(12, y, end, 'leather_sofa', 'south', shape='straight')
        both(13, y, end, 'leather_sofa', 'south', shape='inner_right')
        for z2 in (end + 1, end + 2, end + 3):
            both(13, y, z2, 'leather_sofa', 'west', shape='straight')
        for x, z2 in ((11, end), (13, end + 4)):
            for x2 in (x, wide - x):
                if b.at.get((x2, y, z2), '')[:3] == '68:':
                    b.set(x2, y, z2, 'minecraft:air')
    for (x, y, z), s in b.at.items():
        if s == '118:3' and (x, y, z) not in b.new:
            side = next(w for w, (i, k) in WAYS.items() if b.open(x + i, y, z + k))
            b.set(x, y, z, kit('toilet', facing=side))
    return b


BUILDS = {'midwich': midwich, 'Condo': condo}


def main():
    names = [a for a in sys.argv[1:] if not a.startswith('--')] or list(BUILDS)
    for name in names:
        b = BUILDS[name]()
        counts = collections.Counter(v.split('[')[0].split(':')[1] for v in b.new.values())
        print(name, len(b.new), 'cells:', ', '.join('%s %d' % c for c in counts.most_common()))
        if '--maps' in sys.argv and name == 'midwich':
            for y in (8, 9, 13, 14):
                print('y', y)
                marks = dict(desk='d', metal_desk='D', plastic_chair='c', red_plastic_chair='c', office_chair='C', black_office_chair='C',
                             toilet='T', stall_panel='|', stall_door='/', basin='u', hand_dryer='h', grey_cabinet='g', sleek_cabinet='G',
                             metal_locker='L', metal_bench='=', folding_table='t', whiteboard='w', oven='o', oven_hood='O', kitchen_unit='k',
                             crt_terminal='m', folder_stack='f', laptop='l', air=' ')
                for z in range(11, 55):
                    print('%3d ' % z + ''.join(marks[b.new[(x, y, z)].split('[')[0].split(':')[1]] if (x, y, z) in b.new
                                               else '.' if b.open(x, y, z) else '#' if b.name(x, y, z) in ('clay', 'stone_bricks') else '%'
                                               for x in range(7, 58)))
        if '--write' in sys.argv:
            out = {'schematic': name, 'blocks': [{'pos': list(p), 'block': v} for p, v in sorted(b.new.items(), key=lambda e: (e[0][1], e[0][2], e[0][0]))]}
            with open(os.path.join(OUT, 'citykit_%s.json' % name.lower()), 'w') as f:
                f.write('{\n "schematic": "%s",\n "blocks": [\n' % name + ',\n'.join('  ' + json.dumps(e) for e in out['blocks']) + '\n ]\n}\n')


main()
