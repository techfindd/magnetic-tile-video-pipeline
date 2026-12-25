#!/usr/bin/env python3
"""Snowman v2 under CONSTRAINTS.md (morphology changed from v1):
- tiers share the edge grid: body 3 wide x 2 deep, 2 storeys (z0-2)
  -> head 1 wide x 2 deep centred (z2-3; its side walls land on the
  body-lid seams x=+-0.5, front/back flush) -> prism hat on the head
  footprint (z3-3.87, equilateral gables facing front/back).
  No centred-on-lid stacking: every bottom edge coincides with a
  lower edge or lid seam.
- no flat brim/collar: scarf = red front row of the body lid; hat =
  braced prism, 60 deg slopes forced by the gables.
- nose = closed square pyramid of 4 equilateral triangles on the
  head front square: every face full-edge connected to the head and
  to its neighbouring faces; angles forced by pyramid geometry.
- arms = equilateral fins on body front corner edges (vertical
  hinge), out-forward at 45 deg.
44 pieces (36 square + 8 equilateral), 7 steps."""
import json, math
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



pieces = []
def add(type_, color, pos, step, rotation=None, quaternion=None, name=""):
    p = {"id": f"p{len(pieces)+1:02d}", "type": type_, "color": color,
         "position": [round(v, 6) for v in pos], "step": step}
    if name: p["name"] = name
    if quaternion: p["quaternion"] = quaternion
    else: p["rotation"] = rotation or [0, 0, 0]
    pieces.append(p)

def add_triangle(color, A, B, C, step, name=""):
    """Equilateral tile through world points A, B (base) and C (apex)."""
    def sub(a, b): return [a[i]-b[i] for i in range(3)]
    def norm(a): return math.sqrt(sum(x*x for x in a))
    def cross(a, b): return [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2],
                             a[0]*b[1]-a[1]*b[0]]
    x_axis = [v/norm(sub(B, A)) for v in sub(B, A)]
    mid = [(A[i]+B[i])/2 for i in range(3)]
    y_axis = [v/norm(sub(C, mid)) for v in sub(C, mid)]
    z_axis = cross(x_axis, y_axis)
    centroid = [(A[i]+B[i]+C[i])/3 for i in range(3)]
    add("equilateral", color, centroid, step,
        quaternion=quat_from_basis(x_axis, y_axis, z_axis), name=name)

ICE, WHITE, PURPLE, RED, ORANGE, BROWN = \
    "#7fd4f7", "#eaf6ff", "#8b5cf6", "#ef4444", "#f97316", "#92400e"
H = math.sqrt(3)/2

# Steps 1-2: body walls 3 wide x 2 deep, two storeys (10 + 10)
for step, zc in [(1, 0.5), (2, 1.5)]:
    for xc in (-1, 0, 1):
        add("square", ICE, [xc, -1, zc], step, [90, 0, 0], name="body front")
        add("square", ICE, [xc, 1, zc], step, [90, 0, 0], name="body back")
    for yc in (-0.5, 0.5):
        add("square", WHITE, [-1.5, yc, zc], step, [0, 90, 0], name="body left")
        add("square", WHITE, [1.5, yc, zc], step, [0, 90, 0], name="body right")

# Step 3: body lid 3x2; front row red = scarf
for xc in (-1, 0, 1):
    add("square", RED, [xc, -0.5, 2], 3, name="body lid scarf row")
    add("square", WHITE, [xc, 0.5, 2], 3, name="body lid")

# Step 4: head walls 1 wide x 2 deep, centred; side-wall bottom edges
# on lid seams x=+-0.5, front/back bottom edges on body wall tops
add("square", WHITE, [0, -1, 2.5], 4, [90, 0, 0], name="head front")
add("square", WHITE, [0, 1, 2.5], 4, [90, 0, 0], name="head back")
for sx in (-0.5, 0.5):
    for yc in (-0.5, 0.5):
        add("square", ICE, [sx, yc, 2.5], 4, [0, 90, 0], name="head side")

# Step 5: prism hat on head footprint; gables front/back, slopes
# bottom edges on head side-wall tops, meeting at the ridge
add_triangle(PURPLE, [-0.5, -1, 3], [0.5, -1, 3], [0, -1, 3+H], 5, "hat gable front")
add_triangle(PURPLE, [0.5, 1, 3], [-0.5, 1, 3], [0, 1, 3+H], 5, "hat gable back")
for yc in (-0.5, 0.5):
    q = quat_from_basis([0, 1, 0], [0.5, 0, H], [H, 0, -0.5])
    add("square", PURPLE, [-0.25, yc, 3+H/2], 5, quaternion=q, name="hat slope left")
    q = quat_from_basis([0, 1, 0], [-0.5, 0, H], [H, 0, 0.5])
    add("square", PURPLE, [0.25, yc, 3+H/2], 5, quaternion=q, name="hat slope right")

# Step 6: nose = square pyramid (4 equilateral faces) on head front
TL, TR = [-0.5, -1, 3], [0.5, -1, 3]
BL, BR = [-0.5, -1, 2], [0.5, -1, 2]
APEX = [0, -1-math.sqrt(0.5), 2.5]
add_triangle(ORANGE, TL, TR, APEX, 6, "nose top")
add_triangle(ORANGE, BR, BL, APEX, 6, "nose bottom")
add_triangle(ORANGE, BL, TL, APEX, 6, "nose left")
add_triangle(ORANGE, TR, BR, APEX, 6, "nose right")

# Step 7: arms, fins on body front corner edges, out-forward 45 deg
d = 0.612372  # H/sqrt(2)
add_triangle(BROWN, [-1.5, -1, 1], [-1.5, -1, 2],
             [-1.5-d, -1-d, 1.5], 7, "arm left")
add_triangle(BROWN, [1.5, -1, 2], [1.5, -1, 1],
             [1.5+d, -1-d, 1.5], 7, "arm right")

data = {"name": "snowman-v2", "unit": "tile edge = 1",
        "axes": "x right, y back (front=-y), z up", "pieces": pieces}
with open("snowman-v2.json", "w") as f:
    json.dump(data, f, indent=2)
from collections import Counter
print(len(pieces), "pieces")
print("by type", Counter(p["type"] for p in pieces))
print("by step", sorted(Counter(p["step"] for p in pieces).items()))
