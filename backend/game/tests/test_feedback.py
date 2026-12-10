from django.test import SimpleTestCase

from game.services.feedback import ABSENT, CORRECT, PRESENT, letter_states, score_guess

C, P, A = CORRECT, PRESENT, ABSENT


class ScoreGuessTests(SimpleTestCase):
    def test_exact_match(self):
        self.assertEqual(score_guess("BISON", "BISON"), [C] * 5)

    def test_nothing_matches(self):
        self.assertEqual(score_guess("QUAKY", "BISON"), [A] * 5)

    def test_misplaced_letters(self):
        self.assertEqual(score_guess("NOSIB", "BISON"), [P, P, C, P, P])

    def test_case_insensitive(self):
        self.assertEqual(score_guess("bison", "BISON"), [C] * 5)

    def test_extra_copy_of_letter_is_absent(self):
        # Only one L in PLANT: the green L claims it, the second L is gray.
        self.assertEqual(score_guess("LLAMA", "PLANT"), [A, C, C, A, A])

    def test_exact_copy_uses_up_the_only_e(self):
        # CRANE has one E. The last E is exact, so the first two E's are gray.
        self.assertEqual(score_guess("EERIE", "CRANE"), [A, A, P, A, C])

    def test_one_yellow_when_answer_has_one_copy(self):
        # SLATE has one E, claimed by GEESE's exact final E, so the earlier
        # E's are gray. The S is in SLATE but misplaced, so it is yellow.
        self.assertEqual(score_guess("GEESE", "SLATE"), [A, A, A, P, C])

    def test_green_takes_priority_over_earlier_yellow(self):
        # ABBEY vs BABES: second B is exact, first B should still be yellow.
        self.assertEqual(score_guess("BABES", "ABBEY"), [P, P, C, C, A])

    def test_length_mismatch_raises(self):
        with self.assertRaises(ValueError):
            score_guess("BIS", "BISON")


class LetterStatesTests(SimpleTestCase):
    def test_best_state_wins(self):
        states = letter_states([("NOSIB", score_guess("NOSIB", "BISON")), ("BISON", [C] * 5)])
        self.assertEqual(states["B"], C)

    def test_absent_letters_recorded(self):
        states = letter_states([("QUAKY", [A] * 5)])
        self.assertEqual(states["Q"], A)
