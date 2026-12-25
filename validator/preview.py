#!/usr/bin/env python3
"""Static front/side/top/iso PNG previews from a piece-list JSON."""
import json, sys, math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from validator import world_verts

data = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "snowman.json"))
views = {"front": (0, -90), "side": (0, 0), "top": (90, -90), "iso": (22, -55), "iso_door": (22, -55), "iso_other": (22, 55)}
for name, (elev, azim) in views.items():
    fig = plt.figure(figsize=(6, 7.5), dpi=160)
    ax = fig.add_subplot(111, projection="3d")
    for p in data["pieces"]:
        v = [tuple(x) for x in world_verts(p)]
        if p["type"] == "window" and len(v) == 4:
            # Cross-frame hollow window (十字架镂空): outer frame bars +
            # centre cross bars, four hollow panes. v = square corners.
            def lerp(a, b, t):
                return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))
            def pt(u, w):  # bilinear point on the square, u/w in 0..1
                return lerp(lerp(v[0], v[1], u), lerp(v[3], v[2], u), w)
            f, c = 0.13, 0.045  # frame width, cross half-width (tile units)
            quads = [
                [pt(0, 0), pt(1, 0), pt(1, f), pt(0, f)],          # bottom frame
                [pt(0, 1 - f), pt(1, 1 - f), pt(1, 1), pt(0, 1)],  # top frame
                [pt(0, f), pt(f, f), pt(f, 1 - f), pt(0, 1 - f)],  # left frame
                [pt(1 - f, f), pt(1, f), pt(1, 1 - f), pt(1 - f, 1 - f)],
                [pt(.5 - c, f), pt(.5 + c, f), pt(.5 + c, 1 - f), pt(.5 - c, 1 - f)],
                [pt(f, .5 - c), pt(1 - f, .5 - c), pt(1 - f, .5 + c), pt(f, .5 + c)],
            ]
            ax.add_collection3d(Poly3DCollection(
                quads, alpha=0.95, facecolor=p["color"],
                edgecolor=p["color"], linewidths=1.2))
        elif p["type"] == "car_base":
            # Wheeled rectangular chassis: pink deck slab (z 0.32-0.5)
            # plus 4 black wheels (2 per side) below, touching ground.
            cx, cy, cz = p["position"]
            x0, x1, y0, y1, zb, zt = cx-1, cx+1, cy-.5, cy+.5, cz-.18, cz
            slab = [[(x0,y0,zb),(x1,y0,zb),(x1,y0,zt),(x0,y0,zt)],
                    [(x0,y1,zb),(x1,y1,zb),(x1,y1,zt),(x0,y1,zt)],
                    [(x0,y0,zb),(x0,y1,zb),(x0,y1,zt),(x0,y0,zt)],
                    [(x1,y0,zb),(x1,y1,zb),(x1,y1,zt),(x1,y0,zt)]]
            ax.add_collection3d(Poly3DCollection(
                slab, alpha=0.95, facecolor=p["color"],
                edgecolor=p["color"], linewidths=1.5))
            for wx in (cx-.65, cx+.65):
                for wy in (y0-.02, y1+.02):
                    disc = [(wx+.24*math.cos(a), wy, .24+.24*math.sin(a))
                            for a in [i*math.pi/12 for i in range(24)]]
                    ax.add_collection3d(Poly3DCollection(
                        [disc], alpha=1.0, facecolor="#1f2937",
                        edgecolor="#1f2937", linewidths=1))
                    hub = [(wx+.07*math.cos(a), wy, .24+.07*math.sin(a))
                           for a in [i*math.pi/8 for i in range(16)]]
                    ax.add_collection3d(Poly3DCollection(
                        [hub], alpha=1.0, facecolor="#d1d5db",
                        edgecolor="#d1d5db", linewidths=1))
        else:
            poly = Poly3DCollection([v], alpha=0.78, facecolor=p["color"],
                                    edgecolor=p["color"], linewidths=2.5)
            ax.add_collection3d(poly)
    verts=[v for p in data["pieces"] for v in world_verts(p)]
    xs=[v[0] for v in verts]; ys=[v[1] for v in verts]; zs=[v[2] for v in verts]
    cx,cy=(min(xs)+max(xs))/2,(min(ys)+max(ys))/2
    r=max(max(xs)-min(xs),max(ys)-min(ys),max(zs))/2*1.15
    ax.set_xlim(cx-r,cx+r); ax.set_ylim(cy-r,cy+r); ax.set_zlim(0,2*r)
    ax.set_box_aspect((1,1,1))
    ax.view_init(elev=elev, azim=azim)
    ax.set_axis_off()
    ax.set_title(f"{data['name']} — {name}", fontsize=13)
    fig.tight_layout()
    fig.savefig(f"qa/{data['name']}-{name}.png",
                facecolor="#f5efe4")
    plt.close(fig)
    print("qa/%s-%s.png" % (data["name"], name))
