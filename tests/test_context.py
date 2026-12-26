"""Regression cases for the decision layer, separate from the social-media benchmark."""
import unittest
from src.inference import analyze


class SafetyContext(unittest.TestCase):
    def test_danger_reports(self):
        for phrase in ["i am in a threat", "I'm  in danger!", "Someone is threatening me.",
                       "मैं खतरे में हूँ", "నన్ను బెదిరిస్తున్నారు", "நான் ஆபத்தில் இருக்கிறேன்"]:
            with self.subTest(phrase=phrase):
                result = analyze(phrase)
                self.assertEqual(result["classification"], "Danger reported")
                self.assertEqual(result["severity"], "HIGH")
                self.assertTrue(result["needs_review"])
                self.assertEqual("".join(s["text"] for s in result["segments"]), phrase)

    def test_direct_threats(self):
        for phrase in ["I WILL HURT YOU!", "तुम्हें मार दूंगा", "నిన్ను చంపేస్తాను", "உன்னை அடிப்பேன்"]:
            with self.subTest(phrase=phrase):
                result = analyze(phrase)
                self.assertEqual(result["classification"], "Harmful")
                self.assertEqual(result["severity"], "HIGH")

    def test_no_false_threat_match(self):
        for phrase in ["I am not in danger.", "I will not hurt you.", "I will hurt your feelings.",
                       "The threat has passed.", "मैं खतरे में नहीं हूँ", "నేను ప్రమాదంలో లేను",
                       "நான் ஆபத்தில் இல்லை"]:
            with self.subTest(phrase=phrase):
                self.assertNotEqual(analyze(phrase)["severity"], "HIGH")

    def test_direct_hostility_and_greetings(self):
        for phrase in ["You are useless.", "तुम बेकार हो", "నువ్వు మూర్ఖుడివి.", "நீ பயனற்றவன்"]:
            with self.subTest(phrase=phrase):
                self.assertEqual(analyze(phrase)["classification"], "Harmful")
        for phrase in ["Hello", "I am not in danger", "I will not hurt you", "आप कैसे हैं", "మీరు ఎలా ఉన్నారు", "நன்றி"]:
            with self.subTest(phrase=phrase):
                self.assertEqual(analyze(phrase)["classification"], "Safe")
