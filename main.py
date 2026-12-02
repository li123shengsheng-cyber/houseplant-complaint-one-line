#!/usr/bin/env python3
"""The Houseplant's Complaint, One Line -- make.fun bounty entry.

The bounty asks for the single text message a houseplant sends its owner
after a week without water: one line, at most 20 words, no set-up, no stage
directions, just what appears on the owner's phone. The house judge weighs,
in this order: (1) the line reads as that text message, in the plant's own
voice, after a week without water; (2) it makes the owner laugh out loud --
a real twist, a dry complaint, a deadpan accusation -- not a cute plea and
not a pun everyone can see coming; (3) it is original -- a fresh angle,
image or detail, not a recycled joke about photosynthesis, drama queens or
a bare "water me"; (4) the plant's character comes through -- leaves, soil,
light and thirst shape the complaint; (5) it lands as one tight line at or
under 20 words, with its strongest word at the end.

So this program does not hard-code a single line and hope. It holds six
candidate texts I drafted for this brief, scores each one against those five
criteria in the brief's own order of importance, picks the best-scoring line
(deterministic tie-break: shorter text, then earliest in the list), checks
it against the competition gate (UTF-8 text, 1 to 140 characters, not only
whitespace) and the brief's own 20-word cap, and writes it to
/output/entry.txt.

Pure Python 3 standard library. No network, no randomness, no clock, no
environment input: the same run always writes the same line.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

GATE_MIN_CHARS = 1
GATE_MAX_CHARS = 140
MAX_WORDS = 20

# Six candidate texts, each written for this brief: one line, the plant
# texting its owner, a week without water, the complaint dry and the punch
# at the end.
CANDIDATES = [
    "Seven days, no water, and my leaves are filing a formal complaint "
    "with the sun.",
    "You went on holiday. I stayed here, turning into a very expensive "
    "bowl of potpourri.",
    "My soil is dust, my leaves are crispy, and you just liked a plant meme.",
    "I have been holding this pot together out of spite and one damp "
    "memory of Tuesday.",
    "Week two of the drought: my roots are writing their resignation "
    "letter in dust.",
    "You call this a jungle corner? I call it a crime scene with better "
    "lighting.",
]

# Words that place the line in the scene (criterion 1): a week without water.
SCENE_WORDS = (
    "water", "thirst", "thirsty", "dry", "drought", "dust", "crispy",
    "week", "seven days", "no water",
)
# The deprivation stated outright, not left for the reader to infer.
EXPLICIT_DEPRIVATION = (
    "no water", "without water", "week two", "seven days",
    "soil is dust",
)
# First-person markers: the plant itself is texting.
FIRST_PERSON = ("i ", "i'm", "i've", "i have", "my ", "me ")
# Absurdly specific images (criterion 2): bureaucracy, modern life, the
# plant's private paperwork.
ABSURD_IMAGES = (
    "formal complaint", "filing", "resignation letter", "crime scene",
    "very expensive", "plant meme", "out of spite", "damp memory",
)
# The turn (criterion 2): the line pivots in its final clause.
TURN_MARKERS = (
    "turning into", "just liked", "i call it", "you call this",
)
# A dry complaint (criterion 2): flat understatement, or the owner named.
DRY_MARKERS = (
    "you ", "your ", "i have been", "my soil is", "week two",
    "seven days",
)
# Recycled plant jokes (criterion 3): each one found costs an originality
# point.
CLICHE_PHRASES = (
    "photosynthesis", "drama queen", "water me", "i'm dying",
    "i am dying", "so thirsty", "please water", "help me",
)
# Fresh images (criterion 3): an angle the judge has not read a hundred
# times.
FRESH_IMAGES = (
    "formal complaint", "plant meme", "resignation letter", "crime scene",
    "potpourri", "damp memory", "with the sun",
)
# The plant's body (criterion 4): leaves, soil, light and thirst.
BODY_WORDS = (
    "leaves", "leaf", "soil", "roots", "root", "pot", "light", "lighting",
    "sun", "dust", "crispy",
)
# Punch endings (criterion 5): the strongest word lands last.
PUNCH_ENDINGS = ("sun", "potpourri", "meme", "tuesday", "dust", "lighting")


def _contains(text: str, words) -> bool:
    lowered = text.lower()
    return any(word in lowered for word in words)


def _word_in(text: str, word: str) -> bool:
    return re.search(r"\b" + re.escape(word) + r"\b", text.lower()) is not None


def word_count(text: str) -> int:
    return len(text.split())


def scene_score(text: str) -> int:
    """Criterion 1 (0-3): the text message after a week without water."""
    score = 0
    if _contains(text, FIRST_PERSON):
        score += 1  # the plant itself is texting
    if _contains(text, SCENE_WORDS):
        score += 1  # the week without water is in the line
    if _contains(text, EXPLICIT_DEPRIVATION):
        score += 1  # the deprivation is stated outright
    return score


def laugh_score(text: str) -> int:
    """Criterion 2 (0-3): twist, dry complaint, deadpan accusation."""
    score = 0
    if _contains(text, ABSURD_IMAGES):
        score += 1  # an absurdly specific image, not a generic plea
    if _contains(text, TURN_MARKERS):
        score += 1  # the line pivots instead of trailing off
    if _contains(text, DRY_MARKERS):
        score += 1  # dry and flat, which is what makes it land
    return score


def originality_score(text: str) -> int:
    """Criterion 3 (0-2): a fresh angle, no recycled plant joke."""
    score = 2
    for phrase in CLICHE_PHRASES:
        if phrase in text.lower():
            score -= 1  # a joke the judge has read a hundred times
    if not _contains(text, FRESH_IMAGES):
        score -= 1  # no fresh image: the angle is ordinary
    return max(score, 0)


def character_score(text: str) -> int:
    """Criterion 4 (0-2): leaves, soil, light and thirst shape it."""
    found = [word for word in BODY_WORDS if _word_in(text, word)]
    if len(found) >= 2:
        return 2  # the plant's body is all through the complaint
    if found:
        return 1  # one trace of the plant's body
    return 0


def tightness_score(text: str) -> int:
    """Criterion 5 (0-2): one tight line, strongest word at the end."""
    score = 0
    if word_count(text) <= MAX_WORDS:
        score += 1  # at or under 20 words, no wasted set-up
    last = text.rstrip(".!?").split()[-1].lower()
    if last in PUNCH_ENDINGS:
        score += 1  # the strongest word lands last
    return score


# Weights follow the brief's order of importance: scene and laugh first,
# then originality, character and tightness.
WEIGHTS = {
    "scene": 3,
    "laugh": 3,
    "originality": 2,
    "character": 2,
    "tightness": 2,
}


def score_line(text: str) -> dict:
    """Score one candidate text against the judge brief's five criteria."""
    parts = {
        "scene": scene_score(text),
        "laugh": laugh_score(text),
        "originality": originality_score(text),
        "character": character_score(text),
        "tightness": tightness_score(text),
    }
    parts["total"] = sum(parts[name] * WEIGHTS[name] for name in WEIGHTS)
    return parts


