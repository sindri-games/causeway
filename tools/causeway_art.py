"""Builds every model and texture Causeway draws.

    python3 tools/causeway_art.py

Writes `game/assets/models/*.glb` and `game/assets/textures/*.png`. Run it again
after changing anything here or an island in `islands.decay`; the outputs are
checked in like any other art. `the_art_is_built_from_the_islands_the_rules_read`
checks that every island has a model.

One script rather than a file per asset because the look is a set of decisions
that have to agree: one palette, one bevel, one scale. The wardens are warm --
teal, ochre, navy and brass. The Hollow are the cold slate of tidal mud with
eyes that glow, so a glance at the board says whose side anything is on. The
islands are read from `islands.decay`, the same text the rules read, so the
ground the game is played on and the ground that is drawn cannot disagree.

Conventions are glTF's: Y is up, a metre is a cell. Figures are authored facing
+X and are turned by their entity's yaw. Islands are written in world
coordinates, with cell (0, 0) of the board at (24, 24).
"""
import math
import pathlib
import random
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from glb import Material, Mesh  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
MODELS = ROOT / "assets" / "models"
TEXTURES = ROOT / "assets" / "textures"
ISLANDS = ROOT / "assets" / "scripts" / "islands.decay"

ORIGIN = 24.0
SIZE = 8
BEVEL = 0.035


# --- Palettes -----------------------------------------------------------------

def mat(color, roughness=0.85, metallic=0.0, glow=None, strength=1.0):
    return Material(color, roughness, metallic, glow, strength)


WARDENS = {
    "steel": mat("#c3ccd8", 0.42, 0.45),
    "steel-d": mat("#76828f", 0.5, 0.45),
    "skin": mat("#eab48a", 0.75),
    "boot": mat("#3d2f27", 0.9),
    "cloth-d": mat("#38324a", 0.9),
    "brass": mat("#f2bd4c", 0.38, 0.5),
    "oak": mat("#a5683a", 0.8),
    "teal": mat("#1fb5a3", 0.75),
    "red": mat("#ee4b3a", 0.75),
    "ochre": mat("#f0a03a", 0.8),
    "apron": mat("#6f4b2f", 0.9),
    "beard": mat("#b4572e", 0.9),
    "cap": mat("#5f6670", 0.85),
    "stone": mat("#a4a39c", 0.95),
    "navy": mat("#2f6fd0", 0.75),
    "navy-d": mat("#1f4a93", 0.8),
    "scarf": mat("#ffc23d", 0.8),
    "hat": mat("#2b2533", 0.8),
    "lamp": mat("#fff1b0", 0.6, 0.0, "#ffc94d", 4.0),
    "eye": mat("#1d1a22", 0.6),
    "tide": mat("#25a7d6", 0.75),
    "tide-d": mat("#1b6c93", 0.8),
    "shell-w": mat("#efe2cf", 0.6),
    "clay": mat("#b5683f", 0.85),
    "water": mat("#8fdcff", 0.3, 0.0, "#4ec2ff", 2.2),
    "oilskin": mat("#ffcb2e", 0.5),
    "oilskin-d": mat("#a97a22", 0.6),
    "rope": mat("#cfae76", 0.9),
    "fern": mat("#6f9440", 0.85),
    "fern-d": mat("#4a6429", 0.9),
    "shell": mat("#7b5a35", 0.7),
    "shell-d": mat("#563e24", 0.75),
}

# The burning mountain's Hollow are char and slag rather than tidal mud, with
# fire showing through the cracks; the same glowing eyes say whose side they
# are on.
FIRE = {
    "char": mat("#54404a", 0.9),
    "char-d": mat("#382a34", 0.92),
    "char-l": mat("#7a5a5c", 0.88),
    "slag": mat("#7d4a3a", 0.85),
    "brick": mat("#7d4836", 0.9),
    "brick-d": mat("#5e3428", 0.9),
    "obsidian": mat("#221d2b", 0.25, 0.3),
    "lava": mat("#ff7a2a", 0.5, 0.0, "#ff5a1a", 6.0),
    "lava-hot": mat("#ffd36b", 0.5, 0.0, "#ffb33a", 8.0),
    "eye": mat("#ffe08a", 0.5, 0.0, "#ffc23a", 7.0),
    "bone": mat("#d9ccb0", 0.8),
}

HOLLOW = {
    "mud": mat("#5a4478", 0.9),
    "mud-d": mat("#392a52", 0.9),
    "mud-l": mat("#8263a6", 0.85),
    "weed": mat("#3f9a6c", 0.85),
    "bone": mat("#ddd2b6", 0.8),
    "shell": mat("#a06a8e", 0.65),
    "eye": mat("#9ffff2", 0.5, 0.0, "#5ff4e6", 6.0),
    "rot": mat("#5ff4e6", 0.5, 0.0, "#35e0d2", 2.6),
    "maw": mat("#140f19", 0.9),
    "bile": mat("#c4ff7a", 0.5, 0.0, "#a8ff4d", 4.0),
    "ember": mat("#ffb36b", 0.5, 0.0, "#ff8a3a", 5.0),
}

# The ice's Hollow: the same slate, rimed over, with ice growing out of them
# and eyes the pale blue of deep ice.
FROST = {
    "mud": mat("#5c6590", 0.9),
    "mud-d": mat("#3b4268", 0.9),
    "mud-l": mat("#9aa6bb", 0.85),
    "rime": mat("#e4eef6", 0.6),
    "ice": mat("#a8dcf2", 0.15, 0.1, "#6cc8ff", 0.6),
    "ice-d": mat("#79b6d6", 0.2, 0.1),
    "bone": mat("#ddd2b6", 0.8),
    "eye": mat("#bfeaff", 0.5, 0.0, "#7fd4ff", 6.0),
    "maw": mat("#10141c", 0.9),
}

STEAD = {
    "wall": mat("#efe6d2", 0.9),
    "wall-d": mat("#c9bb9e", 0.9),
    "timber": mat("#6b4529", 0.85),
    "thatch": mat("#d4a04e", 0.95),
    "thatch-d": mat("#a97a35", 0.95),
    "door": mat("#7a4a2a", 0.85),
    "window": mat("#ffe3a0", 0.5, 0.0, "#ffbe55", 3.0),
    "stone": mat("#a29f97", 0.95),
    "stone-d": mat("#77756f", 0.95),
    "moss": mat("#6f9a45", 0.9),
    "iron": mat("#3b3a40", 0.5, 0.6),
    "flame": mat("#ffd06a", 0.5, 0.0, "#ff9a2e", 6.0),
    "flame-hot": mat("#fff6c8", 0.5, 0.0, "#ffe7a0", 8.0),
}

GROUND = {
    "grass": mat("#7fae45", 0.95),
    "grass-b": mat("#8cba50", 0.95),
    "moss": mat("#6d9b4a", 0.95),
    "moss-b": mat("#78a652", 0.95),
    "earth": mat("#a06f45", 0.95),
    "earth-b": mat("#b58153", 0.95),
    "earth-d": mat("#6b4329", 0.95),
    "stone": mat("#9b978e", 0.95),
    "stone-b": mat("#878379", 0.95),
    "stone-d": mat("#5c5952", 0.95),
    "rock": mat("#7f7b74", 0.95),
    "rock-b": mat("#6d6963", 0.95),
    "rock-d": mat("#4a4743", 0.95),
    "sand": mat("#e6d5a2", 0.95),
    "sand-b": mat("#dccb96", 0.95),
    "sand-c": mat("#cbb27a", 0.95),
    "sand-d": mat("#94794c", 0.95),
    "mud": mat("#8b7d5c", 0.95),
    "mud-b": mat("#807352", 0.95),
    "mud-d": mat("#524734", 0.95),
    "gravel": mat("#b3ab98", 0.95),
    "gravel-b": mat("#a69e8b", 0.95),
    "gravel-d": mat("#6f6859", 0.95),
    "seabed": mat("#b39d69", 1.0),
    "seabed-2": mat("#9e9a76", 1.0),
    "seabed-3": mat("#5f7a72", 1.0),
    "seabed-4": mat("#355a62", 1.0),
    "tuft": mat("#5f8f36", 0.95),
    "tuft-l": mat("#9cc75a", 0.95),
    "reed": mat("#b3a56a", 0.95),
    "flower-y": mat("#f4d35e", 0.8),
    "flower-w": mat("#f6f1e4", 0.8),
    "flower-p": mat("#d78ac2", 0.8),
    "pebble": mat("#b8b2a4", 0.95),
    "leaf": mat("#4e8a3a", 0.95),
    "leaf-d": mat("#3c7230", 0.95),
    "pine": mat("#2f6a45", 0.95),
    "trunk": mat("#6a4a32", 0.95),
    "road": mat("#b9b1a0", 0.95),
    "road-d": mat("#8f8878", 0.95),
    "post": mat("#5c4632", 0.9),
    "rope": mat("#c9b37e", 0.9),
    # The burning mountain: ash on the low ground, basalt above, cinder on the
    # heights, and the char and slag it is all made of.
    "ash": mat("#a39b96", 0.98),
    "ash-b": mat("#99918c", 0.98),
    "basalt": mat("#5b5a63", 0.92),
    "basalt-b": mat("#4f4e58", 0.92),
    "basalt-c": mat("#6b6870", 0.92),
    "basalt-d": mat("#2c2a33", 0.95),
    "cinder": mat("#8c5a48", 0.95),
    "cinder-b": mat("#7f503f", 0.95),
    "char": mat("#2e2629", 0.95),
    "char-b": mat("#26201f", 0.95),
    "slag": mat("#6e4a3d", 0.9),
    "slag-b": mat("#805748", 0.9),
    "slag-d": mat("#40291f", 0.95),
    "obsidian": mat("#221d2b", 0.25, 0.3),
    # The ice: snow on the heights, frost and old ice lower down, and the
    # frozen earth the cliffs are cut from.
    "snow": mat("#eef3f6", 0.9),
    "snow-b": mat("#e1e9ef", 0.9),
    "frost": mat("#c3d4dd", 0.7),
    "frost-b": mat("#b5c8d2", 0.7),
    "permafrost": mat("#73899f", 0.95),
    "permafrost-b": mat("#5b6f86", 0.95),
    "permafrost-d": mat("#33465e", 0.95),
    "berg": mat("#dff2fb", 0.25),
    "berg-d": mat("#9fd0e8", 0.25),
    "floe": mat("#e8f4fa", 0.4),
    "snowpine": mat("#36584a", 0.95),
    # The Glass Stair's terraces: volcanic glass, dark and polished.
    "glass": mat("#4a4a66", 0.3, 0.2),
    "glass-b": mat("#433d51", 0.3, 0.2),
    "lavabed": mat("#2a1410", 1.0),
    "glow": mat("#ff7a2a", 0.5, 0.0, "#ff5a1a", 5.0),
    "seam": mat("#ff7a2a", 0.5, 0.0, "#ff5a1a", 1.6),
    "glow-hot": mat("#ffd36b", 0.5, 0.0, "#ffb33a", 7.0),
}


# --- Figures --------------------------------------------------------------------

def ease(low, high, value):
    t = min(1.0, max(0.0, (value - low) / (high - low)))
    return t * t * (3 - 2 * t)


def stout(p):
    """A warden's build: broad and square, the head and what crowns it large,
    so who it is reads from across the board."""
    x, y, z = p
    wide = 1.12 + 0.2 * ease(0.66, 0.9, y)
    return x * wide, y * 1.06 + 0.1 * ease(0.78, 1.15, y), z * wide


def hunched(p):
    """A Hollow's: heavy above, narrow below, and leaning the way it faces."""
    x, y, z = p
    wide = 1.0 + 0.24 * ease(0.15, 0.75, y)
    return x * wide + 0.09 * y * y, y * 1.05, z * wide


BUILD = {name: stout for name in ("bulwark", "mason", "lamplighter", "tidecaller", "harpooner", "shieldback")}
BUILD.update({name: hunched for name in ("husk", "brute", "spitter", "mortar", "imp", "burster", "hailer")})


def spines(m, material, points):
    """What grows out of a Hollow's back: each (x, y, z, length, lean back)."""
    for x, y, z, long, lean in points:
        m.cone(material, (x, y, z), 0.055, long, rotation=(z * 90, 0, lean), segments=4)


def bulwark(m, pose):
    lean = 0.04 if pose == "strike" else 0.0
    shield = 0.3 if pose != "strike" else 0.42
    m.box("boot", (0, 0.11, -0.12), (0.22, 0.22, 0.16), bevel=0.03)
    m.box("boot", (0, 0.11, 0.12), (0.22, 0.22, 0.16), bevel=0.03)
    m.box("steel-d", (0, 0.3, -0.11), (0.17, 0.18, 0.15), bevel=0.02)
    m.box("steel-d", (0, 0.3, 0.11), (0.17, 0.18, 0.15), bevel=0.02)
    m.box("teal", (lean, 0.55, 0), (0.34, 0.38, 0.46), bevel=0.04)
    m.box("steel", (lean, 0.7, 0), (0.37, 0.16, 0.5), bevel=0.04)
    m.box("steel", (lean, 0.74, -0.3), (0.24, 0.17, 0.17), bevel=0.04)
    m.box("steel", (lean, 0.74, 0.3), (0.24, 0.17, 0.17), bevel=0.04)
    m.box("steel", (lean + 0.02, 0.98, 0), (0.32, 0.3, 0.3), bevel=0.06)
    m.box("eye", (lean + 0.18, 0.99, 0), (0.02, 0.05, 0.22))
    m.box("red", (lean - 0.02, 1.17, 0), (0.26, 0.09, 0.06), bevel=0.02)
    m.box("red", (lean - 0.13, 1.1, 0), (0.08, 0.14, 0.06), bevel=0.02)
    m.box("oak", (shield, 0.56, 0.08), (0.08, 0.7, 0.52), bevel=0.03)
    m.box("brass", (shield + 0.045, 0.56, 0.08), (0.02, 0.7, 0.07))
    m.box("brass", (shield + 0.045, 0.6, 0.08), (0.02, 0.07, 0.52))
    m.box("brass", (shield + 0.05, 0.6, 0.08), (0.03, 0.16, 0.16), bevel=0.02)


