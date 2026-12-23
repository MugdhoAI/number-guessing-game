#!/usr/bin/env python3
"""
Number Guessing Game
----------------------
The classic beginner project: the computer picks a random number,
you try to guess it, and get hints (higher/lower) until you run out
of attempts or guess correctly.

Usage:
    python main.py
    python main.py --difficulty hard
    python main.py --seed 7
    python main.py --attempts 3
    python main.py --scores
    python main.py --reverse
"""

import argparse
import json
import random
import sys
from pathlib import Path

from game import generate_target, check_guess, closeness, max_attempts_for, DIFFICULTY_RANGES, narrow_range, next_computer_guess, rating_for_attempts


SCORES_FILE = Path(__file__).with_name("best_scores.json")

__version__ = "1.1.0"


def load_best_scores(scores_file=SCORES_FILE) -> dict:
    """
    Load the saved best scores from the scores file.

    Returns a dict mapping difficulty name to the fewest guesses used
    to win at that difficulty. A missing, unreadable, or invalid file
    returns an empty dict instead of crashing the game, since losing
    a saved score should never stop someone from playing.
    """
    try:
        data = json.loads(Path(scores_file).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}

    if not isinstance(data, dict):
        return {}

    scores = {}
    for difficulty, value in data.items():
        if difficulty in DIFFICULTY_RANGES and isinstance(value, int) and not isinstance(value, bool) and value > 0:
            scores[difficulty] = value
    return scores


def save_best_scores(scores: dict, scores_file=SCORES_FILE) -> None:
    """Save best scores to the scores file, ignoring write failures."""
    try:
        path = Path(scores_file)
        temporary = path.with_suffix(path.suffix + ".tmp")
        temporary.write_text(json.dumps(scores, indent=2, sort_keys=True), encoding="utf-8")
        temporary.replace(path)
    except OSError:
        pass


def record_best_score(difficulty: str, attempts: int, scores_file=SCORES_FILE):
    """
    Record a winning score for a difficulty if it beats the saved best.

    Returns a tuple of the best score for that difficulty after the
    update and a flag that is True when this game set a new best.

    Raises:
        ValueError: If difficulty isn't a recognized option, or
            attempts is not a positive number of guesses.
    """
    if difficulty not in DIFFICULTY_RANGES:
        raise ValueError(f"Unknown difficulty '{difficulty}'. Choose from: {', '.join(DIFFICULTY_RANGES)}")

    if not isinstance(attempts, int) or isinstance(attempts, bool) or attempts <= 0:
        raise ValueError(f"Attempts must be a positive number of guesses, got {attempts!r}.")

    scores = load_best_scores(scores_file)
    previous_best = scores.get(difficulty)

    if previous_best is not None and attempts >= previous_best:
        return previous_best, False

    scores[difficulty] = attempts
    save_best_scores(scores, scores_file)
    return attempts, True


def show_best_scores(scores_file=None) -> None:
    """Print the saved best scores, one line per difficulty."""
    if scores_file is None:
        scores_file = SCORES_FILE
    scores = load_best_scores(scores_file)
    if not scores:
        print("No best scores yet. Win a game to set one.")
        return
    print("Best scores:")
    for difficulty in DIFFICULTY_RANGES:
        if difficulty in scores:
            print(f"  {difficulty}: {scores[difficulty]} attempt(s)")


def get_valid_guess(low: int, high: int) -> int:
    """
    Prompt the player until they enter a valid integer within range.
    Keeps asking on bad input instead of crashing the whole program
    on a typo, since that would be a frustrating way to lose a guess.
    """
    while True:
        raw = input(f"Enter your guess ({low}-{high}): ").strip()
        try:
            value = int(raw)
        except ValueError:
            print("That's not a whole number. Try again.")
            continue

        if value < low or value > high:
            print(f"Out of range. Pick a number between {low} and {high}.")
            continue

        return value


