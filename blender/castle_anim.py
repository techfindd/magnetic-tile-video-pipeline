"""Magnetic-tile castle, 42 pieces — full build animation (Blender 5.0.1).

Structure (physically buildable, every tile shares a full edge):
  two 3-storey square-ring towers + roof platforms, 3-wide 2-high wall
  with bottom-middle gate open, 11 equilateral battlements.
  31 squares + 11 triangles = 42.

Timeline 36.4s @ 24fps = 874 frames (fix17: no countdown segment):
  0.0-3.2s  hero shot of finished castle (poster frame), slow push-in
  3.2-4.6s  pieces scatter away
  4.6-29.8s 7 build steps, pieces fly in staggered, slow orbit
  29.8-36.4s end card: SAVE & BUILD IT + @papanojikken (tally in post
             overlay, upper blank area)

Usage:
  Full render (Mac mini):
    Blender -b --python castle_anim.py -- ANIM <out.mp4> 64
  Test keyframes (hero/mid/end stills):
    Blender -b --python castle_anim.py -- KEYS <out_prefix> 16 50
    (4th arg = resolution %; writes <out_prefix>-hero.png etc.)
"""
import bpy, math, os, sys, time
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
MODE = argv[0] if len(argv) > 0 else "ANIM"
OUT = os.path.abspath(argv[1]) if len(argv) > 1 else os.path.abspath("castle-42.mp4")
SAMPLES = int(argv[2]) if len(argv) > 2 else 64
RESPCT = int(argv[3]) if len(argv) > 3 else 100
MAXFRAMES = int(argv[4]) if len(argv) > 4 else 0

FPS = 24
DUR = 36.4  # fix17: countdown 3-2-1 removed (not a rocket)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = FPS
scene.frame_start = 1
scene.frame_end = int(FPS * DUR)

T, FW = 0.07, 0.11          # fix14: frame thickened back to ~11% of
# tile width (fix13 7% read too narrow vs Logan's reference photos);
# panel still ~62% of tile area, magnet bars sit inside the frame
_RAW = {
    "red": (0.72, 0.01, 0.04), "blue": (0.00, 0.08, 0.78),
    "green": (0.00, 0.44, 0.13), "yellow": (0.96, 0.55, 0.00),
    "purple": (0.30, 0.03, 0.74), "orange": (0.92, 0.24, 0.00),
    "teal": (0.00, 0.48, 0.66), "pink": (0.86, 0.10, 0.44),
}
# fix12: Logan wants vivid multi-colour (do not copy reference
# palette) — use the saturated hues directly, no grey desaturation.
PALETTE = dict(_RAW)

def srgb(c):
    return tuple(v ** 2.2 for v in c) + (1.0,)

