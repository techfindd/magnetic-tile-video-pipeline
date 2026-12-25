#!/usr/bin/env python3
"""Snowman v3: visual identity under CONSTRAINTS.md.
v2 was physically valid but did not read as a snowman (head 1 wide on
body 3 wide, purple prism hat, nose pyramid covering the whole face,
ice-blue body). v3 changes morphology + palette:
- proportions: body 4 wide x 2 deep x 2 storeys -> head 2 wide x 2
  deep centred (side walls x=+-1 land on body-lid seams) -> head:body
  width ratio 1:2 instead of v2's 1:3.
- palette: white front / pale-blue sides (snow), red scarf ring
  storey at the neck (2x2, edge-aligned on the body lid), dark navy
  top-hat box (2x1, front-flush; back wall on the head-lid seam),
  orange nose, dark eyes/buttons, brown arms.
- face: head front 2 squares tiled by 4 right-isosceles triangles;
  the two upper triangles are dark = eyes/brow band above the nose.
  No face-attached pieces: eyes are wall tiles themselves.
- nose: orange equilateral fin on the face centre seam (the two
  front squares provide the seam), vertical hinge, apex forward --
  a carrot wedge in profile, much smaller than v2's face pyramid.
- buttons: dark navy centre column of the body front wall (both
  storeys), white outer front tiles.
- arms: brown equilateral fins on body front corner edges.
59 pieces (52 square + 7 triangle), 7 steps. Piece count is above
the series 25-45 band: the 4-wide body is what buys the 2-wide head
with edge-aligned stacking; trimming depth to 1 would save ~14
pieces but make the build a flat cut-out."""
import json, math
from build_snowman_v2 import quat_from_basis  # reuse; v2 module writes its json on import

pieces = []
def add(type_, color, pos, step, rotation=None, quaternion=None, name=""):
    p = {"id": f"p{len(pieces)+1:02d}", "type": type_, "color": color,
         "position": [round(v, 6) for v in pos], "step": step}
    if name: p["name"] = name
    if quaternion: p["quaternion"] = quaternion
    else: p["rotation"] = rotation or [0, 0, 0]
    pieces.append(p)

def _sub(a, b): return [a[i]-b[i] for i in range(3)]
def _norm(a): return math.sqrt(sum(x*x for x in a))
def _cross(a, b): return [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2],
                          a[0]*b[1]-a[1]*b[0]]

def add_equilateral(color, A, B, C, step, name=""):
    x_axis = [v/_norm(_sub(B, A)) for v in _sub(B, A)]
    mid = [(A[i]+B[i])/2 for i in range(3)]
    y_axis = [v/_norm(_sub(C, mid)) for v in _sub(C, mid)]
    z_axis = _cross(x_axis, y_axis)
    centroid = [(A[i]+B[i]+C[i])/3 for i in range(3)]
    add("equilateral", color, centroid, step,
        quaternion=quat_from_basis(x_axis, y_axis, z_axis), name=name)

def add_right_triangle(color, A, B, C, step, name=""):
    """Right-isosceles tile, local verts (0,0),(1,0),(0,1) -> A,B,C.
    A is the right-angle corner; |AB|=|AC|=1 required."""
    x_axis = _sub(B, A); y_axis = _sub(C, A)
    z_axis = _cross(x_axis, y_axis)
    z_axis = [v/_norm(z_axis) for v in z_axis]
    add("right_isosceles", color, A, step,
        quaternion=quat_from_basis(x_axis, y_axis, z_axis), name=name)

WHITE, PALE, RED, NAVY, ORANGE, BROWN, DARK = \
    "#f4f9ff", "#bfe3f7", "#e63329", "#1e2a4a", "#f97316", "#7c4a21", "#46587e"
H = math.sqrt(3)/2

# Steps 1-2: body walls 4 wide x 2 deep, two storeys.
# Front centre column dark = buttons; outer front white; sides/back pale.
for step, zc in [(1, 0.5), (2, 1.5)]:
    for xc in (-1.5, -0.5, 0.5, 1.5):
        add("square", DARK if abs(xc) == 0.5 else PALE,
            [xc, -1, zc], step, [90, 0, 0],
            name="body front button" if abs(xc) == 0.5 else "body front")
        add("square", PALE, [xc, 1, zc], step, [90, 0, 0], name="body back")
    for yc in (-0.5, 0.5):
        add("square", PALE, [-2, yc, zc], step, [0, 90, 0], name="body left")
        add("square", PALE, [2, yc, zc], step, [0, 90, 0], name="body right")

