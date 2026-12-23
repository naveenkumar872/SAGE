import unittest

from latex_steps import latex_to_sympy_str
from validation_engine import compute_correct_answer, enforce_card_checks, generate_solution_steps, validate_steps


PROBLEM = "Find the probability of drawing a king from a standard deck of 52 cards."


class CardProbabilityTest(unittest.TestCase):
    def grade(self, *steps):
        return validate_steps([latex_to_sympy_str(step) for step in steps], PROBLEM, "stats")

    def test_correct_fraction_does_not_excuse_wrong_counts(self):
        result = self.grade("n(a) = 12", "n(s)=67", "p(a)=4/52")
        self.assertEqual(result["verdict"], "Incorrect")
        self.assertEqual([step["valid"] for step in result["steps"]], [False, False, True])
        self.assertIn("4 kings", result["steps"][0]["error"])
        self.assertIn("52 cards", result["steps"][1]["error"])

    def test_checks_each_count_independently(self):
        for wrong in ("n(A)=5", "n(A)=40", "n(S)=520", "Favourable outcomes = 12",
                      "Total outcomes = 67", "n(A)=4, n(S)=67", r"n\left(A\right)=12",
                      "12 kings", "67 cards", "n(A)=12 kings", "n(S)=67 cards"):
            with self.subTest(wrong=wrong):
                result = self.grade(wrong, r"P(A)=\frac{1}{13}")
                self.assertEqual(result["verdict"], "Incorrect")
                self.assertFalse(result["steps"][0]["valid"])
                self.assertTrue(result["steps"][1]["valid"])

    def test_checks_every_fraction(self):
        for wrong in ("P(A)=14/52", "P(A)=4/520", "P(A)=4/52=1/130",
                      "P(A)=12/67=4/52", "P(A)=4/0"):
            with self.subTest(wrong=wrong):
                result = self.grade("n(A)=4", "n(S)=52", wrong, "1/13")
                self.assertEqual(result["verdict"], "Incorrect")
                self.assertFalse(result["steps"][2]["valid"])

    def test_correct_work_with_editor_notation(self):
        result = self.grade(r"n\left(S\right)=52", r"n\left(A\right)=4",
                            r"P(A)=\frac{n(A)}{n(S)}", r"P(A)=\frac{4}{52}=\frac{1}{13}")
        self.assertEqual(result["verdict"], "Correct")
        self.assertTrue(all(step["valid"] for step in result["steps"]))

    def test_worked_solution_and_contradictory_prose(self):
        lines = [row["detail"] for row in generate_solution_steps(PROBLEM, "stats")]
        self.assertEqual(self.grade(*lines)["verdict"], "Correct")
        lines[1] = lines[1].replace("n(A) = 4", "n(A) = 12")
        self.assertFalse(self.grade(*lines)["steps"][1]["valid"])

    def test_equivalent_probabilities(self):
        for answer in ("4/52", "1/13", "2/26", "0.0769", "0.077"):
            with self.subTest(answer=answer):
                self.assertEqual(self.grade("P(A)=" + answer)["verdict"], "Correct")

    def test_setup_alone_is_incomplete(self):
        self.assertEqual(self.grade("n(S)=52", "n(A)=4", "P(A)=n(A)/n(S)")["verdict"], "Incomplete")

    def test_ai_cannot_replace_wrong_counts_with_correct_ones(self):
        result = {
            "verdict": "Correct",
            "steps": [{"expression": line, "valid": True, "feedback": "Correct"}
                      for line in ("n(A)=4", "n(S)=52", "P(A)=4/52")],
        }
        submitted = ["n(A)=12", "n(S)=67", "P(A)=4/52"]
        enforce_card_checks(result, PROBLEM, submitted)
        self.assertEqual(result["verdict"], "Incorrect")
        self.assertEqual([row["valid"] for row in result["steps"]], [False, False, True])
        self.assertEqual([row["expression"] for row in result["steps"]], submitted)
        self.assertIsNone(result["steps"][0]["feedback"])

    def test_rank_checks_match_the_reference_answer(self):
        for rank in ("king", "queen", "jack", "ace"):
            with self.subTest(rank=rank):
                problem = f"A card is drawn from a standard deck. Find the probability of drawing {rank}s."
                self.assertEqual(compute_correct_answer(problem, "stats"), "1/13")
                result = validate_steps(["n(S)=52", "n(A)=4", f"P({rank})=1/13"], problem, "stats")
                self.assertEqual(result["verdict"], "Correct")

    def test_other_card_events_do_not_use_the_single_rank_answer(self):
        for event in ("a red king", "a king or queen", "two kings"):
            with self.subTest(event=event):
                self.assertIsNone(compute_correct_answer(PROBLEM.replace("a king", event), "stats"))
