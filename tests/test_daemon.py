import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from tg_media_uploader.daemon import compute_sleep_seconds


class DaemonTests(unittest.TestCase):
    def test_after_finish_mode_uses_interval(self):
        self.assertEqual(
            compute_sleep_seconds(
                sleep_mode="after_finish",
                interval=600,
                min_sleep=10,
                loop_started_at=100.0,
                now=140.0,
            ),
            600,
        )

    def test_fixed_start_mode_respects_min_sleep(self):
        self.assertEqual(
            compute_sleep_seconds(
                sleep_mode="fixed_start",
                interval=60,
                min_sleep=10,
                loop_started_at=100.0,
                now=155.0,
            ),
            10,
        )


if __name__ == "__main__":
    unittest.main()
