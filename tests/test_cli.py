import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from tg_media_uploader.cli import build_parser, main


class CliTests(unittest.TestCase):
    def test_parser_exposes_expected_subcommands(self):
        parser = build_parser()
        subparsers_action = next(
            action for action in parser._actions if getattr(action, "choices", None)
        )

        self.assertEqual(
            set(subparsers_action.choices.keys()),
            {"check", "run-once", "daemon"},
        )

    @patch("tg_media_uploader.cli.perform_check")
    @patch("tg_media_uploader.cli.load_uploader_config")
    def test_main_runs_check_command(self, load_uploader_config_mock, perform_check_mock):
        config = object()
        load_uploader_config_mock.return_value = config

        exit_code = main(["check", "--env-file", "/tmp/demo.env"])

        self.assertEqual(exit_code, 0)
        load_uploader_config_mock.assert_called_once_with(env=None, env_file="/tmp/demo.env")
        perform_check_mock.assert_called_once_with(config)


if __name__ == "__main__":
    unittest.main()
