"""
Fixed vocabularies for scene enrichment.

Camera (US-SSA-E04-S02): every scene gets one shot size, one angle and one camera movement, in
that order, from the tuples below. Cue words (matched as whole words on the scene's actions and
prompt, case-insensitive) let the text ask for a value; see ssa.enrich.choose_camera for the
priority order. SHOT_SIZES is ordered from far to near: continuity allows one step at a time.

Style (US-SSA-E04-S03): STYLE_TAGS is the vocabulary of derived tags. "cinematic" is always
given; the others come from whole-word cue words in the scene's location, actions and prompt
(STYLE_CUES, checked in this order for time of day; every matching place and weather tag is
added). User tags (input.options.style_tags) are not limited to this vocabulary.
"""

SHOT_SIZES = ("wide shot", "medium shot", "close-up")
ANGLES = ("eye-level angle", "high angle", "low angle")
MOVES = ("static camera", "tracking camera", "panning camera")

WIDE_WORDS = (
    "crowd", "crowds", "army", "everyone", "landscape", "skyline", "horizon", "city", "valley",
    "field", "fields", "ocean", "desert", "battlefield",
)  # fmt: skip
CLOSE_WORDS = (
    "face", "eyes", "eye", "tear", "tears", "lips", "hand", "hands", "whisper", "whispers",
    "close on", "fingers",
)  # fmt: skip
LOW_ANGLE_WORDS = ("looks up", "towers", "looms", "from below", "gazes up")
HIGH_ANGLE_WORDS = ("looks down", "from above", "overhead", "gazes down", "peers down")
TRACKING_WORDS = (
    "run", "runs", "running", "walk", "walks", "walking", "drive", "drives", "driving", "chase",
    "chases", "ride", "rides", "race", "races", "flee", "flees", "follow", "follows",
)  # fmt: skip
PANNING_WORDS = ("looks around", "scans", "glances around", "surveys")

STYLE_TAGS = (
    "cinematic",
    "dawn",
    "day",
    "dusk",
    "exterior",
    "fog",
    "interior",
    "night",
    "rain",
    "snow",
)
TIME_CUES = (
    ("dawn", ("dawn", "sunrise", "daybreak")),
    ("dusk", ("dusk", "sunset", "evening", "twilight")),
    ("night", ("night", "midnight", "nighttime")),
    ("day", ("day", "morning", "noon", "afternoon", "daytime")),
)
STYLE_CUES = (
    ("interior", ("interior", "int")),
    ("exterior", ("exterior", "ext")),
    ("rain", ("rain", "rains", "raining", "storm", "downpour")),
    ("fog", ("fog", "mist", "foggy", "misty")),
    ("snow", ("snow", "snows", "snowing", "blizzard")),
)