# Step 3: partial body lid (centre 2x2, under the scarf; shoulders
# open) + red scarf ring storey 2x2 (z2-3). Scarf side-wall bottom
# edges land on lid seams x=+-1; front/back on body wall tops.
for xc in (-0.5, 0.5):
    for yc in (-0.5, 0.5):
        add("square", PALE, [xc, yc, 2], 3, name="body lid")
for xc in (-0.5, 0.5):
    add("square", RED, [xc, -1, 2.5], 3, [90, 0, 0], name="scarf front")
    add("square", RED, [xc, 1, 2.5], 3, [90, 0, 0], name="scarf back")
for yc in (-0.5, 0.5):
    add("square", RED, [-1, yc, 2.5], 3, [0, 90, 0], name="scarf left")
    add("square", RED, [1, yc, 2.5], 3, [0, 90, 0], name="scarf right")

# Step 4: head 2 wide x 2 deep (z3-4) on scarf wall tops.
# Face = 4 right triangles; upper pair dark (eyes), lower pair white.
# Left face square x[-1,0]: dark TL,TR,BR / white TL,BR,BL (right
# angles at TR and BL). Right face mirrored.
add_right_triangle(DARK, [-1, -1, 4], [0, -1, 4], [-1, -1, 3], 4, "eye left")
add_right_triangle(WHITE, [0, -1, 3], [-1, -1, 3], [0, -1, 4], 4, "face left")
add_right_triangle(DARK, [1, -1, 4], [1, -1, 3], [0, -1, 4], 4, "eye right")
add_right_triangle(WHITE, [0, -1, 3], [0, -1, 4], [1, -1, 3], 4, "face right")
for xc in (-0.5, 0.5):
    add("square", PALE, [xc, 1, 3.5], 4, [90, 0, 0], name="head back")
for yc in (-0.5, 0.5):
    add("square", PALE, [-1, yc, 3.5], 4, [0, 90, 0], name="head left")
    add("square", PALE, [1, yc, 3.5], 4, [0, 90, 0], name="head right")
# partial head lid, front row (under the hat; back row open)
for xc in (-0.5, 0.5):
    add("square", PALE, [xc, -0.5, 4], 4, name="head lid")

# Step 5: nose fin on face centre seam + arm fins on body corners
add_equilateral(ORANGE, [0, -1, 4], [0, -1, 3], [0, -1-H, 3.5], 5, "nose")
d = H/math.sqrt(2)
add_equilateral(BROWN, [-2, -1, 1], [-2, -1, 2], [-2-d, -1-d, 1.5], 5, "arm left")
add_equilateral(BROWN, [2, -1, 2], [2, -1, 1], [2+d, -1-d, 1.5], 5, "arm right")

# Step 6: top-hat box 2 wide x 1 deep, front-flush (z4-5);
# back wall on head-lid seam y=0, sides on head side-wall tops.
for xc in (-0.5, 0.5):
    add("square", NAVY, [xc, -1, 4.5], 6, [90, 0, 0], name="hat front")
    add("square", NAVY, [xc, 0, 4.5], 6, [90, 0, 0], name="hat back")
add("square", NAVY, [-1, -0.5, 4.5], 6, [0, 90, 0], name="hat left")
add("square", NAVY, [1, -0.5, 4.5], 6, [0, 90, 0], name="hat right")

# Step 7: hat lid
for xc in (-0.5, 0.5):
    add("square", NAVY, [xc, -0.5, 5], 7, name="hat lid")

data = {"name": "snowman-v3", "unit": "tile edge = 1",
        "axes": "x right, y back (front=-y), z up", "pieces": pieces}
with open("snowman-v3.json", "w") as f:
    json.dump(data, f, indent=2)
from collections import Counter
print(len(pieces), "pieces")
print("by type", Counter(p["type"] for p in pieces))
print("by step", sorted(Counter(p["step"] for p in pieces).items()))
