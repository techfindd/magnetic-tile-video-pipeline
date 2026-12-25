#!/usr/bin/env python3
"""Pyramid parking tower, designed under CONSTRAINTS.md.

Geometry (derived, not copied): each parking bay is a tent of two
square tiles leaning at 60 deg (a discrete, geometry-forced angle).
At 60 deg a unit square rises sin60 = 0.866 and projects cos60 = 0.5,
so a tent is exactly 1 tile wide at the base and its apex line sits
over the bay centre. Layers stack 4 -> 3 -> 2 -> 1 tents:
- tent bottom edges land on the apex lines / floor seams below
  (stacking edge alignment, rule 4);
- flat floor plates between layers span apex line to apex line,
  their side edges coincident with the tent top edges below and the
  tent bottom edges above (full-edge contacts, rules 1-3);
- no cantilever, no arbitrary angle, every panel braced by its
  partner panel at the apex and by the floor plate.
10 bays (4+3+2+1), open at the front (-y) so cars slide in.
A ground deck of 4 plates ties the bottom tent feet edge-to-edge:
without it the outer panels have only the apex connection and the
tents would spread (validator single_edge_cantilever, first run).
30 square tiles, 7 steps. Cars are NOT tiles: 10 simple box+cabin
cars listed separately in the JSON "cars" field for the Blender
stage; they carry no structural load."""
import json, math
from collections import Counter

def quat_from_basis(x_axis, y_axis, z_axis):
    m = [[x_axis[0], y_axis[0], z_axis[0]],
         [x_axis[1], y_axis[1], z_axis[1]],
         [x_axis[2], y_axis[2], z_axis[2]]]
    tr = m[0][0]+m[1][1]+m[2][2]
    if tr > 0:
        s = math.sqrt(tr+1)*2
        w, x, y, z = s/4, (m[2][1]-m[1][2])/s, (m[0][2]-m[2][0])/s, (m[1][0]-m[0][1])/s
    elif m[0][0] > m[1][1] and m[0][0] > m[2][2]:
        s = math.sqrt(1+m[0][0]-m[1][1]-m[2][2])*2
        w, x, y, z = (m[2][1]-m[1][2])/s, s/4, (m[0][1]+m[0][0])/s, (m[0][2]+m[2][0])/s
    elif m[1][1] > m[2][2]:
        s = math.sqrt(1+m[1][1]-m[0][0]-m[2][2])*2
        w, x, y, z = (m[0][2]-m[2][0])/s, (m[0][1]+m[0][0])/s, s/4, (m[1][2]+m[2][1])/s
    else:
        s = math.sqrt(1+m[2][2]-m[0][0]-m[1][1])*2
        w, x, y, z = (m[1][0]-m[0][1])/s, (m[0][2]+m[2][0])/s, (m[1][2]+m[2][1])/s, s/4
    return [round(v, 6) for v in (x, y, z, w)]

pieces, cars = [], []
def add(color, pos, step, quaternion=None, name=""):
    p = {"id": f"p{len(pieces)+1:02d}", "type": "square", "color": color,
         "position": [round(v, 6) for v in pos], "step": step}
    if name: p["name"] = name
    if quaternion: p["quaternion"] = quaternion
    else: p["rotation"] = [0, 0, 0]
    pieces.append(p)

H = math.sqrt(3)/2          # tent height, sin60
C, S = 0.5, H               # cos60, sin60
# left panel: local x = up-slope (C,0,S), local y = (0,1,0)
Q_LEFT = quat_from_basis([C, 0, S], [0, 1, 0], [-S, 0, C])
# right panel: local x = up-slope (-C,0,S), local y = (0,-1,0)
Q_RIGHT = quat_from_basis([-C, 0, S], [0, -1, 0], [S, 0, C])

LAYERS = [  # (bay count, left colour, right colour)
    (4, "#2563eb", "#38bdf8"),
    (3, "#16a34a", "#4ade80"),
    (2, "#f97316", "#fbbf24"),
    (1, "#e63329", "#fb7185"),
]
FLOOR = "#fde68a"
CAR_COLORS = ["#e63329", "#f97316", "#facc15", "#22c55e", "#38bdf8",
              "#2563eb", "#a855f7", "#ec4899", "#14b8a6", "#f43f5e"]

step = 1
for xc in [i - 1.5 for i in range(4)]:
    add(FLOOR, [xc, 0, 0], step, name="ground deck")
for layer, (n, cl, cr) in enumerate(LAYERS):
    z0 = layer * H
    centres = [i - (n - 1) / 2 for i in range(n)]
    if layer < 3:
        step += 1
    # top layer shares step 7 with its floor plate (penthouse bay)
    for xc in centres:
        add(cl, [xc - 0.25, 0, z0 + H/2], step, Q_LEFT,
            name=f"L{layer+1} tent left")
        add(cr, [xc + 0.25, 0, z0 + H/2], step, Q_RIGHT,
            name=f"L{layer+1} tent right")
        cars.append({"bay_layer": layer + 1,
                     "position": [xc, 0, z0],
                     "size": [0.55, 0.8, 0.32], "cabin_size": [0.48, 0.42, 0.24],
                     "facing": "-y (front)",
                     "color": CAR_COLORS[len(cars)]})
    if layer < len(LAYERS) - 1:
        step += 1
        # floor plates span apex line to apex line (centres of this
        # layer); next layer's tent bottoms land on these seams
        for a, b in zip(centres, centres[1:]):
            add(FLOOR, [(a + b) / 2, 0, z0 + H], step,
                name=f"floor above L{layer+1}")

data = {"name": "parking", "unit": "tile edge = 1",
        "axes": "x right, y back (front=-y), z up",
        "pieces": pieces,
        "cars": cars,
        "cars_note": "10 toy cars, box+cabin, not tiles, no structural load; "
                     "slide into bays from the front at the end"}
with open("parking.json", "w") as f:
    json.dump(data, f, indent=2)
print(len(pieces), "tiles,", len(cars), "cars")
print("by type", Counter(p["type"] for p in pieces))
print("by step", sorted(Counter(p["step"] for p in pieces).items()))