def mason(m, pose):
    m.box("boot", (0, 0.09, -0.14), (0.24, 0.18, 0.18), bevel=0.03)
    m.box("boot", (0, 0.09, 0.14), (0.24, 0.18, 0.18), bevel=0.03)
    m.box("cloth-d", (0, 0.27, -0.13), (0.2, 0.2, 0.17), bevel=0.02)
    m.box("cloth-d", (0, 0.27, 0.13), (0.2, 0.2, 0.17), bevel=0.02)
    m.box("ochre", (0, 0.56, 0), (0.38, 0.4, 0.54), bevel=0.05)
    m.box("apron", (0.2, 0.46, 0), (0.03, 0.42, 0.38), bevel=0.01)
    if pose == "strike":
        m.box("ochre", (0.1, 0.9, -0.16), (0.13, 0.36, 0.13), (0, 0, -40), bevel=0.03)
        m.box("ochre", (0.1, 0.9, 0.16), (0.13, 0.36, 0.13), (0, 0, -40), bevel=0.03)
        m.sphere("stone", (0.24, 1.28, 0), 0.2, rings=4, segments=7)
    else:
        m.box("ochre", (0, 0.6, -0.3), (0.17, 0.34, 0.13), bevel=0.03)
        m.box("ochre", (0, 0.6, 0.3), (0.17, 0.34, 0.13), bevel=0.03)
        m.sphere("stone", (-0.16, 1.02, 0.18), 0.19, rings=4, segments=7)
        m.box("oak", (0.06, 0.42, -0.36), (0.05, 0.42, 0.05), (0, 0, -12))
        m.box("steel-d", (0.1, 0.22, -0.36), (0.16, 0.1, 0.1), bevel=0.02)
    m.box("skin", (0.02, 0.9, 0), (0.28, 0.26, 0.28), bevel=0.05)
    m.box("eye", (0.165, 0.94, -0.06), (0.01, 0.04, 0.04))
    m.box("eye", (0.165, 0.94, 0.06), (0.01, 0.04, 0.04))
    m.box("beard", (0.14, 0.82, 0), (0.08, 0.16, 0.24), bevel=0.03)
    m.box("cap", (0, 1.06, 0), (0.32, 0.08, 0.32), bevel=0.03)
    m.box("cap", (0.12, 1.04, 0), (0.14, 0.03, 0.3))


def lamplighter(m, pose):
    m.box("boot", (0, 0.09, -0.09), (0.22, 0.18, 0.13), bevel=0.03)
    m.box("boot", (0, 0.09, 0.09), (0.22, 0.18, 0.13), bevel=0.03)
    m.box("navy", (0, 0.46, 0), (0.29, 0.6, 0.38), bevel=0.04)
    m.box("navy-d", (0.15, 0.4, 0), (0.01, 0.46, 0.07))
    m.box("brass", (0.155, 0.55, 0), (0.02, 0.035, 0.035))
    m.box("brass", (0.155, 0.43, 0), (0.02, 0.035, 0.035))
    m.box("navy", (0, 0.66, -0.22), (0.14, 0.32, 0.11), bevel=0.03)
    m.box("scarf", (0, 0.78, 0), (0.28, 0.08, 0.34), bevel=0.02)
    m.box("skin", (0.02, 0.93, 0), (0.25, 0.25, 0.25), bevel=0.05)
    m.box("eye", (0.15, 0.96, -0.06), (0.01, 0.04, 0.04))
    m.box("eye", (0.15, 0.96, 0.06), (0.01, 0.04, 0.04))
    m.cylinder("hat", (0, 1.08, 0), 0.22, 0.035, segments=10)
    m.cylinder("hat", (0, 1.2, 0), 0.13, 0.22, segments=10)
    m.box("scarf", (0, 1.12, 0), (0.27, 0.03, 0.27))
    if pose == "strike":
        m.box("navy", (0.12, 0.8, 0.2), (0.3, 0.11, 0.11), bevel=0.03)
        m.box("oak", (0.2, 0.86, 0.2), (0.04, 1.0, 0.04), (0, 0, -40))
        m.box("brass", (0.5, 1.26, 0.2), (0.16, 0.16, 0.14), bevel=0.02)
        m.box("lamp", (0.5, 1.26, 0.2), (0.12, 0.11, 0.16))
    else:
        m.box("navy", (0.05, 0.66, 0.22), (0.14, 0.32, 0.11), bevel=0.03)
        m.box("oak", (0.06, 0.8, 0.26), (0.045, 1.4, 0.045))
        m.box("brass", (0.12, 1.47, 0.26), (0.16, 0.03, 0.03))
        m.box("brass", (0.18, 1.36, 0.26), (0.15, 0.17, 0.15), bevel=0.02)
        m.box("lamp", (0.18, 1.36, 0.26), (0.11, 0.12, 0.17))


def husk(m, pose):
    reach = 0.12 if pose == "strike" else 0.0
    m.box("mud-d", (-0.04, 0.13, -0.14), (0.2, 0.26, 0.13), bevel=0.04)
    m.box("mud-d", (-0.04, 0.13, 0.14), (0.2, 0.26, 0.13), bevel=0.04)
    m.sphere("mud", (-0.04, 0.47, 0), 0.28, rings=4, segments=8)
    m.sphere("mud-l", (0.14, 0.62, 0), 0.19, rings=4, segments=7)
    m.box("eye", (0.3, 0.66, -0.08), (0.04, 0.06, 0.06))
    m.box("eye", (0.3, 0.66, 0.08), (0.04, 0.06, 0.06))
    m.box("mud-d", (0.12 + reach, 0.38, -0.27), (0.34, 0.1, 0.1), (0, 0, -18), bevel=0.03)
    m.box("mud-d", (0.12 + reach, 0.38, 0.27), (0.34, 0.1, 0.1), (0, 0, -18), bevel=0.03)
    m.cone("bone", (0.32 + reach, 0.3, -0.27), 0.05, 0.16, rotation=(0, 0, -100), segments=5)
    m.cone("bone", (0.32 + reach, 0.3, 0.27), 0.05, 0.16, rotation=(0, 0, -100), segments=5)
    m.box("weed", (-0.14, 0.72, 0.06), (0.14, 0.1, 0.22), (0, 20, 0), bevel=0.03)
    spines(m, "bone", ((-0.24, 0.66, -0.1, 0.26, 50), (-0.3, 0.5, 0.05, 0.24, 70), (-0.2, 0.76, 0.14, 0.2, 40)))
    m.box("rot", (0.2, 0.45, 0), (0.05, 0.05, 0.2), (0, 0, 20))


def brute(m, pose):
    fist = 0.32 if pose != "strike" else 0.4
    fist_y = 0.44 if pose != "strike" else 0.72
    m.box("mud-d", (0, 0.18, -0.18), (0.24, 0.36, 0.2), bevel=0.05)
    m.box("mud-d", (0, 0.18, 0.18), (0.24, 0.36, 0.2), bevel=0.05)
    m.box("mud", (0, 0.64, 0), (0.48, 0.56, 0.64), bevel=0.08)
    m.box("mud-l", (0.04, 0.95, -0.32), (0.32, 0.26, 0.28), bevel=0.06)
    m.box("mud-l", (0.04, 0.95, 0.32), (0.32, 0.26, 0.28), bevel=0.06)
    m.box("weed", (-0.04, 1.08, -0.32), (0.24, 0.06, 0.22), bevel=0.02)
    m.box("mud", (0.16, 1.0, 0), (0.26, 0.22, 0.24), bevel=0.05)
    m.box("eye", (0.295, 1.02, -0.07), (0.02, 0.05, 0.06))
    m.box("eye", (0.295, 1.02, 0.07), (0.02, 0.05, 0.06))
    m.cone("bone", (0.14, 1.18, -0.12), 0.05, 0.24, rotation=(-35, 0, -10), segments=4)
    m.cone("bone", (0.14, 1.18, 0.12), 0.05, 0.24, rotation=(35, 0, -10), segments=4)
    m.box("rot", (0.245, 0.7, 0.0), (0.02, 0.3, 0.05), (18, 0, 0))
    m.box("rot", (0.245, 0.62, 0.08), (0.02, 0.05, 0.16), (-14, 0, 0))
    spines(m, "bone", ((-0.26, 0.92, -0.2, 0.26, 55), (-0.28, 0.8, 0.16, 0.26, 60)))
    m.box("mud", (fist - 0.1, 0.62, -0.38), (0.2, 0.38, 0.16), bevel=0.04)
    m.box("mud", (fist - 0.1, 0.62, 0.38), (0.2, 0.38, 0.16), bevel=0.04)
    m.box("shell", (fist, fist_y, -0.38), (0.24, 0.24, 0.22), bevel=0.05)
    m.box("shell", (fist, fist_y, 0.38), (0.24, 0.24, 0.22), bevel=0.05)


def spitter(m, pose):
    mouth = 0.08 if pose != "strike" else 0.14
    m.sphere("mud-d", (-0.26, 0.17, 0), 0.18, rings=4, segments=7, squash=0.9)
    m.sphere("mud", (-0.06, 0.24, 0), 0.23, rings=4, segments=8, squash=0.9)
    m.sphere("mud-l", (0.14, 0.4, 0), 0.2, rings=4, segments=8)
    m.box("mud", (0.25, 0.6, 0), (0.26, 0.26, 0.28), bevel=0.06)
    m.box("maw", (0.38, 0.56, 0), (0.04, mouth * 2, 0.18))
    m.box("bile", (0.395, 0.56, 0), (0.02, mouth, 0.1))
    m.box("eye", (0.32, 0.72, -0.1), (0.05, 0.06, 0.05))
    m.box("eye", (0.32, 0.72, 0.1), (0.05, 0.06, 0.05))
    m.box("weed", (-0.12, 0.44, 0), (0.14, 0.06, 0.26), bevel=0.02)
    spines(m, "bone", ((0.1, 0.72, 0, 0.24, 40), (-0.06, 0.52, 0, 0.2, 40), (-0.26, 0.38, 0, 0.18, 40)))
    m.sphere("bile", (0.16, 0.36, 0), 0.13, rings=3, segments=6)


def mortar(m, pose):
    glow = 0.11 if pose != "strike" else 0.15
    for x in (-0.18, 0.16):
        for z in (-1, 1):
            m.box("mud-d", (x, 0.11, z * 0.3), (0.09, 0.22, 0.17), (z * 25, 0, 0), bevel=0.02)
    m.box("shell", (0, 0.32, 0), (0.54, 0.22, 0.52), bevel=0.07)
    m.box("mud", (0, 0.45, 0), (0.44, 0.1, 0.42), bevel=0.03)
    m.cylinder("mud-l", (-0.06, 0.64, 0), 0.16, 0.3, top=0.1, segments=8)
    m.cylinder("ember", (-0.06, 0.8, 0), glow, 0.04, segments=8)
    m.box("eye", (0.28, 0.38, -0.1), (0.03, 0.06, 0.06))
    m.box("eye", (0.28, 0.38, 0.1), (0.03, 0.06, 0.06))
    m.box("bone", (0.33, 0.25, -0.2), (0.15, 0.05, 0.08), bevel=0.01)
    m.box("bone", (0.33, 0.25, 0.2), (0.15, 0.05, 0.08), bevel=0.01)
    for z in (-0.27, 0.27):
        m.box("rot", (0.02, 0.34, z), (0.3, 0.05, 0.02))
    spines(m, "bone", ((-0.26, 0.5, -0.16, 0.22, 60), (-0.26, 0.5, 0.16, 0.22, 60)))


