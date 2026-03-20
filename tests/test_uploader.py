import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from tg_media_uploader.config import load_uploader_config
from tg_media_uploader.models import FileCandidate
from tg_media_uploader.uploader import prepare_upload


class UploaderPlanningTests(unittest.TestCase):
    def test_prepare_upload_uses_source_file_when_no_conversion(self):
        config = load_uploader_config(
            {
                "UPLOADER_TELEGRAM_BOT_TOKEN": "bot",
                "UPLOADER_TELEGRAM_CHAT_ID": "chat",
                "UPLOADER_SOURCE_DIR": "/videos",
            }
        )

        candidate = FileCandidate(
            path="/videos/demo.mkv",
            file_date=date(2026, 3, 20),
            date_source="name",
        )
        plan = prepare_upload(candidate, config)

        self.assertEqual(plan.upload_name, "demo.mkv")
        self.assertEqual(len(plan.jobs), 1)
        self.assertFalse(plan.jobs[0].is_mp4)

    def test_prepare_upload_uses_converted_target_when_enabled(self):
        config = load_uploader_config(
            {
                "UPLOADER_TELEGRAM_BOT_TOKEN": "bot",
                "UPLOADER_TELEGRAM_CHAT_ID": "chat",
                "UPLOADER_SOURCE_DIR": "/videos",
                "UPLOADER_CONVERT_TO_MP4": "true",
            }
        )

        candidate = FileCandidate(
            path="/videos/demo.mkv",
            file_date=date(2026, 3, 20),
            date_source="name",
        )
        plan = prepare_upload(candidate, config, converted_path="/videos/_converted/demo.mp4")

        self.assertEqual(plan.upload_path, "/videos/_converted/demo.mp4")
        self.assertEqual(plan.upload_name, "demo.mp4")
        self.assertTrue(plan.jobs[0].is_mp4)

    def test_prepare_upload_splits_large_mp4_jobs(self):
        config = load_uploader_config(
            {
                "UPLOADER_TELEGRAM_BOT_TOKEN": "bot",
                "UPLOADER_TELEGRAM_CHAT_ID": "chat",
                "UPLOADER_SOURCE_DIR": "/videos",
                "UPLOADER_MAX_UPLOAD_MB": "1",
            }
        )

        candidate = FileCandidate(
            path="/videos/demo.mp4",
            file_date=date(2026, 3, 20),
            date_source="name",
        )

        with tempfile.TemporaryDirectory() as temp_dir:
            mp4_path = Path(temp_dir) / "demo.mp4"
            mp4_path.write_bytes(b"x" * 1_500_000)

            plan = prepare_upload(
                FileCandidate(path=str(mp4_path), file_date=candidate.file_date, date_source="name"),
                config,
                split_func=lambda *_args, **_kwargs: [
                    str(Path(temp_dir) / "demo.part001.mp4"),
                    str(Path(temp_dir) / "demo.part002.mp4"),
                ],
            )

        self.assertEqual([Path(job.file_path).name for job in plan.jobs], ["demo.part001.mp4", "demo.part002.mp4"])
        self.assertTrue(all(job.is_mp4 for job in plan.jobs))


if __name__ == "__main__":
    unittest.main()
