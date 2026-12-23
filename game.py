"""
game.py

Core logic for the number guessing game. No input() or print() calls
live here on purpose, same separation used in every earlier project:
this module only makes decisions given a guess and a target number,
it never talks to the terminal directly. That means it can be tested
without simulating keyboard input at all.
"""

import random
from dataclasses import dataclass


@dataclass
class GuessResult:
    """Outcome of a single guess."""
    is_correct: bool
    hint: str  # "higher", "lower", or "correct"


DIFFICULTY_RANGES = {
    "easy": (1, 50),
    "medium": (1, 100),
    "hard": (1, 500),
    "expert": (1, 1000),
}

MAX_ATTEMPTS_BY_DIFFICULTY = {
    "easy": 10,
    "medium": 8,
    "hard": 10,
    "expert": 12,
}


def generate_target(difficulty: str, rng=None) -> int:
    """
    Pick a random target number for the given difficulty.

    Args:
        difficulty: One of "easy", "medium", "hard".

    Returns:
        A random integer within that difficulty's range.

    Raises:
        ValueError: If difficulty isn't a recognized option.
    """
    if difficulty not in DIFFICULTY_RANGES:
        raise ValueError(f"Unknown difficulty '{difficulty}'. Choose from: {', '.join(DIFFICULTY_RANGES)}")

    low, high = DIFFICULTY_RANGES[difficulty]
    return (rng or random).randint(low, high)


def check_guess(guess: int, target: int) -> GuessResult:
    """
    Compare a guess against the target and return the outcome.

    Args:
        guess: The player's guessed number.
        target: The actual number to guess.

    Returns:
        A GuessResult indicating whether the guess was correct, and
        if not, whether the real answer is higher or lower.
    """
    if guess == target:
        return GuessResult(is_correct=True, hint="correct")
    if guess < target:
        return GuessResult(is_correct=False, hint="higher")
    return GuessResult(is_correct=False, hint="lower")


def closeness(guess: int, target: int, range_size: int = 100) -> str:
    """
    Describe how close a wrong guess is to the target.

    Returns "very close" when the guess is within 5 of the target,
    "close" when it is within 15, and "far" otherwise.
    """
    distance = abs(guess - target)
    very_close = max(5, range_size // 20)
    close = max(15, range_size * 3 // 20)

    if distance <= very_close:
        return "very close"

    if distance <= close:
        return "close"
    return "far"


def rating_for_attempts(attempts: int, attempts_allowed: int) -> str:
    """Rate a win by how much of the attempt budget it used."""
    if attempts < 1 or attempts_allowed < 1 or attempts > attempts_allowed:
        raise ValueError("Attempts must be within the allowed budget.")
    if attempts == 1:
        return "perfect"
    if attempts * 2 <= attempts_allowed:
        return "great"
    if attempts < attempts_allowed:
        return "good"
    return "close call"


def max_attempts_for(difficulty: str) -> int:
    """Return the number of guesses allowed for a given difficulty."""
    if difficulty not in MAX_ATTEMPTS_BY_DIFFICULTY:
        raise ValueError(f"Unknown difficulty '{difficulty}'. Choose from: {', '.join(MAX_ATTEMPTS_BY_DIFFICULTY)}")
    return MAX_ATTEMPTS_BY_DIFFICULTY[difficulty]


def next_computer_guess(low: int, high: int) -> int:
    """
    Pick the computer's next guess for a number known to be between
    low and high, using binary search: the middle of the range.

    Raises:
        ValueError: If low is above high, so no number is left to guess.
    """
    if low > high:
        raise ValueError(f"No number left to guess between {low} and {high}.")
    return (low + high) // 2


def narrow_range(low: int, high: int, guess: int, hint: str) -> tuple[int, int]:
    """
    Shrink the range of possible numbers after one computer guess.

    Args:
        low, high: The range the number is known to be in.
        guess: The number the computer just guessed.
        hint: "higher" if the number is above the guess, "lower" if below.

    Returns:
        The new (low, high) bounds.

    Raises:
        ValueError: If the guess is outside the range, the hint is not
            "higher" or "lower", or the hint leaves no number possible,
            which means an earlier answer was wrong.
    """
    if guess < low or guess > high:
        raise ValueError(f"Guess {guess} is outside the range {low}-{high}.")
    if hint == "higher":
        new_low, new_high = guess + 1, high
    elif hint == "lower":
        new_low, new_high = low, guess - 1
    else:
        raise ValueError(f"Unknown hint '{hint}'. Choose from: higher, lower.")
    if new_low > new_high:
        raise ValueError(
            f"Hint '{hint}' for guess {guess} leaves no number between {low} and {high}. "
            "An earlier answer must have been wrong."
        )
    return new_low, new_high