def colossus(m, pose):
    arm_y = 0.98 if pose != "strike" else 1.34
    arm_x = 0.08 if pose != "strike" else 0.26
    m.box("mud-d", (0, 0.32, -0.21), (0.32, 0.64, 0.24), bevel=0.06)
    m.box("mud-d", (0, 0.32, 0.21), (0.32, 0.64, 0.24), bevel=0.06)
    m.box("mud", (0, 1.04, 0), (0.6, 0.86, 0.66), bevel=0.1)
    m.box("shell", (0, 1.46, -0.34), (0.52, 0.38, 0.36), bevel=0.08)
    m.box("shell", (0, 1.46, 0.34), (0.52, 0.38, 0.36), bevel=0.08)
    m.cone("bone", (0.08, 1.72, -0.38), 0.07, 0.2, segments=5)
    m.cone("bone", (-0.1, 1.74, 0.36), 0.07, 0.22, segments=5)
    m.box("mud-l", (0.12, 1.72, 0), (0.38, 0.34, 0.34), bevel=0.07)
    m.box("eye", (0.32, 1.76, -0.09), (0.02, 0.07, 0.08))
    m.box("eye", (0.32, 1.76, 0.09), (0.02, 0.07, 0.08))
    m.box("eye", (0.305, 1.12, 0), (0.02, 0.44, 0.05))
    m.box("weed", (-0.1, 1.93, 0), (0.32, 0.08, 0.32), (0, 30, 0), bevel=0.02)
    m.box("mud", (arm_x, arm_y, -0.41), (0.26, 0.7, 0.21), bevel=0.05)
    m.box("mud", (arm_x, arm_y, 0.41), (0.26, 0.7, 0.21), bevel=0.05)
    m.box("shell", (arm_x + 0.06, arm_y - 0.44, -0.4), (0.32, 0.28, 0.26), bevel=0.06)
    m.box("shell", (arm_x + 0.06, arm_y - 0.44, 0.4), (0.32, 0.28, 0.26), bevel=0.06)


def tidecaller(m, pose):
    """A wader in a long blue coat, with a clay jar of seawater on her hip."""
    m.box("boot", (0, 0.08, -0.1), (0.22, 0.16, 0.13), bevel=0.03)
    m.box("boot", (0, 0.08, 0.1), (0.22, 0.16, 0.13), bevel=0.03)
    m.box("tide", (0, 0.42, 0), (0.32, 0.56, 0.4), bevel=0.05)
    m.box("tide-d", (0.02, 0.2, 0), (0.36, 0.12, 0.44), bevel=0.03)
    m.box("shell-w", (0.165, 0.68, -0.08), (0.02, 0.05, 0.05))
    m.box("shell-w", (0.165, 0.7, 0.0), (0.02, 0.06, 0.06))
    m.box("shell-w", (0.165, 0.68, 0.08), (0.02, 0.05, 0.05))
    m.box("skin", (0.02, 0.9, 0), (0.25, 0.25, 0.25), bevel=0.05)
    m.box("eye", (0.15, 0.93, -0.06), (0.01, 0.04, 0.04))
    m.box("eye", (0.15, 0.93, 0.06), (0.01, 0.04, 0.04))
    m.box("tide-d", (-0.02, 1.06, 0), (0.29, 0.1, 0.29), bevel=0.04)
    m.box("tide-d", (-0.12, 0.98, 0), (0.08, 0.2, 0.27), bevel=0.03)
    if pose == "strike":
        # The jar swung up and tipped, its water going out ahead.
        m.box("tide", (0.12, 0.74, -0.22), (0.3, 0.11, 0.11), bevel=0.03)
        m.box("tide", (0.12, 0.74, 0.22), (0.3, 0.11, 0.11), bevel=0.03)
        m.cylinder("clay", (0.32, 0.8, 0), 0.15, 0.3, top=0.09, segments=8, rotation=(0, 0, -70))
        m.sphere("water", (0.5, 0.72, 0), 0.1, rings=3, segments=6)
    else:
        m.box("tide", (0, 0.62, -0.23), (0.13, 0.32, 0.11), bevel=0.03)
        m.box("tide", (0.04, 0.62, 0.23), (0.13, 0.32, 0.11), bevel=0.03)
        m.cylinder("clay", (0.04, 0.42, 0.3), 0.15, 0.32, top=0.09, segments=8)
        m.cylinder("water", (0.04, 0.585, 0.3), 0.075, 0.02, segments=8)


def harpooner(m, pose):
    """A whaler in yellow oilskins and a sou'wester, a barbed harpoon in
    hand and a coil of line on the hip."""
    m.box("boot", (0, 0.09, -0.1), (0.22, 0.18, 0.14), bevel=0.03)
    m.box("boot", (0, 0.09, 0.1), (0.22, 0.18, 0.14), bevel=0.03)
    m.box("oilskin", (0, 0.45, 0), (0.31, 0.56, 0.42), bevel=0.05)
    m.box("oilskin-d", (0.16, 0.42, 0), (0.01, 0.44, 0.06))
    m.cylinder("rope", (0.0, 0.42, -0.25), 0.13, 0.07, segments=10, rotation=(90, 0, 0))
    m.box("skin", (0.02, 0.88, 0), (0.25, 0.24, 0.25), bevel=0.05)
    m.box("eye", (0.15, 0.91, -0.06), (0.01, 0.04, 0.04))
    m.box("eye", (0.15, 0.91, 0.06), (0.01, 0.04, 0.04))
    m.box("beard", (0.14, 0.8, 0), (0.06, 0.08, 0.2), bevel=0.02)
    # The sou'wester: a round brim, longer behind.
    m.cylinder("oilskin", (-0.03, 1.02, 0), 0.25, 0.04, segments=10)
    m.box("oilskin", (0, 1.1, 0), (0.24, 0.14, 0.24), bevel=0.06)
    m.box("oilskin-d", (-0.2, 0.98, 0), (0.12, 0.04, 0.3), (0, 0, 20))
    if pose == "strike":
        # Arm back, the harpoon level and going.
        m.box("oilskin", (0.06, 0.72, 0.22), (0.34, 0.11, 0.11), bevel=0.03)
        m.box("oak", (0.25, 0.76, 0.22), (1.0, 0.04, 0.04))
        m.cone("steel", (0.8, 0.76, 0.22), 0.06, 0.16, segments=4, rotation=(0, 0, -90))
        m.box("rope", (-0.15, 0.6, 0.0), (0.4, 0.02, 0.02), (0, 25, 0))
    else:
        m.box("oilskin", (0.02, 0.62, 0.23), (0.13, 0.32, 0.11), bevel=0.03)
        m.box("oilskin", (0, 0.62, -0.23), (0.13, 0.32, 0.11), bevel=0.03)
        m.box("oak", (0.1, 0.72, 0.3), (0.04, 1.2, 0.04), (0, 0, -8))
        m.cone("steel", (0.18, 1.4, 0.3), 0.06, 0.18, segments=4, rotation=(0, 0, -8))
        m.box("steel", (0.18, 1.33, 0.3), (0.16, 0.03, 0.03), (0, 0, -8))


def shieldback(m, pose):
    """Broad and slow, with a great round shield of oak and brass slung on
    its back like a shell, which it sets in front of whatever it guards."""
    m.box("boot", (0, 0.1, -0.15), (0.26, 0.2, 0.2), bevel=0.04)
    m.box("boot", (0, 0.1, 0.15), (0.26, 0.2, 0.2), bevel=0.04)
    m.box("fern-d", (0, 0.3, -0.14), (0.22, 0.2, 0.2), bevel=0.03)
    m.box("fern-d", (0, 0.3, 0.14), (0.22, 0.2, 0.2), bevel=0.03)
    m.box("fern", (0, 0.6, 0), (0.44, 0.46, 0.6), bevel=0.06)
    m.box("steel-d", (0.02, 0.44, 0), (0.46, 0.08, 0.62), bevel=0.02)
    m.box("fern", (0, 0.66, -0.36), (0.2, 0.36, 0.16), bevel=0.04)
    m.box("fern", (0, 0.66, 0.36), (0.2, 0.36, 0.16), bevel=0.04)
    m.box("skin", (0.04, 0.98, 0), (0.28, 0.26, 0.28), bevel=0.06)
    m.box("eye", (0.185, 1.0, -0.07), (0.01, 0.04, 0.04))
    m.box("eye", (0.185, 1.0, 0.07), (0.01, 0.04, 0.04))
    m.box("steel", (0.03, 1.13, 0), (0.32, 0.08, 0.32), bevel=0.03)
    m.box("steel", (0.03, 1.19, 0), (0.18, 0.06, 0.18), bevel=0.02)
    if pose == "strike":
        # The shield brought round in front and set.
        x = 0.36
        m.cylinder("shell", (x, 0.62, 0), 0.4, 0.1, segments=12, rotation=(0, 0, 90))
        m.cylinder("shell-d", (x + 0.05, 0.62, 0), 0.3, 0.02, segments=12, rotation=(0, 0, 90))
        m.cylinder("brass", (x + 0.08, 0.62, 0), 0.1, 0.04, segments=8, rotation=(0, 0, 90))
    else:
        x = -0.32
        m.cylinder("shell", (x, 0.68, 0), 0.42, 0.12, segments=12, rotation=(0, 0, 90))
        m.cylinder("shell-d", (x - 0.06, 0.68, 0), 0.32, 0.02, segments=12, rotation=(0, 0, 90))
        m.cylinder("brass", (x - 0.08, 0.68, 0), 0.1, 0.04, segments=8, rotation=(0, 0, 90))
        for z in (-0.24, 0.24):
            m.box("brass", (x - 0.07, 0.68, z), (0.02, 0.06, 0.06))


def hailer(m, pose):
    """A hunched thing of rimed slate with a sling of hail over its shoulder,
    ice growing out of its back."""
    arm = 0.0 if pose != "strike" else 0.16
    m.box("mud-d", (-0.04, 0.12, -0.13), (0.18, 0.24, 0.12), bevel=0.04)
    m.box("mud-d", (-0.04, 0.12, 0.13), (0.18, 0.24, 0.12), bevel=0.04)
    m.sphere("mud", (-0.06, 0.46, 0), 0.27, rings=4, segments=8)
    m.sphere("rime", (-0.1, 0.62, 0), 0.2, rings=3, segments=7, squash=0.6)
    m.box("mud-l", (0.14, 0.62, 0), (0.24, 0.22, 0.24), bevel=0.05)
    m.box("eye", (0.265, 0.66, -0.07), (0.02, 0.05, 0.05))
    m.box("eye", (0.265, 0.66, 0.07), (0.02, 0.05, 0.05))
    for z, lean in ((-0.12, -20), (0.0, 0), (0.12, 20)):
        m.cone("ice", (-0.22, 0.72, z), 0.05, 0.22, rotation=(lean, 0, 30), segments=4)
    # The sling, and a stone of hail ready in it.
    m.box("mud-d", (0.1 + arm, 0.5 + arm, 0.28), (0.3, 0.09, 0.09), (0, 0, -30 - arm * 200), bevel=0.02)
    m.sphere("ice", (0.24 + arm * 1.4, 0.72 + arm * 1.6, 0.28), 0.08, rings=3, segments=6)
    m.box("bone", (-0.02, 0.4, -0.27), (0.08, 0.3, 0.08), (0, 0, -15))


def rimeback(m, pose):
    """The great beast of the ice: a slate hulk with a ridge of ice down its
    back and a breath that freezes what it touches."""
    lift = 0.0 if pose != "strike" else 0.12
    for x in (-0.32, 0.2):
        for z in (-0.3, 0.3):
            m.box("mud-d", (x, 0.22, z), (0.24, 0.44, 0.22), bevel=0.05)
    m.box("mud", (-0.06, 0.74, 0), (0.92, 0.62, 0.74), bevel=0.12)
    m.box("rime", (-0.08, 1.06, 0), (0.86, 0.12, 0.66), bevel=0.05)
    for i, x in enumerate((-0.42, -0.2, 0.02, 0.22)):
        h = 0.44 + 0.12 * (i % 2)
        m.cone("ice" if i % 2 else "ice-d", (x, 1.1, 0), 0.13, h, segments=5)
        m.cone("ice-d", (x + 0.06, 1.06, -0.22), 0.08, h * 0.6, rotation=(-25, 0, 0), segments=4)
        m.cone("ice", (x - 0.04, 1.06, 0.22), 0.08, h * 0.6, rotation=(25, 0, 0), segments=4)
    # The head, low and broad, the jaw open when it breathes.
    m.box("mud-l", (0.5, 0.86 + lift, 0), (0.36, 0.34, 0.46), bevel=0.07)
    m.box("maw", (0.66, 0.72 + lift, 0), (0.06, 0.08 + lift, 0.3))
    m.box("eye", (0.685, 0.94 + lift, -0.12), (0.02, 0.06, 0.07))
    m.box("eye", (0.685, 0.94 + lift, 0.12), (0.02, 0.06, 0.07))
    m.cone("bone", (0.56, 1.06 + lift, -0.2), 0.05, 0.2, rotation=(-30, 0, -20), segments=5)
    m.cone("bone", (0.56, 1.06 + lift, 0.2), 0.05, 0.2, rotation=(30, 0, -20), segments=5)


def ice_slab(m, pose):
    """The ice a pool freezes into: a thin, faceted slab over the ground."""
    m.box("ice", (0, 0.03, 0), (0.92, 0.06, 0.92), bevel=0.02)
    m.box("rime", (-0.2, 0.065, 0.15), (0.3, 0.01, 0.22), (0, 25, 0))
    m.box("rime", (0.22, 0.065, -0.18), (0.2, 0.01, 0.16), (0, -15, 0))


