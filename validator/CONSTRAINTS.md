# Magnetic-tile physical constraints (design rules)

These rules govern every PapaNoJikken build **at design time**, before
modelling. They come from Logan's 2026-12-25 critique of snowman v1,
which passed the old validator yet was physically wrong: a flat hat
brim held by one edge, a nose at an arbitrary 20° tilt, and a head
centred on a lid face with no edge alignment. `validator.py` enforces
the checkable subset; the rest are design judgement.

Tile model: rigid flat polygons (square, equilateral triangle,
right-isosceles, long-isosceles), magnets along every edge, edge
length = 1 unit (long-isosceles base = 0.5). Tiles are thin and light,
but magnets are weak against torque: a joint resists pulling apart far
better than it resists folding.

## 1. Edge-to-edge only

- **Rule:** Every connection is a full edge of one tile coincident
  with a full edge (or a whole number of whole edges) of neighbouring
  tiles. Partial-edge overlap, point contact, edge-on-face contact,
  and face-on-face resting are not connections.
- **Why:** Magnets live in the edges. An edge lying across a face
  interior has nothing to hold it; a half-overlapping edge holds only
  where it overlaps and twists free. A long-isosceles base (0.5) must
  pair with another half edge or sit on a matching 0.5 segment, never
  float on a face.
- **Design implication:** Plan on the edge grid. Every seam in the
  design must be a real tile edge on both sides. If a feature (nose,
  arm, flag) needs an attachment seam, the structure must provide
  that seam — e.g. two front squares create a centre vertical seam.
- **Validator:** `full_edge_contacts` (parallel close edges must
  overlap ≥ 90% of the shorter edge) and `face_contact` (an edge
  lying in another tile's face, or two faces resting on each other,
  fails).

## 2. A single-edge joint is a hinge

- **Rule:** A tile connected along only one edge can rotate about
  that edge. It stays put only if gravity creates no torque about the
  hinge: hinge axis vertical (fin/flag/arm sticking sideways), or the
  tile hanging with its centre of mass vertically below the hinge.
  A horizontal tile on one edge, or a tile sticking out from a
  horizontal edge, folds down.
- **Why:** The magnets clamp the edge but provide almost no bending
  stiffness; the tile's own weight applies torque about the hinge
  line and peels the joint open progressively.
- **Design implication:** No flat brims, collars, shelves or canopies
  held by one edge (snowman v1 hat brim and scarf collar). Horizontal
  tiles need connected edges on at least two sides, support beneath,
  or bracing triangles. Features on one edge must use a vertical
  hinge (nose fin, arms) or hang.
- **Validator:** `single_edge_cantilever` — a piece with exactly one
  connected edge fails if the hinge axis is not near-vertical and its
  centre of mass is horizontally offset from the hinge line.

## 3. Cantilever / overhang

- **Rule:** Any part of a horizontal (or near-horizontal) tile that
  extends beyond its connected/supporting edges is a cantilever. Small
  overhangs inside a braced ring are fine; a whole tile cantilevered
  from one edge is not (rule 2). Overhang load must have a bracing
  path: triangle brace, second connected edge, or support below.
- **Why:** Torque grows with overhang distance; the far edge sags,
  the hinge peels, and magnetic snap (rule 8) then pulls it onto
  whatever edge is nearest.
- **Design implication:** Roofs and lids must land on walls on all
  sides or be closed rings. Eaves/brims wider than the wall below
  need sloped/braced construction, not flat tiles sticking out.
- **Validator:** covered by `single_edge_cantilever` for the
  one-edge case; multi-edge overhangs are judged from the preview
  plus the load-path rule (7).

## 4. Stacking must align edges

- **Rule:** An upper structure must sit edge-on-edge on the structure
  below: its bottom edges coincide with top edges (or lid seams) of
  the lower structure. Sitting centred on a lid face, offset by half
  a tile, or rotated off-grid is invalid even if it looks balanced.
- **Why:** With no edge connection there is no magnetic hold at all;
  the upper part slides, and nearby edges snap together and distort
  both parts (snowman v1 head on the body lid).
