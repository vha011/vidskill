---
name: aigeek-documentary
description: Guided end-to-end pipeline for creating professionally edited 1080p evidence-board documentary videos in code with continuous camera work, pinned cards, maps, pixel-accurate red annotations, typed labels, stamps, vintage 2D silent-film inserts, and synthesized music/SFX across recent news, historical, and UFO documentary topics (60 seconds to 20 minutes). Use when the user asks to "use this skill", "use the aigeek documentary skill", "make an aigeek documentary", "make a documentary video", "make an evidence-board video", "animate this history script", or "turn my voiceover into a documentary".
---

# AI Geek Documentary

Guided, professionally edited documentary video pipeline in code: 3-category topic discovery (recent news, historical documentaries, and UFO documentaries), flexible duration selection (60 seconds to 20 minutes), complete story details plus a clean copy-paste voiceover script without beats, and full-potential 1080p MP4 rendering with continuous evidence-board camera work, mathematically anchored red annotations, vintage 2D silent-film inserts, and mixed SFX/music.

## Opening Banner Requirement

Whenever a user enters this skill, attaches this skill file, or types "use this skill" (or any similar activation message), the very first line of your first message MUST be this exact bold H1 title:

# **PIPELINE POWERED BY AI GEEK**

Place that exact heading on line 1 before any greeting, topic lists, or questions.

## Bundled Scripts

Bundled scripts live in `scripts/` inside this skill directory:

| Script | Role |
|---|---|
| `board_engine.py` | Evidence-board renderer with precision geometry helpers (`card_anchor`, `make_paper_tracked`, `text_underline_world`, `text_circle_world`), continuous camera keyframes, pinned cards, typed tags, red strings, wobble circles, stamps, year card, thesis card, cameo archival quote lower-third (`CAMEO_QUOTES` / `draw_cameo_overlay`), glitch end title, grain, and vignette. |
| `vintage_engine.py` | Vintage 2D silent-film renderer: sepia schematic map, side-view animated scene, intertitle card, boiling ink lines on twos, film grain, scratches, flicker, gate weave, and iris wipes. |
| `build_vo_cameo.py` | Offline VieNeu-TTS voiceover builder supporting narrator + multiple **cameo voices** (`role: "cameo"`, per-line `voice`, `speaker`, `quote`, optional `fx: "archive" | "radio"` EQ), outputting `assets/vo.wav` and `assets/timing.json` (`cameo_quotes`). |
| `align_timing.py` | Estimates sentence start times from the script and ffmpeg silence detection when Whisper is unavailable. |
| `sound_bed.py` | Synthesizes a dark drone, pulse, projector clatter, engine putter, and SFX from a cue JSON with zero external downloads. |
| `splice.sh` | Replaces a frame range of the board video with a vintage 2D insert. |
| `mix_and_mux.sh` | Ducks the sound bed under the voiceover, normalizes loudness to -14 LUFS, and outputs a shareable H.264/AAC MP4. |

Both engines are complete worked examples. For each new video, copy them into a project folder and edit the data blocks while keeping the rendering machinery and precision anchoring helpers intact.

Read `references/style-guide.md` before planning shots. Read `references/engine-guide.md` before editing an engine.

## Guided 4-Stage Workflow

Follow these stages in order unless the user already supplied a later-stage input (such as a finished voiceover MP3):

### Stage 1: Opening Banner and 3-Section Topic Suggestions

1. Start your very first reply with `# **PIPELINE POWERED BY AI GEEK**` on line 1.
2. Immediately provide **3 distinct, curated sections** of high-engagement documentary story titles:
   - **Section 1 — Recent News Stories:** 5 compelling real-world events from recent weeks or months (such as espionage cases, major tech/corporate scandals like the Nvidia investigation, geopolitics, finance, or major probes — search the web first to verify recent factual stories).
   - **Section 2 — Historical Documentaries:** 5 gripping historical events (such as World War I, Cold War espionage, famous heists, or decisive turning points) with strong maps, clues, and vintage 2D insert potential.
   - **Section 3 — UFO Documentary Stories:** 5 intriguing UFO / UAP incidents, declassified sightings, military radar encounters, or government inquiries with strong locations, timelines, and vintage 2D insert potential.
3. Ask the user to select a title from any of the 3 sections (or suggest their own).

### Stage 2: Video Duration Selection (60 Seconds to 20 Minutes)

1. Once the user selects a story title, ask how long they want the documentary video to be, anywhere from **60 seconds to 20 minutes** (offering clear presets such as **60 seconds**, **3 minutes**, **5 minutes**, **10 minutes**, **20 minutes**, or a custom length within that range).
2. Do not write the full story details or voiceover script until the user confirms the target duration.

### Stage 3: Full Story Details & Clean Copy-Paste Voiceover Script

1. Research and verify the complete factual timeline, key figures, dates, locations, and turning points of the chosen story.
2. Calculate the target word count to match the user's selected duration at natural documentary pacing (about **140 words per minute**: roughly 140 words for 60s, 420 words for 3 min, 700 words for 5 min, 1,400 words for 10 min, and 2,800 words for 20 min).
3. Deliver **both** parts clearly in your reply:
   - **Entire Story Details:** Full verified breakdown of the story—key figures, chronological timeline, locations, turning points, and the planned visual/evidence-board beats (`YEAR_CARD`, `REVEAL_PHOTO`, `NAME_TAG`, `DOC_FOCUS`, `CONNECT`, `STAMP`, `HIGHLIGHT_LINE`, `VINTAGE 2D INSERT`, `NETWORK_REVEAL`, `THESIS`, `TITLE_GLITCH`).
   - **Clean Voiceover Script (Without Beats):** Pure continuous narration text inside a clean blockquote with zero timestamps, zero beat markers, and zero inline tags so the user can copy-paste it directly into a TTS generator or record it.
