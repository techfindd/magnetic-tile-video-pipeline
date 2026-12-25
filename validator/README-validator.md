# Magnetic-tile structure validator v2

Purpose: verify a magnetic-tile build is physically plausible **before**
any Blender/video work. One piece-list JSON is the single source of truth:
this validator checks it, the Three.js page previews it interactively,
and Blender will later read the same data for production.

## Data format

```json
{
  "name": "snowman-41",
  "unit": "tile edge = 1",
  "axes": "x right, y back (front=-y), z up",
  "pieces": [
    {"id": "p01", "type": "square", "color": "#7fd4f7",
     "position": [-0.5, -1, 0.5], "rotation": [90, 0, 0], "step": 1,
     "name": "body front"}
  ]
}
```

- `type`: `square` | `equilateral` | `right_isosceles` | `long_isosceles` |
  `window` (square outline, same edges) | `rectangle` (1x0.5) |
  `car_base` (2x1 wheeled platform, deck plane; counts as ground
  support, resting on its deck is exempt from face-contact)
  (local vertices defined in `validator.py:TILE_VERTS`; edge = 1 unit,
  long isosceles base 0.5 × height 1.0).
- `position`: tile origin in tile units, `[x, y, z]`, z up, ground z=0.
- Orientation: either `rotation` = euler degrees `[rx, ry, rz]`
  (applied R = Rx·Ry·Rz) or `quaternion` = `[x, y, z, w]`.
  Unrotated tile lies flat in the XY plane.
- `step`: build step (1-based) for step-by-step animation/cards.
- `color`: hex; `name`: optional human label.

## Validator

```bash
python3 validator.py snowman.json [--json qa/report.json]
```

Checks (exit 0 only if all pass):

1. **ground_connectivity** — contact graph (edge-to-edge distance ≤ 0.07);
   every piece must connect through contacts to a ground piece
   (min z ≤ 0.07). Reports floating/isolated pieces. This encodes
   "magnetic tiles attach edge-to-edge": a piece touching only a face
   interior is *not* connected.
2. **edge_alignment** — flags near-miss pairs: edges 0.07–0.18 units from
   another piece (intended to meet but misaligned).
3. **interpenetration** — vertex-inside-slab test (thickness 0.04),
   excluding edges resting in another tile's plane.
4. **com_in_footprint** — area-weighted centre of mass projected to XY
   must lie inside the ground pieces' footprint.
5. **full_edge_contacts** — parallel close edges must overlap >= 90%
   of the shorter edge; partial-edge contact fails.
6. **face_contact** — an edge lying in another tile's face interior,
   or two faces resting on each other, fails (not edge-to-edge).
7. **single_edge_cantilever** — a piece held by one edge fails unless
   the hinge axis is near-vertical; a non-ground piece with no
   full-edge connection also fails.
8. **stacking_alignment** — a non-ground piece's lowest horizontal
   edge must coincide with an edge of a piece below it (wall top or
   lid seam), not sit on a lid face.
9. **discrete_angles** — dihedral angles and plane tilts must be in
   the geometry-derived set {0, 30, 35.26, 45, 54.74, 60, 70.53, 90}
   (pyramid angles included); arbitrary tilt fails.

Design rules behind checks 5-9: see CONSTRAINTS.md. Limits: no
magnet-strength simulation; multi-edge overhangs and loop closure
(rules 3/6) still need preview judgement.

## Preview

- `python3 preview.py snowman.json` → `qa/<name>-{front,side,top,iso}.png`
- `index.html` — Three.js orbit preview. Serve the folder
  (`python3 -m http.server`) and open it; it fetches `snowman.json`
  (change `?file=other.json` for other builds). Step slider shows the
  build step by step.

## Snowman v1 (snowman.json, build_snowman.py)

41 pieces (38 square + 3 long isosceles), 7 steps:
1 body lower walls 8 · 2 body upper walls 8 · 3 lid + red scarf collar 8 ·
4 head column 5 · 5 purple hat brim 4 · 6 hat column 5 ·
7 carrot nose + 2 arms 3.
All validator checks pass (qa/snowman-report.json).
Design note found by the validator: nose/arm bases must sit on existing
edges (head top-front edge / body front corner edges), not on faces.

## Snowman v2 (snowman-v2.json, build_snowman_v2.py)

Redesigned under CONSTRAINTS.md after Logan's critique; v1 now FAILS
the v2 validator (face_contact, single_edge_cantilever,
stacking_alignment, discrete_angles — qa/snowman-v1-v2validator.txt).
v2: 44 pieces (36 square + 8 equilateral), 7 steps: body 3x2 two
storeys -> lid (red front row = scarf) -> head 1x2 centred on lid
seams -> prism hat -> nose as closed square pyramid of 4 equilateral
faces on the head front -> arm fins on front corner edges.
All 9 checks pass (qa/snowman-v2-report.json); previews
qa/snowman-v2-{front,side,top,iso}.png. Caveat: the nose pyramid
covers the whole head front face — structurally sound, visually big.

## Bus (bus.json, build_bus.py)

41 pieces (24 square + 7 window + 6 rectangle + 2 car_base +
2 right-isosceles), 7 steps, from Logan's reference video: body
4 long x 1 wide, two storeys on two car bases, sloped windshield,
side double doors + stairs. Supported variant passes 9/9;
bus-video-exact.json (video-faithful windshield rectangle +
folding stairs) fails: slope square+rectangle = 1.5 > sqrt(2)
hypotenuse, and folding treads have no full-edge support.
Window visual spec (Logan 2026-12-25): window tiles are cross-frame
hollow （十字架镂空） — outer frame + centre cross bars, four hollow
panes, not solid translucent panels. preview.py draws frame+cross;
Blender stage must model the same.
