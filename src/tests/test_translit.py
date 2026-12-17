"""Unit tests for app/translit.py. No API calls.  Run from src/:  python -m unittest tests.test_translit"""
import sys, pathlib, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from app import translit as T

class EnglishUnchanged(unittest.TestCase):
    def test_english_queries(self):
        for q in ["phone charger", "rubber band", "tomato ketchup", "cold drink", "mobile recharge", "hair oil",
                  "the honey", "long cable", "pan masala", "jute bag", "cement", "pencil rubber", "motorcycle",
                  "bath soap", "laundry detergent", "ghee", "tea", "me to the shop", "he is in", "toast rusk"]:
            self.assertEqual(T.transliterate(q), q, q)
            self.assertIsNone(T.variant(q), q)

    def test_stoplist_never_converts(self):
        for w in ["the", "to", "me", "hai", "he", "pan", "oil"]:
            self.assertFalse(T.convertible(w), w)

    def test_unknown_left_alone(self):
        self.assertEqual(T.transliterate("xyzzy qwerty"), "xyzzy qwerty")

    def test_particles_alone_do_not_convert(self):
        self.assertIsNone(T.variant("phone ka charger"))

class HinglishMapped(unittest.TestCase):
    CASES = {
        "shahad": "शहद", "shehad": "शहद", "sabun": "साबुन", "chappal": "चप्पल", "laung": "लौंग",
        "agarbati": "अगरबत्ती", "namak": "नमक", "chawal": "चावल", "chaawal": "चावल", "aata": "आटा",
        "nahane ka sabun": "नहाने का साबुन", "sarson ka tel": "सरसों का तेल", "haldi powder": "हल्दी powder",
        "basmati chawal": "basmati चावल", "jhadu": "झाड़ू", "cheeni": "चीनी",
    }
    def test_mapping(self):
        for q, want in self.CASES.items():
            self.assertEqual(T.transliterate(q), want, q)

    def test_case_insensitive_and_spacing_kept(self):
        self.assertEqual(T.transliterate("Shahad  ka packet"), "शहद  का packet")

    def test_deterministic(self):
        self.assertEqual(T.transliterate("desi ghee namak"), T.transliterate("desi ghee namak"))

if __name__ == "__main__":
    unittest.main()