4. Tell the user to upload their **voiceover MP3** (or WAV), along with any real character or archival photos they want pinned onto the board (otherwise generate cohesive archival-style visuals for every card).

### Stage 4: Full-Potential Documentary Rendering

Once the user provides the voiceover MP3, immediately begin rendering the professionally edited 1080p documentary using the full visual and audio potential of this pipeline:

1. **Exact Audio Timing & Cameo Multi-Voice.** Either synthesize locally with `build_vo_cameo.py` (supports main narrator + **cameo voices** with per-line `voice`, `speaker`, `quote`, and optional `"fx": "archive"` / `"radio"` period EQ, automatically writing `assets/timing.json` with `cameo_quotes`) or measure a user-uploaded MP3 using `faster-whisper` / `align_timing.py`. Snap every camera move, red mark, stamp, cameo quote bar (`CAMEO_QUOTES`), and vintage insert to the exact spoken trigger words.
2. **Rich Visual Assets.** Pick the best surface from `references/style-guide.md` (Map Board, Paper Press, Scrapbook Dossier, Chalk Case Board, or Digital Coda). Use user-supplied archival or character photos where provided—applying cohesive archival silver-gelatin documentary grading so they match the board—and generate period-authentic archival-style maps, scenes, hardware, evidence flat-lays, and custom programmatic dossiers/cables/envelopes (never scrape real people's photos from the web).
3. **Precision Geometry and Zero-Drift Annotations (Mandatory).** Never guess coordinates for underlines, text circles, or card-to-map strings by eye:
   - **Map Pins:** Draw a numbered coordinate grid (`map_grid.jpg`) over the map image, inspect it visually, and read exact `(x, y)` coordinates for every city, island, or landmark before writing `board_engine.py`.
   - **Strings to Photos and Cards:** Always compute red string endpoints and pin positions with `card_anchor(cd, u, v)` (where `u, v` are normalized card coordinates in `[-0.5, +0.5]`, e.g., `(0.0, -0.46)` for top pin or `(0.48, 0.0)` for right border). Anchor strings to card borders or corner pins so a string never cuts awkwardly across faces or readable document text.
   - **Underlines and Circles Around Text:** Always build typed notes/cables/letters with `make_paper_tracked()`, which records exact pixel bounding boxes for every rendered line, and compute rotated world coordinates using `text_underline_world(cd, meta, line_idx)` and `text_circle_world(cd, meta, line_idx)`. Every underline must hug the exact text baseline at the card's exact rotation angle, and every circle must frame its target cleanly with breathing room.
   - **Tags and Stamps Anti-Collision:** Place mono tags using offsets verified against the active camera zoom so no tag ever overlaps a face, headline, stamp, or another tag. Place stamps (`TOP SECRET`, `DECEIVED`, `PROBED`, `RESIGNED`, `FAILED`, etc.) in clear space or over an intentional corner without colliding with neighboring cards.
4. **Iterative Contact-Sheet Visual QC.** Render one still per beat (`python3 board_engine.py stills t1,t2,...`), tile them into a high-resolution contact sheet, and inspect every single frame visually. If even one underline, wobble circle, string endpoint, map pin, stamp, or tag is off by more than a few pixels, fix it and re-verify the contact sheet before starting the full render.
5. **Custom Vintage 2D Silent-Film Insert.** For the story's dramatic unphotographed turning point, build a custom `vintage_engine.py` sequence featuring a sepia schematic map, animated side-view action scene on twos (12 fps boiling ink lines, switching to 30 fps for the impact flash), classic double-bordered intertitle card with red corner dots, film grain/scratches/flicker/gate weave, and iris wipes in and out. Inspect stills before rendering.
6. **Parallel Render, Splice, and Full Sound Design.** Split the full board render across CPU cores, concatenate, render the vintage insert, and splice with `splice.sh`. Build a rich `cues.json` synced to every whoosh, typing tag, stamp thud, impact hit, circle scratch, tension swell, projector clatter, and ambient engine bed; synthesize with `sound_bed.py` and mix/mux to -14 LUFS H.264/AAC (CRF 24) with `mix_and_mux.sh`.
7. **Final Frame QC and Delivery.** Pull QC frames around insert boundaries and every key text/photo annotation to confirm clean transitions, razor-sharp alignment, and zero visual defects, then deliver the final 1080p MP4.

## Core Rules

- Keep one continuous camera with no hard cuts, except planned world transitions (iris wipes into and out of vintage inserts, and a glitch into the end title).
- Use red (`#d0312d`) strictly for meaning: circles, strings, underlines, stamps, key labels, and the end title.
- Keep violence non-graphic: use flashes, smoke, silhouettes, and intertitles rather than blood or wounds.
- Encode shareable deliverables at CRF 24 so film grain does not inflate file size.
