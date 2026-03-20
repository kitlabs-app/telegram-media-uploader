import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from tg_media_uploader.naming import build_caption, extract_prefix_for_tag, normalize_tags


class NamingTests(unittest.TestCase):
    def test_normalize_tags_adds_hashes_and_deduplicates(self):
        tags = normalize_tags("bilibili demo #demo")
        self.assertEqual(tags, ("#bilibili", "#demo"))

    def test_extract_prefix_for_tag(self):
        prefix = extract_prefix_for_tag("主播A-2026-03-20 12_00_00.mp4")
        self.assertEqual(prefix, "主播A")

    def test_build_caption_uses_template_and_truncates(self):
        caption = build_caption(
            filename="demo.mp4",
            tags=("#bilibili", "#demo"),
            template="{filename}\n{tags}\n" + ("x" * 1200),
        )

        self.assertTrue(caption.startswith("demo.mp4\n#bilibili #demo"))
        self.assertLessEqual(len(caption), 1000)


if __name__ == "__main__":
    unittest.main()
