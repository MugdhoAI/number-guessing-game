"""
Tests for the CLI entry point in main.py: leaving the game mid-prompt
should exit cleanly, whether the player presses Ctrl+C or the input
stream simply ends (Ctrl+D, or piped stdin running out).

Run with:
    python -m unittest discover tests
"""

import io
import random
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from main import ask_play_again, get_valid_guess, load_best_scores, main, play, play_reverse, record_best_score


class TestAskPlayAgain(unittest.TestCase):

    def run_ask_play_again(self, answers):
        with mock.patch("builtins.input", side_effect=answers), \
                redirect_stdout(io.StringIO()):
            return ask_play_again()

    def test_yes_starts_another_round(self):
        self.assertTrue(self.run_ask_play_again(["y"]))

    def test_full_word_yes_is_accepted(self):
        self.assertTrue(self.run_ask_play_again(["YES"]))

    def test_no_ends_the_game(self):
        self.assertFalse(self.run_ask_play_again(["n"]))

    def test_invalid_answer_is_asked_again(self):
        self.assertTrue(self.run_ask_play_again(["maybe", "y"]))


class TestPlayAgainLoop(unittest.TestCase):

    def setUp(self):
        # Keep played games out of the real best_scores.json.
        self.tmpdir = tempfile.TemporaryDirectory()
        self.scores_file = Path(self.tmpdir.name) / "best_scores.json"
        self._patcher = mock.patch("main.SCORES_FILE", self.scores_file)
        self._patcher.start()

    def tearDown(self):
        self._patcher.stop()
        self.tmpdir.cleanup()

    def test_winning_then_declining_plays_once(self):
        # Target fixed at 42, so the first guess wins and "n" ends it.
        with mock.patch("sys.argv", ["main.py", "--difficulty", "easy"]), \
                mock.patch("main.generate_target", return_value=42), \
                mock.patch("builtins.input", side_effect=["42", "n"]), \
                redirect_stdout(io.StringIO()) as out:
            main()
        self.assertIn("Correct!", out.getvalue())
        self.assertIn("You got it in 1 attempt(s)", out.getvalue())

    def test_winning_then_accepting_plays_twice(self):
        # Two winning rounds: guess 42, say yes, guess 42 again, say no.
        with mock.patch("sys.argv", ["main.py", "--difficulty", "easy"]), \
                mock.patch("main.generate_target", return_value=42), \
                mock.patch("builtins.input", side_effect=["42", "y", "42", "n"]), \
                redirect_stdout(io.StringIO()) as out:
            main()
        self.assertEqual(out.getvalue().count("Correct!"), 2)


class TestPlay(unittest.TestCase):

    def setUp(self):
        # Keep played games out of the real best_scores.json.
        self.tmpdir = tempfile.TemporaryDirectory()
        self.scores_file = Path(self.tmpdir.name) / "best_scores.json"
        self._patcher = mock.patch("main.SCORES_FILE", self.scores_file)
        self._patcher.start()

    def tearDown(self):
        self._patcher.stop()
        self.tmpdir.cleanup()

    def run_play(self, target, answers, difficulty="medium", attempts=None):
        with mock.patch("main.generate_target", return_value=target), \
                mock.patch("builtins.input", side_effect=answers), \
                redirect_stdout(io.StringIO()) as out:
            play(difficulty, attempts=attempts)
        return out.getvalue()

    def test_winning_game_reports_attempts_and_records_best(self):
        output = self.run_play(42, ["10", "90", "42"])
        self.assertIn("Go higher, far.", output)
        self.assertIn("Go lower, far.", output)
        self.assertIn("Correct! The number was 42. You got it in 3 attempt(s).", output)
        self.assertIn("New best score for medium: 3 attempt(s).", output)
        self.assertIn("Rating: great.", output)
        self.assertEqual(load_best_scores(self.scores_file), {"medium": 3})

    def test_losing_game_reveals_the_target(self):
        guesses = ["1", "2", "3", "4", "5", "6", "7", "8"]
        output = self.run_play(42, guesses)
        self.assertIn("Out of attempts. The number was 42.", output)
        self.assertEqual(load_best_scores(self.scores_file), {})

    def test_winning_game_shows_existing_best_first(self):
        record_best_score("medium", 2, self.scores_file)
        output = self.run_play(42, ["42"])
        self.assertIn("Best score for medium: 2 attempt(s). Try to beat it!", output)
        self.assertIn("New best score for medium: 1 attempt(s).", output)

    def test_attempts_option_limits_the_game(self):
        output = self.run_play(42, ["1", "2"], difficulty="easy", attempts=2)
        self.assertIn("Out of attempts. The number was 42.", output)

    def test_attempts_option_allows_a_first_guess_win(self):
        output = self.run_play(42, ["42"], difficulty="medium", attempts=1)
        self.assertIn("You got it in 1 attempt(s).", output)

    def test_unknown_difficulty_raises_error(self):
        with self.assertRaises(ValueError):
            play("impossible")


