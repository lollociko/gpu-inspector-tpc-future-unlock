import json
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch

import gpu_inspector as app


def observation(**changes):
    values = dict(index=0, name="NVIDIA GeForce RTX 5070", active_sms=48,
                  active_cuda_cores=6144, pci_device_id=0x2F04, compute_capability="12.0")
    values.update(changes)
    return app.Observation(**values)


class EvidenceTests(unittest.TestCase):
    def test_recognized_profile_counts_and_unknowns(self):
        report = app.build_report(observation())
        self.assertEqual(report["configuration"]["sm"], {"active": 48, "documented_total": 50, "not_enabled": 2})
        self.assertEqual(report["configuration"]["cuda_cores"]["not_enabled"], 256)
        self.assertAlmostEqual(report["potential"]["additional_core_percentage"], 256 / 6144 * 100, places=4)
        self.assertIsNone(report["potential"]["performance_gain_percentage"])
        self.assertTrue(all(value is None for value in report["unknown"].values()))
        self.assertIsNone(report["topology"]["off_positions"])
        self.assertFalse(report["activation"]["available"])

    def test_product_name_alone_does_not_identify_chip(self):
        for pci in (None, 0x2C02, 0x2F18):
            with self.subTest(pci=pci):
                report = app.build_report(observation(pci_device_id=pci))
                self.assertIsNone(report["configuration"]["sm"]["documented_total"])
                self.assertIsNone(report["configuration"]["cuda_cores"]["not_enabled"])

    def test_other_names_and_compute_capabilities_fail_closed(self):
        for change in ({"name": "NVIDIA GeForce RTX 5070 Ti"}, {"name": "NVIDIA GeForce RTX 5070 Laptop GPU"}, {"compute_capability": "8.9"}):
            with self.subTest(change=change):
                report = app.build_report(observation(**change))
                self.assertFalse(report["configuration"]["comparison_valid"])

    def test_nvml_unavailable_is_explicitly_a_calculation(self):
        report = app.build_report(observation(active_cuda_cores=None))
        self.assertEqual(report["configuration"]["cuda_cores"]["active"], 6144)
        self.assertEqual(report["evidence"]["active_cuda_cores"], "calculated_from_sms")
        report = app.build_report(observation(active_cuda_cores=None, pci_device_id=None))
        self.assertEqual(report["configuration"]["cuda_cores"]["active"], 6144)
        self.assertIsNone(report["configuration"]["cuda_cores"]["not_enabled"])

    def test_disagreeing_queries_do_not_infer_disabled_units(self):
        report = app.build_report(observation(active_cuda_cores=6400))
        self.assertFalse(report["configuration"]["comparison_valid"])
        self.assertIsNone(report["configuration"]["sm"]["not_enabled"])
        self.assertIsNone(report["configuration"]["cuda_cores"]["not_enabled"])
        self.assertIsNone(report["potential"]["additional_core_percentage"])
        self.assertTrue(report["warnings"])

    def test_above_documented_capacity_does_not_make_negative_counts(self):
        report = app.build_report(observation(active_sms=52, active_cuda_cores=6656))
        self.assertIsNone(report["configuration"]["sm"]["not_enabled"])

    def test_invalid_observations_are_rejected(self):
        for changes in ({"active_sms": 0}, {"active_sms": -1}, {"active_sms": True}, {"active_cuda_cores": -1}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                app.build_report(observation(**changes))

    def test_bus_matching_and_pci_vendor(self):
        self.assertEqual(app.normalize_bus("00000000:01:00.0"), "0000:01:00.0")
        self.assertEqual(app.parse_pci_device(" 0x2F0410DE "), 0x2F04)
        self.assertIsNone(app.parse_pci_device("0x2F041234"))
        self.assertIsNone(app.parse_pci_device("unknown"))

    def test_report_contains_no_unique_machine_identifiers(self):
        serialized = json.dumps(app.build_report(observation()))
        for key in ('"uuid":', '"serial":', '"hostname":', '"username":', '"bus_id":'):
            self.assertNotIn(key, serialized.lower())

    def test_multiple_documented_desktop_die_profiles(self):
        cases = [("NVIDIA GeForce RTX 5090", 0x2B85, 170, 192, 2816),
                 ("NVIDIA GeForce RTX 5080", 0x2C02, 84, 84, 0),
                 ("NVIDIA GeForce RTX 5070 Ti", 0x2C05, 70, 84, 1792),
                 ("NVIDIA GeForce RTX 5070", 0x2F04, 48, 50, 256)]
        for name, pci, active, total, off in cases:
            with self.subTest(name=name):
                report=app.build_report(observation(name=name,pci_device_id=pci,active_sms=active,active_cuda_cores=active*128))
                self.assertEqual(report["configuration"]["sm"]["documented_total"],total)
                self.assertEqual(report["configuration"]["cuda_cores"]["not_enabled"],off)

    def test_lower_tier_product_reference_is_not_a_complete_die_total(self):
        for name,pci,sms,cores in [("NVIDIA GeForce RTX 5060 Ti",0x2D04,36,4608),
                                    ("NVIDIA GeForce RTX 5060",0x2D05,30,3840),
                                    ("NVIDIA GeForce RTX 5050",0x2D83,20,2560)]:
            with self.subTest(name=name):
                report=app.build_report(observation(name=name,pci_device_id=pci,active_sms=sms,active_cuda_cores=cores))
                self.assertEqual(report["configuration"]["cuda_cores"]["active"],cores)
                self.assertEqual(report["configuration"]["product_reference_cuda_cores"],cores)
                self.assertIsNone(report["configuration"]["cuda_cores"]["documented_total"])
                self.assertIsNone(report["configuration"]["cuda_cores"]["not_enabled"])

    def test_console_summary_contains_author_model_counts_and_conditional_percentage(self):
        report=app.build_report(observation())
        text=app.console_summary(report,"it")
        for value in ("lollociko","RTX 5070","6.144","256","6.400","4,17%","se fossero"):
            if value=="se fossero":
                self.assertIn("fossero funzionanti e riattivabili",text)
            else:
                self.assertIn(value,text)
        self.assertEqual(report["tool"]["author"],"lollociko")

    def test_compute_exception_does_not_export_arbitrary_paths(self):
        report=app.build_report(observation())
        with patch("compute_check.run_compute_test",side_effect=RuntimeError("C:/Users/private/file.py CUDA status 999")):
            app.attach_compute_test(report)
        self.assertEqual(report["compute_test"]["cuda_status"],999)
        self.assertNotIn("private",json.dumps(report["compute_test"]))


class ReportTests(unittest.TestCase):
    def test_untrusted_names_cannot_break_out_of_embedded_json(self):
        name = '</script><img src=x onerror="alert(1)">'
        page = app.render_html(app.build_report(observation(name=name)), "it")
        payload = re.search(r'<script id="report-data" type="application/json">(.*?)</script>', page, re.S).group(1)
        self.assertNotIn("<", payload)
        self.assertEqual(json.loads(payload)["device"]["name"], name)
        self.assertIn("connect-src 'none'", page)

    def test_demo_is_marked_and_never_uses_hardware(self):
        with patch.object(app, "collect_observations", side_effect=AssertionError("hardware used")):
            report = app.demo_report()
            self.assertEqual(report["mode"], "demo")
            with self.assertRaises(ValueError):
                app.attach_compute_test(report)

    def test_existing_reports_are_not_silently_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "report.html"
            app.write_report(app.demo_report(), target)
            with self.assertRaises(FileExistsError):
                app.write_report(app.demo_report(), target)
            app.write_report(app.demo_report(), target, overwrite=True)
            with self.assertRaises(ValueError):
                app.write_report(app.demo_report(), Path(directory) / "report.exe")

    def test_failed_or_incomplete_compute_checks_have_nonzero_cli_status(self):
        def fake_check(report):
            report["compute_test"] = {"status": "failed"}
        with patch.object(app, "collect_observations", return_value=[observation()]), patch.object(app, "attach_compute_test", side_effect=fake_check), patch("sys.stdout", new_callable=__import__('io').StringIO):
            self.assertEqual(app.main(["--json", "--test"]), 2)


if __name__ == "__main__":
    unittest.main()
