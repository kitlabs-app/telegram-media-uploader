import os
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from tg_media_uploader.scanner import date_from_name, file_date, in_scope, list_video_files


class ScannerTests(unittest.TestCase):
    def test_extracts_date_from_timestamped_filename(self):
        parsed = date_from_name("直播回放-2026-03-20_08-30-15.mp4")
        self.assertEqual(parsed, date(2026, 3, 20))

    def test_prefers_filename_date_when_name_first(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "demo-2026-03-19.mp4"
            path.write_text("x", encoding="utf-8")
            os.utime(path, (0, 0))

            parsed, origin = file_date(path, "name_first")

        self.assertEqual(parsed, date(2026, 3, 19))
        self.assertEqual(origin, "name")

    def test_scope_filter_matches_before_today(self):
        self.assertTrue(in_scope(date(2026, 3, 18), "before_today", date(2026, 3, 20)))
        self.assertFalse(in_scope(date(2026, 3, 20), "before_today", date(2026, 3, 20)))

    def test_lists_only_matching_extensions(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            Path(temp_dir, "a.mp4").write_text("a", encoding="utf-8")
            Path(temp_dir, "b.txt").write_text("b", encoding="utf-8")
            Path(temp_dir, "c.MKV").write_text("c", encoding="utf-8")

            files = list_video_files(temp_dir, [".mp4", ".mkv"])

        self.assertEqual([Path(path).name for path in files], ["a.mp4", "c.MKV"])


if __name__ == "__main__":
    unittest.main()
