#!/usr/bin/env python3
"""Generates the "on a crossarm" models and blockstates for the insulators and cutoff switches.

Run from the repository root:

    python scripts/gen_insulator_seats.py

A crossarm sits flush against its pole, at the back of its block (BlockCrossarm), so an insulator
standing on one has to move back towards the pole to sit on the arm's centre line: SEAT_SHIFT, the
distance from the middle of a block to the middle of the arm. BlockInsulatorBase reports the way it
moves as the `seat` property (none, or the way to the pole), and TileEntityInsulatorBase moves the
wire point and box by the same amount.

The insulators' own models are hand-made JSON, rotated to each facing by the blockstate's `y`.
Forge keeps only one model state per variant, so the shift can't be a second, per-property
transform; instead this writes four shifted copies of each model (`<model>_seat_<n|e|s|w>`, shifted
in the model's own directions) and lists every facing x seat combination in the blockstate, picking
the copy whose shift, once the facing's rotation is applied, points the right way. Rerun it after
editing an insulator's model.

Blocks that hang from their back (side-mount and dead-end insulators, cutoff switches) are fixed to
an arm's front face, back face or an end instead: the `arm` property (ArmSeat in Java), worked out
from the block behind them. Their moves are fixed in the block's own facing frame (closing the
10 px gap to an arm's front face, or 5 px sideways to an end's centre line, and lifting the wire
point to the arm's centre line), so each model needs only one copy per kind,
`<model>_arm_<front|back|end_left|end_right>`, whatever the facing. Which models these are is
read from the Java sources (InsulatorGeometry presets, the cutoff blocks), and the lifts must match
InsulatorGeometry and BlockCutoffSwitchBase.ARM_LIFT_PX.

A side-mount insulator's copies also get LADWP's small side-mount bracket (issue #46): a galvanized
cradle round the insulator's base, hooked over the top of the arm and bolted down through it, fitted
to each model's own base. It is drawn in the model, not the arm, so the arm needs no more state;
nothing moves, so the wire point and box are unchanged. Dead-ends and cutoffs keep the arm's plain
eyebolt.
"""

import glob
import json
import os
import re

import model_uv

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'main', 'resources', 'assets', 'realgrid')
MODEL_DIR = os.path.join(ROOT, 'models', 'block')
BLOCKSTATE_DIR = os.path.join(ROOT, 'blockstates')

SEAT_SHIFT = 5          # pixels: block centre (8) to the arm's centre line (13, the arm is 10-16)

# The top-mounted insulators (InsulatorGeometry VISE_TOP, F_NECK, POST_TOP), by registry name.
TOP_INSULATORS = [
    'hendrix_vti_2core', 'hendrix_vti_3core', 'hendrix_vti_3core_small',
    'locke_insulator_2core_new', 'locke_insulator_2core_old', 'locke_insulator_3core_new', 'locke_insulator_3core_old',
    'large_maclean_porcelain_insulator_new', 'small_maclean_porcelain_insulator_new',
    'small_maclean_porcelain_insulator_new_2', 'large_maclean_porcelain_insulator_old',
    'small_maclean_porcelain_insulator_old',
    'maclean_pti_2core', 'maclean_pti_3core', 'maclean_pti_5core', 'maclean_pti_5core_2', 'maclean_pti_5core_3',
    'maclean_pti_6core',
]

JAVA = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'main', 'java', 'com', 'micatechnologies',
                    'realgrid', 'blocks')

# Pixels each kind of back-hung block rises on an arm (InsulatorGeometry / BlockCutoffSwitchBase).
LIFTS = {'SIDE_MOUNT': 4, 'DEAD_END': 2, 'CUTOFF': 2}
FRONT_GAP = 10          # pixels from an arm block's front to the arm's front face
END_SHIFT = 5           # pixels from a block's centre to the arm's centre line
ARM_KINDS = ('front', 'back', 'end_left', 'end_right')

# (dx, dz) per direction, in block coordinates (north is -z).
DIRS = {'north': (0, -1), 'east': (1, 0), 'south': (0, 1), 'west': (-1, 0)}
SHORT = {'north': 'n', 'east': 'e', 'south': 's', 'west': 'w'}


