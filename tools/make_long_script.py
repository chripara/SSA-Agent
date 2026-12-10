"""Rebuild tests/fixtures/scripts/long-7500.txt (US-SSA-E02-S02): a deterministic English script of
at least 7,500 words, made of numbered scenes with sluglines. Run: python tools/make_long_script.py"""

from pathlib import Path

PLACES = [
    "HARBOR PIER",
    "BOAT CABIN",
    "OPEN SEA",
    "VILLAGE SQUARE",
    "OLD LIGHTHOUSE",
    "FISH MARKET",
    "CLIFF PATH",
    "KITCHEN",
]
TIMES = ["DAWN", "MORNING", "NOON", "AFTERNOON", "EVENING", "NIGHT"]
PEOPLE = ["Nadia", "Tomas", "Irene", "Victor", "Lena", "Marco", "Ada", "Felix"]
TARGET_WORDS = 7500


def scene(n: int) -> str:
    place = PLACES[n % len(PLACES)]
    time = TIMES[n % len(TIMES)]
    a = PEOPLE[n % len(PEOPLE)]
    b = PEOPLE[(n + 3) % len(PEOPLE)]
    kind = "EXT." if n % 2 == 0 else "INT."
    return (
        f"{kind} {place} - {time}\n\n"
        f"{a} walks slowly through the {place.lower()} and looks at the grey sky above the water. "
        f"The wind pulls at the old ropes and the wooden boards creak under every step. "
        f"{b} follows a few steps behind, carrying a heavy basket full of nets and tools. "
        f"They stop near the edge and watch the waves roll in from the far side of the bay.\n\n"
        f"{a.upper()}\nWe have to finish this before the weather turns, so do not waste the light.\n\n"
        f"{b} nods, sets the basket down and starts to untangle the first net with careful hands. "
        f"A gull lands on a post nearby and watches them work in silence for a long time.\n"
    )


def build() -> str:
    parts, words, n = [], 0, 0
    while words < TARGET_WORDS:
        text = scene(n)
        parts.append(text)
        words += len(text.split())
        n += 1
    return "\n".join(parts)


if __name__ == "__main__":
    out = (
        Path(__file__).resolve().parent.parent / "tests" / "fixtures" / "scripts" / "long-7500.txt"
    )
    out.write_text(build(), encoding="utf-8")
    print(out, len(build().split()), "words")
