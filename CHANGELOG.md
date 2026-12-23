# Changelog

## Unreleased

- Added an expert difficulty, 1 to 1000 with twelve guesses.
- Added a win rating and range-scaled closeness hints.
- A repeated guess no longer uses an attempt.
- Best scores are now saved atomically, and a --version flag was added.

- Added a --attempts option to set the guess limit per game.
- Added a --scores option to print the saved best scores and exit.
- Added a --reverse mode where the computer guesses your number with binary search.
- Fixed record_best_score accepting scores for unknown difficulties.
- Fixed play failing with a bare KeyError for an unknown difficulty.
