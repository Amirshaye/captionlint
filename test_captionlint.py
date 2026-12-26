import unittest
from captionlint import Cue, parse_srt, audit, visible_length

class CaptionLintTests(unittest.TestCase):
    def test_persian_and_bom(self):
        cues, errors = parse_srt("\ufeff1\r\n00:00:01,000 --> 00:00:03,000\r\nسلام دنیا\r\n")
        self.assertFalse(errors)
        self.assertEqual(cues[0].start, 1000)
        self.assertFalse(audit(cues))
    def test_overlap(self):
        cues = [Cue(1, 0, 2000, ("Hello",)), Cue(2, 1000, 3000, ("World",))]
        self.assertIn("OVERLAP", {x.code for x in audit(cues)})
    def test_nested_overlap(self):
        cues = [Cue(1, 0, 10000, ("a",)), Cue(2, 1000, 2000, ("b",)), Cue(3, 3000, 4000, ("c",))]
        self.assertEqual([f.cue for f in audit(cues) if f.code == "OVERLAP"], [2, 3])
    def test_invalid_timestamp(self):
        self.assertEqual(parse_srt("1\n00:99:00,000 --> 00:00:02,000\nHi")[1][0].code, "INVALID_TIMESTAMP")
    def test_formatting_and_zwnj(self):
        self.assertEqual(visible_length("<i>می‌روم</i>"), 5)
    def test_speed_and_length(self):
        codes = {x.code for x in audit([Cue(1, 0, 500, ("0123456789",))], max_line=4, max_cps=10)}
        self.assertTrue({"SHORT_DURATION", "LONG_LINE", "FAST_READING"} <= codes)
    def test_empty(self):
        self.assertEqual(parse_srt("")[1][0].code, "EMPTY_FILE")
    def test_duplicate_order_and_duration(self):
        cues = [Cue(1, 3000, 4000, ("a",)), Cue(1, 2000, 1000, ("",))]
        self.assertTrue({"DUPLICATE_INDEX", "OUT_OF_ORDER", "INVALID_DURATION", "EMPTY_CUE"} <= {x.code for x in audit(cues)})