def make_mat(name, color, rough, alpha=1.0, spec=0.6, coat=0.0, coat_rough=0.1,
             transmission=0.0, thickness=0.0, atten_dist=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = srgb(color)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Alpha"].default_value = alpha
    b.inputs["Specular IOR Level"].default_value = spec
    if "Coat Weight" in b.inputs:
        b.inputs["Coat Weight"].default_value = coat
        b.inputs["Coat Roughness"].default_value = coat_rough
    if transmission > 0:
        # thickness-based colour deepening like real translucent plastic:
        # light passing through more material absorbs more colour
        if "Transmission Weight" in b.inputs:
            b.inputs["Transmission Weight"].default_value = transmission
        if "IOR" in b.inputs:
            b.inputs["IOR"].default_value = 1.45
        if "Thickness" in b.inputs:
            b.inputs["Thickness"].default_value = thickness
        if "Attenuation Color" in b.inputs:
            b.inputs["Attenuation Color"].default_value = srgb(color)
        if "Attenuation Distance" in b.inputs and atten_dist:
            b.inputs["Attenuation Distance"].default_value = atten_dist
    if alpha < 1.0:
        try:
            m.surface_render_method = 'BLENDED'
        except Exception:
            pass
    return m

# fix12: thin frame stays translucent but saturated (alpha 0.75);
# panel keeps most of the hue with only slight lift (alpha 0.38),
# so colours read vivid multi-colour, not washed pale.
FRAME = {k: make_mat("frame_" + k, tuple(c * 0.95 for c in v), 0.06,
                     alpha=0.84, spec=1.0, coat=1.0, coat_rough=0.03)  # fix16: covers magnet bars
         for k, v in PALETTE.items()}
PANEL = {k: make_mat("panel_" + k,
                     tuple(min(1.0, c * 0.82 + 0.10) for c in v), 0.03,
                     alpha=0.38, spec=1.0, coat=1.0, coat_rough=0.02)
         for k, v in PALETTE.items()}

# fix14: moulded diamond-facet pattern on the panel (Logan ref photo:
# real tiles have triangular/diamond embossing, not a flat sheet).
# Procedural bump: height = pingpong((x+y)*f) + pingpong((x-y)*f)
# gives a grid of diamond pyramids in tile-local object space, so
# every panel catches light in facets like the reference.
def add_panel_pattern(mat, freq=6.0, strength=1.0, distance=0.035):
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    def math(op, a=None, b=None):
        n = nt.nodes.new("ShaderNodeMath"); n.operation = op
        if a is not None: nt.links.new(a, n.inputs[0])
        if b is not None:
            if hasattr(b, "name"): nt.links.new(b, n.inputs[1])
            else: n.inputs[1].default_value = b
        return n.outputs[0]
    u = math('MULTIPLY', math('ADD', sep.outputs["X"], sep.outputs["Y"]), freq)
    v = math('MULTIPLY', math('SUBTRACT', sep.outputs["X"], sep.outputs["Y"]), freq)
    h = math('ADD', math('PINGPONG', u, 1.0), math('PINGPONG', v, 1.0))
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = strength
    bump.inputs["Distance"].default_value = distance
    nt.links.new(h, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    # fix15: bump was invisible at fix14 strength — also drive the
    # clearcoat normal (glossy layer catches facet highlights) and
    # vary roughness with the same height field (h in 0..2 ->
    # roughness 0.02..0.16), so moulded facets read in reflections
    # without looking noisy.
    if "Coat Normal" in bsdf.inputs:
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Coat Normal"])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.0
    mr.inputs["From Max"].default_value = 2.0
    mr.inputs["To Min"].default_value = 0.02
    mr.inputs["To Max"].default_value = 0.16
    nt.links.new(h, mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
for _m in PANEL.values():
    add_panel_pattern(_m)

# fix14: dark magnet strips inside each frame edge (visible through
# the translucent frame, like real magnetic tiles in Logan's refs).
# fix16: Logan — bars must be faintly visible inside the frame
# (若隐若现), not stuck on the surface. Light warm grey at alpha
# 0.50, sunk in the frame thickness, frame tint covers them.
MAGNET = make_mat("magnet_strip", (0.34, 0.32, 0.30), 0.6,
                  alpha=0.50, spec=0.3)

def box(name, loc, dims, mat, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    o.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if mat:
        o.data.materials.append(mat)
    bev = o.modifiers.new("bev", 'BEVEL')
    bev.width, bev.segments = 0.020, 4
    return o

def prism(name, pts2d, thick, mat):
    n = len(pts2d)
    verts = [(x, y, -thick / 2) for x, y in pts2d] + \
            [(x, y, thick / 2) for x, y in pts2d]
    faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    if mat:
        me.materials.append(mat)
    bev = o.modifiers.new("bev", 'BEVEL')   # rounded corners, no spikes
    bev.width, bev.segments = 0.015, 4
    bev.limit_method = 'ANGLE'
    return o


def rounded_poly(pts, radius, seg=5):
    """Polygon outline with visibly rounded vertices (quadratic arcs)."""
    vs=[Vector(pt) for pt in pts]; out=[]; n=len(vs)
    for i in range(n):
        v=vs[i]; prev=vs[i-1]; nxt=vs[(i+1)%n]
        d1=(prev-v); d2=(nxt-v)
        r=min(radius, d1.length*0.45, d2.length*0.45)
        a=v+d1.normalized()*r; b=v+d2.normalized()*r
        for j in range(seg+1):
            t=j/seg
            q=(1-t)**2*a+2*(1-t)*t*v+t*t*b
            out.append((q.x,q.y))
    return out

def ring_prism(name, outer_pts, inner_pts, thick, mat, r_out, r_in):
    """ONE continuous frame ring: no separate bars, no corner gaps."""
    outer=rounded_poly(outer_pts,r_out); inner=rounded_poly(inner_pts,r_in)
    n=len(outer); assert len(inner)==n
    verts=[]
    for z in (-thick/2, thick/2):
        verts+=[(x,y,z) for x,y in outer]+[(x,y,z) for x,y in inner]
    faces=[]
    for i in range(n):
        j=(i+1)%n
        faces.append((i,j,n+j,n+i))                    # back annulus
        faces.append((2*n+j,2*n+i,3*n+i,3*n+j))        # front annulus
        faces.append((j,i,2*n+i,2*n+j))                # outer wall
        faces.append((n+i,n+j,3*n+j,3*n+i))            # inner wall
    me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.update()
    o=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(o)
    if mat: me.materials.append(mat)
    bev=o.modifiers.new("bev",'BEVEL'); bev.width,bev.segments=0.008,3
    bev.limit_method='ANGLE'
    return o

def solid_prism(name, pts, thick, mat, radius):
    return prism(name, rounded_poly(pts,radius), thick, mat)

def place(obj, center, x_dir, y_dir):
    x, y = Vector(x_dir).normalized(), Vector(y_dir).normalized()
    z = x.cross(y)
    obj.matrix_world = Matrix(((x.x, y.x, z.x, center[0]),
                               (x.y, y.y, z.y, center[1]),
                               (x.z, y.z, z.z, center[2]),
                               (0, 0, 0, 1)))

# ---- tile registry: each tile = parts parented to an animated empty ----
castle = bpy.data.objects.new("castle", None)
bpy.context.collection.objects.link(castle)
tiles = []          # dicts: empty, center, step, order

def register(parts, center, step):
    e = bpy.data.objects.new(f"tile{len(tiles)+1}", None)
    bpy.context.collection.objects.link(e)
    e.location = center
    e.parent = castle
    bpy.context.view_layer.update()
    inv = e.matrix_world.inverted()
    for o in parts:
        mw = o.matrix_world.copy()
        o.parent = e
        o.matrix_parent_inverse = inv
        o.matrix_world = mw
    tiles.append(dict(empty=e, parts=parts, center=Vector(center), step=step,
                      order=sum(1 for t in tiles if t["step"] == step)))
    return e

def magnet_bars(pts2d, length=0.44):
    """Dark rounded bar inset centred in each polygon edge's frame."""
    vs = [Vector(p) for p in pts2d]
    centroid = sum(vs, Vector((0, 0))) / len(vs)
    bars = []
    for i in range(len(vs)):
        a, b = vs[i], vs[(i + 1) % len(vs)]
        mid = (a + b) / 2
        edge = b - a
        inward = (centroid - mid).normalized()
        c = mid + inward * (FW / 2)
        # fix16: EVERY edge gets a bar (square 4, triangle 3) — the
        # right/bottom bars read as missing in fix15 because the
        # thin (T*0.42) bar sat behind the panel's front face and
        # lost Eevee alpha sorting / was occluded at glancing angles.
        # Bar is now T*0.60 thick and offset +0.006 toward the
        # tile's outer face — still fully inside the frame thickness
        # (front face 0.027 < frame 0.035) so it stays embedded and
        # faint, but no longer swallowed by the panel.
        hl, hw = length / 2, 0.017
        bar = solid_prism("magnet", [(-hl, -hw), (hl, -hw), (hl, hw),
                                     (-hl, hw)], T * 0.60, MAGNET, hw)
        ang = math.atan2(edge.y, edge.x)
        bar.matrix_world = Matrix.Translation((c.x, c.y, 0.006)) @ \
            Matrix.Rotation(ang, 4, 'Z')
        bars.append(bar)
    bpy.context.view_layer.update()
    return bars

def square_tile(center, x_dir, y_dir, color, step):
    h=0.5; hi=0.5-FW
    outer=[(-h,-h),(h,-h),(h,h),(-h,h)]
    inner=[(-hi,-hi),(hi,-hi),(hi,hi),(-hi,hi)]
    parts=[ring_prism("sq_f",outer,inner,T,FRAME[color],0.06,0.04)]
    hp=hi+0.015
    parts.append(solid_prism("sq_p",[(-hp,-hp),(hp,-hp),(hp,hp),(-hp,hp)],
                             T*0.72,PANEL[color],0.04))
    parts += magnet_bars(outer)
    for o in parts:
        local=o.matrix_world.copy()
        place(o,center,x_dir,y_dir)
        o.matrix_world=o.matrix_world@local
    return register(parts,center,step)

def triangle_tile(pts2d, center, x_dir, y_dir, color, step):
    vs=[Vector(p) for p in pts2d]
    sides=[(vs[(i+1)%3]-vs[(i+2)%3]).length for i in range(3)]
    per=sum(sides)
    inc=sum((vs[i]*sides[i] for i in range(3)),Vector((0,0)))/per
    area=abs((vs[1]-vs[0]).cross(vs[2]-vs[0]))/2
    r_in=2*area/per
    inner=[tuple(inc+(v-inc)*((r_in-FW)/r_in)) for v in vs]
    parts=[ring_prism("tri_f",[tuple(v) for v in vs],inner,T,
                      FRAME[color],0.07,0.04)]
    inset=[tuple(inc+(v-inc)*((r_in-FW+0.02)/r_in)) for v in vs]
    parts.append(solid_prism("tri_p",inset,T*0.72,PANEL[color],0.04))
    parts += magnet_bars([tuple(v) for v in vs], length=0.38)
    for o in parts:
        local=o.matrix_world.copy()
        place(o,center,x_dir,y_dir)
        o.matrix_world=o.matrix_world@local
    return register(parts,center,step)

EQ = [(-0.5, 0), (0.5, 0), (0, math.sqrt(3) / 2)]

# ---- geometry: towers x=-2,+2 (3 storeys), wall x=-1..1, front y=-0.5 ----
storey_colors = [("blue", "red"), ("green", "yellow"), ("teal", "purple")]
for ti, tx in enumerate((-2, 2)):
    for storey in range(3):
        z = 0.5 + storey
        c_fb, c_side = storey_colors[storey]
        if ti == 1:
            c_fb, c_side = c_side, c_fb
        step = storey + 1                      # steps 1-3: tower storeys
        square_tile((tx, -0.5, z), (1, 0, 0), (0, 0, 1), c_fb, step)
        square_tile((tx, 0.5, z), (-1, 0, 0), (0, 0, 1), c_fb, step)
        square_tile((tx - 0.5, 0, z), (0, 1, 0), (0, 0, 1), c_side, step)
        square_tile((tx + 0.5, 0, z), (0, -1, 0), (0, 0, 1), c_side, step)
    square_tile((tx, 0, 3.0), (1, 0, 0), (0, 1, 0),
                "orange" if ti == 0 else "pink", 5)          # roof platform
    bc = "yellow" if ti == 0 else "teal"
    triangle_tile(EQ, (tx, -0.5, 3.0), (1, 0, 0), (0, 0, 1), bc, 7)
    triangle_tile(EQ, (tx, 0.5, 3.0), (-1, 0, 0), (0, 0, 1), bc, 7)
    triangle_tile(EQ, (tx - 0.5, 0, 3.0), (0, 1, 0), (0, 0, 1), bc, 7)
    triangle_tile(EQ, (tx + 0.5, 0, 3.0), (0, -1, 0), (0, 0, 1), bc, 7)

wall_colors = {(-1, 0): "orange", (1, 0): "teal",
               (-1, 1): "purple", (0, 1): "pink", (1, 1): "blue"}
for (wx, storey), c in wall_colors.items():
    square_tile((wx, -0.5, 0.5 + storey), (1, 0, 0), (0, 0, 1), c, 4)
for wx in (-1, 0, 1):
    triangle_tile(EQ, (wx, -0.5, 2.0), (1, 0, 0), (0, 0, 1),
                  "green" if wx != 0 else "yellow", 6)

assert len(tiles) == 42, len(tiles)
print("TILES: 42")

# ---- photo background plate + fake contact shadow (fix10) ----
# Real-photo plate (oak desk, hazy window upper-left) replaces all
# procedural backdrop geometry. film_transparent=True and the plate
# is composited under the render layer (Alpha Over) in the
# compositor, so tiles/text alpha sit on the plate. World is
# ambient light only. Eevee's shadow catcher rendered opaque white
# over the desk plate even on transparent film (fix8/fix9), so it
# is gone: grounding comes from a fake soft contact shadow (below),
# a radial-gradient ellipse just above the desk plane.
_script_dir = os.path.dirname(os.path.abspath(__file__)) \
    if "__file__" in globals() else os.getcwd()
_plate_path = next((q for q in (os.path.join(_script_dir, "bg-plate.webp"),
                                os.path.join(_script_dir, "assets",
                                             "bg-plate.webp"))
                    if os.path.exists(q)), None)
assert _plate_path, "bg-plate.webp not found next to castle_anim.py"
plate_img = bpy.data.images.load(_plate_path)
plate_img.colorspace_settings.name = 'sRGB'

world = bpy.data.worlds.new("world"); scene.world = world
world.use_nodes = True
wn = world.node_tree; wn.nodes.clear()
w_out = wn.nodes.new("ShaderNodeOutputWorld")
w_bg_amb = wn.nodes.new("ShaderNodeBackground")
w_bg_amb.inputs[0].default_value = (0.98, 0.93, 0.85, 1)
w_bg_amb.inputs[1].default_value = 0.45
wn.links.new(w_bg_amb.outputs[0], w_out.inputs[0])

# ---- compositor: plate under render layer (fix9) ----
# Blender 5.0: compositor is a node group on
# scene.compositing_node_group with an interface output socket
# (scene.node_tree / CompositorNodeComposite are gone). Verified
# headless on 5.0.1. Scale 'Render Size' stretches the plate to the
# exact render frame at any resolution percentage, so KEYS stills
# and ANIM video both composite identically.
comp = bpy.data.node_groups.new("plate_comp", "CompositorNodeTree")
scene.compositing_node_group = comp
comp.interface.new_socket("Image", in_out='OUTPUT',
                          socket_type='NodeSocketColor')
c_rl = comp.nodes.new("CompositorNodeRLayers")
c_img = comp.nodes.new("CompositorNodeImage")
c_img.image = plate_img
c_scale = comp.nodes.new("CompositorNodeScale")
c_scale.inputs["Type"].default_value = 'Render Size'
c_scale.inputs["Frame Type"].default_value = 'Stretch'
c_over = comp.nodes.new("CompositorNodeAlphaOver")
c_out = comp.nodes.new("NodeGroupOutput")
comp.links.new(c_img.outputs["Image"], c_scale.inputs["Image"])
comp.links.new(c_scale.outputs["Image"], c_over.inputs["Background"])
comp.links.new(c_rl.outputs["Image"], c_over.inputs["Foreground"])
comp.links.new(c_over.outputs["Image"], c_out.inputs["Image"])

# ---- fake soft contact shadow (fix10, replaces shadow catcher) ----
# Flattened ellipse fan mesh at z=0.01 under the castle footprint
# (x -2.5..2.5, y -0.5..0.5), nudged right/toward camera since the
# key light is upper-left. Radial-gradient alpha shader: dark warm
# brown centre fading to fully transparent at the rim, so Alpha
# Over the desk plate it reads as a soft multiply shadow. Emission
# (unlit) keeps the tone predictable regardless of scene lights.
# Scale is keyframed with the build steps further down.
def contact_shadow_mesh(rx=3.15, ry=1.10, seg=48):
    verts = [(0.0, 0.0, 0.0)]
    uvs = [(0.5, 0.5)]
    for i in range(seg):
        a = 2 * math.pi * i / seg
        verts.append((rx * math.cos(a), ry * math.sin(a), 0.0))
        uvs.append((0.5 + 0.5 * math.cos(a), 0.5 + 0.5 * math.sin(a)))
    faces = [(0, 1 + i, 1 + (i + 1) % seg) for i in range(seg)]
    me = bpy.data.meshes.new("contact_shadow")
    me.from_pydata(verts, [], faces)
    me.update()
    uv_layer = me.uv_layers.new(name="UVMap")
    for loop in me.loops:
        uv_layer.data[loop.index].uv = uvs[loop.vertex_index]
    return me

shadow_mat = bpy.data.materials.new("contact_shadow")
shadow_mat.use_nodes = True
try:
    shadow_mat.surface_render_method = 'BLENDED'
except Exception:
    pass
snt = shadow_mat.node_tree
snt.nodes.clear()
s_out = snt.nodes.new("ShaderNodeOutputMaterial")
s_mix = snt.nodes.new("ShaderNodeMixShader")
s_transp = snt.nodes.new("ShaderNodeBsdfTransparent")
s_emit = snt.nodes.new("ShaderNodeEmission")
s_emit.inputs[0].default_value = srgb((0.08, 0.05, 0.03))  # fix16: darker, grounds the base
s_emit.inputs[1].default_value = 1.0
# alpha = radial falloff: r=0 -> 0.88 (fix16, strong contact under base edges)
s_uv = snt.nodes.new("ShaderNodeTexCoord")
s_sep = snt.nodes.new("ShaderNodeSeparateXYZ")
def s_math(op, a=None, b=None):
    n = snt.nodes.new("ShaderNodeMath")
    n.operation = op
    if a is not None:
        snt.links.new(a, n.inputs[0])
    if b is not None:
        if hasattr(b, "name") or hasattr(b, "type"):
            snt.links.new(b, n.inputs[1])
        else:
            n.inputs[1].default_value = b
    return n.outputs[0]
s_dx = s_math('MULTIPLY', s_math('SUBTRACT', s_sep.outputs["X"], 0.5), 2.0)
s_dy = s_math('MULTIPLY', s_math('SUBTRACT', s_sep.outputs["Y"], 0.5), 2.0)
s_r = s_math('SQRT', s_math('ADD', s_math('MULTIPLY', s_dx, s_dx),
                            s_math('MULTIPLY', s_dy, s_dy)))
s_ramp = snt.nodes.new("ShaderNodeValToRGB")
s_ramp.color_ramp.elements[0].position = 0.0
s_ramp.color_ramp.elements[0].color = (0.88, 0.88, 0.88, 1)
s_ramp.color_ramp.elements[1].position = 1.0
s_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1)
s_mid = s_ramp.color_ramp.elements.new(0.55)
s_mid.color = (0.68, 0.68, 0.68, 1)
s_edge = s_ramp.color_ramp.elements.new(0.85)
s_edge.color = (0.28, 0.28, 0.28, 1)
snt.links.new(s_uv.outputs["UV"], s_sep.inputs["Vector"])
snt.links.new(s_r, s_ramp.inputs["Fac"])
# fix17: build-progress fade — Value node scales ramp alpha so the
# shadow is faint while only tower bases exist, full by step 5
SHADOW_FADE = snt.nodes.new("ShaderNodeValue")
SHADOW_FADE.outputs[0].default_value = 1.0
s_fade_mul = s_math('MULTIPLY', s_ramp.outputs["Color"],
                    SHADOW_FADE.outputs[0])
snt.links.new(s_fade_mul, s_mix.inputs["Fac"])
snt.links.new(s_transp.outputs[0], s_mix.inputs[1])
snt.links.new(s_emit.outputs[0], s_mix.inputs[2])
snt.links.new(s_mix.outputs[0], s_out.inputs["Surface"])

contact_shadow = bpy.data.objects.new("contact_shadow",
                                      contact_shadow_mesh(3.15, 1.05))
bpy.context.collection.objects.link(contact_shadow)
contact_shadow.location = (0.20, -0.18, 0.01)  # fix16: tight under footprint
contact_shadow.data.materials.append(shadow_mat)
# camera-only: never cast/receive or bounce into the tiles
for attr in ("visible_shadow", "visible_diffuse", "visible_glossy",
             "visible_transmission", "visible_volume_scatter"):
    if hasattr(contact_shadow, attr):
        setattr(contact_shadow, attr, False)

# fix14: coloured-glass caustic patches on the table (Logan ref:
# rainbow light pools spilling from translucent tiles). Fake with
# soft radial-gradient coloured ellipses offset right/toward camera
# (key light is upper-left), layered just above the contact shadow.
CAUSTIC_FADES = []  # fix17: Value nodes keyframed with build progress
def radial_patch_mat(name, color, peak=0.38):  # fix16: pools closer/stronger
    m = bpy.data.materials.new(name); m.use_nodes = True
    try:
        m.surface_render_method = 'BLENDED'
    except Exception:
        pass
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs[0].default_value = srgb(
        tuple(min(1.0, c * 0.9 + 0.18) for c in color))
    emit.inputs[1].default_value = 1.0
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    def math(op, a=None, b=None):
        n = nt.nodes.new("ShaderNodeMath"); n.operation = op
        if a is not None: nt.links.new(a, n.inputs[0])
        if b is not None:
            if hasattr(b, "name"): nt.links.new(b, n.inputs[1])
            else: n.inputs[1].default_value = b
        return n.outputs[0]
    dx = math('MULTIPLY', math('SUBTRACT', sep.outputs["X"], 0.5), 2.0)
    dy = math('MULTIPLY', math('SUBTRACT', sep.outputs["Y"], 0.5), 2.0)
    r = math('SQRT', math('ADD', math('MULTIPLY', dx, dx),
                          math('MULTIPLY', dy, dy)))
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (peak, peak, peak, 1)
    ramp.color_ramp.elements[1].position = 1.0
    ramp.color_ramp.elements[1].color = (0, 0, 0, 1)
    mid = ramp.color_ramp.elements.new(0.55)
    mid.color = (peak * 0.55,) * 3 + (1,)
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
    nt.links.new(r, ramp.inputs["Fac"])
    fade = nt.nodes.new("ShaderNodeValue")
    fade.outputs[0].default_value = 1.0
    CAUSTIC_FADES.append(fade)
    nt.links.new(math('MULTIPLY', ramp.outputs["Color"], fade.outputs[0]),
                 mix.inputs["Fac"])
    nt.links.new(transp.outputs[0], mix.inputs[1])
    nt.links.new(emit.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return m

caustics = bpy.data.objects.new("caustics", None)
bpy.context.collection.objects.link(caustics)
# (x, y, rx, ry, rot_deg, colour) — spilling front-right of footprint
for i, (cx, cy, rx, ry, rot, col) in enumerate([
        (-1.9, -0.72, 1.05, 0.38, -14, "blue"),
        (-0.8, -0.95, 1.15, 0.42, -8, "pink"),
        (0.35, -0.82, 1.05, 0.40, -16, "yellow"),
        (1.45, -1.00, 1.20, 0.44, -6, "teal"),
        (2.55, -0.72, 1.00, 0.38, -18, "purple"),
        (-1.35, -0.48, 0.80, 0.30, -20, "green"),
        (0.95, -0.52, 0.85, 0.32, -12, "orange"),
        (2.95, -0.38, 0.75, 0.28, -22, "red")]):
    p = bpy.data.objects.new(f"caustic_{i}", contact_shadow_mesh(rx, ry))
    bpy.context.collection.objects.link(p)
    p.location = (cx, cy, 0.012)
    p.rotation_euler = (0, 0, math.radians(rot))
    p.data.materials.append(radial_patch_mat("caustic_" + col,
                                             PALETTE[col]))
    p.parent = caustics
    for attr in ("visible_shadow", "visible_diffuse", "visible_glossy",
                 "visible_transmission", "visible_volume_scatter"):
        if hasattr(p, attr):
            setattr(p, attr, False)

def area_light(name, loc, energy, size, color=(1, 1, 1)):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.energy, ld.shape, ld.size, ld.color = energy, 'DISK', size, color
    o = bpy.data.objects.new(name, ld)
    bpy.context.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector((0, 0, 1.6)) - Vector(loc)) \
        .to_track_quat('-Z', 'Y').to_euler()
    return o

key_light = area_light("key", (-5, -6, 8), 1500, 9, (1.0,0.90,0.76))
area_light("fill", (6, -4, 3.5), 220, 8, (1.0,0.96,0.90))
area_light("rim", (-6, 7, 7), 700, 8, (1.0,0.90,0.76))
# warm daylight sun from the window side (directional modelling
# light on the tiles; desk grounding is the fake contact shadow)
sun_data = bpy.data.lights.new("window_sun", 'SUN')
sun_data.energy, sun_data.angle = 2.2, math.radians(10)
sun_data.color = (1.0, 0.90, 0.76)
sun = bpy.data.objects.new("window_sun", sun_data)
bpy.context.collection.objects.link(sun)
sun.rotation_euler = (Vector((0.6, -0.8, 0)) - Vector((-6, 6, 9))) \
    .to_track_quat('-Z', 'Y').to_euler()

# emissive softbox cards (camera-invisible) for glassy specular streaks
# in the clearcoat reflections, like studio product photos
def softbox(loc, size, strength, rot):
    bpy.ops.mesh.primitive_plane_add(location=loc, rotation=rot)
    o = bpy.context.object
    o.name = "softbox"
    o.dimensions = (size, size * 0.45, 0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    m = bpy.data.materials.new("softbox")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs[0].default_value = (1, 1, 1, 1)
    em.inputs[1].default_value = strength
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs[0], out.inputs[0])
    o.data.materials.append(m)
    o.visible_camera = False
    o.visible_shadow = False
    return o

softbox((-3.5, -5, 6.5), 10, 5.0, (math.radians(55), 0, math.radians(-20)))
softbox((4.5, -3, 5), 8, 2.5, (math.radians(65), 0, math.radians(25)))

# ---- camera rig: orbit empty at target, 25deg elevation, LARGE subject ----
rig = bpy.data.objects.new("cam_rig", None)
bpy.context.collection.objects.link(rig)
rig.location = (0, 0, 3.80)  # fix16: safe area + grounding.
# DIST pulled back (below) shrinks the castle into the short-video
# safe zone (x ~13-87%, towers/text well below top 14%); rig target
# raised a touch so the smaller castle still sits low on the table,
# base ~77-78% frame height, above the bottom caption zone.
cam_data = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_data)
bpy.context.collection.objects.link(cam)
scene.camera = cam
cam.parent = rig
elev = math.radians(23)
DIST = 12.4   # fix16: castle ~72-76% frame width, inside safe area x 8-92% even at closest push-in (dist_k 0.96)
cam.location = (0, -DIST * math.cos(elev), DIST * math.sin(elev))
cam.rotation_euler = (Vector((0, 0, 0)) - Vector(cam.location)) \
    .to_track_quat('-Z', 'Y').to_euler()
cam_data.lens = 36
cam_data.dof.use_dof = True
cam_data.dof.focus_distance = DIST
cam_data.dof.aperture_fstop = 2.0   # plate is pre-blurred; keep tiles crisp;
# focus stays on castle (near limit ~8.6m keeps end text readable)
bpy.context.view_layer.update()

# ---- end-card text (appears 29.8s+, tally overlay upper blank) ----
def text_obj(body, loc, size, color):
    cu = bpy.data.curves.new(body, 'FONT')
    cu.body = body
    cu.size = size
    cu.align_x = 'CENTER'
    cu.extrude = 0.012
    o = bpy.data.objects.new(body, cu)
    bpy.context.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (math.radians(90), 0, 0)
    o.data.materials.append(make_mat("txt_" + body[:6], color, 0.5))
    return o

save_txt = text_obj("SAVE & BUILD IT", (0, -0.9, 4.95), 0.44, (0.10, 0.10, 0.12))
acct_txt = text_obj("@papanojikken", (0, -0.9, 4.42), 0.26, (0.10, 0.10, 0.12))

# ---- animation helpers ----
def key(obj, frame, loc=None, rot_z=None, scale=None):
    if loc is not None:
        obj.location = loc
        obj.keyframe_insert("location", frame=frame)
    if rot_z is not None:
        obj.rotation_euler = (0, 0, rot_z)
        obj.keyframe_insert("rotation_euler", frame=frame)
    if scale is not None:
        obj.scale = (scale, scale, scale)
        obj.keyframe_insert("scale", frame=frame)

def F(sec):
    return max(1, round(sec * FPS))

STEP_T0, STEP_DUR = 4.6, 3.6     # step s starts 4.6+(s-1)*3.6, 7 steps -> 29.8
for t in tiles:
    e, c = t["empty"], t["center"]
    arrive = STEP_T0 + (t["step"] - 1) * STEP_DUR + 0.55 + t["order"] * 0.16
    above = c + Vector((0, 0, 4.6))          # directly over its own slot
    # hero: in place
    key(e, F(0.0), loc=c, rot_z=0, scale=1)
    key(e, F(3.2), loc=c, rot_z=0, scale=1)
    # scatter: whole castle lifts as one rigid body (zero interpenetration)
    key(e, F(4.3), loc=c + Vector((0, -1.2, 3.6)), rot_z=0, scale=0.9)
    # wait hidden above its slot, then drop straight down into place:
    # vertical column is its own footprint, crosses nothing already built
    key(e, F(arrive - 0.55), loc=above, rot_z=0, scale=1)
    key(e, F(arrive - 0.16), loc=c + Vector((0, 0, 0.32)), rot_z=0, scale=1)
    key(e, F(arrive), loc=c, rot_z=0, scale=1)
    key(e, F(DUR), loc=c, rot_z=0, scale=1)
    for o in t["parts"]:
        for fr, hid in [(F(0.0), False), (F(4.35), True),
                        (F(arrive - 0.55), False), (F(DUR), False)]:
            o.hide_render = hid
            o.hide_viewport = hid
            o.keyframe_insert("hide_render", frame=fr)
            o.keyframe_insert("hide_viewport", frame=fr)

# fix17: contact shadow + caustics grow in BOTH size and opacity
# with the build (Logan: step1 only two tower bases exist, yet the
# full dark ellipse sat in the empty middle). Hero/end full; scatter
# and step1 small (sx~0.45) and faint (alpha ~0.22 of full), steps
# 2-4 medium, full from step5 (19.0) on.
for sec, sx, sy, al in [(0.0, 1.0, 1.0, 1.0), (3.2, 1.0, 1.0, 1.0),
                        (4.35, 0.45, 0.55, 0.18),
                        (4.6, 0.45, 0.55, 0.22),
                        (8.2, 0.58, 0.66, 0.38),
                        (11.8, 0.70, 0.76, 0.55),
                        (15.4, 0.86, 0.88, 0.78),
                        (19.0, 1.0, 1.0, 1.0), (DUR, 1.0, 1.0, 1.0)]:
    contact_shadow.scale = (sx, sy, 1.0)
    contact_shadow.keyframe_insert("scale", frame=F(sec))
    caustics.scale = (sx, sy, 1.0)
    caustics.keyframe_insert("scale", frame=F(sec))
    SHADOW_FADE.outputs[0].default_value = al
    SHADOW_FADE.outputs[0].keyframe_insert("default_value", frame=F(sec))
    for fade in CAUSTIC_FADES:
        fade.outputs[0].default_value = al
        fade.outputs[0].keyframe_insert("default_value", frame=F(sec))

# camera: azimuth orbit + push-in/out
for sec, az_deg, dist_k in [(0.0, -16, 1.06), (3.2, -13, 0.97),
                            (4.6, -20, 1.02), (17.0, 12, 1.0),
                            (29.8, 16, 1.0), (30.8, -16, 0.96),
                            (DUR, -16, 1.04)]:
    key(rig, F(sec), rot_z=math.radians(az_deg))
    cam.location = (0, -DIST * dist_k * math.cos(elev),
                    DIST * dist_k * math.sin(elev))
    cam.keyframe_insert("location", frame=F(sec))

# fix17: countdown pulse + light sweep removed with the 3-2-1 segment

# end text: scale in
for o in (save_txt, acct_txt):
    key(o, F(29.6), scale=0.001)
    key(o, F(30.15), scale=1.08)
    key(o, F(30.4), scale=1.0)
    key(o, F(DUR), scale=1.0)

# smooth interpolation everywhere
for ob in bpy.data.objects:
    ad = ob.animation_data
    if ad and ad.action:
        for fc in ad.action.fcurves if hasattr(ad.action, "fcurves") else []:
            for kp in fc.keyframe_points:
                kp.interpolation = 'BEZIER'
                kp.handle_left_type = kp.handle_right_type = 'AUTO_CLAMPED'

# ---- render settings ----
scene.render.resolution_x, scene.render.resolution_y = 1080, 1920
scene.render.resolution_percentage = RESPCT
scene.render.film_transparent = True  # plate via compositor Alpha Over;
# tiles + fake contact shadow alpha composite over the desk plate
scene.view_settings.view_transform = 'Standard'
scene.view_settings.exposure = 0.1
try:
    scene.render.engine = 'BLENDER_EEVEE_NEXT'
except TypeError:
    scene.render.engine = 'BLENDER_EEVEE'
if hasattr(scene.eevee, "taa_render_samples"):
    scene.eevee.taa_render_samples = SAMPLES
if hasattr(scene.eevee, "use_raytracing"):
    scene.eevee.use_raytracing = SAMPLES >= 64

t0 = time.time()
if MODE == "KEYS":
    scene.render.image_settings.file_format = 'PNG'
    for name, sec in [("hero", 1.6), ("step1", 6.5), ("step2", 9.6),
                      ("mid", 17.0), ("end", 33.0)]:
        scene.frame_set(F(sec))
        scene.render.filepath = f"{OUT}-{name}.png"
        bpy.ops.render.render(write_still=True)
        print(f"KEYFRAME {name} t={sec}s done")
else:
    if hasattr(scene.render.image_settings, "media_type"):
        scene.render.image_settings.media_type = 'VIDEO'
    scene.render.image_settings.file_format = 'FFMPEG'
    ff = scene.render.ffmpeg
    ff.format = 'MPEG4'
    ff.codec = 'H264'
    ff.constant_rate_factor = 'HIGH'
    ff.ffmpeg_preset = 'GOOD'
    ff.audio_codec = 'NONE'
    scene.render.filepath = OUT
    if MAXFRAMES:
        scene.frame_end = MAXFRAMES
    bpy.ops.render.render(animation=True)
print(f"RENDER_SECONDS {time.time() - t0:.2f} MODE {MODE} SAMPLES {SAMPLES}")
