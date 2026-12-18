import pathlib
import re
import unittest


LANDING_HTML = (
    pathlib.Path(__file__).resolve().parents[1] / "landing" / "index.html"
)


class TestLandingOfferConsistency(unittest.TestCase):
    def setUp(self):
        self.html = LANDING_HTML.read_text(encoding="utf-8")

    def test_checkout_uses_live_gumroad_url_without_placeholders(self):
        self.assertIn(
            'href="https://omnitender.gumroad.com/l/private-scribe?wanted=true"',
            self.html,
        )
        self.assertNotIn("PLACEHOLDER", self.html)
        self.assertNotIn("buy.stripe.com/PLACEHOLDER", self.html)

    def test_landing_does_not_market_basic_checkout_as_pro_or_lifetime_updates(self):
        forbidden_phrases = [
            "Pro Desktop",
            "Get Pro ($29)",
            "Buy Pro Lifetime ($29)",
            "Lifetime Updates",
            "Privacy Scribe Pro Desktop",
        ]
        for phrase in forbidden_phrases:
            self.assertNotIn(phrase, self.html)

        self.assertIsNotNone(
            re.search(r"Get Basic \(\$29\)", self.html),
            "Navigation CTA should identify the Basic $29 offer",
        )
        self.assertIsNotNone(
            re.search(r"Buy Basic Windows \(\$29\)", self.html),
            "Hero CTA should identify the Basic Windows $29 offer",
        )


if __name__ == "__main__":
    unittest.main()
