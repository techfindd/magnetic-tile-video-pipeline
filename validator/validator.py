#!/usr/bin/env python3
"""Magnetic-tile structure validator v2.

Checks (see README.md + CONSTRAINTS.md): ground connectivity, edge
alignment, interpenetration, COM footprint, full-edge contacts,
face contact, single-edge cantilever, stacking alignment, discrete
angles.
Usage: python3 validator.py snowman.json [--json report.json]
"""
import argparse, itertools, json, math, sys

# Local 2D vertices per tile type, edge length = 1 unit, tile in XY plane.
TILE_VERTS = {
    "square": [(-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5)],
    "equilateral": [(-.5, -math.sqrt(3)/6), (.5, -math.sqrt(3)/6),
                    (0, math.sqrt(3)/3)],
    "right_isosceles": [(0, 0), (1, 0), (0, 1)],
    # base 0.5, height 1.0 (long isosceles as in common tile sets)
    "long_isosceles": [(-.25, -.5), (.25, -.5), (0, .5)],
    # window tile: square outline, same edge geometry as square
    "window": [(-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5)],
    # rectangle tile: 1 x 0.5 (half-square), long edge = 1
    "rectangle": [(-.5, -.25), (.5, -.25), (.5, .25), (-.5, .25)],
    # car base: 2 x 1 wheeled platform; polygon is its top deck,
    # wheels reach ground below deck plane (see ground handling)
    "car_base": [(-1, -.5), (1, -.5), (1, .5), (-1, .5)],
}
THICK = 0.04          # tile thickness, units
TOL = 0.07            # contact / alignment tolerance, units


