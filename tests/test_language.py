"""Tests for English-only input (US-SSA-E01-S02): offline, deterministic language check."""

import json
from pathlib import Path

import pytest

from ssa import errors
from ssa.errors import SsaError
from ssa.language import is_english
from ssa.request import parse_request

FIXTURES = Path(__file__).parent / "fixtures"
REF01 = (FIXTURES / "scripts" / "ref-01.txt").read_text(encoding="utf-8")

NON_ENGLISH = {
    "spanish": "INT. COCINA - NOCHE\nMara sirve el café y mira la lluvia por la ventana. Su hermano entra con las llaves en la mano y le dice que el coche no arranca. Ella se ríe y le pide que se siente con ella.",
    "french": "INT. CUISINE - NUIT\nMara verse le café et regarde la pluie par la fenêtre. Son frère entre avec les clés dans la main et lui dit que la voiture ne démarre pas. Elle rit et lui demande de s'asseoir avec elle.",
    "german": "INT. KÜCHE - NACHT\nMara gießt den Kaffee ein und sieht dem Regen durch das Fenster zu. Ihr Bruder kommt mit den Schlüsseln in der Hand herein und sagt, dass das Auto nicht anspringt. Sie lacht und bittet ihn, sich zu ihr zu setzen.",
    "italian": "INT. CUCINA - NOTTE\nMara versa il caffè e guarda la pioggia dalla finestra. Suo fratello entra con le chiavi in mano e le dice che la macchina non parte. Lei ride e gli chiede di sedersi con lei.",
    "greek": "ΕΣΩΤ. ΚΟΥΖΙΝΑ - ΝΥΧΤΑ\nΗ Μάρα σερβίρει καφέ και κοιτάζει τη βροχή από το παράθυρο. Ο αδελφός της μπαίνει με τα κλειδιά στο χέρι.",
    "russian": "ИНТ. КУХНЯ - НОЧЬ\nМара наливает кофе и смотрит на дождь за окном. Её брат входит с ключами в руке.",
    "japanese": "室内 台所 夜\nマラはコーヒーを注ぎ、窓の外の雨を見ている。兄が鍵を手に入ってくる。",
}


@pytest.mark.parametrize("language", sorted(NON_ENGLISH))
def test_rejects_non_english_text(language):
    """US-SSA-E01-S02 C1, I2."""
    assert is_english(NON_ENGLISH[language]) is False


def test_accepts_english_with_foreign_names():
    """US-SSA-E01-S02 I3: foreign names and a short foreign quote do not make a text non-English."""
    text = (
        "INT. CAFÉ MÜLLER - DAY\nSøren and Zoë sit across from Jürgen Ødegård. "
        'Zoë raises her glass and says "à votre santé, mes amis" with a smile. '
        "Jürgen laughs, and the waiter brings the bill to their table."
    )
    assert is_english(text) is True


@pytest.mark.parametrize(
    "text",
    [REF01, "INT. KITCHEN - NIGHT\nMara pours coffee and stares at the rain.", "Mara runs."],
)
def test_accepts_english(text):
    assert is_english(text) is True


def test_is_deterministic():
    assert [is_english(NON_ENGLISH["french"]) for _ in range(5)] == [False] * 5


def request_with(text: str) -> str:
    data = json.loads((FIXTURES / "requests" / "valid-minimal.json").read_text(encoding="utf-8"))
    data["input"]["script_document"]["text"] = text
    return json.dumps(data, ensure_ascii=False)


def test_request_with_non_english_text_is_rejected():
    with pytest.raises(SsaError) as info:
        parse_request(request_with(NON_ENGLISH["spanish"]))
    assert info.value.code == errors.NON_ENGLISH_TEXT
    assert info.value.pointer == "/input/script_document/text"


def test_language_option_other_than_en_keeps_its_own_code():
    """I1: the option is checked by the schema first and keeps UNSUPPORTED_LANGUAGE."""
    data = json.loads(request_with(NON_ENGLISH["spanish"]))
    data["input"]["options"]["language"] = "es"
    with pytest.raises(SsaError) as info:
        parse_request(json.dumps(data, ensure_ascii=False))
    assert info.value.code == errors.UNSUPPORTED_LANGUAGE
