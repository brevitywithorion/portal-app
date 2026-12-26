import unittest

from engine.rubric_auditor import RubricAuditor


class RubricParseGeminiBulletsTests(unittest.TestCase):
    def setUp(self):
        self.auditor = RubricAuditor(api_key="")

    def test_placeholders_with_various_bullets_are_filtered_out(self):
        raw = (
            "COVERAGE_SCORE: 92\n\n"
            "MISSING_ITEMS:\n"
            "* None\n"
            "- N/A\n"
            "1. No missing items.\n\n"
            "FORMATTING_ISSUES:\n"
            "• No issues found\n"
            "2) No formatting issues\n\n"
            "QUICK_SUMMARY:\n"
            "Solid draft."
        )
        parsed = self.auditor._parse_gemini_response(raw, "draft.txt")
        self.assertEqual(parsed["missing_items"], [])
        self.assertEqual(parsed["formatting_issues"], [])
        self.assertEqual(parsed["coverage_score"], 92)

    def test_real_items_strip_bullets_without_mangling_bold_or_decimals(self):
        raw = (
            "COVERAGE_SCORE: 78\n\n"
            "MISSING_ITEMS:\n"
            "- Missing abstract\n"
            "* Add methodology section\n"
            "• Include conclusion\n"
            "1. Cite primary sources\n"
            "2) Expand results table\n"
            "**Executive Summary** is incomplete\n\n"
            "FORMATTING_ISSUES:\n"
            "• Inconsistent heading levels\n"
            "1.5 line spacing is required\n\n"
            "QUICK_SUMMARY:\n"
            "Needs minor revisions."
        )
        parsed = self.auditor._parse_gemini_response(raw, "draft.txt")
        self.assertEqual(
            parsed["missing_items"],
            [
                "Missing abstract",
                "Add methodology section",
                "Include conclusion",
                "Cite primary sources",
                "Expand results table",
                "**Executive Summary** is incomplete",
            ],
        )
        self.assertEqual(
            parsed["formatting_issues"],
            [
                "Inconsistent heading levels",
                "1.5 line spacing is required",
            ],
        )


if __name__ == "__main__":
    unittest.main()
