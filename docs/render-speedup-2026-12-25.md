# Render speedup test (Mac mini, hero frame / 24-frame anim, 1080x1920)

| settings | sec/frame | est. 874 frames |
|---|---|---|
| 64 samples + raytracing (castle settings) | 5.15 | ~75 min |
| 32 samples, RT off | 2.55 | ~37 min |
| 16 samples, RT off | 1.31 | ~19 min |
| 32 samples, RT off, shadows OFF | 0.81 | ~12 min |
| 16 samples, RT off, shadows OFF | 0.43 | ~6 min |
| 8 samples, RT off, shadows OFF | 0.24 | ~3.5 min |

- Raytracing on/off: no measurable difference (still 5.34 vs 5.26s).
- Persistent data: no effect (61.30 vs 61.16s / 24f).
- Quality vs 64+RT reference (mean abs diff /255): 32 = 0.063, 16 = 0.105, 8 = 0.155 — invisible. Shadows OFF = 1.975 (p99 31) — tile self-shadows gone, fake contact shadow + caustics remain; visible on close inspection.
- Recommendation: 16 samples, RT off, shadows ON for full render (~19 min, 4x faster, no visible loss). Aggressive option 16 + shadows off (~6 min) if Logan accepts flatter tile shading.
- Env switches in ballrun_anim.py: BR_RAYTRACE, BR_SHADOW, BR_PERSISTENT.