def rotate(d, y):
    """A blockstate 'y' turns the model clockwise seen from above: north becomes east at 90."""
    dx, dz = d
    for _ in range((y // 90) % 4):
        dx, dz = -dz, dx
    return dx, dz


def direction_of(d):
    return next(name for name, v in DIRS.items() if v == d)


def shifted(model, d):
    dx, dz = (v * SEAT_SHIFT for v in DIRS[d])
    out = json.loads(json.dumps(model))
    for e in out.get('elements', []):
        for k in ('from', 'to'):
            e[k] = [e[k][0] + dx, e[k][1], e[k][2] + dz]
        if 'rotation' in e and 'origin' in e['rotation']:
            o = e['rotation']['origin']
            e['rotation']['origin'] = [o[0] + dx, o[1], o[2] + dz]
    return out


def cw(d):
    return -d[1], d[0]


def ccw(d):
    return d[1], -d[0]


BRACKET_TEXTURE = 'realgrid:blocks/crossarm_galvanized'
BRACKET_PLATE = 0.6                     # the bracket's plate thickness, in pixels


def rotate_point(p, y):
    """A point turned as a blockstate 'y' turns a model: clockwise seen from above, about the block's centre."""
    x, yy, z = p
    for _ in range((y // 90) % 4):
        x, z = 16 - z, x
    return [x, yy, z]


def with_bracket(model, y_north, lift):
    """The model with LADWP's side-mount bracket added (issue #46).

    The bracket is laid out facing north, then turned into the model's own frame. Facing north, the
    insulator reaches out along -z with its base at the back of its block (z 16), against the arm.
    Whatever the seat, before the seat's shift the arm's face is at z 16, and before the lift its top
    is at y 16 - lift and its bottom 6 px lower."""
    north = [[rotate_point(e['from'], y_north), rotate_point(e['to'], y_north)] for e in model.get('elements', [])]
    base = [pts for pts in north if max(pts[0][2], pts[1][2]) >= 15.4]       # the pieces against the arm
    if not base:
        return model
    x0 = min(min(a[0], b[0]) for a, b in base)
    x1 = max(max(a[0], b[0]) for a, b in base)
    y0 = min(min(a[1], b[1]) for a, b in base)
    t = BRACKET_PLATE
    top, bottom = 16 - lift, 10 - lift
    boxes = [
        ((x0 - t, y0 - t, 13.5), (x1 + t, y0, 16)),            # seat under the insulator's base
        ((x0 - t, y0 - t, 14.5), (x0, top + t, 16)),           # a cheek up each side of it
        ((x1, y0 - t, 14.5), (x1 + t, top + t, 16)),
        ((x0 - t, top, 14.5), (x1 + t, top + t, 21)),          # lip hooked over the arm's top
        ((7, top + t, 18), (9, top + 2 * t, 20)),              # through-bolt: nut on top of the arm
        ((7, bottom - t, 18), (9, bottom, 20)),                # and under it
    ]
    out = json.loads(json.dumps(model))
    out.setdefault('textures', {})['rg_bracket'] = BRACKET_TEXTURE
    back = -y_north % 360
    for lo, hi in boxes:
        a, b = rotate_point(list(lo), back), rotate_point(list(hi), back)
        lo2 = [round(min(a[i], b[i]), 4) for i in range(3)]
        hi2 = [round(max(a[i], b[i]), 4) for i in range(3)]
        out['elements'].append({'name': 'side_mount_bracket', 'from': lo2, 'to': hi2,
                                'faces': model_uv.faces(lo2, hi2, '#rg_bracket')})
    return out


def back_hung():
    """(registry name, lift, kind) of every side-mount and dead-end insulator and every cutoff switch."""
    out = []
    for te in sorted(glob.glob(os.path.join(JAVA, 'insulators', 'TileEntity*.java'))):
        m = re.search(r'InsulatorGeometry\.(DEAD_END|SIDE_MOUNT)(?:\.raisedBy\((-?[\d.]+)\))?',
                      open(te, encoding='utf-8').read())
        if not m:
            continue
        raise_px = float(m.group(2) or 0)                       # InsulatorGeometry.raisedBy
        lift = LIFTS[m.group(1)] - (int(raise_px) if raise_px == int(raise_px) else raise_px)
        block = os.path.join(os.path.dirname(te), 'Block' + os.path.basename(te)[len('TileEntity'):])
        reg = re.search(r'super\("([^"]+)"', open(block, encoding='utf-8').read())
        if reg:
            out.append((reg.group(1), lift, m.group(1)))
    for block in sorted(glob.glob(os.path.join(JAVA, 'cutoffs', 'BlockCutoffSwitch[0-9]*.java')) +
                        glob.glob(os.path.join(JAVA, 'cutoffs', 'BlockCutoffSwitch.java'))):
        reg = re.search(r'super\("([^"]+)"', open(block, encoding='utf-8').read())
        if reg:
            out.append((reg.group(1), LIFTS['CUTOFF'], 'CUTOFF'))
    return out


def moved(model, dx, dy, dz):
    out = json.loads(json.dumps(model))
    for e in out.get('elements', []):
        for k in ('from', 'to'):
            e[k] = [e[k][0] + dx, e[k][1] + dy, e[k][2] + dz]
        if 'rotation' in e and 'origin' in e['rotation']:
            o = e['rotation']['origin']
            e['rotation']['origin'] = [o[0] + dx, o[1] + dy, o[2] + dz]
    return out


def arm_offsets(y_north, lift):
    """Model-space (dx, dy, dz) per arm kind, for a model the blockstate turns by y_north to face north."""
    fwd = rotate(DIRS['north'], -y_north % 360)
    left, right = ccw(fwd), cw(fwd)
    return {
        'front': (-fwd[0] * FRONT_GAP, lift, -fwd[1] * FRONT_GAP),
        'back': (0, lift, 0),
        'end_left': (left[0] * END_SHIFT, lift, left[1] * END_SHIFT),
        'end_right': (right[0] * END_SHIFT, lift, right[1] * END_SHIFT),
    }


def model_path(base):
    return os.path.join(MODEL_DIR, base.split(':')[1].split('/', 1)[1] + '.json')


def back_hung_blockstate(reg, lift, kind):
    bs_path = os.path.join(BLOCKSTATE_DIR, reg + '.json')
    bs = json.load(open(bs_path, encoding='utf-8'))
    v = bs['variants']
    if 'facing' in v:                                            # first run: the hand-written form
        ys = {f: fv.get('y', 0) for f, fv in v['facing'].items()}
        actives = {a: av['custom']['base'] for a, av in v['active'].items()} if 'active' in v else None
    else:                                                         # rerun: read the combined form back
        ys, actives = {}, {}
        for k, val in v.items():
            if k == 'inventory' or 'arm=none' not in k:
                continue
            props = dict(kv.split('=') for kv in k.split(','))
            ys[props['facing']] = val.get('y', 0)
            if 'active' in props:
                actives[props['active']] = val['custom']['base']
        actives = actives or None
    default_base = bs['defaults']['custom']['base']
    bases = set(actives.values()) if actives else {default_base}
    offsets = arm_offsets(ys['north'], lift)
    for base in bases:
        model = json.load(open(model_path(base), encoding='utf-8'))
        if kind == 'SIDE_MOUNT':
            model = with_bracket(model, ys['north'], lift)
        for seat, off in offsets.items():
            with open(model_path(base)[:-5] + '_arm_%s.json' % seat, 'w', newline='\n') as f:
                json.dump(moved(model, *off), f, indent=2)
                f.write('\n')
    variants = {}
    for facing, y in ys.items():
        for seat in ('none',) + ARM_KINDS:
            for active, base in (actives.items() if actives else [(None, default_base)]):
                b = base if seat == 'none' else '%s_arm_%s' % (base, seat)
                key = 'active=%s,arm=%s,facing=%s' % (active, seat, facing) if active else 'arm=%s,facing=%s' % (seat, facing)
                variants[key] = {'model': bs['defaults']['model'], 'custom': {'base': b}, 'y': y}
    variants['inventory'] = v['inventory']
    bs['variants'] = variants
    with open(bs_path, 'w', newline='\n') as f:
        json.dump(bs, f, indent=2)
        f.write('\n')


def main():
    for reg, lift, kind in back_hung():
        back_hung_blockstate(reg, lift, kind)
    for reg in TOP_INSULATORS:
        bs_path = os.path.join(BLOCKSTATE_DIR, reg + '.json')
        bs = json.load(open(bs_path, encoding='utf-8'))
        base = bs['defaults']['custom']['base']                 # e.g. realgrid:block/hendrix_vti_2core
        name = base.split(':')[1].split('/', 1)[1]
        model = json.load(open(os.path.join(MODEL_DIR, name + '.json'), encoding='utf-8'))
        for d in DIRS:
            with open(os.path.join(MODEL_DIR, '%s_seat_%s.json' % (name, SHORT[d])), 'w', newline='\n') as f:
                json.dump(shifted(model, d), f, indent=2)
                f.write('\n')

        facings = bs['variants'].get('facing') or {}
        if not facings:                                          # already in the combined form
            facings = {f: {'y': v['y']} for f, v in ((k.split(',')[0].split('=')[1], v)
                       for k, v in bs['variants'].items() if k.startswith('facing=') and 'seat=none' in k)}
        variants = {}
        for facing, fv in facings.items():
            y = fv.get('y', 0)
            for seat in ['none'] + list(DIRS):
                if seat == 'none':
                    b = base
                else:
                    in_model = direction_of(rotate(DIRS[seat], -y % 360))
                    b = '%s_seat_%s' % (base, SHORT[in_model])
                variants['facing=%s,seat=%s' % (facing, seat)] = {
                    'model': bs['defaults']['model'], 'custom': {'base': b}, 'y': y}
        variants['inventory'] = bs['variants']['inventory']
        bs['variants'] = variants
        with open(bs_path, 'w', newline='\n') as f:
            json.dump(bs, f, indent=2)
            f.write('\n')


if __name__ == '__main__':
    main()
