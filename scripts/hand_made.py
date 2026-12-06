#!/usr/bin/env python3
"""Asset files reworked by hand (in Blockbench or an image editor) that the generators must never
overwrite.

The generators wrote these first; Brandon has since remodelled or repainted them, and he asked that
they be edited directly from now on. Every generator writer (write, write_json, png, png_rgb) checks
this list and leaves a listed file alone, so the scripts can still be rerun for everything else. Add a
file here when it is reworked by hand; take it out only to hand it back to its generator.

Paths are relative to src/main/resources/assets/realgrid, with forward slashes.
"""

import os

ASSETS = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'main', 'resources',
                                       'assets', 'realgrid'))

HAND_MADE = frozenset((
    'models/block/crossarm/brooks_brown/cap_left.json',
    'models/block/crossarm/brooks_brown/cap_right.json',
    'models/block/crossarm/brooks_brown/sign_high_sticker.json',
    'models/block/crossarm/brooks_brown/sign_n_sticker.json',
    'models/block/crossarm/brooks_brown/sign_voltage_sticker.json',
    'models/block/crossarm/brooks_orange/cap_left.json',
    'models/block/crossarm/brooks_orange/cap_right.json',
    'models/block/crossarm/brooks_orange/sign_high_sticker.json',
    'models/block/crossarm/brooks_orange/sign_n_sticker.json',
    'models/block/crossarm/brooks_orange/sign_voltage_sticker.json',
    'models/block/crossarm/brooks_tan/cap_left.json',
    'models/block/crossarm/brooks_tan/cap_right.json',
    'models/block/crossarm/brooks_tan/sign_high_sticker.json',
    'models/block/crossarm/brooks_tan/sign_n_sticker.json',
    'models/block/crossarm/brooks_tan/sign_voltage_sticker.json',
    'models/block/crossarm/maclean_dark_brown/bracket_box.json',
    'models/block/crossarm/maclean_dark_brown/sign_high_sticker.json',
    'models/block/crossarm/maclean_dark_brown/sign_n_sticker.json',
    'models/block/crossarm/maclean_dark_brown/sign_voltage_sticker.json',
    'models/block/crossarm/maclean_tan/bracket_box.json',
    'models/block/crossarm/maclean_tan/sign_high_sticker.json',
    'models/block/crossarm/maclean_tan/sign_n_sticker.json',
    'models/block/crossarm/maclean_tan/sign_voltage_sticker.json',
    'models/block/crossarm/maclean_white/bracket_box.json',
    'models/block/crossarm/maclean_white/sign_high_sticker.json',
    'models/block/crossarm/maclean_white/sign_n_sticker.json',
    'models/block/crossarm/maclean_white/sign_voltage_sticker.json',
    'models/block/crossarm/pupi_dark_brown/beam.json',
    'models/block/crossarm/pupi_dark_brown/bracket_cross.json',
    'models/block/crossarm/pupi_dark_brown/sign_high_sticker.json',
    'models/block/crossarm/pupi_dark_brown/sign_n_sticker.json',
    'models/block/crossarm/pupi_dark_brown/sign_voltage_sticker.json',
    'models/block/crossarm/pupi_white/beam.json',
    'models/block/crossarm/pupi_white/bracket_cross.json',
    'models/block/crossarm/pupi_white/sign_high_sticker.json',
    'models/block/crossarm/pupi_white/sign_n_sticker.json',
    'models/block/crossarm/pupi_white/sign_voltage_sticker.json',
    'models/block/crossarm/shakespeare_maroon/bracket_gusset.json',
    'models/block/crossarm/shakespeare_maroon/sign_high_sticker.json',
    'models/block/crossarm/shakespeare_maroon/sign_n_sticker.json',
    'models/block/crossarm/shakespeare_maroon/sign_voltage_sticker.json',
    'models/item/crossarm_maclean_dark_brown.json',
    'models/item/crossarm_maclean_tan.json',
    'models/item/crossarm_maclean_white.json',
    'models/item/crossarm_pupi_dark_brown.json',
    'models/item/crossarm_pupi_white.json',
    'models/item/crossarm_shakespeare_maroon.json',
    'textures/blocks/crossarm_brooks_brown.png',
    'textures/blocks/crossarm_brooks_tan.png',
    'textures/blocks/crossarm_maclean_dark_brown.png',
    'textures/blocks/crossarm_maclean_tan.png',
    'textures/blocks/crossarm_maclean_white.png',
    'textures/blocks/crossarm_pupi_dark_brown.png',
    'textures/blocks/crossarm_sign_n_nailed.png',
    'textures/blocks/transformer_case_grating.png',
))


def is_hand_made(path):
    """@return whether the asset at this path (absolute or relative to the working directory) is hand-made"""
    rel = os.path.relpath(os.path.normpath(os.path.abspath(path)), ASSETS).replace(os.sep, '/')
    return rel in HAND_MADE
