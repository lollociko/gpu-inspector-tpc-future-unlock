import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

import gpu_cli
import gpu_inspector
from console_style import render_summary


class ConsoleStyleTests(unittest.TestCase):
    def test_styled_console_preserves_real_counts_and_conditional_percentage(self):
        text=render_summary(gpu_inspector.demo_report(),"it",color=True)
        for value in ("GPU INSPECTOR","TPC FUTURE UNLOCK","lollociko","6.144","256","4,17%"):
            self.assertIn(value,text)
        self.assertIn("\x1b[92m",text)
        self.assertIn("\x1b[91m",text)
        self.assertIn("fossero funzionanti e riattivabili",text)

    def test_plain_summary_has_no_terminal_escape_sequences(self):
        text=render_summary(gpu_inspector.demo_report(),"en",plain=True,color=False)
        self.assertNotIn("\x1b",text)
        self.assertIn("6,144",text)

    def test_json_stays_machine_readable_even_when_color_is_forced(self):
        output=io.StringIO()
        with contextlib.redirect_stdout(output):
            status=gpu_cli.main(["--demo","--json","--color","always"])
        self.assertEqual(status,0)
        report=json.loads(output.getvalue())
        self.assertEqual(report["configuration"]["cuda_cores"]["active"],6144)
        self.assertNotIn("\x1b",output.getvalue())

    def test_single_dash_help_alias_lists_real_commands_without_a_gpu_read(self):
        output=io.StringIO()
        with contextlib.redirect_stdout(output), self.assertRaises(SystemExit) as result:
            gpu_cli.main(["-help"])
        self.assertEqual(result.exception.code,0)
        for option in ("--summary","--test","--report","--install","--json","--color"):
            self.assertIn(option,output.getvalue())

    @unittest.skipUnless(sys.platform == "win32", "Windows legacy-codepage regression")
    def test_cli_writes_localized_utf8_through_a_legacy_windows_pipe(self):
        source = Path(gpu_cli.__file__)
        env = dict(os.environ, PYTHONIOENCODING="cp1252:strict", PYTHONUTF8="0")
        for arguments, expected in (
            (["--languages"], "繁體中文"),
            (["--demo", "--summary", "--lang", "zh-Hant"], "已啟用 CUDA 核心"),
        ):
            with self.subTest(arguments=arguments):
                result = subprocess.run(
                    [sys.executable, str(source), *arguments], capture_output=True,
                    env=env, timeout=15, check=True,
                )
                self.assertIn(expected, result.stdout.decode("utf-8"))


if __name__=="__main__":
    unittest.main()
