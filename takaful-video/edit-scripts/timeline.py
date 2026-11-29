"""Shared edit timeline: cuts, word timings, events (all event times in SOURCE seconds)."""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "dl", "video.bin")
FPS = 30
W, H = 1080, 1920

SRC_END = 28.42          # last spoken word ends ~28.2
ENDCARD = 3.8            # seconds of call-to-action end card

# silence removed for tighter jump-cut pacing (source seconds)
CUTS = [(0.78, 1.17), (4.90, 5.21), (6.20, 6.51), (8.37, 8.50), (9.62, 9.84),
        (13.80, 14.05), (14.77, 15.35), (24.84, 25.29)]

# camera-angle segments in the original (used for alternating punch-in)
KEEP = []
_t = 0.0
for a, b in CUTS:
    KEEP.append((_t, a)); _t = b
KEEP.append((_t, SRC_END))

def src_to_out(t):
    out = 0.0
    for a, b in KEEP:
        if t < a:
            return out
        if t <= b:
            return out + (t - a)
        out += b - a
    return out

TALK_DUR = sum(b - a for a, b in KEEP)
TOTAL = TALK_DUR + ENDCARD

def load_words():
    words = json.load(open(os.path.join(HERE, "..", "words.json")))
    fixed = []
    for s, e, w in words:
        w = w.strip()
        if w in ("dah",) and s >= 27.8:      # "dah baik" -> "dapat" (verified re-transcription)
            continue
        if w == "baik." and s >= 27.8:
            s, w = 27.88, "dapat."
        if w == "RM8":
            w = "RM8,000"
        if w == ",000":
            continue
        if w.startswith("-") and fixed:      # glue "semata-mata", "hari-hari", "dua-dua"
            ps, pe, pw = fixed[-1]
            fixed[-1] = (ps, e, pw + w)
            continue
        fixed.append((s, e, w))
    return fixed

# caption phrase groups (index ranges into word list are built automatically by pauses / max words)
EMPHASIS = {"resign", "RM8,000", "anak.", "6", "tahun", "Allah", "lebih", "AIA.", "educated", "woman",
            "kerjaya", "keluarga,", "takut", "besar", "pilih", "dapat.", "Dua-dua"}

# punch-zoom pulses on key words (source time)
PULSES = [1.82, 3.64, 5.78, 7.06, 9.94, 12.8, 14.16, 16.46, 21.92, 23.46, 27.22]
