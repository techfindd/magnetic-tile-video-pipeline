#!/usr/bin/env python3
"""3-lane race track, designed under CONSTRAINTS.md (derived geometry).

Layout (x = lanes -1/0/+1, y back->front, cars run +y to -y):
- Ground deck 3x4 squares (y centres 2,1,0,-1).
- Start deck 3 squares at z=0.866 (y 2..3), front edge joined to ramp.
- Ramp 3 squares at 60 deg: top edge (y=2, z=0.866) on start-deck
  front edge, bottom edge (y=1.5, z=0) on the ground-deck seam.
  60 deg is forced by equilateral brace triangles in the y-z plane at
  the lane dividers (x=-0.5,+0.5): base on ground-deck seams
  (y 1.5..2.5), front sloped edge coincident with ramp side edges.
- Tunnel over deck row y=0: side walls (x=+-1.5, bottom edges on
  deck outer edges) + 3 roof squares at z=1 on wall top edges.
- Hanging gates: pairs of long-isosceles triangles per lane, bases
  coincident with tunnel roof front edge (y=-0.5, z=1), apexes down
  to the deck seam z=0. Single-edge hinge, COM below hinge (rule 2),
  swings open when a car pushes through. (Equilateral gates failed:
  apex 0.134 above deck is inside snap range, rule 8.)
- Finish gantry over row y=-1: side walls + checkered roof row.
36 tiles, 7 steps. Cars are not tiles: 3 listed separately.
"""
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

pieces = []
def add(type_, color, pos, step, quaternion=None, name=""):
    p = {"id": f"p{len(pieces)+1:02d}", "type": type_, "color": color,
         "position": [round(v, 6) for v in pos], "step": step}
    if name: p["name"] = name
    if quaternion: p["quaternion"] = quaternion
    else: p["rotation"] = [0, 0, 0]
    pieces.append(p)

H = math.sqrt(3)/2
LANES = [-1, 0, 1]
LANE_COLORS = ["#e63329", "#facc15", "#2563eb"]
DECK = "#d6d3cd"
# ramp: local x -> world x, local y -> up-slope (0, .5, H)
Q_RAMP = quat_from_basis([1,0,0], [0,.5,H], [0,-H,.5])
# vertical y-z plane: local x -> world y, local y -> world z
Q_YZ = quat_from_basis([0,1,0], [0,0,1], [1,0,0])
# hanging gate: local x -> world x, local y -> world -z (apex down)
Q_GATE = quat_from_basis([1,0,0], [0,0,-1], [0,1,0])

# step 1: ground deck 3x4
for yc in [2, 1, 0, -1]:
    for xc in LANES:
        add("square", DECK, [xc, yc, 0], 1, name="ground deck")
# step 2: braces + ramp
for x in [-0.5, 0.5]:
    add("equilateral", "#16a34a", [x, 2, H/3], 2, Q_YZ, name="ramp brace")
for xc, c in zip(LANES, LANE_COLORS):
    add("square", c, [xc, 1.75, H/2], 2, Q_RAMP, name="ramp")
# step 3: start deck
for xc, c in zip(LANES, LANE_COLORS):
    add("square", c, [xc, 2.5, H], 3, name="start deck")
# step 4: tunnel walls
for x in [-1.5, 1.5]:
    add("square", "#7c3aed", [x, 0, 0.5], 4, Q_YZ, name="tunnel wall")
# step 5: tunnel roof
for xc in LANES:
    add("square", "#a855f7", [xc, 0, 1], 5, name="tunnel roof")
# step 6: hanging gates — pairs of long-isosceles triangles per lane.
# (Equilateral gates failed edge_alignment: apex 0.134 above deck is
# inside magnetic snap range, rule 8. Long-isosceles height is 1.0,
# so base on roof edge z=1 puts the apex exactly on the deck seam.)
for xc, c in zip(LANES, LANE_COLORS):
    for dx in [-0.25, 0.25]:
        add("long_isosceles", c, [xc+dx, -0.5, 0.5], 6, Q_GATE,
            name="hanging gate")
# step 7: finish gantry walls + checkered roof
for x in [-1.5, 1.5]:
    add("square", "#111827", [x, -1, 0.5], 7, Q_YZ, name="finish wall")
for xc, c in zip(LANES, ["#111827", "#f8fafc", "#111827"]):
    add("square", c, [xc, -1, 1], 7, name="finish roof")

cars = [{"lane": i+1, "position": [xc, 2.5, H],
         "size": [0.55, 0.8, 0.32], "cabin_size": [0.48, 0.42, 0.24],
         "facing": "-y (front)", "color": c}
        for i, (xc, c) in enumerate(zip(LANES, LANE_COLORS))]

data = {"name": "racetrack", "unit": "tile edge = 1",
        "axes": "x right, y back (front=-y), z up",
        "pieces": pieces, "cars": cars,
        "cars_note": "3 toy cars on start deck, not tiles, no structural "
                     "load; race down ramp, through tunnel gates, to finish"}
with open("racetrack.json", "w") as f:
    json.dump(data, f, indent=2)
print(len(pieces), "tiles,", len(cars), "cars")
print("by type", Counter(p["type"] for p in pieces))
print("by step", sorted(Counter(p["step"] for p in pieces).items()))