def play(difficulty: str, scores_file=None, attempts=None) -> bool:
    """
    Run one full game at the given difficulty.

    Pass attempts to override how many guesses the player gets,
    instead of the default for the difficulty.

    Raises:
        ValueError: If difficulty isn't a recognized option.
    """
    if difficulty not in DIFFICULTY_RANGES:
        raise ValueError(f"Unknown difficulty '{difficulty}'. Choose from: {', '.join(DIFFICULTY_RANGES)}")

    if scores_file is None:
        scores_file = SCORES_FILE
    low, high = DIFFICULTY_RANGES[difficulty]
    target = generate_target(difficulty)
    attempts_allowed = attempts if attempts is not None else max_attempts_for(difficulty)

    print(f"\nI'm thinking of a number between {low} and {high}.")
    print(f"You have {attempts_allowed} attempts. Good luck!")

    best = load_best_scores(scores_file).get(difficulty)
    if best is not None:
        print(f"Best score for {difficulty}: {best} attempt(s). Try to beat it!")
    print()

    seen_guesses = set()
    attempt_number = 0
    while attempt_number < attempts_allowed:
        guess = get_valid_guess(low, high)
        if guess in seen_guesses:
            print(f"You already guessed {guess}. That one is free, try another.")
            continue
        seen_guesses.add(guess)
        attempt_number += 1
        result = check_guess(guess, target)

        if result.is_correct:
            print(f"\nCorrect! The number was {target}. You got it in {attempt_number} attempt(s).")
            print(f"Rating: {rating_for_attempts(attempt_number, attempts_allowed)}.")
            best, is_new_best = record_best_score(difficulty, attempt_number, scores_file)
            if is_new_best:
                print(f"New best score for {difficulty}: {best} attempt(s).")
            else:
                print(f"Best score for {difficulty}: {best} attempt(s).")
            return True

        remaining = attempts_allowed - attempt_number
        direction = "higher" if result.hint == "higher" else "lower"
        print(f"Go {direction}, {closeness(guess, target, high - low + 1)}. ", end="")
        if remaining > 0:
            print(f"{remaining} attempt(s) left.\n")
        else:
            print()

    print(f"\nOut of attempts. The number was {target}. Better luck next time!")
    return False


def get_hint_answer(guess: int) -> str:
    """
    Ask the player whether the computer's guess is too high, too low,
    or correct. Accepts "h", "l", "c" and the full words.
    """
    while True:
        answer = input(f"Is {guess} higher, lower, or correct? (h/l/c): ").strip().lower()
        if answer in ("h", "higher"):
            return "higher"
        if answer in ("l", "lower"):
            return "lower"
        if answer in ("c", "correct"):
            return "correct"
        print("Please answer higher, lower, or correct (h/l/c).")


def play_reverse(difficulty: str) -> None:
    """Run one reverse game: the computer guesses the player's number."""
    low, high = DIFFICULTY_RANGES[difficulty]
    attempts_allowed = max_attempts_for(difficulty)

    print(f"\nThink of a number between {low} and {high}.")
    print(f"I will guess it within {attempts_allowed} tries. After each guess, tell me")
    print("whether your number is higher, lower, or correct.")

    for attempt_number in range(1, attempts_allowed + 1):
        guess = next_computer_guess(low, high)
        print(f"\nGuess {attempt_number}: is it {guess}?")
        hint = get_hint_answer(guess)

        if hint == "correct":
            print(f"Got it in {attempt_number} guess(es)! Your number was {guess}.")
            return

        try:
            low, high = narrow_range(low, high, guess, hint)
        except ValueError:
            print("Those answers contradict each other, so no number is left.")
            print("Start a new round and I will try again.")
            return

    print("\nI ran out of attempts. Your number wins this time!")


def ask_play_again() -> bool:
    """Ask the player whether to start another round."""
    while True:
        answer = input("Play again? (y/n): ").strip().lower()
        if answer in ("y", "yes"):
            return True
        if answer in ("n", "no"):
            return False
        print("Please answer y or n.")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Play a number guessing game against the computer."
    )
    parser.add_argument(
        "--difficulty", default="medium", choices=list(DIFFICULTY_RANGES.keys()),
        help="Game difficulty, which changes the number range and attempts allowed. Default: medium."
    )
    parser.add_argument(
        "--seed", type=int, default=None,
        help="Seed the random number generator, so the same seed always picks the same target. Useful for testing and replaying a game."
    )
    parser.add_argument(
        "--attempts", type=int, default=None,
        help="How many guesses the player gets, overriding the default for the difficulty."
    )
    parser.add_argument(
        "--scores", action="store_true",
        help="Print the saved best scores and exit, without starting a game."
    )
    parser.add_argument(
        "--reverse", action="store_true",
        help="Reverse mode: you pick a number and the computer guesses it."
    )
    parser.add_argument(
        "--version", action="version", version=__version__,
        help="Print the version and exit."
    )

    args = parser.parse_args()

    if args.attempts is not None and args.attempts <= 0:
        parser.error("--attempts must be a positive number of guesses.")

    if args.scores:
        show_best_scores()
        return

    if args.seed is not None:
        random.seed(args.seed)

    try:
        while True:
            if args.reverse:
                play_reverse(args.difficulty)
            else:
                play(args.difficulty, attempts=args.attempts)
            if not ask_play_again():
                break
    except (KeyboardInterrupt, EOFError):
        # Ctrl+C interrupts the prompt, and Ctrl+D (or a closed/piped
        # stdin) raises EOFError from the same input() call. Both mean
        # "the player left mid-game", so both exit the same clean way
        # instead of dumping a traceback.
        print("\n\nGame interrupted. See you next time.")
        sys.exit(0)


if __name__ == "__main__":
    main()
