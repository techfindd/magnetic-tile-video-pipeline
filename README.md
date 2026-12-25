# Magnetic Tile Video Pipeline

Procedural magnetic-tile build videos for the PapaNoJikken （パパの実験） account:
short vertical videos (1080×1920) where a magnetic-tile structure is built step
by step in Blender, with English voiceover, subtitles, and a save-and-build
ending card. This repo is the complete handoff: methodology, physical
constraints, validator, designs, Blender/audio scripts, and assets.
No rendered videos live here (see `.gitignore`).

## Methodology — every episode, in order, with owner confirmation gates

The owner (Logan) confirms each step before the next begins. Do not batch-produce.

1. **Theme** — pick from `docs/idea-library.md` (owner-supplied references with
   likes) or the theme lines: calendar/season, kids' world (animals, vehicles,
   buildings, food), audience vote, comment requests, format (moving / holds
   things / lights up / two subjects). One new theme per day, no repeats.
2. **Silhouette** — one-glance-readable outline, 25–45 pieces, 6–7 steps, one
   memory point (moves / holds / lights / vote payoff). Round characters with
   facial features do NOT work at tile granularity (snowman rejected 2026-12-25).
3. **Decompose** — if a reference exists, break it into an exact piece list.
   References are inspiration only; screenshots are unreliable (paywalls,
   blur) — derive the structure, don't copy images. Reference renders can hide
   physically impossible joints (bus windshield/stairs, see `designs/`).
4. **Validate** — write the design as JSON (format in
   `validator/README-validator.md`), run the 9-check validator. All checks must
   pass. Render front/iso/side/top previews and show the owner.
5. **Owner confirms structure** — only then production.
6. **Blender keyframes** — hero / step 1 / mid / end frames first, owner reviews.
7. **Full render** — Eevee, **16 samples, raytracing off, shadows on**
   (~19 min for ~874 frames at 1080×1920; see `docs/render-speedup-2026-12-25.md`).
8. **Audio** — English voiceover (Azure Speech en-US-AndrewNeural, rate −4%,
   pitch −2%; key NOT in this repo — owner supplies via secure storage),
   click sounds aligned to each piece landing, voice starts slightly early,
   loudnorm ≈ −14.5 LUFS. Compose overlays with ffmpeg.
9. **Cards** — cover + step cards; last card: piece tally + step list in a
   translucent panel in the upper blank area, `@papanojikken` BELOW the panel.
10. **Publish** — only after owner confirmation (see Publishing rules).

## Physical constraints (summary — full text in `validator/CONSTRAINTS.md`)

Designs must be physically buildable with real magnetic tiles:

1. **Edge-to-edge only** — full-edge contact counts; partial overlap, point
   contact, edge-to-face, face-to-face do not.
2. **Single edge = hinge** — stable only with vertical hinge axis (fins, doors,
   arms) or hanging; a horizontal piece on one edge folds.
3. **Cantilever rule** — horizontal overhang past a support edge needs a
   triangle brace, second connected edge, or support below.
4. **Stacking must align edges** — upper structure's bottom edges land on lower
   top edges or lid seams; sitting centered on a lid face slides/snaps apart.
5. **Discrete angles only** — orientations come from tile geometry
   (0/30/45/60/90°…); arbitrary tilt does not exist.
6. **Closed boxes/rings are the stable units**; open chains are weak.
7. **Gravity load path** — every piece's weight reaches the ground via edge contacts.
8. **Magnetic snap** — near-miss edges attract and pull structures out of pose.

Validator checks (9): ground connectivity, edge alignment, interpenetration,
center-of-mass in footprint, full-edge contacts, face contact,
single-edge cantilever, stacking alignment, discrete angles.

```bash
python3 validator/validator.py designs/bus.json
python3 validator/preview.py designs/bus.json   # front/iso/side/top PNGs
```

Piece types: square, equilateral, right_isosceles, long_isosceles,
window (cross-frame hollow: outer frame + cross bars, four open panes),
rectangle (1×0.5), car_base (2×1 wheeled chassis platform).

## Series visual standards (locked with owner, do not change unilaterally)

- Saturated color frame ≈11% of tile width, translucent panel with diamond
  facet texture, dark magnet bars inside the frame on all four sides, subtle.
- Multicolor palette. Cream desk, warm blurred room background
  (`assets/bg-plate.webp`, compositor Alpha Over; Eevee shadow catcher failed).
- Colorful glass-caustic shadows that **grow with the build** (early steps:
  small pale shadow only). No turntable disc. Base sits on desk, soft contact shadow.
- Subject ≈72–80% of frame width, inside short-video safe area
  (x 8–92%, y 14–80%). Camera top-down ≈25°, subject dead center.
- Hero frame first (finished build, ~3s), then explode, then steps; each piece
  drops vertically into place, unused pieces hidden. No 3-2-1 countdown
  (except rocket-style launches).
- End card: tally (e.g. `31 □  11 △`, same color/height, one line, upper blank
  area) + `SAVE & BUILD IT` large + `@papanojikken` small below.
  Note spelling: brand/handle in video is `@papanojikken` (o);
  TikTok/YouTube/X handles are `@papanajikken` (a); Instagram/Threads `papanojikken`.
- Voice must not lag the visuals; clicks land exactly when pieces land.

## Publishing rules

- Owner confirms before anything is scheduled or published. Ever.
- Four platforms: TikTok + YouTube via Buffer (owner's PapaNoJikken Buffer
  account; Buffer has no custom thumbnail upload — default frame is used),
  Instagram Reels + Threads step-card carousel direct. X is manual-only by
  owner (anti-ban: owner phone app + own network; never log in from VM/cloud).
- Copy: English, save-and-build CTA, end with a two-choice vote for the next
  build. TikTok ≤5 hashtags, no bare domains, no brand hashtags
  (no MagnaTiles/Connetix). YouTube: public, not made for kids,
  category Science & Technology.
- After publishing: read back links, record them, report. On failure check
  whether it actually posted before retrying — never blind-repost.

## Working with the owner (hard-won lessons)

- Show results **in the chat**, not as file references. Review images:
  **one image per message** (multi-image messages get lost on his client),
  fresh filename each time (client caches by URL), put review images under
  `~/workspace/your_files/`.
- Confirm structure before modeling; confirm keyframes before full render;
  confirm final before scheduling. Each gate exists because skipping it
  produced rejected work (ball run geometry, snowman, parking "boring").
- Report weak results plainly; arithmetic on his data over generic advice.

## Repo layout

- `validator/` — CONSTRAINTS.md, validator.py, preview.py, build_*.py design
  generators, index.html (Three.js orbit preview with step slider)
- `designs/` — piece-list JSON. `bus.json` current (supported version, 9/9);
  `bus-video-exact.json` reference-exact (fails — kept as evidence);
  `racetrack.json`, `parking.json` valid but owner found parking boring;
  `snowman*.json` rejected (unreadable silhouette), kept for the record.
  Castle design predates the JSON format — its geometry is hardcoded in
  `blender/castle_anim.py`.
- `blender/` — `castle_anim.py` (reference implementation of the visual
  standard + animation), `make_cover_cards.py`.
  **TODO: JSON→Blender generator** so any validated design renders without
  hand-written geometry. Bus is validated but not yet in Blender.
- `audio/` — `make_audio_overlays.py` (voice/music/clicks mix + overlay PNGs;
  no keys inside).
- `docs/` — idea library, render speedup report.
- `assets/` — background plate.

## Secrets

None in this repo. Azure Speech key, Buffer login, and platform credentials
live in the owner's secure storage and are supplied at runtime. Never commit
keys, passwords, tokens, or rendered videos.
