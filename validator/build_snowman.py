#!/usr/bin/env python3
"""Generate snowman.json (41 pieces, 7 steps). Tile edge = 1 unit.
Axes: x right, y back (front = -y), z up. Body 2x2 box z0-2,
head 1x1 column z2-3, purple hat z3-4."""
import json, math

pieces = []
def add(type_, color, pos, step, rotation=None, quaternion=None, name=""):
    p = {"id": f"p{len(pieces)+1:02d}", "type": type_, "color": color,
         "position": pos, "step": step}
    if name: p["name"] = name
    if quaternion: p["quaternion"] = quaternion
    else: p["rotation"] = rotation or [0, 0, 0]
    pieces.append(p)

def quat_from_basis(x_axis, y_axis, z_axis):
    # rotation matrix columns = local axes in world; convert to quaternion
    m = [[x_axis[0], y_axis[0], z_axis[0]],
         [x_axis[1], y_axis[1], z_axis[1]],
         [x_axis[2], y_axis[2], z_axis[2]]]
    tr = m[0][0]+m[1][1]+m[2][2]
    if tr > 0:
        s = math.sqrt(tr+1)*2
        w, x, y, z = s/4, (m[2][1]-m[1][2])/s, (m[0][2]-m[2][0])/s, (m[1][0]-m[0][1])/s
    elif m[0][0] > m[1][1] and m[0][0] > m[2][2]:
        s = math.sqrt(1+m[0][0]-m[1][1]-m[2][2])*2
        w, x, y, z = (m[2][1]-m[1][2])/s, s/4, (m[0][1]+m[1][0])/s, (m[0][2]+m[2][0])/s
    elif m[1][1] > m[2][2]:
        s = math.sqrt(1+m[1][1]-m[0][0]-m[2][2])*2
        w, x, y, z = (m[0][2]-m[2][0])/s, (m[0][1]+m[1][0])/s, s/4, (m[1][2]+m[2][1])/s
    else:
        s = math.sqrt(1+m[2][2]-m[0][0]-m[1][1])*2
        w, x, y, z = (m[1][0]-m[0][1])/s, (m[0][2]+m[2][0])/s, (m[1][2]+m[2][1])/s, s/4
    return [round(v, 6) for v in (x, y, z, w)]

ICE, WHITE, PURPLE, RED, ORANGE, BROWN = \
    "#7fd4f7", "#eaf6ff", "#8b5cf6", "#ef4444", "#f97316", "#92400e"

# Steps 1-2: body walls, 2x2 box, two storeys (8 + 8 squares)
for step, zc in [(1, 0.5), (2, 1.5)]:
    for xc in (-0.5, 0.5):
        add("square", ICE, [xc, -1, zc], step, [90, 0, 0], name="body front")
        add("square", ICE, [xc, 1, zc], step, [90, 0, 0], name="body back")
    for yc in (-0.5, 0.5):
        add("square", WHITE, [-1, yc, zc], step, [0, 90, 0], name="body left")
        add("square", WHITE, [1, yc, zc], step, [0, 90, 0], name="body right")

# Step 3: body lid (4 flat) + red scarf collar (4 flat, just above lid)
for xc in (-0.5, 0.5):
    for yc in (-0.5, 0.5):
        add("square", WHITE, [xc, yc, 2], 3, name="body lid")
for pos in [(0, -1, 2.04), (0, 1, 2.04), (-1, 0, 2.04), (1, 0, 2.04)]:
    add("square", RED, list(pos), 3, name="scarf collar")

# Step 4: head column 1x1, z2-3 (4 walls + top)
add("square", WHITE, [0, -0.5, 2.5], 4, [90, 0, 0], name="head front")
add("square", WHITE, [0, 0.5, 2.5], 4, [90, 0, 0], name="head back")
add("square", ICE, [-0.5, 0, 2.5], 4, [0, 90, 0], name="head left")
add("square", ICE, [0.5, 0, 2.5], 4, [0, 90, 0], name="head right")
add("square", WHITE, [0, 0, 3], 4, name="head top")

# Step 5: hat brim (4 flat purple, just above head top)
for pos in [(0, -1, 3.04), (0, 1, 3.04), (-1, 0, 3.04), (1, 0, 3.04)]:
    add("square", PURPLE, list(pos), 5, name="hat brim")

# Step 6: hat column z3-4 (4 walls + top)
add("square", PURPLE, [0, -0.5, 3.5], 6, [90, 0, 0], name="hat front")
add("square", PURPLE, [0, 0.5, 3.5], 6, [90, 0, 0], name="hat back")
add("square", PURPLE, [-0.5, 0, 3.5], 6, [0, 90, 0], name="hat left")
add("square", PURPLE, [0.5, 0, 3.5], 6, [0, 90, 0], name="hat right")
add("square", PURPLE, [0, 0, 4], 6, name="hat top")

# Step 7: carrot nose. Magnetic tiles attach edge-to-edge, so the nose
# base edge sits ON the head's top front edge; apex points forward and
# 20 deg down. local X -> world X; local +Y -> (0,-cos20,-sin20).
a = math.radians(20)
q_nose = quat_from_basis([1, 0, 0], [0, -math.cos(a), -math.sin(a)],
                         [0, math.sin(a), -math.cos(a)])
add("long_isosceles", ORANGE, [0, -0.5, 3], 7,
    quaternion=q_nose, name="carrot nose")
# arms: long triangles in the front plane, base edge vertical coincident
# with the body front corner edge, apex pointing straight out sideways.
for sign, nm in [(-1, "arm left"), (1, "arm right")]:
    # local X -> world Z; local +Y -> (sign,0,0); normal = X x Y = (0,sign,0)
    q = quat_from_basis([0, 0, 1], [sign, 0, 0], [0, sign, 0])
    add("long_isosceles", BROWN, [sign*1, -1, 1.5], 7,
        quaternion=q, name=nm)

data = {"name": "snowman-41", "unit": "tile edge = 1",
        "axes": "x right, y back (front=-y), z up", "pieces": pieces}
with open("snowman.json", "w") as f:
    json.dump(data, f, indent=2)
from collections import Counter
print(len(pieces), "pieces")
print("by type", Counter(p["type"] for p in pieces))
print("by step", sorted(Counter(p["step"] for p in pieces).items()))
