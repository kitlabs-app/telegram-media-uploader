import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from tg_media_uploader.ffmpeg_ops import estimate_segment_seconds, mb_to_bytes
from tg_media_uploader.telegram_api import ascii_fallback, rfc5987_filename_star


class RuntimeHelperTests(unittest.TestCase):
    def test_mb_to_bytes_uses_decimal_megabytes(self):
        self.assertEqual(mb_to_bytes(2), 2_000_000)

    def test_estimate_segment_seconds_uses_bitrate_when_available(self):
        self.assertGreater(
            estimate_segment_seconds(bit_rate=8_000_000, max_bytes=2_000_000, fallback_seconds=1800),
            1,
        )

    def test_ascii_fallback_replaces_non_ascii_characters(self):
        self.assertEqual(ascii_fallback("主播A.mp4"), "__A.mp4")

    def test_rfc5987_filename_star_uses_utf8_prefix(self):
        self.assertTrue(rfc5987_filename_star("视频.mp4").startswith("UTF-8''"))


if __name__ == "__main__":
    unittest.main()
