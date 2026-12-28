import ctypes
import io
import contextlib
import json
import unittest
from unittest.mock import Mock, patch

import amd_reader
import gpu_cli
import gpu_inspector as app


def amd(index=0,units=32):
    return amd_reader.AMDObservation(index,"AMD Radeon (test fixture)",units,"TEST","OpenCL 2.0 TEST")


class AMDTests(unittest.TestCase):
    def test_native_query_filters_vendor_and_uses_only_nonidentifying_info(self):
        queried=[]
        def uint(pointer,value): ctypes.cast(pointer,ctypes.POINTER(ctypes.c_uint))[0]=value
        def platforms(count,values,returned):
            if count: values[0]=1
            else: uint(returned,1)
            return 0
        def devices(platform,kind,count,values,returned):
            self.assertEqual(kind,4)  # GPUs only, never CPU devices
            if count: values[0]=11;values[1]=12
            else: uint(returned,2)
            return 0
        def info(device,key,size,value,returned):
            queried.append((device,key))
            if key==0x4038: return -30  # optional board name absent: use standard name
            if key==0x1001: uint(value,0x10DE if device==11 else 0x1002)
            elif key==0x1002: uint(value,32)
            else:
                strings={0x102B:b"AMD Radeon fixture\0",0x102D:b"TEST\0",0x102F:b"OpenCL 2.0 TEST\0"}
                raw=strings[key]
                if size: ctypes.memmove(value,raw,len(raw))
                else: ctypes.cast(returned,ctypes.POINTER(ctypes.c_size_t))[0]=len(raw)
            return 0
        library=Mock(clGetPlatformIDs=Mock(side_effect=platforms),clGetDeviceIDs=Mock(side_effect=devices),clGetDeviceInfo=Mock(side_effect=info))
        result=amd_reader.collect_amd_observations(library)
        self.assertEqual(len(result),1)
        self.assertEqual(result[0].compute_units,32)
        self.assertEqual(result[0].name,"AMD Radeon fixture")
        self.assertEqual({key for _,key in queried},{0x1001,0x1002,0x102B,0x102D,0x102F,0x4038})
        self.assertEqual([key for device,key in queried if device==11],[0x1001])

    def test_missing_platforms_are_empty_not_a_fabricated_gpu(self):
        lib=Mock(clGetPlatformIDs=Mock(return_value=-1001))
        self.assertEqual(amd_reader.collect_amd_observations(lib),[])

    def test_opencl_failures_do_not_export_arbitrary_paths(self):
        lib=Mock(clGetPlatformIDs=Mock(return_value=-30))
        with self.assertRaisesRegex(amd_reader.OpenCLError,"OpenCL status -30"):
            amd_reader.collect_amd_observations(lib)

    def test_amd_does_not_depend_on_an_nvidia_driver(self):
        with patch.object(app,"collect_nvidia_observations",side_effect=app.ProbeError("unavailable")),patch.object(amd_reader,"collect_amd_observations",return_value=[amd()]):
            result=app.collect_observations()
        self.assertEqual(result[0].vendor,"amd")

    def test_vendor_selection_does_not_call_the_other_reader(self):
        with patch.object(app,"collect_nvidia_observations") as nvidia,patch.object(amd_reader,"collect_amd_observations",return_value=[amd()]):
            self.assertEqual(app.collect_observations("amd")[0].compute_units,32)
        nvidia.assert_not_called()

    def test_mixed_device_indexes_are_stable_and_cuda_index_is_preserved(self):
        nvidia=app.Observation(0,"NVIDIA fixture",2,256,None,"8.0")
        with patch.object(app,"collect_nvidia_observations",return_value=[nvidia]),patch.object(amd_reader,"collect_amd_observations",return_value=[amd(0),amd(1,64)]):
            result=app.collect_observations()
        self.assertEqual([x.index for x in result],[0,1,2])
        self.assertEqual(result[0].index,0)

    def test_amd_report_never_invents_cuda_physical_cu_or_disabled_counts(self):
        report=app.build_report(amd())
        self.assertEqual(report["configuration"]["compute_units"]["active"],32)
        for field in ("sm","cuda_cores"):
            self.assertEqual(report["configuration"][field],{"active":None,"documented_total":None,"not_enabled":None})
        self.assertIsNone(report["configuration"]["compute_units"]["not_enabled"])
        self.assertIsNone(report["unknown"]["physical_cus"])
        self.assertIsNone(report["potential"]["additional_core_percentage"])
        self.assertFalse(report["activation"]["available"])
        self.assertEqual(report["compute_test"]["status"],"unsupported")
        self.assertNotIn("runtime_sm_ids",report["compute_test"])

    def test_amd_compute_test_never_calls_cuda(self):
        report=app.build_report(amd())
        with patch("compute_check.run_compute_test") as check:
            app.attach_compute_test(report)
        check.assert_not_called()
        self.assertEqual(report["compute_test"]["status"],"unsupported")

    def test_amd_cli_demo_is_simulated_and_opens_no_driver(self):
        with patch.object(app,"collect_observations",side_effect=AssertionError("hardware used")),contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(gpu_cli.main(["--demo","--vendor","amd","--json"]),0)
        report=json.loads(output.getvalue())
        self.assertEqual(report["mode"],"demo")
        self.assertEqual(report["device"]["vendor"],"amd")

    def test_report_command_opens_html_by_default_and_no_open_suppresses_it(self):
        from pathlib import Path
        for no_open in (False,True):
            with self.subTest(no_open=no_open),patch.object(app,"write_report",return_value=Path.cwd()/"test-report.html") as write,patch.object(app.webbrowser,"open") as browser,contextlib.redirect_stdout(io.StringIO()):
                args=["--demo","--vendor","amd","--report","test-report.html","--lang","zh-Hant"]
                if no_open: args.append("--no-open")
                self.assertEqual(gpu_cli.main(args),0)
                self.assertEqual(write.call_args.args[2],"zh-Hant")
                self.assertEqual(browser.call_count,0 if no_open else 1)

    def test_help_covers_every_public_entry_and_never_reads_hardware(self):
        with patch.object(app,"collect_observations",side_effect=AssertionError("hardware used")),contextlib.redirect_stdout(io.StringIO()) as output,self.assertRaises(SystemExit) as result:
            gpu_cli.main(["-help"])
        self.assertEqual(result.exception.code,0)
        for command in ("--vendor","--gpu","--list","--report","--no-open","--force","--json","--summary","--test","--demo","-language","--languages","--lang","--color","--plain","--install","--dry-run","--version"):
            self.assertIn(command,output.getvalue())


if __name__=="__main__": unittest.main()