def imp(m, pose):
    """A small hunched thing of char, cracked through with fire."""
    reach = 0.1 if pose == "strike" else 0.0
    m.box("char-d", (-0.04, 0.1, -0.11), (0.15, 0.2, 0.1), bevel=0.03)
    m.box("char-d", (-0.04, 0.1, 0.11), (0.15, 0.2, 0.1), bevel=0.03)
    m.sphere("char", (-0.04, 0.36, 0), 0.22, rings=4, segments=7)
    m.box("lava", (0.05, 0.36, 0), (0.2, 0.03, 0.3), (0, 0, 20))
    m.box("lava", (-0.06, 0.42, 0), (0.03, 0.2, 0.36), (12, 0, 0))
    m.sphere("char-l", (0.12, 0.54, 0), 0.15, rings=3, segments=7)
    m.box("eye", (0.25, 0.56, -0.06), (0.03, 0.05, 0.05))
    m.box("eye", (0.25, 0.56, 0.06), (0.03, 0.05, 0.05))
    m.cone("obsidian", (0.08, 0.7, -0.09), 0.04, 0.16, rotation=(-20, 0, -15), segments=4)
    m.cone("obsidian", (0.08, 0.7, 0.09), 0.04, 0.16, rotation=(20, 0, -15), segments=4)
    m.box("char-d", (0.1 + reach, 0.3, -0.2), (0.26, 0.07, 0.07), (0, 0, -20), bevel=0.02)
    m.box("char-d", (0.1 + reach, 0.3, 0.2), (0.26, 0.07, 0.07), (0, 0, -20), bevel=0.02)
    m.cone("lava-hot", (-0.3, 0.3, 0), 0.06, 0.24, rotation=(0, 0, 70), segments=5)


def burster(m, pose):
    """A swollen sack of slag on stubby legs, glowing where it is splitting."""
    swell = 1.08 if pose == "strike" else 1.0
    for x in (-0.12, 0.12):
        for z in (-1, 1):
            m.box("char-d", (x, 0.08, z * 0.18), (0.1, 0.16, 0.1), bevel=0.02)
    m.sphere("slag", (0, 0.44, 0), 0.32 * swell, rings=5, segments=9)
    for angle, y in ((20, 0.36), (110, 0.52), (200, 0.4), (290, 0.56)):
        a = math.radians(angle)
        m.box("lava-hot", (math.cos(a) * 0.3 * swell, y, math.sin(a) * 0.3 * swell), (0.04, 0.2, 0.04),
              (0, -angle, 25))
    m.sphere("char-l", (0.2, 0.62, 0), 0.12, rings=3, segments=6)
    m.box("eye", (0.31, 0.64, -0.05), (0.03, 0.05, 0.05))
    m.box("eye", (0.31, 0.64, 0.05), (0.03, 0.05, 0.05))
    m.cone("lava", (-0.04, 0.8 * swell, 0), 0.07, 0.12, segments=6)


def kiln(m, pose):
    """The mountain's own furnace, walked out of it: brick and slag with the
    fire showing in its belly and a flue for a head."""
    arm_y = 0.95 if pose != "strike" else 1.3
    m.box("char-d", (0, 0.3, -0.22), (0.34, 0.6, 0.26), bevel=0.06)
    m.box("char-d", (0, 0.3, 0.22), (0.34, 0.6, 0.26), bevel=0.06)
    m.box("brick", (0, 1.0, 0), (0.66, 0.84, 0.72), bevel=0.08)
    for y in (0.72, 0.92, 1.12, 1.32):
        m.box("brick-d", (0.0, y, 0), (0.67, 0.03, 0.73))
    # The furnace mouth, and the fire in it.
    m.box("char-d", (0.31, 0.98, 0), (0.06, 0.4, 0.42), bevel=0.03)
    m.box("lava", (0.335, 0.95, 0), (0.03, 0.3, 0.32))
    m.box("lava-hot", (0.345, 0.9, 0), (0.02, 0.14, 0.2))
    # Shoulders, the flue and its glow.
    m.box("slag", (0, 1.44, -0.34), (0.5, 0.3, 0.32), bevel=0.07)
    m.box("slag", (0, 1.44, 0.34), (0.5, 0.3, 0.32), bevel=0.07)
    m.cylinder("brick-d", (-0.04, 1.62, 0), 0.22, 0.42, top=0.16, segments=8)
    m.cylinder("lava-hot", (-0.04, 1.84, 0), 0.12, 0.03, segments=8)
    m.box("eye", (0.14, 1.66, -0.08), (0.02, 0.06, 0.06))
    m.box("eye", (0.14, 1.66, 0.08), (0.02, 0.06, 0.06))
    for z in (-1, 1):
        m.box("char", (0.08, arm_y, z * 0.44), (0.26, 0.72, 0.22), bevel=0.05)
        m.box("obsidian", (0.14, arm_y - 0.44, z * 0.44), (0.32, 0.28, 0.26), bevel=0.06)
        m.box("lava", (0.3, arm_y - 0.44, z * 0.44), (0.02, 0.12, 0.14))


def vent(m, pose):
    """A cone of black rock with fire in its throat."""
    m.cylinder("char-d", (0, 0.1, 0), 0.46, 0.2, top=0.42, segments=9)
    m.cylinder("obsidian", (0, 0.34, 0), 0.4, 0.3, top=0.24, segments=9)
    m.cylinder("char", (0, 0.56, 0), 0.25, 0.16, top=0.2, segments=9)
    m.cylinder("lava", (0, 0.645, 0), 0.17, 0.02, segments=9)
    m.cylinder("lava-hot", (0, 0.655, 0), 0.09, 0.02, segments=7)
    for angle in (30, 150, 260):
        a = math.radians(angle)
        m.box("char-d", (math.cos(a) * 0.42, 0.1, math.sin(a) * 0.42), (0.18, 0.16, 0.14), (0, angle, 10),
              bevel=0.03)
        m.box("lava", (math.cos(a) * 0.3, 0.36, math.sin(a) * 0.3), (0.03, 0.22, 0.03), (0, -angle, 30))


def basalt(m, pose):
    """New ground cooled out of lava and water: a column a cell across and one
    level tall, from y 0 to 1, stretched to the cell's height. Its top keeps
    the cracks of the lava it was."""
    m.box("basalt", (0, 0.5, 0), (0.98, 0.98, 0.98), bevel=0.035)
    m.box("basalt-b", (0, 0.93, 0), (1.0, 0.14, 1.0), bevel=0.04)
    m.box("glow", (0.12, 1.004, -0.05), (0.5, 0.012, 0.03), (0, 25, 0))
    m.box("glow", (-0.18, 1.004, 0.16), (0.03, 0.012, 0.36), (0, 15, 0))


def droplet(m, pose):
    """What a Tidecaller's water is while it flies."""
    m.sphere("water", (0, 0, 0), 0.13, rings=3, segments=6)
    m.sphere("water", (-0.12, 0.02, 0), 0.08, rings=3, segments=5)


def pointer(m, pose):
    """The gem over the warden in hand: brass, pointing down, lit from inside."""
    m.cone("brass", (0, 0.0, 0), 0.16, 0.3, segments=4, rotation=(180, 0, 0))
    m.cone("brass", (0, 0.15, 0), 0.16, 0.12, segments=4)
    m.cylinder("lamp", (0, 0.15, 0), 0.1, 0.02, segments=4)


def house(m, pose):
    m.box("stone-d", (0, 0.05, 0), (0.78, 0.1, 0.84), bevel=0.02)
    m.box("wall", (0, 0.32, 0), (0.7, 0.5, 0.76), bevel=0.03)
    for z in (-0.38, 0.38):
        m.box("timber", (0, 0.32, z), (0.72, 0.05, 0.03))
    for x in (-0.35, 0.35):
        m.box("timber", (x, 0.32, 0), (0.03, 0.5, 0.78))
    m.wedge("thatch", (0, 0.78, 0), (0.86, 0.46, 0.92), rotation=(0, 90, 0))
    m.box("thatch-d", (0, 1.0, 0), (0.94, 0.05, 0.12), bevel=0.02)
    m.box("door", (0.36, 0.22, 0.14), (0.03, 0.32, 0.18))
    m.box("window", (0.36, 0.38, -0.18), (0.03, 0.14, 0.14))
    m.box("window", (0, 0.38, 0.385), (0.16, 0.14, 0.03))
    m.box("stone-d", (-0.22, 0.98, 0.2), (0.12, 0.36, 0.12), bevel=0.02)


def beacon(m, pose):
    m.cylinder("stone-d", (0, 0.14, 0), 0.36, 0.28, top=0.34, segments=8)
    m.cylinder("stone", (0, 0.68, 0), 0.31, 0.8, top=0.26, segments=8)
    m.cylinder("stone-d", (0, 1.1, 0), 0.32, 0.08, segments=8)
    m.box("door", (0.29, 0.22, 0), (0.04, 0.3, 0.15))
    m.box("window", (0.25, 0.74, 0), (0.04, 0.12, 0.07))
    m.cylinder("iron", (0, 1.2, 0), 0.2, 0.12, top=0.27, segments=8)
    m.cone("flame", (0, 1.44, 0), 0.19, 0.38, segments=7)
    m.cone("flame-hot", (0.02, 1.38, 0.03), 0.1, 0.26, segments=6)
    m.box("moss", (0.2, 0.08, -0.22), (0.16, 0.08, 0.14), bevel=0.02)


def stone(m, pose):
    m.box("stone", (0, 0.24, 0), (0.54, 0.46, 0.5), (6, 18, 4), bevel=0.07)
    m.box("stone-d", (-0.08, 0.54, 0.04), (0.34, 0.22, 0.32), (10, 40, -8), bevel=0.05)
    m.box("stone", (0.2, 0.12, 0.18), (0.22, 0.22, 0.22), (0, 30, 12), bevel=0.04)
    m.box("moss", (-0.04, 0.66, 0), (0.24, 0.04, 0.22), (0, 40, 0), bevel=0.01)


def missile(m, pose):
    """What a bolt, a stone or a glob is while it flies: a small hot ember."""
    m.sphere("flame-hot", (0, 0, 0), 0.11, rings=3, segments=6)
    m.sphere("flame", (0, 0, 0), 0.16, rings=3, segments=6, squash=0.8)


FIGURES = {
    "bulwark": (bulwark, WARDENS, ["idle"]),
    "mason": (mason, WARDENS, ["idle"]),
    "lamplighter": (lamplighter, WARDENS, ["idle"]),
    "husk": (husk, HOLLOW, ["idle"]),
    "brute": (brute, HOLLOW, ["idle"]),
    "spitter": (spitter, HOLLOW, ["idle"]),
    "mortar": (mortar, HOLLOW, ["idle"]),
    "colossus": (colossus, HOLLOW, ["idle"]),
    "tidecaller": (tidecaller, WARDENS, ["idle"]),
    "harpooner": (harpooner, WARDENS, ["idle"]),
    "shieldback": (shieldback, WARDENS, ["idle"]),
    "imp": (imp, FIRE, ["idle"]),
    "burster": (burster, FIRE, ["idle"]),
    "kiln": (kiln, FIRE, ["idle"]),
    "hailer": (hailer, FROST, ["idle"]),
    "rimeback": (rimeback, FROST, ["idle"]),
    "ice-slab": (ice_slab, FROST, ["idle"]),
    "vent": (vent, FIRE, ["idle"]),
    "basalt": (basalt, GROUND, ["idle"]),
    "droplet": (droplet, WARDENS, ["idle"]),
    "pointer": (pointer, WARDENS, ["idle"]),
    "house": (house, STEAD, ["idle"]),
    "beacon": (beacon, STEAD, ["idle"]),
    "stone": (stone, STEAD, ["idle"]),
    "missile": (missile, STEAD, ["idle"]),
}


# --- Islands -------------------------------------------------------------------

def islands():
    """Every island's name, heights, features and top blocks, from islands.decay."""
    text = ISLANDS.read_text()
    found = []
    for block in re.split(r"IslandDef\(", text)[1:]:
        def field(name):
            match = re.search(name + r':\s*((?:"[^"]*"\s*\+?\s*)+)', block)
            return "".join(re.findall(r'"([^"]*)"', match.group(1)))
        found.append({
            "name": field("name"),
            "heights": field("heights"),
            "features": field("features"),
            "shore": field("shore"),
            "land": field("land"),
            "high": field("high"),
            "world": field("world") if re.search(r"world:", block) else "sea",
        })
    return found


def island_slug(name):
    """The file an island's model is written to: its name, lower case, without
    its article or anything a file name should not carry."""
    words = re.sub(r"[^a-z ]", "", name.lower()).split()
    return "-".join(word for word in words if word != "the")


def column_top(island, height):
    if height <= 1:
        return island["shore"]
    if height >= 4:
        return island["high"]
    return island["land"]


SIDE = {"ground": "earth", "moss": "earth", "stone": "stone", "rock": "rock", "sand": "sand",
        "mud": "mud", "gravel": "gravel", "ash": "basalt", "basalt": "basalt", "cinder": "slag",
        "glass": "basalt", "snow": "permafrost", "frost": "permafrost"}
TOP = {"ground": "grass", "moss": "moss", "stone": "stone", "rock": "rock", "sand": "sand",
       "mud": "mud", "gravel": "gravel", "ash": "ash", "basalt": "basalt", "cinder": "cinder",
       "glass": "glass", "snow": "snow", "frost": "frost"}


