"""
Tests for the number guessing game logic.

Run with:
    python -m unittest discover tests
"""

import random
import unittest

from game import generate_target, check_guess, closeness, max_attempts_for, DIFFICULTY_RANGES, narrow_range, next_computer_guess, rating_for_attempts


class TestCloseness(unittest.TestCase):

    def test_exact_guess_is_very_close(self):
        self.assertEqual(closeness(50, 50), "very close")

    def test_five_away_is_very_close(self):
        self.assertEqual(closeness(45, 50), "very close")
        self.assertEqual(closeness(55, 50), "very close")

    def test_fifteen_away_is_close(self):
        self.assertEqual(closeness(35, 50), "close")
        self.assertEqual(closeness(65, 50), "close")

    def test_sixteen_away_is_far(self):
        self.assertEqual(closeness(34, 50), "far")
        self.assertEqual(closeness(66, 50), "far")


class TestGenerateTarget(unittest.TestCase):

    def test_easy_target_within_range(self):
        for _ in range(50):  # run many times since it's random
            target = generate_target("easy")
            self.assertGreaterEqual(target, 1)
            self.assertLessEqual(target, 50)

    def test_hard_target_within_range(self):
        for _ in range(50):
            target = generate_target("hard")
            self.assertGreaterEqual(target, 1)
            self.assertLessEqual(target, 500)

    def test_invalid_difficulty_raises_error(self):
        with self.assertRaises(ValueError):
            generate_target("impossible")

    def test_expert_target_within_range(self):
        for _ in range(50):
            target = generate_target("expert")
            self.assertGreaterEqual(target, 1)
            self.assertLessEqual(target, 1000)
        self.assertEqual(DIFFICULTY_RANGES["expert"], (1, 1000))


class TestCheckGuess(unittest.TestCase):

    def test_correct_guess(self):
        result = check_guess(50, 50)
        self.assertTrue(result.is_correct)
        self.assertEqual(result.hint, "correct")

    def test_guess_too_low(self):
        result = check_guess(10, 50)
        self.assertFalse(result.is_correct)
        self.assertEqual(result.hint, "higher")

    def test_guess_too_high(self):
        result = check_guess(90, 50)
        self.assertFalse(result.is_correct)
        self.assertEqual(result.hint, "lower")


class TestMaxAttempts(unittest.TestCase):

    def test_known_difficulties_return_expected_values(self):
        self.assertEqual(max_attempts_for("easy"), 10)
        self.assertEqual(max_attempts_for("medium"), 8)
        self.assertEqual(max_attempts_for("hard"), 10)
        self.assertEqual(max_attempts_for("expert"), 12)

    def test_invalid_difficulty_raises_error(self):
        with self.assertRaises(ValueError):
            max_attempts_for("nightmare")

    def test_all_difficulty_ranges_have_matching_attempt_entries(self):
        # Catches the case where someone adds a new difficulty to one
        # dict but forgets to add it to the other.
        self.assertEqual(set(DIFFICULTY_RANGES.keys()), set(max_attempts_for.__globals__["MAX_ATTEMPTS_BY_DIFFICULTY"].keys()))


class TestNextComputerGuess(unittest.TestCase):

    def test_picks_the_middle_of_the_range(self):
        self.assertEqual(next_computer_guess(1, 100), 50)
        self.assertEqual(next_computer_guess(1, 50), 25)

    def test_single_number_range_guesses_that_number(self):
        self.assertEqual(next_computer_guess(42, 42), 42)

    def test_empty_range_raises_error(self):
        with self.assertRaises(ValueError):
            next_computer_guess(10, 5)


class TestNarrowRange(unittest.TestCase):

    def test_higher_moves_the_low_bound_up(self):
        self.assertEqual(narrow_range(1, 100, 50, "higher"), (51, 100))

    def test_lower_moves_the_high_bound_down(self):
        self.assertEqual(narrow_range(1, 100, 50, "lower"), (1, 49))

    def test_guess_outside_the_range_raises_error(self):
        with self.assertRaises(ValueError):
            narrow_range(1, 100, 150, "higher")

    def test_unknown_hint_raises_error(self):
        with self.assertRaises(ValueError):
            narrow_range(1, 100, 50, "correct")

    def test_hint_that_empties_the_range_raises_error(self):
        with self.assertRaises(ValueError):
            narrow_range(50, 50, 50, "higher")


class TestRatingForAttempts(unittest.TestCase):
    def test_first_guess_is_perfect(self):
        self.assertEqual(rating_for_attempts(1, 8), "perfect")

    def test_half_the_budget_is_great(self):
        self.assertEqual(rating_for_attempts(4, 8), "great")
        self.assertEqual(rating_for_attempts(7, 8), "good")

    def test_last_attempt_is_a_close_call(self):
        self.assertEqual(rating_for_attempts(8, 8), "close call")
        with self.assertRaises(ValueError):
            rating_for_attempts(9, 8)


class TestGenerateTargetWithRng(unittest.TestCase):
    def test_same_seed_rng_picks_same_target(self):
        first = generate_target("medium", rng=random.Random(7))
        second = generate_target("medium", rng=random.Random(7))
        self.assertEqual(first, second)

    def test_rng_target_stays_in_range(self):
        rng = random.Random(1)
        for _ in range(50):
            self.assertTrue(1 <= generate_target("expert", rng=rng) <= 1000)


class TestClosenessScaled(unittest.TestCase):
    def test_wide_range_widens_the_bands(self):
        self.assertEqual(closeness(450, 500, range_size=1000), "very close")
        self.assertEqual(closeness(400, 500, range_size=1000), "close")

    def test_default_bands_are_unchanged(self):
        self.assertEqual(closeness(45, 50), "very close")
        self.assertEqual(closeness(34, 50), "far")


if __name__ == "__main__":
    unittest.main()
