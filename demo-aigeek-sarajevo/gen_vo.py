"""Generate multi-voice documentary voiceover (narrator + cameo voices) via build_vo_cameo.py."""
import os, sys

SCRIPTS_DIR = r"d:\Downloads\git\vidskill\skills-v2\aigeek-documentary\scripts"
sys.path.insert(0, SCRIPTS_DIR)
from build_vo_cameo import build_voiceover

PROJ_DIR = r"d:\Downloads\git\vidskill\demo-aigeek-sarajevo"
SCRIPT_JSON = os.path.join(PROJ_DIR, "script_cameo.json")

if __name__ == "__main__":
    build_voiceover(PROJ_DIR, SCRIPT_JSON)