def scatter(m, rng, top, cx, cy, cz, busy):
    """Small things on a cell's top: never in its middle, where a figure stands."""
    def spot():
        for _ in range(8):
            u, v = rng.uniform(-0.4, 0.4), rng.uniform(-0.4, 0.4)
            if max(abs(u), abs(v)) > 0.26:
                return u, v
        return 0.38, 0.38
    if top in ("grass", "moss"):
        for _ in range(rng.randint(1, 3) if not busy else 1):
            u, v = spot()
            shade = rng.choice(["tuft", "tuft-l"])
            m.cone(shade, (cx + u, cy + 0.05, cz + v), 0.045, 0.12, segments=4)
            m.cone(shade, (cx + u + 0.04, cy + 0.04, cz + v + 0.02), 0.035, 0.09, segments=4)
        if rng.random() < 0.35:
            u, v = spot()
            m.box(rng.choice(["flower-y", "flower-w", "flower-p"]), (cx + u, cy + 0.03, cz + v),
                  (0.05, 0.05, 0.05))
    elif top in ("sand", "gravel", "stone"):
        for _ in range(rng.randint(0, 2)):
            u, v = spot()
            m.box("pebble", (cx + u, cy + 0.025, cz + v), (0.08, 0.05, 0.07),
                  (0, rng.uniform(0, 90), 0), bevel=0.015)
    elif top in ("ash", "cinder", "basalt"):
        for _ in range(rng.randint(0, 2)):
            u, v = spot()
            m.box(rng.choice(["slag", "obsidian", "char"]), (cx + u, cy + 0.03, cz + v), (0.08, 0.06, 0.07),
                  (0, rng.uniform(0, 90), 0), bevel=0.015)
    elif top in ("snow", "frost"):
        for _ in range(rng.randint(0, 2)):
            u, v = spot()
            if rng.random() < 0.5:
                m.sphere("snow", (cx + u, cy + 0.02, cz + v), 0.07, rings=2, segments=6, squash=0.45)
            else:
                m.cone(rng.choice(["berg", "berg-d"]), (cx + u, cy, cz + v), 0.04, 0.14,
                       rotation=(rng.uniform(-15, 15), 0, rng.uniform(-15, 15)), segments=4)
        if top == "snow" and not busy and rng.random() < 0.22:
            u, v = spot()
            snowy_pine(m, cx + u * 0.9, cy, cz + v * 0.9, 0.55)
    elif top == "mud":
        for _ in range(rng.randint(1, 3)):
            u, v = spot()
            for k in range(3):
                m.box("reed", (cx + u + k * 0.03, cy + 0.14 + k * 0.02, cz + v), (0.015, 0.28 + k * 0.04, 0.015),
                      (rng.uniform(-8, 8), 0, rng.uniform(-8, 8)))


def tree(m, rng, x, y, z, pine=False):
    if pine:
        m.box("trunk", (x, y + 0.12, z), (0.1, 0.24, 0.1))
        for i, r in enumerate((0.36, 0.28, 0.18)):
            m.cone("pine", (x, y + 0.36 + i * 0.26, z), r, 0.42, segments=7)
        return
    m.box("trunk", (x, y + 0.2, z), (0.1, 0.4, 0.1))
    m.sphere(rng.choice(["leaf", "leaf-d"]), (x, y + 0.58, z), 0.3, rings=3, segments=7)
    m.sphere("leaf", (x + 0.14, y + 0.48, z + 0.08), 0.18, rings=3, segments=6)


def snowy_pine(m, x, y, z, scale=1.0):
    """A pine with snow on its boughs."""
    m.box("trunk", (x, y + 0.1 * scale, z), (0.08 * scale, 0.2 * scale, 0.08 * scale))
    for i, r in enumerate((0.34, 0.26, 0.17)):
        ry = y + (0.3 + i * 0.24) * scale
        m.cone("snowpine", (x, ry, z), r * scale, 0.4 * scale, segments=7)
        m.cone("snow", (x, ry + 0.12 * scale, z), r * 0.62 * scale, 0.2 * scale, segments=7)


# How each block's cliff is cut: the shades of its strata, the dark line at the
# foot of every level, and what juts out of it here and there.
CLIFF = {
    "earth": ("earth", "earth-b", "earth-d", "rock"),
    "stone": ("stone", "stone-b", "stone-d", "moss"),
    "rock": ("rock", "rock-b", "rock-d", "stone"),
    "sand": ("sand-c", "sand-b", "sand-d", "pebble"),
    "mud": ("mud", "mud-b", "mud-d", "pebble"),
    "gravel": ("gravel", "gravel-b", "gravel-d", "pebble"),
    "basalt": ("basalt-c", "basalt-b", "basalt-d", "glow"),
    "slag": ("slag", "slag-b", "slag-d", "glow"),
    "permafrost": ("permafrost", "permafrost-b", "permafrost-d", "berg"),
}

# How a top hangs over its edge: the least and most it drops, and how far it
# stands out. Only a
# little of either: turf has a short ragged fringe, snow is thicker, rock is worn.
LIP = {"grass": (0.05, 0.125, 0.018), "moss": (0.05, 0.125, 0.018), "snow": (0.08, 0.15, 0.03),
       "frost": (0.06, 0.13, 0.022), "sand": (0.05, 0.1, 0.016), "mud": (0.05, 0.1, 0.016),
       "ash": (0.05, 0.11, 0.016), "gravel": (0.05, 0.11, 0.016)}
LIP_ROCK = (0.06, 0.12, 0.012)
LIP_CUTS = 6
CLIFF_CUTS = 3

# The four sides of a cell, each its outward normal; the side one round from
# another is the one it meets at its corner.
SIDES = ((1, 0), (0, 1), (-1, 0), (0, -1))


