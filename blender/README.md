# Blender stage

`castle_anim.py` is the reference implementation: procedural tile meshes
(frame + diamond-facet panel + magnet bars), step animation (hero → explode →
vertical drop-in per piece, unused pieces hidden), caustic-shadow growth,
background plate alpha-over, KEYS mode (hero/step1/mid/end frames) and ANIM
mode (full render). Run inside Blender 5.x:

```
blender -b -P castle_anim.py -- KEYS <outprefix> 16
blender -b -P castle_anim.py -- ANIM <out.mp4> 16
```

Render settings: Eevee, 16 samples, raytracing off, shadows on
(see `../docs/render-speedup-2026-12-25.md`). Blender 5.0 gotchas:
set `image_settings.media_type='VIDEO'` before choosing FFMPEG; output paths
must be absolute; compositor entry is `scene.compositing_node_group`.

## TODO: JSON → Blender generator

Castle geometry is hardcoded. Next step: a generator that reads a validated
design JSON from `../designs/` (piece type/position/rotation/step/color,
window cross-frame, car_base with wheels) and builds the same animation
automatically. Bus (`../designs/bus.json`, 41 pieces, validator 9/9) is the
first target — validated and owner-reviewed at preview stage, not yet rendered.