def rot_matrix(piece):
    """3x3 rotation from quaternion [x,y,z,w] or euler degrees [rx,ry,rz]
    applied as R = Rx @ Ry @ Rz."""
    if "quaternion" in piece:
        x, y, z, w = piece["quaternion"]
        return [
            [1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],
            [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
            [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)],
        ]
    rx, ry, rz = [math.radians(a) for a in piece.get("rotation", [0, 0, 0])]
    cx, sx, cy, sy, cz, sz = (math.cos(rx), math.sin(rx), math.cos(ry),
                              math.sin(ry), math.cos(rz), math.sin(rz))
    Rx = [[1, 0, 0], [0, cx, -sx], [0, sx, cx]]
    Ry = [[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]
    Rz = [[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]
    def mul(A, B):
        return [[sum(A[i][k]*B[k][j] for k in range(3)) for j in range(3)]
                for i in range(3)]
    return mul(Rx, mul(Ry, Rz))


def world_verts(piece):
    R, p = rot_matrix(piece), piece["position"]
    out = []
    for vx, vy in TILE_VERTS[piece["type"]]:
        out.append([p[i] + R[i][0]*vx + R[i][1]*vy for i in range(3)])
    return out


def edges(verts):
    return [(verts[i], verts[(i+1) % len(verts)]) for i in range(len(verts))]


def sub(a, b): return [a[i]-b[i] for i in range(3)]
def dot(a, b): return sum(a[i]*b[i] for i in range(3))
def norm(a): return math.sqrt(dot(a, a))


def seg_seg_dist(p1, p2, p3, p4):
    """Minimum distance between segments p1p2 and p3p4 (sampled + endpoints)."""
    best = 1e9
    for t in [i/10 for i in range(11)]:
        a = [p1[i] + t*(p2[i]-p1[i]) for i in range(3)]
        d = sub(p4, p3); L2 = dot(d, d) or 1e-12
        s = max(0, min(1, dot(sub(a, p3), d)/L2))
        b = [p3[i] + s*d[i] for i in range(3)]
        best = min(best, norm(sub(a, b)))
    return best


def piece_dist(va, vb):
    return min(seg_seg_dist(a1, a2, b1, b2)
               for a1, a2 in edges(va) for b1, b2 in edges(vb))


def bbox(verts):
    return ([min(v[i] for v in verts) for i in range(3)],
            [max(v[i] for v in verts) for i in range(3)])


def obb_overlap(pa, va, pb, vb):
    """Approx interpenetration: shrink each piece's bbox by thickness/2 in
    its normal direction is complex; instead test whether any vertex of A
    lies strictly inside B's slab (polygon plane +- THICK/2, inside polygon)
    or vice versa, excluding mere touching."""
    def inside(pt, piece, verts):
        R = rot_matrix(piece)
        local = [dot(sub(pt, piece["position"]), [R[0][i], R[1][i], R[2][i]])
                 for i in range(3)]
        if abs(local[2]) > THICK/2 + 0.005:
            return False
        # point-in-polygon (2D), shrunk by margin so shared edges don't count
        poly = TILE_VERTS[piece["type"]]
        cx = sum(v[0] for v in poly)/len(poly)
        cy = sum(v[1] for v in poly)/len(poly)
        m = 0.06
        shrunk = [(cx+(x-cx)*(1-m), cy+(y-cy)*(1-m)) for x, y in poly]
        x, y = local[0], local[1]
        c = False
        n = len(shrunk)
        for i in range(n):
            x1, y1 = shrunk[i]; x2, y2 = shrunk[(i+1) % n]
            if (y1 > y) != (y2 > y) and x < (x2-x1)*(y-y1)/(y2-y1)+x1:
                c = not c
        return c
    def resting_verts(verts, piece):
        # vertices belonging to an edge lying in the other piece's slab
        # plane = resting contact, not penetration
        R = rot_matrix(piece)
        normal = [R[0][2], R[1][2], R[2][2]]
        def in_slab(pt):
            return abs(dot(sub(pt, piece["position"]), normal)) <= \
                THICK/2 + 0.005
        out = set()
        for i, (a, b) in enumerate(edges(verts)):
            if in_slab(a) and in_slab(b):  # edge resting in slab plane
                out.add(i); out.add((i+1) % len(verts))
        return out
    ra, rb = resting_verts(va, pb), resting_verts(vb, pa)
    return (any(inside(v, pb, vb) for i, v in enumerate(va) if i not in ra) or
            any(inside(v, pa, va) for i, v in enumerate(vb) if i not in rb))


def area(piece):
    v = TILE_VERTS[piece["type"]]
    return abs(sum(v[i][0]*v[(i+1) % len(v)][1] -
                   v[(i+1) % len(v)][0]*v[i][1] for i in range(len(v))))/2


def piece_normal(piece):
    R = rot_matrix(piece)
    return [R[0][2], R[1][2], R[2][2]]


def centroid(verts):
    return [sum(v[i] for v in verts)/len(verts) for i in range(3)]


def edge_contacts(pieces, verts):
    """Detailed parallel-edge contacts. A contact is FULL when the
    overlapping length is >=90% of the shorter edge (CONSTRAINTS.md
    rule 1); otherwise it is a partial-edge contact."""
    full, partial = [], []
    connected = {p["id"]: set() for p in pieces}
    for a, b in itertools.combinations(pieces, 2):
        for i, (a1, a2) in enumerate(edges(verts[a["id"]])):
            da = sub(a2, a1); la = norm(da)
            if la < 1e-6:
                continue
            ua = [x/la for x in da]
            for j, (b1, b2) in enumerate(edges(verts[b["id"]])):
                db = sub(b2, b1); lb = norm(db)
                if lb < 1e-6 or abs(dot(ua, [x/lb for x in db])) < 0.98:
                    continue
                if seg_seg_dist(a1, a2, b1, b2) > TOL:
                    continue
                # overlap of b's projection onto a's axis with [0, la]
                t1 = dot(sub(b1, a1), ua); t2 = dot(sub(b2, a1), ua)
                lo, hi = max(0.0, min(t1, t2)), min(la, max(t1, t2))
                overlap = hi - lo
                if overlap <= 0.08:
                    continue
                ratio = overlap / min(la, lb)
                rec = {"a": a["id"], "b": b["id"], "edge_a": i,
                       "edge_b": j, "overlap": round(overlap, 3),
                       "ratio": round(ratio, 3)}
                if ratio >= 0.9:
                    full.append(rec)
                    connected[a["id"]].add(i)
                    connected[b["id"]].add(j)
                else:
                    partial.append(rec)
    return full, partial, connected


def point_in_poly2d(x, y, poly):
    c = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]; x2, y2 = poly[(i+1) % n]
        if (y1 > y) != (y2 > y) and x < (x2-x1)*(y-y1)/(y2-y1)+x1:
            c = not c
    return c


def local_coords(piece, pt):
    R = rot_matrix(piece)
    return [dot(sub(pt, piece["position"]), [R[0][i], R[1][i], R[2][i]])
            for i in range(3)]



def validate(data):
    pieces = data["pieces"]
    verts = {p["id"]: world_verts(p) for p in pieces}
    by_id = {p["id"]: p for p in pieces}
    report = {"name": data.get("name"), "piece_count": len(pieces),
              "checks": {}, "problems": []}

    # --- contact graph + ground connectivity / floating ---
    adj = {p["id"]: set() for p in pieces}
    contacts = []
    for a, b in itertools.combinations(pieces, 2):
        d = piece_dist(verts[a["id"]], verts[b["id"]])
        if d <= TOL:
            adj[a["id"]].add(b["id"]); adj[b["id"]].add(a["id"])
            contacts.append((a["id"], b["id"], round(d, 3)))
    for a, b in itertools.combinations(pieces, 2):
        for p, q in [(a, b), (b, a)]:
            if q["type"] == "car_base" and p["type"] != "car_base":
                pv, qv = verts[p["id"]], verts[q["id"]]
                if abs(min(v[2] for v in pv) - q["position"][2]) <= 0.12 and \
                   max(v[0] for v in pv) >= min(v[0] for v in qv) and \
                   min(v[0] for v in pv) <= max(v[0] for v in qv) and \
                   max(v[1] for v in pv) >= min(v[1] for v in qv) and \
                   min(v[1] for v in pv) <= max(v[1] for v in qv):
                    adj[a["id"]].add(b["id"]); adj[b["id"]].add(a["id"])
    ground = [p["id"] for p in pieces
              if min(v[2] for v in verts[p["id"]]) <= TOL
              or p["type"] == "car_base"]
    seen, stack = set(ground), list(ground)
    while stack:
        cur = stack.pop()
        for nb in adj[cur]:
            if nb not in seen:
                seen.add(nb); stack.append(nb)
    floating = [p["id"] for p in pieces if p["id"] not in seen]
    isolated = [p["id"] for p in pieces if not adj[p["id"]]
                and p["id"] not in ground]
    report["checks"]["ground_connectivity"] = {
        "pass": not floating, "ground_pieces": ground,
        "floating": floating, "isolated": isolated,
        "contact_pairs": len(contacts)}
    if floating:
        report["problems"].append(f"floating pieces: {floating}")

    # --- edge alignment: each edge should touch ground, a neighbour edge,
    #     or be a free outer edge; flag edges ending mid-air near (but not
    #     on) another piece = misalignment ---
    misaligned = []
    for p in pieces:
        for e in edges(verts[p["id"]]):
            for q in pieces:
                if q["id"] == p["id"]:
                    continue
                d = min(seg_seg_dist(e[0], e[1], f[0], f[1])
                        for f in edges(verts[q["id"]]))
                if TOL < d < 0.18:
                    misaligned.append({"piece": p["id"], "near": q["id"],
                                       "gap": round(d, 3)})
                    break
    # dedupe
    seen_keys, uniq = set(), []
    for m in misaligned:
        k = tuple(sorted([m["piece"], m["near"]]))
        if k not in seen_keys:
            seen_keys.add(k); uniq.append(m)
    report["checks"]["edge_alignment"] = {
        "pass": not uniq, "near_miss_pairs": uniq}
    if uniq:
        report["problems"].append(f"near-miss (misaligned) pairs: {uniq}")

    # --- interpenetration ---
    pen = []
    for a, b in itertools.combinations(pieces, 2):
        if piece_dist(verts[a["id"]], verts[b["id"]]) > 0.3:
            continue
        if obb_overlap(a, verts[a["id"]], b, verts[b["id"]]):
            pen.append([a["id"], b["id"]])
    report["checks"]["interpenetration"] = {"pass": not pen, "pairs": pen}
    if pen:
        report["problems"].append(f"interpenetrating pairs: {pen}")

    # --- centre of mass vs support footprint ---
    total = sum(area(p) for p in pieces)
    com = [sum(area(p)*sum(v[i] for v in verts[p["id"]]) /
               len(verts[p["id"]]) for p in pieces)/total for i in range(3)]
    gverts = [v for pid in ground for v in verts[pid]]
    fp = {"x": [min(v[0] for v in gverts), max(v[0] for v in gverts)],
          "y": [min(v[1] for v in gverts), max(v[1] for v in gverts)]}
    inside = fp["x"][0] <= com[0] <= fp["x"][1] and \
        fp["y"][0] <= com[1] <= fp["y"][1]
    report["checks"]["com_in_footprint"] = {
        "pass": inside, "com": [round(c, 3) for c in com],
        "footprint": {k: [round(x, 3) for x in v] for k, v in fp.items()}}
    if not inside:
        report["problems"].append("COM projection outside support footprint")


    # --- physical constraints (CONSTRAINTS.md rules 1-5) ---
    full_contacts, partial_contacts, connected_edges = \
        edge_contacts(pieces, verts)
    report["checks"]["full_edge_contacts"] = {
        "pass": not partial_contacts,
        "full_contacts": len(full_contacts),
        "partial_contacts": partial_contacts}
    if partial_contacts:
        report["problems"].append(
            f"partial-edge contacts: {partial_contacts}")

    # face contact: edge lying in another tile's face interior, or two
    # faces resting on each other (rule 1/4)
    face_hits = []
    for p in pieces:
        for i, (e1, e2) in enumerate(edges(verts[p["id"]])):
            if i in connected_edges[p["id"]]:
                continue
            for q in pieces:
                if q["id"] == p["id"] or q["type"] == "car_base" \
                        or p["type"] == "car_base":
                    continue
                l1, l2 = local_coords(q, e1), local_coords(q, e2)
                if abs(l1[2]) > TOL or abs(l2[2]) > TOL:
                    continue
                poly = TILE_VERTS[q["type"]]
                mid = [(l1[k]+l2[k])/2 for k in range(2)]
                if point_in_poly2d(mid[0], mid[1], poly):
                    face_hits.append({"piece": p["id"], "edge": i,
                                      "on_face_of": q["id"]})
                    break
    for a, b in itertools.combinations(pieces, 2):
        if a["type"] == "car_base" or b["type"] == "car_base":
            continue
        na, nb = piece_normal(a), piece_normal(b)
        if abs(dot(na, nb)) < 0.98:
            continue
        if abs(dot(sub(b["position"], a["position"]), na)) > TOL:
            continue
        # sample a's face, measure overlap area with b's face
        va = TILE_VERTS[a["type"]]
        xs = [v[0] for v in va]; ys = [v[1] for v in va]
        n = 25; hit = 0
        Ra = rot_matrix(a)
        for ix in range(n):
            for iy in range(n):
                lx = min(xs)+(ix+.5)/n*(max(xs)-min(xs))
                ly = min(ys)+(iy+.5)/n*(max(ys)-min(ys))
                if not point_in_poly2d(lx, ly, va):
                    continue
                pt = [a["position"][k]+Ra[k][0]*lx+Ra[k][1]*ly
                      for k in range(3)]
                lb = local_coords(b, pt)
                if point_in_poly2d(lb[0], lb[1], TILE_VERTS[b["type"]]):
                    hit += 1
        cell = (max(xs)-min(xs))*(max(ys)-min(ys))/(n*n)
        if hit*cell > 0.05:
            face_hits.append({"face_on_face": [a["id"], b["id"]],
                              "overlap_area": round(hit*cell, 3)})
    report["checks"]["face_contact"] = {
        "pass": not face_hits, "hits": face_hits}
    if face_hits:
        report["problems"].append(f"face contact (not edge-to-edge): "
                                  f"{face_hits}")

    # single-edge cantilever / hinge (rules 2-3)
    cant = []
    for p in pieces:
        ce = connected_edges[p["id"]]
        if len(ce) == 0:
            if min(v[2] for v in verts[p["id"]]) > TOL:
                cant.append({"piece": p["id"], "name": p.get("name"),
                             "reason": "no full-edge connection at all"})
            continue
        if len(ce) != 1:
            continue
        if min(v[2] for v in verts[p["id"]]) <= TOL:
            continue  # resting on ground: no cantilever torque
        i = next(iter(ce))
        e1, e2 = edges(verts[p["id"]])[i]
        axis = sub(e2, e1); la = norm(axis)
        axis = [x/la for x in axis]
        if abs(axis[2]) > 0.9:
            continue  # vertical hinge: gravity makes no torque
        c = centroid(verts[p["id"]])
        # horizontal distance from COM to hinge line
        rel = sub(c, e1)
        along = dot(rel, axis)
        perp = [rel[k]-along*axis[k] for k in range(3)]
        if math.hypot(perp[0], perp[1]) > 0.05:
            cant.append({"piece": p["id"], "name": p.get("name"),
                         "hinge_axis_z": round(axis[2], 3),
                         "com_offset": round(
                             math.hypot(perp[0], perp[1]), 3)})
    report["checks"]["single_edge_cantilever"] = {
        "pass": not cant, "pieces": cant}
    if cant:
        report["problems"].append(
            f"single-edge cantilever (hinge folds): {cant}")

    # stacking alignment (rule 4): a non-ground piece with lowest
    # horizontal edges needs at least one of them coincident with an
    # edge of a piece below it (wall top / lid seam), not merely
    # touching a piece at/above its own level
    support_edges = {p["id"]: set() for p in pieces}
    for rec in full_contacts:
        for pid, oid, ei in [(rec["a"], rec["b"], rec["edge_a"]),
                             (rec["b"], rec["a"], rec["edge_b"])]:
            if centroid(verts[oid])[2] < \
                    centroid(verts[pid])[2] - 0.01 or \
                    by_id[oid]["type"] == "car_base":
                support_edges[pid].add(ei)
    stack_bad = []
    for p in pieces:
        vs = verts[p["id"]]
        minz = min(v[2] for v in vs)
        if minz <= TOL:
            continue
        lowest = [i for i, (e1, e2) in enumerate(edges(vs))
                  if abs(e1[2]-minz) < 0.01 and abs(e2[2]-minz) < 0.01
                  and norm(sub(e2, e1)) > 0.3]
        # sloped panels (windshield) are supported via side edges on
        # braces, not their lowest edge; require some support edge
        if lowest and not support_edges[p["id"]]:
            stack_bad.append({"piece": p["id"], "name": p.get("name"),
                              "lowest_edges": lowest})
    report["checks"]["stacking_alignment"] = {
        "pass": not stack_bad, "pieces": stack_bad}
    if stack_bad:
        report["problems"].append(
            f"stacking without edge alignment: {stack_bad}")

    # discrete angles (rule 5)
    allowed = [0, 30, 35.26, 45, 54.74, 60, 70.53, 90]  # incl. equilateral square-pyramid angles
    angle_bad = []
    seen_pairs = set()
    for rec in full_contacts:
        key = (rec["a"], rec["b"])
        if key in seen_pairs:
            continue
        seen_pairs.add(key)
        na = piece_normal(by_id[rec["a"]])
        nb = piece_normal(by_id[rec["b"]])
        ang = math.degrees(math.acos(min(1.0, abs(dot(na, nb)))))
        if min(abs(ang-a) for a in allowed) > 2:
            angle_bad.append({"pair": [rec["a"], rec["b"]],
                              "angle": round(ang, 1)})
    for p in pieces:
        n = piece_normal(p)
        tilt = math.degrees(math.acos(min(1.0, abs(n[2]))))
        if min(abs(tilt-a) for a in allowed) > 2:
            angle_bad.append({"piece": p["id"], "name": p.get("name"),
                              "plane_tilt_from_horizontal":
                                  round(90-tilt, 1)})
    report["checks"]["discrete_angles"] = {
        "pass": not angle_bad, "allowed": allowed, "bad": angle_bad}
    if angle_bad:
        report["problems"].append(f"arbitrary angles: {angle_bad}")

    report["pass"] = all(c["pass"] for c in report["checks"].values())
    return report


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--json")
    args = ap.parse_args()
    data = json.load(open(args.file))
    r = validate(data)
    print(f"{r['name']}: {r['piece_count']} pieces")
    for name, c in r["checks"].items():
        print(f"  {'PASS' if c['pass'] else 'FAIL'}  {name}")
        for k, v in c.items():
            if k != "pass":
                print(f"      {k}: {v}")
    print("OVERALL:", "PASS" if r["pass"] else "FAIL")
    if args.json:
        json.dump(r, open(args.json, "w"), indent=2, ensure_ascii=False)
    sys.exit(0 if r["pass"] else 1)


if __name__ == "__main__":
    main()
