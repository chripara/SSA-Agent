"""Tests for long scripts (US-SSA-E02-S02) and chunk rules (US-SSA-E02-S03 I2) with a fake model."""

import json
import re
from pathlib import Path

import pytest

from ssa import errors, pipeline, segment
from ssa.errors import SsaError
from ssa.request import parse_request
from ssa.text import split_sentences

FIXTURES = Path(__file__).parent / "fixtures"
LONG = (FIXTURES / "scripts" / "long-7500.txt").read_text(encoding="utf-8")
NUMBER = re.compile(r"^\[(\d+)\] (.*)$")


class SluglineModel:
    """Fake model: one scene per slugline it sees; a chunk without one continues the last scene."""

    def __init__(self):
        self.calls = []
        self.last = "place 0"

    def generate_json(self, prompt, seed, schema=None):
        lines = [NUMBER.match(line) for line in prompt.splitlines()]
        numbered = [(int(m.group(1)), m.group(2)) for m in lines if m]
        self.calls.append([n for n, _ in numbered])
        starts = [n for n, text in numbered if text.startswith(("INT.", "EXT."))]
        scenes = [
            {
                "first_sentence": n,
                "change": "location",
                "location": f"place {n}",
                "characters": ["Nadia"],
                "actions": ["works"],
                "prompt": f"scene {n}",
            }
            for n in starts
        ]
        if not starts or starts[0] != numbered[0][0]:
            scenes.insert(
                0,
                {
                    "first_sentence": numbered[0][0],
                    "change": "none",
                    "location": self.last,
                    "characters": ["Nadia"],
                    "actions": ["works"],
                    "prompt": "continues",
                },
            )
        self.last = scenes[-1]["location"]
        return {"scenes": scenes}


def request_for(text: str):
    data = json.loads((FIXTURES / "requests" / "valid-minimal.json").read_text(encoding="utf-8"))
    data["input"]["script_document"]["text"] = text
    return parse_request(json.dumps(data))


def covered(scenes):
    return [
        i
        for s in scenes
        for i in range(s["source_span"]["first_sentence"], s["source_span"]["last_sentence"] + 1)
    ]


def test_fixture_has_at_least_7500_words():
    assert len(LONG.split()) >= 7500


def test_long_script_succeeds():
    """US-SSA-E02-S02 C1, I1: 7,500 words -> succeeded, every sentence assigned, several model calls."""
    request = request_for(LONG)
    model = SluglineModel()
    response = pipeline.analyze(request, model=model)
    assert response["status"] == "succeeded"
    assert covered(response["output"]["scenes"]) == list(range(len(split_sentences(request.text))))
    assert len(model.calls) > 1
    assert len(response["output"]["scenes"]) == LONG.count("\nINT. ") + LONG.count("\nEXT. ") + 1


def test_double_size_succeeds():
    """I2: twice the size succeeds too (or would fail with a code, never partially)."""
    request = request_for(LONG + "\n\n" + LONG)
    response = pipeline.analyze(request, model=SluglineModel())
    assert covered(response["output"]["scenes"]) == list(range(len(split_sentences(request.text))))


def test_chunks_are_consecutive_bounded_and_fixed():
    """US-SSA-E02-S03 I2: chunk boundaries are deterministic and cover the sentences in order."""
    sentences = split_sentences(request_for(LONG).text)
    chunks = segment.chunk(sentences)
    assert chunks == segment.chunk(sentences)
    assert [i for c in chunks for i in range(c[0], c[1] + 1)] == list(range(len(sentences)))
    for first, last in chunks:
        words = sum(len(s.split()) for s in sentences[first : last + 1])
        assert words <= segment.MAX_CHUNK_WORDS or first == last


def test_model_sees_each_sentence_once_with_its_global_number():
    model = SluglineModel()
    pipeline.analyze(request_for(LONG), model=model)
    seen = [n for call in model.calls for n in call]
    assert seen == list(range(len(seen)))


def test_chunk_edge_without_change_is_merged():
    """A scene that runs across a chunk edge stays one scene when nothing changes."""
    sentences = [f"Nadia keeps mending the same net, knot {i} of many." for i in range(200)]

    class SameScene:
        def generate_json(self, prompt, seed, schema=None):
            first = int(
                NUMBER.match(
                    next(line for line in prompt.splitlines() if NUMBER.match(line))
                ).group(1)
            )
            return {
                "scenes": [
                    {
                        "first_sentence": first,
                        "change": "none",
                        "location": "pier",
                        "characters": ["Nadia"],
                        "actions": ["mends"],
                        "prompt": "p",
                    }
                ]
            }

    drafts = segment.segment(sentences, SameScene(), seed=1)
    assert len(segment.chunk(sentences)) > 1
    assert [(d["first_sentence"], d["last_sentence"]) for d in drafts] == [(0, 199)]


def test_a_failing_chunk_fails_the_whole_run():
    class FailsSecond(SluglineModel):
        def generate_json(self, prompt, seed, schema=None):
            if self.calls:
                raise SsaError(errors.MODEL_INFERENCE_FAILED, "timeout")
            return super().generate_json(prompt, seed, schema)

    with pytest.raises(SsaError) as info:
        pipeline.analyze(request_for(LONG), model=FailsSecond())
    assert info.value.code == errors.MODEL_INFERENCE_FAILED
