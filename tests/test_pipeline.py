"""Tests that run from the repository alone: no API key, no raw source files."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))

import build_site  # noqa: E402
from normalize import normalize  # noqa: E402
from reuse import containment, load, tokens  # noqa: E402


class Tokens(unittest.TestCase):
    def test_lowercases_and_drops_numbering(self):
        self.assertEqual(tokens("(a) The Teacher (1) shall NOT 12"), ["the", "teacher", "shall", "not"])

    def test_rejoins_line_break_hyphenation(self):
        self.assertEqual(tokens("psycho-\n  logical distress"), ["psychological", "distress"])

    def test_keeps_possessives(self):
        self.assertEqual(tokens("the individual’s race"), ["the", "individual's", "race"])


class Normalize(unittest.TestCase):
    def test_protected_class_lists_collapse(self):
        a = normalize(tokens("on account of his or her race or sex"))
        b = normalize(tokens("on account of the individual's race, color, sex, or national origin"))
        self.assertEqual(a, b)


class Containment(unittest.TestCase):
    def test_identical_text_is_100(self):
        t = tokens("one two three four five six seven")
        self.assertEqual(containment(t, t), 100)

    def test_unrelated_text_is_0(self):
        self.assertEqual(containment(tokens("one two three four five six"), tokens("a b c d e f g")), 0)

    def test_asymmetric(self):
        origin = tokens("one two three four five six")
        longer = tokens("x y z one two three four five six p q r s")
        self.assertEqual(containment(origin, longer), 100)
        self.assertLess(containment(longer, origin), 100)


class OrderQuotations(unittest.TestCase):
    """Every passage the site attributes to the executive order is in the order's text."""

    def test_order_passages_appear_in_eo(self):
        eo = normalize(load("data/origins/text")["eo13950"])
        quotes = [q for a, b, q in build_site.LINKS if "eo13950" in (a[1], b[1])]
        quotes += [c[4] for c in build_site.CLAUSE if c[3] == "eo13950"]
        self.assertTrue(quotes)
        for q in quotes:
            with self.subTest(q=q):
                self.assertTrue(build_site.contains(eo, normalize(tokens(q))))


class MissingInputs(unittest.TestCase):
    def test_reports_inputs_not_in_repo(self):
        missing = build_site.missing_inputs()
        if not missing:
            self.skipTest("full source data present")
        self.assertIn("data/versions/raw/TX_HB3979_I.htm", missing)


if __name__ == "__main__":
    unittest.main()
