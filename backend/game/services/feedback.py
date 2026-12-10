"""Color-coded guess feedback (FR5).

Each letter of a guess gets one of three marks:
  correct  - right letter, right spot (green)
  present  - letter is in the word but somewhere else (yellow)
  absent   - letter is not in the word, or every copy is already used (gray)

Two passes handle repeated letters properly: exact matches claim their copies
first, then misplaced letters use whatever copies are left.
"""
from collections import Counter

CORRECT = "correct"
PRESENT = "present"
ABSENT = "absent"


def score_guess(guess: str, answer: str) -> list[str]:
    guess = guess.upper()
    answer = answer.upper()
    if len(guess) != len(answer):
        raise ValueError("guess and answer must be the same length")

    marks = [ABSENT] * len(guess)
    remaining = Counter()

    for i, (g, a) in enumerate(zip(guess, answer)):
        if g == a:
            marks[i] = CORRECT
        else:
            remaining[a] += 1

    for i, g in enumerate(guess):
        if marks[i] == CORRECT:
            continue
        if remaining[g] > 0:
            marks[i] = PRESENT
            remaining[g] -= 1

    return marks


def letter_states(guesses: list[tuple[str, list[str]]]) -> dict[str, str]:
    """Best known state of each letter across all guesses, for the keyboard."""
    rank = {ABSENT: 0, PRESENT: 1, CORRECT: 2}
    states: dict[str, str] = {}
    for word, marks in guesses:
        for letter, mark in zip(word.upper(), marks):
            if letter not in states or rank[mark] > rank[states[letter]]:
                states[letter] = mark
    return states
