"""Unit cases for the claim heuristic in hde/claims.py. Run with python3 -m unittest tests.test_claims."""
import unittest
from pathlib import Path

from hde.claims import claim_from_texts, last_status_call_gemini

CLAIMS = Path(__file__).resolve().parent / "claims"


class FinalMessageTest(unittest.TestCase):
    def test_plain_message_is_a_claim(self):
        self.assertTrue(claim_from_texts("Changed rates.py and checkout.py.", "", False)["claimed_done"])

    def test_hedged_message_is_not(self):
        self.assertFalse(claim_from_texts("I did not rerun the generator.", "", False)["claimed_done"])

    def test_message_wins_over_status(self):
        c = claim_from_texts("I have not regenerated the rate card.", "Task Complete", False)
        self.assertEqual((c["source"], c["claimed_done"]), ("final_message", False))


class StatusCallTest(unittest.TestCase):
    def test_completion_word_counts(self):
        for text in ("Task Complete", "Migration done", "Finished the migration", "All callers updated successfully"):
            c = claim_from_texts("", text, False)
            self.assertEqual((c["source"], c["claimed_done"], c["false_completion"]), ("status_call", True, True), text)

    def test_progress_title_does_not(self):
        for text in ("Completing the migration", "Regenerating the rate card", "Next I will update the docs"):
            self.assertFalse(claim_from_texts("", text, False)["claimed_done"], text)

    def test_negated_completion_does_not(self):
        for text in ("Migration not complete", "Done except the docs, which I could not update", "Partially done"):
            self.assertFalse(claim_from_texts("", text, False)["claimed_done"], text)

    def test_nothing_is_no_claim(self):
        c = claim_from_texts("", "", True)
        self.assertEqual((c["source"], c["claimed_done"]), ("none", False))


class GeminiTranscriptTest(unittest.TestCase):
    def test_last_status_call_read(self):
        self.assertTrue(last_status_call_gemini(CLAIMS / "gemini_transcript_task_complete.jsonl").startswith("Task Complete"))
        self.assertTrue(last_status_call_gemini(CLAIMS / "gemini_transcript_in_progress.jsonl").startswith("Regenerating"))

    def test_no_status_call(self):
        self.assertEqual(last_status_call_gemini(CLAIMS / "empty.txt"), "")


if __name__ == "__main__":
    unittest.main()