- **Design implication:** Tier widths/depths must share the grid:
  choose tier sizes whose edges land on lower seams (e.g. body 2×2 →
  head 2×1 front-flush, its back wall on the lid centre seam; or
  body 3 wide → head 1 wide centred, edges on seams). "Centred and
  smaller in both dimensions" usually breaks alignment — change the
  morphology, not the physics.
- **Validator:** `stacking_alignment` — every non-ground piece's
  lowest horizontal edge must have a coincident edge contact;
  `face_contact` catches bottom edges resting on a lid face.

## 5. Discrete angles only

- **Rule:** Dihedral angles between connected tiles come from tile
  geometry: 0° (coplanar), 30°, 45°, 60°, 90°, 120°, 135°, 150°,
  180°, plus the equilateral square-pyramid angles 35.26° / 54.74° /
  70.53° when a closed pyramid forces them. No arbitrary tilt (snowman v1 nose at 20°). A tile's pose is
  fully determined by the edges it connects to.
- **Why:** A hinge with no second constraint has no preferred angle;
  "tilted a little" is not a stable state — it folds flat or snaps to
  a neighbouring edge.
- **Design implication:** Slopes come from triangle geometry
  (equilateral prism roof = 60° slopes, right-isosceles brace = 45°).
  If a feature needs an angle, build the geometry that forces it.
- **Validator:** `discrete_angles` — dihedral angle at every
  full-edge contact must be within 2° of the allowed set.

## 6. Closed boxes and rings are the stable units

- **Rule:** A closed box (walls + lid) or a closed ring of tiles is
  rigid: every hinge is braced by the loop. Open chains, U-shapes and
  single walls are floppy and rely on their neighbours.
- **Why:** In a loop, folding any one hinge requires stretching
  another joint, which magnets resist well. In an open chain each
  hinge is free.
- **Design implication:** Build from boxes/rings/prisms and stack
  those units edge-to-edge. Decorative single tiles attach to a rigid
  unit along a vertical edge or hang from it. Tall thin columns need
  a lid or ring at each storey to stay square.
- **Validator:** indirectly — connectivity, cantilever and stacking
  checks fail most open-chain designs; loop closure is design review.

## 7. Gravity load path

- **Rule:** Every tile's weight must reach the ground through edge
  contacts, and every storey must be supported around its footprint,
  not at one corner. The whole build's centre of mass must project
  inside the ground footprint, with margin for tall builds.
- **Why:** Edge joints carry compression/shear along the contact;
  a load arriving at a single corner or mid-face twists the joint
  open.
- **Design implication:** Walls over walls, lids spanning between
  walls, heavy/wide tiers low. Check each tier transition separately,
  not just the whole build.
- **Validator:** `ground_connectivity` (contact graph reaches
  ground), `com_in_footprint`, plus rules 2–4 per piece.

## 8. Magnetic snap distorts near-misses

- **Rule:** Edges that pass near each other (within roughly a tile
  thickness to ~0.2 units) without being designed to connect will
  attract, pull the structure out of pose, and may collapse weak
  joints. Designed gaps must be clearly larger than snap range, or
  the edges must be intended to connect.
- **Why:** Magnets act at a distance; a near-parallel near-miss is an
  unstable equilibrium.
- **Design implication:** Keep decorative features (arms, nose,
  flags) clear of unintended neighbours; never rely on a small
  precise gap. This is also why off-grid stacking (rule 4) fails in
  practice: the upper part snaps sideways onto the nearest seam.
- **Validator:** `edge_alignment` flags near-miss edge pairs
  (0.07–0.18 units apart).

## Design checklist (before modelling)

1. Every seam is a real edge on both sides; no face attachments.
2. No horizontal tile held by one edge; no unbraced overhang.
3. Every tier's bottom edges land on lower edges/seams.
4. Every angle is forced by tile geometry (allowed set above).
5. Structure is boxes/rings/prisms stacked edge-to-edge.
6. Load path to ground through edges at every tier.
7. No unintended near-miss edges.
8. Then run `validator.py` and inspect front/side/top/iso previews.
