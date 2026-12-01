"""Parallel render & master pipeline for aigeek-documentary 25s demo."""
import os, sys, time, subprocess

PY = r"d:\Downloads\git\VieNeu-TTS\.venv\Scripts\python.exe"
BASE = r"d:\Downloads\git\vidskill\demo-aigeek-sarajevo"
SOUND_BED = r"d:\Downloads\git\vidskill\skills-v2\aigeek-documentary\scripts\sound_bed.py"

t0 = time.time()

# 1. Launch parallel workers: 3 board chunks + vintage insert + sound bed
procs = [
    ("board_p1", subprocess.Popen([PY, os.path.join(BASE, "board_engine.py"), "full", "0", "201", os.path.join(BASE, "board_p1.mp4")])),
    ("board_p2", subprocess.Popen([PY, os.path.join(BASE, "board_engine.py"), "full", "201", "402", os.path.join(BASE, "board_p2.mp4")])),
    ("vintage",  subprocess.Popen([PY, os.path.join(BASE, "vintage_engine.py"), "full"])),
    ("board_p3", subprocess.Popen([PY, os.path.join(BASE, "board_engine.py"), "full", "558", "791", os.path.join(BASE, "board_p3.mp4")])),
    ("soundbed", subprocess.Popen([PY, SOUND_BED, os.path.join(BASE, "cues.json"), os.path.join(BASE, "bed.wav")])),
]

for name, p in procs:
    rc = p.wait()
    print(f"[{name}] exited {rc} at +{time.time()-t0:.1f}s", flush=True)
    if rc != 0:
        sys.exit(rc)

# 2. Concatenate video chunks seamlessly (board_p1 + board_p2 + vintage + board_p3)
concat_txt = os.path.join(BASE, "concat.txt")
with open(concat_txt, "w", encoding="utf-8") as f:
    for fn in ["board_p1.mp4", "board_p2.mp4", "vintage.mp4", "board_p3.mp4"]:
        f.write(f"file '{os.path.join(BASE, fn)}'\n")

master_vid = os.path.join(BASE, "master_video.mp4")
subprocess.run([
    "ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", concat_txt,
    "-c", "copy", master_vid
], check=True)
print(f"[concat] done at +{time.time()-t0:.1f}s", flush=True)

# 3. Mix & mux (sidechain duck bed under voiceover, -14 LUFS loudnorm, CRF 24 H.264/AAC)
final_mp4 = os.path.join(BASE, "demo-aigeek-sarajevo.mp4")
vo_wav = os.path.join(BASE, "assets", "vo.wav")
bed_wav = os.path.join(BASE, "bed.wav")

subprocess.run([
    "ffmpeg", "-y", "-loglevel", "error",
    "-i", master_vid, "-i", vo_wav, "-i", bed_wav,
    "-filter_complex",
    "[1:a]aresample=48000,asplit=2[v1][v2];"
    "[2:a]aformat=channel_layouts=mono[b];"
    "[b][v1]sidechaincompress=threshold=0.05:ratio=6:attack=20:release=300[bd];"
    "[bd][v2]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5[a]",
    "-map", "0:v", "-map", "[a]",
    "-c:v", "libx264", "-preset", "veryfast", "-crf", "24", "-pix_fmt", "yuv420p",
    "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest",
    final_mp4
], check=True)

sz_mb = os.path.getsize(final_mp4) / (1024 * 1024)
print(f"[FINAL] {final_mp4} ({sz_mb:.2f} MB) completed in {time.time()-t0:.1f}s", flush=True)
