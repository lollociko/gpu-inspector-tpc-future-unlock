import contextlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import gpu_cli
import gpu_desktop
import install_cli


class EditionTests(unittest.TestCase):
    def test_console_defaults_to_real_summary_and_disallows_gui(self):
        with patch.object(gpu_cli, "engine_main", return_value=0) as engine:
            self.assertEqual(gpu_cli.main([]), 0)
            self.assertEqual(engine.call_args.args[0], ["--summary"])
            self.assertFalse(engine.call_args.kwargs["allow_gui"])
            self.assertTrue(callable(engine.call_args.kwargs["summary_renderer"]))

    def test_console_json_flags_are_preserved(self):
        with patch.object(gpu_cli, "engine_main", return_value=0) as engine:
            gpu_cli.main(["--json", "--gpu", "1"])
            self.assertEqual(engine.call_args.args[0], ["--json", "--gpu", "1"])
            self.assertFalse(engine.call_args.kwargs["allow_gui"])

    def test_desktop_has_its_own_graphical_entry(self):
        with patch.object(gpu_desktop, "run_gui", return_value=0) as gui:
            self.assertEqual(gpu_desktop.main(["--lang", "it"]), 0)
            gui.assert_called_once_with("it")

    def test_source_cannot_install_the_python_interpreter_as_the_program(self):
        with self.assertRaises(RuntimeError):
            install_cli.install(dry_run=True)

    def test_install_plan_only_targets_its_own_current_user_program_folder(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            executable = root / "example.exe"
            executable.write_bytes(b"unit-test-artifact")
            plan = install_cli.installation_plan(executable, root / "appdata")
            self.assertEqual(plan["target"].relative_to(root / "appdata").parts[:3], ("Programs", "GPUInspector", "versions"))
            self.assertEqual(plan["target"].name, "gpu-inspector.exe")
            self.assertEqual(plan["bin"], root / "appdata" / "Programs" / "GPUInspector" / "bin")


if __name__ == "__main__":
    unittest.main()