def grain(*key):
    """A steady number in 0..1 for a key of whole numbers: the same corner of
    rock is moved the same way whichever cell is asking."""
    h = 2166136261
    for k in key:
        h = ((h ^ (k & 0xFFFFFFFF)) * 16777619) & 0xFFFFFFFF
        h ^= h >> 13
    h = (h * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0


def ground_cell(m, rng, cx, cz, h, top, side, alt, around, key):
    """One cell of an island, `h` blocks tall. `around` gives the height at an
    offset of cells from this one, and only what stands clear of a neighbour is
    built. `key` turns a point into whole numbers: neighbours that agree on it
    meet without a crack, so a cliff runs on across cells as one face of rock."""
    a, b, dark, jut = CLIFF[side]
    least, most, out = LIP.get(top, LIP_ROCK)
    bare = [around(dx, dz) < h for dx, dz in SIDES]

    # The cliffs, a level at a time.
    for s, (dx, dz) in enumerate(SIDES):
        foot = around(dx, dz)
        if foot >= h:
            continue
        tx, tz = SIDES[(s + 1) % 4]
        for level in range(foot, h):
            base = -1.0 if level == 0 else float(level)
            tall = level + 1.0 - base
            # Where each stratum starts, up the level, and how far it is cut in.
            rows = [(0.0, 0.05), (0.11, 0.0), (0.42, 0.012), (0.68, 0.0), (1.0, 0.03)]
            if level == foot and level > 0:
                rows[0] = (-0.06, 0.05)
            if level == h - 1:
                # Stopped short under the cap, so it never shows through it.
                rows[-1] = (1.0 - 0.09 / tall, 0.03)
            strata = (dark, b, a, b) if level % 2 else (dark, a, b, a)
            grid = []
            for r, (f, inset) in enumerate(rows):
                line = []
                for i in range(CLIFF_CUTS + 1):
                    u = i / CLIFF_CUTS - 0.5
                    x, y, z = cx + dx * 0.5 + tx * u, base + tall * f, cz + dz * 0.5 + tz * u
                    k = key(x, z, s) + (round((level + f) * 100),)
                    x += (grain(*k, 1) - 0.5) * 0.09 - dx * inset
                    z += (grain(*k, 2) - 0.5) * 0.09 - dz * inset
                    if 0 < r < len(rows) - 1:
                        y += (grain(*k, 3) - 0.5) * 0.12
                    # A corner standing clear on both sides is worn back.
                    if i in (0, CLIFF_CUTS):
                        sign = 1 if i else -1
                        ox, oz = tx * sign, tz * sign
                        if around(ox, oz) <= level:
                            chip = 0.02 + grain(*k, 4) ** 2 * 0.08
                            x -= (dx + ox) * chip + ox * inset
                            z -= (dz + oz) * chip + oz * inset
                        elif around(ox + dx, oz + dz) > level:
                            # Into the rock it meets at an inner corner.
                            x += ox * 0.14
                            z += oz * 0.14
                    line.append((x, y, z))
                grid.append(line)
            inside = (cx, base + tall / 2, cz)
            for r, shade in enumerate(strata):
                for i in range(CLIFF_CUTS):
                    p, q, v, w = grid[r][i], grid[r][i + 1], grid[r + 1][i + 1], grid[r + 1][i]
                    tone = shade
                    if r and rng.random() < 0.14:
                        tone = b if shade == a else a
                    if (r + i + s) % 2:
                        m.polygon(tone, [p, q, v], inside)
                        m.polygon(tone, [p, v, w], inside)
                    else:
                        m.polygon(tone, [p, q, w], inside)
                        m.polygon(tone, [q, v, w], inside)
            # Something in the rock: a stone, a seam of fire, a shard of ice.
            if rng.random() < (0.3 if jut == "glow" else 0.4):
                u, y = rng.uniform(-0.3, 0.3), level + rng.uniform(0.25, 0.6)
                at = (cx + dx * 0.485 + tx * u, y, cz + dz * 0.485 + tz * u)
                if jut == "glow":
                    lean = rng.uniform(-35, 35)
                    for part, slip in ((0.2, 0.0), (0.13, 0.12)):
                        size = (0.05, part, 0.022) if dx else (0.022, part, 0.05)
                        spot = (at[0] + tx * slip * 0.5, at[1] - slip, at[2] + tz * slip * 0.5)
                        m.box("seam", spot, size, (lean, 0, 0) if dx else (0, 0, lean))
                else:
                    w = rng.uniform(0.09, 0.18)
                    m.box(jut, at, (w, w * 0.7, w), (rng.uniform(-20, 20), rng.uniform(0, 60), rng.uniform(-20, 20)),
                          bevel=w * 0.2)

    # The top: flat, where a figure stands, sloping off at every edge so the
    # grid reads, and hanging over where there is nothing beside it.
    shade = top + alt
    b = 0.04
    ring = [(cx + (SIDES[s][0] + SIDES[(s + 1) % 4][0]) * (0.5 - b), h,
             cz + (SIDES[s][1] + SIDES[(s + 1) % 4][1]) * (0.5 - b)) for s in range(4)]
    under = (cx, h - 1.0, cz)
    m.polygon(shade, ring, under)

    def stands_out(s, corner):
        """How far side `s` hangs out at the corner towards side `corner`, or
        runs in under a cliff that stands on it."""
        if around(*SIDES[s]) > h:
            return 0.14
        if not bare[s]:
            return 0.0
        if bare[corner]:
            return out
        dx, dz = SIDES[s]
        ox, oz = SIDES[corner]
        level = around(ox, oz) == h and around(ox + dx, oz + dz) < h
        return out if level else 0.0

    corners = []
    for s in range(4):
        n = (s + 1) % 4
        ps, pn = stands_out(s, n), stands_out(n, s)
        corners.append((cx + SIDES[s][0] * (0.5 + ps) + SIDES[n][0] * (0.5 + pn), h - b,
                        cz + SIDES[s][1] * (0.5 + ps) + SIDES[n][1] * (0.5 + pn)))
    for s, (dx, dz) in enumerate(SIDES):
        start, stop = corners[(s + 3) % 4], corners[s]
        near, far = ring[(s + 3) % 4], ring[s]
        if not bare[s]:
            m.polygon(shade, [near, far, stop, start], under)
            continue
        tx, tz = SIDES[(s + 1) % 4]
        edge = []
        for i in range(LIP_CUTS + 1):
            u = i / LIP_CUTS
            if i == 0:
                x, y, z = start
            elif i == LIP_CUTS:
                x, y, z = stop
            else:
                bulge = out * (0.75 + 0.5 * grain(*key(cx + dx * 0.5 + tx * (u - 0.5), cz + dz * 0.5 + tz * (u - 0.5), s), 7))
                x, y, z = cx + dx * (0.5 + bulge) + tx * (u - 0.5), h - b, cz + dz * (0.5 + bulge) + tz * (u - 0.5)
            k = key(cx + dx * 0.5 + tx * (u - 0.5), cz + dz * 0.5 + tz * (u - 0.5), s)
            ragged = grain(*k, h, 8)
            edge.append(((x, y, z), y - least - (most - least) * ragged))
        for i in range(LIP_CUTS):
            (p, pd), (q, qd) = edge[i], edge[i + 1]
            inner = [near[j] + (far[j] - near[j]) * i / LIP_CUTS for j in range(3)]
            onward = [near[j] + (far[j] - near[j]) * (i + 1) / LIP_CUTS for j in range(3)]
            m.polygon(shade, [tuple(inner), tuple(onward), q, p], under)
            foot_p = (p[0] - dx * out * 0.35, pd, p[2] - dz * out * 0.35)
            foot_q = (q[0] - dx * out * 0.35, qd, q[2] - dz * out * 0.35)
            m.polygon(shade, [p, q, foot_q], under)
            m.polygon(shade, [p, foot_q, foot_p], under)
            back_p = (p[0] - dx * (out + 0.1), pd + 0.02, p[2] - dz * (out + 0.1))
            back_q = (q[0] - dx * (out + 0.1), qd + 0.02, q[2] - dz * (out + 0.1))
            m.polygon(shade, [foot_p, foot_q, back_q, back_p], (cx, h + 1.0, cz))
            if top in ("snow", "frost") and 0 < i and rng.random() < 0.22:
                long = rng.uniform(0.14, 0.3)
                m.cone("berg", (foot_p[0] - dx * 0.02, pd - long / 2 + 0.03, foot_p[2] - dz * 0.02), 0.028, long,
                       segments=4, rotation=(180, 0, 0))


def island_mesh(island, seed):
    """An island: a column per cell, the sea floor round it, and the shore beyond."""
    m = Mesh()
    rng = random.Random(seed)
    heights = [int(c) for c in island["heights"]]

    def key(x, z, side):
        return (seed, round(x * 100), round(z * 100))

    for c, h in enumerate(heights):
        x, z = c % SIZE, c // SIZE
        cx, cz = ORIGIN + x + 0.5, ORIGIN + z + 0.5
        if h <= 0:
            continue

        def around(dx, dz, x=x, z=z):
            nx, nz = x + dx, z + dz
            return heights[nz * SIZE + nx] if 0 <= nx < SIZE and 0 <= nz < SIZE else 0

        top_block = column_top(island, h)
        # A checker between neighbouring cells, faint, so the grid reads
        # without a line drawn over the art.
        ground_cell(m, rng, cx, cz, h, TOP[top_block], SIDE[top_block], "-b" if (x + z) % 2 else "", around, key)
        busy = island["features"][c] != "."
        scatter(m, rng, TOP[top_block], cx, h, cz, busy)

    surroundings(m, rng, island.get("world", "sea"))
    return m


def surroundings(m, rng, world):
    """Everything round the board: a world's floor, its scenery, and the
    Hollow's road in from the east."""
    if world == "caldera":
        caldera(m, rng)
        return
    if world == "rime":
        rime(m, rng)
        return
    shallows(m, rng)


def boulder(m, material, rng, x, y, z, radius, height, sides=7, top=0.7):
    """An uneven lump of rock or earth: a ring of corners at the waterline,
    another at the top, no two the same distance out."""
    turn = rng.uniform(0, math.tau)
    reach = [rng.uniform(0.8, 1.15) for _ in range(sides)]
    rings = []
    for level, (f, r) in enumerate(((0.0, 1.0), (0.62, 0.5 + top * 0.5), (1.0, top))):
        ring = []
        for i in range(sides):
            a = turn + math.tau * i / sides
            far = radius * r * reach[i] * (1 + 0.06 * rng.uniform(-1, 1) * level)
            ring.append((x + math.cos(a) * far, y + height * f + (rng.uniform(-0.05, 0.05) * height if level == 1 else 0),
                         z + math.sin(a) * far))
        rings.append(ring)
    inside = (x, y + height * 0.4, z)
    for low, high in zip(rings, rings[1:]):
        for i in range(sides):
            j = (i + 1) % sides
            m.polygon(material, [low[i], low[j], high[j]], inside)
            m.polygon(material, [low[i], high[j], high[i]], inside)
    # Closed round its middle: the ring is not convex enough to fan from a corner.
    middle = tuple(sum(p[k] for p in rings[-1]) / sides for k in range(3))
    for i in range(sides):
        m.polygon(material, [rings[-1][i], rings[-1][(i + 1) % sides], middle], inside)


def shallows(m, rng):
    """Round an island of the causeway: the sea floor, rocks and islets, the
    causeway itself out to the mainland."""
    # The sea floor: sand round the island fading through weed to deep water,
    # far wider than the screen so the sea has no edge.
    centre = (ORIGIN + 4, 0, ORIGIN + 4)
    for name, radius, y in (("seabed", 7.5, -0.7), ("seabed-2", 11.0, -1.0), ("seabed-3", 16.0, -1.5)):
        m.cylinder(name, (centre[0], y, centre[2]), radius, 0.5, top=radius - 0.4, segments=28)
    m.box("seabed-4", (centre[0], -2.4, centre[2]), (140, 0.5, 140))

    # Rocks in the shallows, and islets with trees, off the board.
    for _ in range(14):
        while True:
            x = rng.uniform(-5, 13)
            z = rng.uniform(-5, 13)
            if not (-0.8 < x < 8.8 and -0.8 < z < 8.8):
                break
        size = rng.uniform(0.25, 0.7)
        shade = rng.choice(["rock", "rock-b", "stone"])
        boulder(m, shade, rng, ORIGIN + x, -0.75, ORIGIN + z, size * 0.62, 0.75 + size * 0.75, 6, 0.55)
        if size > 0.45:
            boulder(m, "rock-b", rng, ORIGIN + x + size * 0.6, -0.75, ORIGIN + z + size * 0.25, size * 0.36,
                    0.75 + size * 0.3, 5, 0.5)
    for ix, iz, r in ((-3.5, 2.0, 1.6), (2.0, -3.6, 1.3), (-2.6, 10.5, 1.2)):
        cx, cz = ORIGIN + ix, ORIGIN + iz
        boulder(m, "sand", rng, cx, -0.75, cz, r * 1.12, 1.0, 11, 0.86)
        boulder(m, "earth", rng, cx, 0.1, cz, r * 0.78, 0.45, 9, 0.92)
        boulder(m, "grass", rng, cx, 0.5, cz, r * 0.78, 0.22, 9, 0.9)
        boulder(m, "rock", rng, cx + r * 0.7, -0.2, cz + r * 0.35, r * 0.2, 0.75, 6, 0.6)
        for t in range(3):
            tree(m, rng, cx + rng.uniform(-0.4, 0.4) * r, 0.7, cz + rng.uniform(-0.35, 0.35) * r,
                 pine=rng.random() < 0.5)

    # The causeway itself: a stone road on posts from the island's east edge
    # out to the mainland, low enough that the tide covers it.
    road_z = ORIGIN + 3.5
    for k in range(10):
        x = ORIGIN + SIZE + 0.5 + k
        m.box("road" if k % 2 else "road-d", (x, 0.55, road_z), (1.0, 0.3, 1.2), bevel=0.04)
        m.box("post", (x - 0.4, 0.15, road_z - 0.62), (0.1, 1.2, 0.1))
        m.box("post", (x - 0.4, 0.15, road_z + 0.62), (0.1, 1.2, 0.1))
        if k % 2 == 0:
            m.box("rope", (x, 0.82, road_z - 0.62), (1.0, 0.03, 0.03))
            m.box("rope", (x, 0.82, road_z + 0.62), (1.0, 0.03, 0.03))
    m.box("sand", (ORIGIN + SIZE + 14, -0.2, ORIGIN + 4), (8, 1.2, 30), bevel=0.2)
    m.box("grass", (ORIGIN + SIZE + 15.5, 0.6, ORIGIN + 4), (6, 0.8, 30), bevel=0.2)
    for t in range(9):
        tree(m, rng, ORIGIN + SIZE + 14 + rng.uniform(0, 3), 1.0, ORIGIN - 8 + t * 3.2 + rng.uniform(-1, 1),
             pine=True)


# --- Islands built as they are played ----------------------------------------------

# The blocks a generated island is built of in each world, low to high, as
# `generate.decay` names them.
GENERATED_TOPS = {"sea": ("sand", "ground", "ground"), "caldera": ("ash", "basalt", "cinder"),
                  "rime": ("frost", "snow", "snow")}


def column_mesh(world, height, alt, seed):
    """One cell of a generated island, `height` blocks tall, its top in the
    world's block for that height, with the same small things scattered on
    it that a written island has. `alt` is the checker's second shade."""
    m = Mesh()
    rng = random.Random(seed)
    shore, land, high = GENERATED_TOPS[world]
    top_block = column_top({"shore": shore, "land": land, "high": high}, height)
    top, side = TOP[top_block], SIDE[top_block]

    def key(x, z, side):
        # Every corner of every column is moved alike, so any two stand side by
        # side without a crack; between the corners the two shades differ.
        if abs(abs(x) - 0.5) < 1e-6 and abs(abs(z) - 0.5) < 1e-6:
            return (0, 0, 0)
        return (1 + alt, side, round((x if side % 2 else z) * 100))

    ground_cell(m, rng, 0, 0, height, top, side, "-b" if alt else "",
                lambda dx, dz: height if dx == dz == 0 else 0, key)
    scatter(m, rng, top, 0, height, 0, False)
    return m


def generated_pieces():
    """The columns and surroundings generated islands are built from."""
    for world in GENERATED_TOPS:
        for height in range(1, 6):
            for alt in (False, True):
                name = f"column-{world}-{height}{'b' if alt else ''}"
                column_mesh(world, height, alt, height * 13 + (7 if alt else 0)).write(
                    MODELS / f"{name}.glb", GROUND, name)
        m = Mesh()
        surroundings(m, random.Random(len(world) * 101), world)
        m.write(MODELS / f"surround-{world}.glb", GROUND, f"surround-{world}")


def rime(m, rng):
    """What lies round an island in the ice: a cold sea floor under the water,
    bergs and floes standing out of it, and the Hollow's road in from the
    east, slabs of old ice on posts from a snowbound shore."""
    centre = (ORIGIN + 4, 0, ORIGIN + 4)
    for name, radius, y in (("seabed", 7.5, -0.7), ("seabed-2", 11.0, -1.0), ("seabed-3", 16.0, -1.5)):
        m.cylinder(name, (centre[0], y, centre[2]), radius, 0.5, top=radius - 0.4, segments=28)
    m.box("seabed-4", (centre[0], -2.4, centre[2]), (140, 0.5, 140))
    # Floes, flat and low, close in; bergs, tall and faceted, further out.
    for _ in range(12):
        while True:
            x = rng.uniform(-5, 13)
            z = rng.uniform(-5, 13)
            if not (-0.8 < x < 8.8 and -0.8 < z < 8.8) and not (8.8 < x and 2.4 < z < 4.6):
                break
        size = rng.uniform(0.5, 1.3)
        m.box("floe", (ORIGIN + x, 0.02, ORIGIN + z), (size, 0.16, size * rng.uniform(0.6, 1.0)),
              (0, rng.uniform(0, 90), 0), bevel=0.05)
    for k in range(8):
        angle = rng.uniform(0, math.tau)
        if abs(math.atan2(math.sin(angle), math.cos(angle))) < 0.35:
            continue
        radius = rng.uniform(9.5, 13.0)
        bx, bz = centre[0] + math.cos(angle) * radius, centre[2] + math.sin(angle) * radius
        h = rng.uniform(1.2, 3.2)
        m.cone(rng.choice(["berg", "berg-d"]), (bx, -0.3, bz), rng.uniform(0.6, 1.2), h,
               segments=rng.choice([4, 5, 6]))
        m.box("berg", (bx + 0.3, 0.1, bz - 0.2), (1.0, 0.6, 0.8), (0, rng.uniform(0, 90), 0), bevel=0.1)
    # The Hollow's road: slabs of old ice on posts, low enough for the tide.
    road_z = ORIGIN + 3.5
    for k in range(10):
        x = ORIGIN + SIZE + 0.5 + k
        m.box("frost" if k % 2 else "frost-b", (x, 0.55, road_z), (1.0, 0.3, 1.2), bevel=0.04)
        m.box("post", (x - 0.4, 0.15, road_z - 0.62), (0.1, 1.2, 0.1))
        m.box("post", (x - 0.4, 0.15, road_z + 0.62), (0.1, 1.2, 0.1))
    m.box("frost", (ORIGIN + SIZE + 14, -0.2, ORIGIN + 4), (8, 1.2, 30), bevel=0.2)
    m.box("snow", (ORIGIN + SIZE + 15.5, 0.6, ORIGIN + 4), (6, 0.8, 30), bevel=0.2)
    for t in range(9):
        snowy_pine(m, ORIGIN + SIZE + 14 + rng.uniform(0, 3), 1.0, ORIGIN - 8 + t * 3.2 + rng.uniform(-1, 1), 1.4)


def caldera(m, rng):
    """What lies round an island inside the mountain: the floor of the lava lake
    under its surface, spires of obsidian and rock standing out of it, and the
    Hollow's road in from the east, a basalt causeway out of a glowing tunnel.
    No crater wall: the camera looks down too steeply to see the far side of
    one, and the near side only stands black in front of the board."""
    centre = (ORIGIN + 4, 0, ORIGIN + 4)
    m.box("lavabed", (centre[0], -1.6, centre[2]), (140, 0.5, 140))
    for _ in range(12):
        while True:
            x = rng.uniform(-6, 14)
            z = rng.uniform(-6, 14)
            if not (-0.8 < x < 8.8 and -0.8 < z < 8.8):
                break
        size = rng.uniform(0.25, 0.6)
        m.cone("obsidian", (ORIGIN + x, -0.6, ORIGIN + z), size, size * rng.uniform(2.5, 4.5),
               segments=rng.choice([4, 5]))
    # Spires of rock nearer in, for depth.
    for k in range(9):
        angle = rng.uniform(0, math.tau)
        if abs(math.atan2(math.sin(angle), math.cos(angle))) < 0.3:
            continue
        radius = rng.uniform(10.5, 13.0)
        h = rng.uniform(2.0, 4.0)
        m.cone(rng.choice(["obsidian", "char"]), (centre[0] + math.cos(angle) * radius, -0.8,
               centre[2] + math.sin(angle) * radius), rng.uniform(0.6, 1.1), h, segments=5)
    # The Hollow's road: basalt slabs on pillars, out of a tunnel in the wall.
    road_z = ORIGIN + 3.5
    for k in range(10):
        x = ORIGIN + SIZE + 0.5 + k
        m.box("basalt" if k % 2 else "basalt-b", (x, 0.55, road_z), (1.0, 0.3, 1.2), bevel=0.04)
        m.box("char-b", (x - 0.4, -0.2, road_z), (0.3, 1.2, 0.3))
    tunnel_x = ORIGIN + SIZE + 10.5
    m.box("char", (tunnel_x + 1.5, 2.0, road_z - 2.2), (3.0, 7.0, 2.4), bevel=0.15)
    m.box("char", (tunnel_x + 1.5, 2.0, road_z + 2.2), (3.0, 7.0, 2.4), bevel=0.15)
    m.box("char-b", (tunnel_x + 1.5, 4.6, road_z), (3.0, 1.8, 2.2), bevel=0.15)
    m.box("glow", (tunnel_x + 2.4, 1.6, road_z), (0.3, 2.2, 1.6))
    m.box("glow-hot", (tunnel_x + 2.5, 1.4, road_z), (0.2, 1.4, 1.0))


# --- Textures ------------------------------------------------------------------

def textures():
    from PIL import Image, ImageDraw

    TEXTURES.mkdir(parents=True, exist_ok=True)
    # The sea: a calm swell and the odd glint, tiled across the plane.
    size = 256
    water = Image.new("RGBA", (size, size))
    px = water.load()
    for y in range(size):
        for x in range(size):
            v = 0.5 + 0.25 * math.sin((x + y) * 2 * math.pi / size * 3) + 0.25 * math.sin((x - 2 * y) * 2 * math.pi / size * 2)
            g = int(222 + 33 * v)
            px[x, y] = (g, g, g, 255)
    rng = random.Random(5)
    for _ in range(70):
        x, y, length = rng.randrange(size), rng.randrange(size), rng.randrange(5, 16)
        for d in range(length):
            px[(x + d) % size, y] = (255, 255, 255, 255)
    water.save(TEXTURES / "water.png")

    # Marks on the ground: one sheet, a frame each, drawn at 64 pixels.
    marks = [
        ("move", (110, 200, 255), "fill"),
        ("aim", (255, 196, 80), "fill"),
        ("danger", (255, 86, 70), "stripes"),
        ("spawn", (196, 120, 255), "ring"),
        ("tide", (120, 210, 255), "waves"),
        ("selected", (255, 255, 255), "corners"),
        ("cursor", (255, 246, 214), "brackets"),
        ("arrow", (255, 120, 90), "arrow"),
        ("push", (255, 255, 255), "arrow"),
    ]
    cell = 64
    sheet = Image.new("RGBA", (cell * len(marks) + 4 * (len(marks) - 1), cell), (0, 0, 0, 0))
    names = []
    for i, (name, rgb, style) in enumerate(marks):
        tile = Image.new("RGBA", (cell, cell), (0, 0, 0, 0))
        d = ImageDraw.Draw(tile)
        r, g, b = rgb
        if style == "fill":
            d.rounded_rectangle((3, 3, cell - 4, cell - 4), 8, fill=(r, g, b, 70), outline=(r, g, b, 235), width=3)
        elif style == "stripes":
            d.rounded_rectangle((3, 3, cell - 4, cell - 4), 8, fill=(r, g, b, 60))
            for k in range(-cell, cell, 12):
                d.line((k, cell, k + cell, 0), fill=(r, g, b, 150), width=4)
            d.rounded_rectangle((3, 3, cell - 4, cell - 4), 8, outline=(r, g, b, 255), width=3)
        elif style == "ring":
            d.ellipse((10, 10, cell - 11, cell - 11), outline=(r, g, b, 235), width=4)
            d.ellipse((22, 22, cell - 23, cell - 23), fill=(r, g, b, 150))
        elif style == "waves":
            for k in range(3):
                y = 16 + k * 14
                d.arc((6, y - 6, 32, y + 6), 200, 340, fill=(r, g, b, 210), width=3)
                d.arc((32, y - 6, 58, y + 6), 200, 340, fill=(r, g, b, 210), width=3)
        elif style == "corners":
            for (x0, y0, dx, dy) in ((4, 4, 1, 1), (cell - 5, 4, -1, 1), (4, cell - 5, 1, -1), (cell - 5, cell - 5, -1, -1)):
                d.line((x0, y0, x0 + dx * 16, y0), fill=(r, g, b, 255), width=4)
                d.line((x0, y0, x0, y0 + dy * 16), fill=(r, g, b, 255), width=4)
        elif style == "brackets":
            d.rounded_rectangle((2, 2, cell - 3, cell - 3), 8, outline=(r, g, b, 200), width=3)
        elif style == "arrow":
            d.polygon([(cell * 0.5, 6), (cell - 10, cell * 0.5), (cell * 0.62, cell * 0.5), (cell * 0.62, cell - 8),
                       (cell * 0.38, cell - 8), (cell * 0.38, cell * 0.5), (10, cell * 0.5)], fill=(r, g, b, 235))
        sheet.paste(tile, (i * (cell + 4), 0))
        names.append(name)
    sheet.save(TEXTURES / "marks.png")
    width = sheet.width
    (TEXTURES / "marks.sheet").write_text(
        '{\n  "format_version": 1,\n  "anchor": "center",\n  "grid": {\n'
        f'    "columns": {len(names)},\n    "rows": 1,\n    "size": [{width}, {cell}],\n'
        '    "spacing": [4, 0],\n    "names": [' + ", ".join(f'"{n}"' for n in names) + ']\n  }\n}\n')

    # A soft round shadow under every figure, which a billboard never cast and
    # a model standing on a lit tile needs less, but still reads better with.
    blob = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    bp = blob.load()
    for y in range(64):
        for x in range(64):
            d2 = ((x - 31.5) / 30) ** 2 + ((y - 31.5) / 30) ** 2
            bp[x, y] = (12, 16, 24, int(max(0.0, 1.0 - d2) ** 1.5 * 140))
    blob.save(TEXTURES / "blob.png")

    # A hit: a white star that opens and fades over four frames, drawn facing
    # the camera over whatever was struck.
    frames = 4
    spark = Image.new("RGBA", (64 * frames + 4 * (frames - 1), 64), (0, 0, 0, 0))
    for f in range(frames):
        tile = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        d = ImageDraw.Draw(tile)
        reach = 12 + f * 6
        alpha = 255 - f * 55
        for k in range(8):
            a = k * math.pi / 4 + (0.2 if k % 2 else 0.0)
            length = reach if k % 2 == 0 else reach * 0.6
            x, y = 32 + math.cos(a) * length, 32 + math.sin(a) * length
            d.line((32, 32, x, y), fill=(255, 250, 225, alpha), width=max(1, 5 - f))
        d.ellipse((32 - 7 + f, 32 - 7 + f, 32 + 7 - f, 32 + 7 - f), fill=(255, 255, 255, alpha))
        spark.paste(tile, (f * 68, 0))
    spark.save(TEXTURES / "spark.png")
    (TEXTURES / "spark.sheet").write_text(
        '{\n  "format_version": 1,\n  "anchor": "center",\n  "grid": {\n'
        f'    "columns": {frames},\n    "rows": 1,\n    "size": [{spark.width}, 64],\n'
        '    "spacing": [4, 0],\n    "names": ["spark-0", "spark-1", "spark-2", "spark-3"]\n  }\n}\n')


def title_textures():
    """The title's shading, the halo behind its logo, its button plates and a
    white square to fade with. Drawn at four times their size and scaled down,
    which is the antialiasing."""
    from PIL import Image, ImageDraw

    ink = (5, 13, 19)

    # Shade over the top and bottom of the screen, so the logo and the menu
    # read over a bright sea.
    for name, flip in (("shade-down", False), ("shade-up", True)):
        shade = Image.new("RGBA", (8, 256))
        for y in range(256):
            t = y / 255
            alpha = int(235 * (1 - t) ** 1.7)
            for x in range(8):
                shade.putpixel((x, 255 - y if flip else y), (*ink, alpha))
        shade.save(TEXTURES / f"{name}.png")

    # And down the left of a wide screen, where the logo and menu stand.
    side = Image.new("RGBA", (256, 8))
    for x in range(256):
        t = x / 255
        alpha = int(225 * (1 - t) ** 1.5)
        for y in range(8):
            side.putpixel((x, y), (*ink, alpha))
    side.save(TEXTURES / "shade-side.png")

    # A soft dark cloud behind the logo, wider than tall.
    halo = Image.new("RGBA", (256, 128))
    for y in range(128):
        for x in range(256):
            d2 = ((x - 127.5) / 128) ** 2 + ((y - 63.5) / 64) ** 2
            halo.putpixel((x, y), (*ink, int(max(0.0, 1.0 - d2) ** 1.1 * 240)))
    halo.save(TEXTURES / "halo.png")

    # A soft round speck for whatever drifts in the air; white, so a tint
    # makes it pollen, rain, a firefly or an ember.
    mote = Image.new("RGBA", (32, 32))
    for y in range(32):
        for x in range(32):
            d2 = ((x - 15.5) / 15.5) ** 2 + ((y - 15.5) / 15.5) ** 2
            mote.putpixel((x, y), (255, 255, 255, int(max(0.0, 1.0 - d2) ** 1.6 * 255)))
    mote.save(TEXTURES / "mote.png")

    white = Image.new("RGBA", (4, 4), (255, 255, 255, 255))
    white.save(TEXTURES / "white.png")

    # A button plate: a banner with pointed ends, a brass rim, an inner line
    # and a diamond at each point. Ember for the way in, ink for the rest.
    scale = 4
    w, h = 640, 128
    for name, top, bottom, rim in (
        ("plate-ember", (214, 124, 56), (148, 66, 28), (255, 222, 160)),
        ("plate-ink", (22, 46, 58), (10, 24, 32), (233, 201, 138)),
    ):
        big = Image.new("RGBA", (w * scale, h * scale), (0, 0, 0, 0))
        W, H = big.size
        tip = H * 0.42
        inset = H * 0.16

        def banner(margin):
            m = margin
            return [(tip + m * 0.4, m), (W - tip - m * 0.4, m), (W - m * 1.6, H / 2), (W - tip - m * 0.4, H - m),
                    (tip + m * 0.4, H - m), (m * 1.6, H / 2)]

        body = Image.new("RGBA", big.size, (0, 0, 0, 0))
        mask = Image.new("L", big.size, 0)
        ImageDraw.Draw(mask).polygon(banner(inset), fill=255)
        for y in range(H):
            t = y / (H - 1)
            c = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
            ImageDraw.Draw(body).line((0, y, W, y), fill=(*c, 238))
        big.paste(body, (0, 0), mask)
        d = ImageDraw.Draw(big)
        d.line(banner(inset) + [banner(inset)[0]], fill=(*rim, 255), width=3 * scale, joint="curve")
        d.line(banner(inset + 7 * scale) + [banner(inset + 7 * scale)[0]], fill=(*rim, 110), width=scale,
               joint="curve")
        for cx in (inset * 0.55, W - inset * 0.55):
            r = H * 0.1
            d.polygon([(cx, H / 2 - r), (cx + r * 0.7, H / 2), (cx, H / 2 + r), (cx - r * 0.7, H / 2)],
                      fill=(*rim, 255))
        big.resize((w, h), Image.LANCZOS).save(TEXTURES / f"{name}.png")

    # A boon card: dark and near grey, with a light rim and corner diamonds,
    # so a tint colors it for the warden it is for.
    w, h = 300, 400
    big = Image.new("RGBA", (w * scale, h * scale), (0, 0, 0, 0))
    W, H = big.size
    d = ImageDraw.Draw(big)
    m = 10 * scale
    for y in range(m, H - m):
        t = (y - m) / (H - 2 * m)
        c = int(40 - 18 * t)
        d.line((m, y, W - m, y), fill=(c, c + 4, c + 8, 236))
    d.rounded_rectangle((m, m, W - m, H - m), 14 * scale, outline=(236, 226, 205, 255), width=3 * scale)
    d.rounded_rectangle((m + 9 * scale, m + 9 * scale, W - m - 9 * scale, H - m - 9 * scale), 10 * scale,
                        outline=(236, 226, 205, 110), width=scale)
    # Diamonds in the corners, which a nine-slice never stretches.
    for cx, cy in ((m + 6 * scale, m + 6 * scale), (W - m - 6 * scale, m + 6 * scale),
                   (m + 6 * scale, H - m - 6 * scale), (W - m - 6 * scale, H - m - 6 * scale)):
        r = 8 * scale
        d.polygon([(cx, cy - r), (cx + r * 0.7, cy), (cx, cy + r), (cx - r * 0.7, cy)], fill=(236, 226, 205, 255))
    big.resize((w, h), Image.LANCZOS).save(TEXTURES / "card.png")
    # Drawn sliced, so a card keeps its rim whether it stands tall on a desk or
    # lies wide on a phone.
    (TEXTURES / "card.sheet").write_text(
        '{\n  "format_version": 1,\n  "size": [300, 400],\n'
        '  "grid": { "columns": 1, "rows": 1, "names": ["card"] },\n'
        '  "borders": { "": [40, 40, 40, 40] }\n}\n')


# --- The HUD ---------------------------------------------------------------------

BRASS = (226, 186, 106)


def hud_textures():
    """The pieces the battle's HUD is framed in: a panel, a lantern per point
    of the Hearth, and a chip for the view's small buttons."""
    from PIL import Image, ImageDraw

    scale = 4

    def sheet(name, size, border):
        (TEXTURES / f"{name}.sheet").write_text(
            '{\n  "format_version": 1,\n  "size": [%d, %d],\n'
            '  "grid": { "columns": 1, "rows": 1, "names": ["%s"] },\n'
            '  "borders": { "": [%d, %d, %d, %d] }\n}\n' % (*size, name, border, border, border, border))

    # A panel: ink deepening downwards inside a brass rule, a fainter rule
    # within it, and a bracket and rivet at each corner, which a nine-slice
    # keeps whole however the panel is stretched.
    w = h = 240
    big = Image.new("RGBA", (w * scale, h * scale), (0, 0, 0, 0))
    W, H = big.size
    d = ImageDraw.Draw(big)
    m = 8 * scale
    body = Image.new("RGBA", big.size, (0, 0, 0, 0))
    for y in range(H):
        t = y / H
        body_line = (int(18 - 8 * t), int(36 - 14 * t), int(46 - 16 * t), 238)
        ImageDraw.Draw(body).line((0, y, W, y), fill=body_line)
    mask = Image.new("L", big.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((m, m, W - m, H - m), 12 * scale, fill=255)
    big.paste(body, (0, 0), mask)
    d.rounded_rectangle((m, m, W - m, H - m), 12 * scale, outline=(*BRASS, 255), width=2 * scale)
    d.rounded_rectangle((m + 7 * scale, m + 7 * scale, W - m - 7 * scale, H - m - 7 * scale), 8 * scale,
                        outline=(*BRASS, 70), width=scale)
    d.line((m + 16 * scale, m + 4 * scale, W - m - 16 * scale, m + 4 * scale), fill=(255, 240, 210, 40),
           width=scale)
    arm, thick = 34 * scale, 7 * scale
    for sx, sy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
        cx = m if sx > 0 else W - m
        cy = m if sy > 0 else H - m
        d.polygon([(cx - sx * scale, cy - sy * scale), (cx + sx * arm, cy - sy * scale),
                   (cx + sx * arm, cy + sy * (thick - scale)), (cx + sx * (thick - scale), cy + sy * (thick - scale)),
                   (cx + sx * (thick - scale), cy + sy * arm), (cx - sx * scale, cy + sy * arm)],
                  fill=(*BRASS, 255))
        r = 7 * scale
        rx, ry = cx + sx * 2 * scale, cy + sy * 2 * scale
        d.polygon([(rx, ry - r), (rx + r, ry), (rx, ry + r), (rx - r, ry)], fill=(255, 226, 150, 255),
                  outline=(120, 86, 40, 255))
    big.resize((w, h), Image.LANCZOS).save(TEXTURES / "frame.png")
    sheet("frame", (w, h), 48)

    # A lantern of the Hearth, burning, and the same lantern gone out.
    w, h = 48, 64
    for name, lit in (("lantern", True), ("lantern-out", False)):
        big = Image.new("RGBA", (w * scale, h * scale), (0, 0, 0, 0))
        d = ImageDraw.Draw(big)
        S = scale
        cx = w * S / 2
        brass = BRASS if lit else (110, 96, 80)
        dark = (70, 48, 26) if lit else (40, 36, 34)
        if lit:
            for r in range(22 * S, 0, -S):
                a = int(70 * (1 - r / (22 * S)) ** 1.6)
                d.ellipse((cx - r, 36 * S - r, cx + r, 36 * S + r), fill=(255, 170, 70, a))
        d.ellipse((cx - 5 * S, 2 * S, cx + 5 * S, 10 * S), outline=(*brass, 255), width=2 * S)
        d.polygon([(cx - 13 * S, 18 * S), (cx - 7 * S, 10 * S), (cx + 7 * S, 10 * S), (cx + 13 * S, 18 * S)],
                  fill=(*brass, 255), outline=(*dark, 255))
        glass = (255, 200, 110, 255) if lit else (46, 54, 60, 255)
        d.rectangle((cx - 11 * S, 18 * S, cx + 11 * S, 50 * S), fill=glass, outline=(*dark, 255), width=S)
        if lit:
            d.polygon([(cx, 22 * S), (cx + 6 * S, 36 * S), (cx + 4 * S, 44 * S), (cx - 4 * S, 44 * S),
                       (cx - 6 * S, 36 * S)], fill=(255, 120, 40, 255))
            d.polygon([(cx, 29 * S), (cx + 3 * S, 38 * S), (cx, 43 * S), (cx - 3 * S, 38 * S)],
                      fill=(255, 244, 190, 255))
        for x in (-11, 0, 11):
            d.line((cx + x * S, 18 * S, cx + x * S, 50 * S), fill=(*brass, 255), width=2 * S)
        d.polygon([(cx - 14 * S, 50 * S), (cx + 14 * S, 50 * S), (cx + 11 * S, 57 * S), (cx - 11 * S, 57 * S)],
                  fill=(*brass, 255), outline=(*dark, 255))
        big.resize((w, h), Image.LANCZOS).save(TEXTURES / f"{name}.png")

    # A chip for the view's buttons: ink inside a brass edge, lit along the top.
    w, h = 96, 72
    big = Image.new("RGBA", (w * scale, h * scale), (0, 0, 0, 0))
    W, H = big.size
    d = ImageDraw.Draw(big)
    m = 4 * scale
    for y in range(m, H - m):
        t = (y - m) / (H - 2 * m)
        d.line((m, y, W - m, y), fill=(int(30 - 16 * t), int(58 - 26 * t), int(70 - 30 * t), 245))
    mask = Image.new("L", big.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((m, m, W - m, H - m), 14 * scale, fill=255)
    chip = Image.new("RGBA", big.size, (0, 0, 0, 0))
    chip.paste(big, (0, 0), mask)
    d = ImageDraw.Draw(chip)
    d.rounded_rectangle((m, m, W - m, H - m), 14 * scale, outline=(*BRASS, 255), width=3 * scale)
    d.line((m + 14 * scale, m + 5 * scale, W - m - 14 * scale, m + 5 * scale), fill=(255, 240, 210, 70),
           width=2 * scale)
    chip.resize((w, h), Image.LANCZOS).save(TEXTURES / "chip.png")
    sheet("chip", (w, h), 24)


def route_textures():
    """A stop on the route map: a pale disc in a ring, with a diamond at its
    heart, drawn light so a tint says whether it is behind, ahead or offered."""
    from PIL import Image, ImageDraw

    scale = 4
    w = h = 64
    big = Image.new("RGBA", (w * scale, h * scale), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    S = scale
    d.ellipse((4 * S, 4 * S, 60 * S, 60 * S), fill=(40, 52, 60, 235), outline=(255, 255, 255, 255), width=4 * S)
    d.ellipse((11 * S, 11 * S, 53 * S, 53 * S), outline=(255, 255, 255, 110), width=S)
    d.polygon([(32 * S, 18 * S), (44 * S, 32 * S), (32 * S, 46 * S), (20 * S, 32 * S)], fill=(255, 255, 255, 255))
    big.resize((w, h), Image.LANCZOS).save(TEXTURES / "node.png")


# --- Portraits -------------------------------------------------------------------

# Each warden's portrait is its own figure, drawn here rather than painted, so
# the face on a card is the face on the board. The colors behind are the
# warden's own, as on its muster card and its boons.
PORTRAITS = {
    "bulwark": (158, 199, 255),
    "mason": (230, 209, 173),
    "lamplighter": (255, 194, 107),
    "tidecaller": (128, 219, 255),
    "harpooner": (255, 219, 115),
    "shieldback": (184, 219, 153),
}


def linear_to_srgb(channel):
    channel = max(0.0, min(1.0, channel))
    if channel <= 0.0031308:
        return channel * 12.92
    return 1.055 * channel ** (1 / 2.4) - 0.055


def render_figure(mesh, materials, size, centre, half, view=(0.78, 0.24, -0.58)):
    """Draws a mesh flat-shaded and orthographic, the way the board's light
    falls on it, onto a transparent square: far faces first, each facet one
    color. `centre` and `half` frame it, in metres up the figure."""
    from PIL import Image, ImageDraw

    def unit(v):
        length = math.sqrt(sum(c * c for c in v)) or 1.0
        return tuple(c / length for c in v)

    def cross(a, b):
        return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])

    def dot(a, b):
        return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]

    toward = unit(view)
    right = unit(cross((0, 1, 0), toward))
    up = cross(toward, right)
    light = unit((0.7, 0.9, 0.35))
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    scale = size / (2 * half)
    faces = []
    for name, (positions, normals, indices) in mesh.groups.items():
        material = materials[name]
        for i in range(0, len(indices), 3):
            a, b, c = (positions[j] for j in indices[i:i + 3])
            normal = normals[indices[i]]
            if dot(normal, toward) <= 0.0:
                continue
            lit = 0.42 + 0.7 * max(0.0, dot(normal, light))
            rgb = tuple(int(255 * linear_to_srgb(material.base[k] * lit + material.emissive[k] * 0.6))
                        for k in range(3))
            points = [(size / 2 + dot(p, right) * scale, size / 2 - (p[1] - centre) * scale) for p in (a, b, c)]
            depth = sum(dot(p, toward) for p in (a, b, c)) / 3
            faces.append((depth, points, rgb))
    for _, points, rgb in sorted(faces, key=lambda face: face[0]):
        draw.polygon(points, fill=(*rgb, 255), outline=(*rgb, 255))
    return image


def portraits():
    """A medallion per warden: its head and shoulders on its own color, in a
    brass ring."""
    from PIL import Image, ImageDraw, ImageFilter

    size, scale = 160, 4
    big = size * scale
    for name, tint in PORTRAITS.items():
        build, palette, _ = FIGURES[name]
        m = Mesh()
        build(m, "idle")
        figure = render_figure(m, palette, big, centre=0.92, half=0.52)
        disc = Image.new("RGBA", (big, big), (0, 0, 0, 0))
        mask = Image.new("L", (big, big), 0)
        inset = 10 * scale
        ImageDraw.Draw(mask).ellipse((inset, inset, big - inset, big - inset), fill=255)
        # The warden's color, light behind the head and darker at the rim.
        ground = Image.new("RGBA", (big, big), (0, 0, 0, 0))
        g = ImageDraw.Draw(ground)
        for r in range(big // 2, 0, -scale):
            t = r / (big / 2)
            k = 0.32 + 0.5 * (1 - t) ** 0.7
            g.ellipse((big / 2 - r, big * 0.42 - r, big / 2 + r, big * 0.42 + r),
                      fill=(int(tint[0] * k), int(tint[1] * k), int(tint[2] * k), 255))
        disc.paste(ground, (0, 0), mask)
        # A soft shadow under the figure, so it stands off its ground.
        shadow = Image.new("RGBA", (big, big), (0, 0, 0, 0))
        shadow.paste((8, 12, 18, 150), (0, 0), figure.split()[3])
        shadow = shadow.filter(ImageFilter.GaussianBlur(5 * scale))
        layered = Image.alpha_composite(disc, Image.new("RGBA", (big, big)))
        layered.paste(shadow, (3 * scale, 4 * scale), Image.composite(shadow.split()[3], Image.new("L", (big, big)),
                                                                      mask))
        clipped = Image.new("RGBA", (big, big), (0, 0, 0, 0))
        clipped.paste(figure, (0, 0), Image.composite(figure.split()[3], Image.new("L", (big, big)), mask))
        layered = Image.alpha_composite(layered, clipped)
        # The brass ring, with a dark line inside it.
        ring = ImageDraw.Draw(layered)
        ring.ellipse((inset, inset, big - inset, big - inset), outline=(20, 26, 32, 255), width=5 * scale)
        ring.ellipse((inset - 3 * scale, inset - 3 * scale, big - inset + 3 * scale, big - inset + 3 * scale),
                     outline=(232, 190, 104, 255), width=5 * scale)
        ring.ellipse((inset + 2 * scale, inset + 2 * scale, big - inset - 2 * scale, big - inset - 2 * scale),
                     outline=(255, 236, 190, 90), width=scale)
        layered.resize((size, size), Image.LANCZOS).save(TEXTURES / f"portrait-{name}.png")


def main():
    MODELS.mkdir(parents=True, exist_ok=True)
    for name, (build, palette, poses) in FIGURES.items():
        for pose in poses:
            m = Mesh()
            build(m, pose)
            if name in BUILD:
                m.reshape(BUILD[name])
            suffix = "" if pose == "idle" else f"-{pose}"
            m.write(MODELS / f"{name}{suffix}.glb", palette, name)
    for index, island in enumerate(islands()):
        mesh = island_mesh(island, seed=index + 1)
        slug = island_slug(island["name"])
        mesh.write(MODELS / f"island-{slug}.glb", GROUND, island["name"])
        print(f"island {index}: {island['name']} -> island-{slug}.glb")
    generated_pieces()
    textures()
    title_textures()
    hud_textures()
    route_textures()
    portraits()
    print("wrote", len(list(MODELS.glob("*.glb"))), "models")


if __name__ == "__main__":
    main()