class TestPlayResult(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.scores_file = Path(self.tmpdir.name) / "best_scores.json"

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_winning_game_returns_true(self):
        with mock.patch("main.generate_target", return_value=42), mock.patch("builtins.input", side_effect=["42"]), redirect_stdout(io.StringIO()):
            self.assertTrue(play("medium", scores_file=self.scores_file))

    def test_losing_game_returns_false(self):
        with mock.patch("main.generate_target", return_value=42), mock.patch("builtins.input", side_effect=["1"]), redirect_stdout(io.StringIO()):
            self.assertFalse(play("medium", scores_file=self.scores_file, attempts=1))


class TestDuplicateGuess(unittest.TestCase):
    def test_repeat_guess_does_not_use_an_attempt(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            scores = Path(tmpdir) / "best_scores.json"
            with mock.patch("main.generate_target", return_value=42), mock.patch("builtins.input", side_effect=["10", "10", "42"]), redirect_stdout(io.StringIO()) as out:
                self.assertTrue(play("medium", scores_file=scores, attempts=2))
            self.assertIn("You already guessed 10.", out.getvalue())
            self.assertIn("You got it in 2 attempt(s).", out.getvalue())


class TestAttemptsFlag(unittest.TestCase):

    def setUp(self):
        # Keep played games out of the real best_scores.json.
        self.tmpdir = tempfile.TemporaryDirectory()
        self.scores_file = Path(self.tmpdir.name) / "best_scores.json"
        self._patcher = mock.patch("main.SCORES_FILE", self.scores_file)
        self._patcher.start()

    def tearDown(self):
        self._patcher.stop()
        self.tmpdir.cleanup()

    def test_attempts_flag_reaches_the_game(self):
        with mock.patch("sys.argv", ["main.py", "--difficulty", "easy", "--attempts", "2"]), \
                mock.patch("main.generate_target", return_value=42), \
                mock.patch("builtins.input", side_effect=["1", "2", "n"]), \
                redirect_stdout(io.StringIO()) as out:
            main()
        self.assertIn("Out of attempts. The number was 42.", out.getvalue())

    def test_non_positive_attempts_is_rejected(self):
        with mock.patch("sys.argv", ["main.py", "--attempts", "0"]), \
                redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as ctx:
                main()
        self.assertEqual(ctx.exception.code, 2)


class TestShowBestScores(unittest.TestCase):

    def setUp(self):
        # Keep played games out of the real best_scores.json.
        self.tmpdir = tempfile.TemporaryDirectory()
        self.scores_file = Path(self.tmpdir.name) / "best_scores.json"
        self._patcher = mock.patch("main.SCORES_FILE", self.scores_file)
        self._patcher.start()

    def tearDown(self):
        self._patcher.stop()
        self.tmpdir.cleanup()

    def test_scores_flag_prints_saved_scores(self):
        record_best_score("easy", 3, self.scores_file)
        record_best_score("hard", 7, self.scores_file)
        with mock.patch("sys.argv", ["main.py", "--scores"]), \
                redirect_stdout(io.StringIO()) as out:
            main()
        self.assertIn("Best scores:", out.getvalue())
        self.assertIn("easy: 3 attempt(s)", out.getvalue())
        self.assertIn("hard: 7 attempt(s)", out.getvalue())

    def test_scores_flag_reports_when_nothing_is_saved(self):
        with mock.patch("sys.argv", ["main.py", "--scores"]), \
                redirect_stdout(io.StringIO()) as out:
            main()
        self.assertIn("No best scores yet.", out.getvalue())


class TestReverseMode(unittest.TestCase):

    def run_reverse(self, answers, difficulty="easy"):
        with mock.patch("builtins.input", side_effect=answers), \
                redirect_stdout(io.StringIO()) as out:
            play_reverse(difficulty)
        return out.getvalue()

    def test_first_guess_win(self):
        output = self.run_reverse(["c"])
        self.assertIn("Got it in 1 guess(es)! Your number was 25.", output)

    def test_binary_search_finds_the_number(self):
        # Number 42: 25 higher, 38 higher, 44 lower, 41 higher, 42 correct.
        output = self.run_reverse(["h", "h", "l", "h", "c"])
        self.assertIn("Got it in 5 guess(es)! Your number was 42.", output)

    def test_contradictory_answers_end_the_game(self):
        # Saying higher every time runs out of numbers at 50.
        output = self.run_reverse(["h", "h", "h", "h", "h", "h"])
        self.assertIn("contradict each other", output)

    def test_invalid_answer_is_asked_again(self):
        output = self.run_reverse(["maybe", "c"])
        self.assertIn("Please answer higher, lower, or correct", output)
        self.assertIn("Got it in 1 guess(es)!", output)

    def test_reverse_flag_plays_a_reverse_game(self):
        with mock.patch("sys.argv", ["main.py", "--difficulty", "easy", "--reverse"]), \
                mock.patch("builtins.input", side_effect=["c", "n"]), \
                redirect_stdout(io.StringIO()) as out:
            main()
        self.assertIn("Got it in 1 guess(es)!", out.getvalue())


class TestGetValidGuess(unittest.TestCase):

    def run_get_valid_guess(self, answers, low=1, high=100):
        with mock.patch("builtins.input", side_effect=answers), \
                redirect_stdout(io.StringIO()) as out:
            value = get_valid_guess(low, high)
        return value, out.getvalue()

    def test_non_numeric_input_is_asked_again(self):
        value, output = self.run_get_valid_guess(["abc", "42"])
        self.assertEqual(value, 42)
        self.assertIn("not a whole number", output)

    def test_out_of_range_input_is_asked_again(self):
        value, output = self.run_get_valid_guess(["0", "101", "42"])
        self.assertEqual(value, 42)
        self.assertEqual(output.count("Out of range"), 2)

    def test_blank_input_is_asked_again(self):
        value, _ = self.run_get_valid_guess(["   ", "7"])
        self.assertEqual(value, 7)

    def test_boundary_values_are_accepted(self):
        self.assertEqual(self.run_get_valid_guess(["1"])[0], 1)
        self.assertEqual(self.run_get_valid_guess(["100"])[0], 100)


class TestSeededGame(unittest.TestCase):

    def test_same_seed_gives_same_target(self):
        # The seeded target is known up front, so feed eight wrong
        # guesses and check the revealed number matches it.
        expected = random.Random(7).randint(1, 100)
        guesses = [n for n in range(1, 101) if n != expected][:8]
        inputs = [str(g) for g in guesses] + ["n"]
        with mock.patch("sys.argv", ["main.py", "--seed", "7"]), \
                mock.patch("builtins.input", side_effect=inputs), \
                redirect_stdout(io.StringIO()) as out:
            main()
        self.assertIn(f"The number was {expected}", out.getvalue())


class TestVersionFlag(unittest.TestCase):
    def test_version_flag_prints_version_and_exits(self):
        with mock.patch("sys.argv", ["main.py", "--version"]), redirect_stdout(io.StringIO()) as out:
            with self.assertRaises(SystemExit) as ctx:
                main()
        self.assertEqual(ctx.exception.code, 0)
        self.assertIn("1.1.0", out.getvalue())


class TestCleanExit(unittest.TestCase):

    def run_main_with_input_error(self, error):
        with mock.patch("sys.argv", ["main.py"]), \
                mock.patch("builtins.input", side_effect=error), \
                redirect_stdout(io.StringIO()):
            with self.assertRaises(SystemExit) as ctx:
                main()
        return ctx.exception.code

    def test_eof_from_input_exits_cleanly(self):
        # Regression test: EOFError used to escape main() and crash
        # with a traceback whenever stdin closed mid-game.
        self.assertEqual(self.run_main_with_input_error(EOFError), 0)

    def test_keyboard_interrupt_still_exits_cleanly(self):
        self.assertEqual(self.run_main_with_input_error(KeyboardInterrupt), 0)


if __name__ == "__main__":
    unittest.main()
