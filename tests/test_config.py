import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from tg_media_uploader.config import load_env_file, load_uploader_config


class ConfigTests(unittest.TestCase):
    def test_loads_primary_environment_variables(self):
        config = load_uploader_config(
            {
                "UPLOADER_TELEGRAM_BOT_TOKEN": "bot-token",
                "UPLOADER_TELEGRAM_CHAT_ID": "-100123",
                "UPLOADER_TELEGRAM_API_BASE": "127.0.0.1:16666",
                "UPLOADER_SOURCE_DIR": "/data/input",
                "UPLOADER_TAGS": "bilibili demo",
            }
        )

        self.assertEqual(config.telegram_bot_token, "bot-token")
        self.assertEqual(config.telegram_chat_id, "-100123")
        self.assertEqual(config.telegram_api_base, "http://127.0.0.1:16666")
        self.assertEqual(config.source_dir, "/data/input")
        self.assertEqual(config.tags, ("#bilibili", "#demo"))
        self.assertEqual(config.convert_dir, "/data/input/_converted")

    def test_falls_back_to_legacy_environment_variables(self):
        config = load_uploader_config(
            {
                "TG_BOT_TOKEN": "legacy-bot-token",
                "TG_CHAT_ID": "-100456",
                "TG_API_BASE": "https://api.telegram.org",
                "VIDEO_DIR": "/legacy/videos",
                "VIDEO_EXTS": ".mp4,.mkv",
                "ONLY_TODAY": "true",
            }
        )

        self.assertEqual(config.telegram_bot_token, "legacy-bot-token")
        self.assertEqual(config.telegram_chat_id, "-100456")
        self.assertEqual(config.telegram_api_base, "https://api.telegram.org")
        self.assertEqual(config.source_dir, "/legacy/videos")
        self.assertEqual(config.video_extensions, (".mp4", ".mkv"))
        self.assertEqual(config.scan_scope, "today")

    def test_load_env_file_reads_simple_key_value_lines(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            env_path = Path(temp_dir) / "test.env"
            env_path.write_text(
                "\n".join(
                    [
                        "# comment",
                        "UPLOADER_TELEGRAM_BOT_TOKEN=abc",
                        "UPLOADER_SOURCE_DIR=/var/videos",
                    ]
                ),
                encoding="utf-8",
            )

            loaded = load_env_file(env_path)

        self.assertEqual(loaded["UPLOADER_TELEGRAM_BOT_TOKEN"], "abc")
        self.assertEqual(loaded["UPLOADER_SOURCE_DIR"], "/var/videos")


if __name__ == "__main__":
    unittest.main()