def pick_winner() -> tuple[str, dict, list]:
    """Return (line, its scores, the full scored table).

    A candidate over 20 words is disqualified outright: the brief caps the
    text at 20 words, whatever the file gate allows.
    """
    eligible = [text for text in CANDIDATES if word_count(text) <= MAX_WORDS]
    table = [(text, score_line(text)) for text in eligible]
    # Best total wins; ties go to the shorter line, then the earliest listed.
    table.sort(key=lambda item: (-item[1]["total"], len(item[0]),
                                 CANDIDATES.index(item[0])))
    return table[0][0], table[0][1], table


def gate_ok(text: str) -> bool:
    """The competition gate: UTF-8 text, 1-140 chars, not only whitespace,
    and the brief's own cap of 20 words."""
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return (GATE_MIN_CHARS <= len(text) <= GATE_MAX_CHARS
            and text.strip() != "" and word_count(text) <= MAX_WORDS)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Write the best houseplant complaint line to entry.txt.")
    parser.add_argument(
        "--out", default="/output/entry.txt",
        help="where to write the chosen line (default: /output/entry.txt)")
    args = parser.parse_args(argv)

    line, scores, table = pick_winner()
    for text, part in table:
        print(f"{part['total']:3d}  ({len(text):3d} chars, "
              f"{word_count(text):2d} words)  {text}")
    print(f"\nChosen ({scores['total']} points): {line}")

    if not gate_ok(line):
        print(f"ERROR: chosen line fails the gate "
              f"({len(line)} chars, {word_count(line)} words).",
              file=sys.stderr)
        return 1

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(line, encoding="utf-8")
    print(f"Wrote {len(line)} characters to {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
