"""Read-only AMD GPU inventory through the installed OpenCL ICD.

Only enumeration and device-info calls are used: no contexts, queues, kernels,
UUIDs, PCI topology, enable masks, or configuration writes.
"""
from __future__ import annotations

import ctypes
from dataclasses import dataclass
import sys

OPENCL_DOCS = "https://registry.khronos.org/OpenCL/specs/unified/refpages/man/html/clGetDeviceInfo.html"


class OpenCLError(RuntimeError):
    pass


@dataclass
class AMDObservation:
    index: int
    name: str
    compute_units: int
    driver_version: str
    opencl_version: str
    vendor: str = "amd"
    notes: tuple[str, ...] = ()


def load_opencl():
    try:
        if sys.platform == "win32":
            return ctypes.WinDLL("OpenCL.dll", winmode=0x00000800)
        if sys.platform == "linux":
            return ctypes.CDLL("libOpenCL.so.1")
        raise OpenCLError("AMD inventory requires Windows or Linux x64 and an AMD OpenCL driver.")
    except OSError:
        raise OpenCLError("OpenCL loader unavailable. Install an official AMD driver with OpenCL support.") from None


def collect_amd_observations(library=None):
    if ctypes.sizeof(ctypes.c_void_p) != 8:
        raise OpenCLError("Use the x64 edition or a 64-bit Python interpreter.")
    cl = library if library is not None else load_opencl()
    platforms = cl.clGetPlatformIDs
    platforms.argtypes = [ctypes.c_uint, ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(ctypes.c_uint)]
    platforms.restype = ctypes.c_int
    devices = cl.clGetDeviceIDs
    devices.argtypes = [ctypes.c_void_p, ctypes.c_ulonglong, ctypes.c_uint, ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(ctypes.c_uint)]
    devices.restype = ctypes.c_int
    info = cl.clGetDeviceInfo
    info.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_void_p, ctypes.POINTER(ctypes.c_size_t)]
    info.restype = ctypes.c_int

    def checked(status, operation):
        if status:
            raise OpenCLError(f"{operation} failed (OpenCL status {status}).")

    def scalar(device, key):
        result=ctypes.c_uint()
        checked(info(device,key,ctypes.sizeof(result),ctypes.byref(result),None),"clGetDeviceInfo")
        return result.value

    def string(device, key):
        size=ctypes.c_size_t()
        checked(info(device,key,0,None,ctypes.byref(size)),"clGetDeviceInfo")
        if not 1 <= size.value <= 4096:
            raise OpenCLError("Unexpected OpenCL device string length.")
        result=ctypes.create_string_buffer(size.value)
        checked(info(device,key,len(result),result,None),"clGetDeviceInfo")
        return result.value.decode("utf-8",errors="replace").strip()

    count=ctypes.c_uint()
    status=platforms(0,None,ctypes.byref(count))
    if status == -1001:  # CL_PLATFORM_NOT_FOUND_KHR
        return []
    checked(status,"clGetPlatformIDs")
    if count.value == 0:
        return []
    if count.value > 256:
        raise OpenCLError("Unexpected OpenCL platform count.")
    platform_ids=(ctypes.c_void_p*count.value)()
    checked(platforms(count.value,platform_ids,None),"clGetPlatformIDs")
    result=[]
    failures=[]
    for platform in platform_ids:
        device_count=ctypes.c_uint()
        status=devices(platform,4,0,None,ctypes.byref(device_count))  # CL_DEVICE_TYPE_GPU only
        if status == -1:  # CL_DEVICE_NOT_FOUND: CPU-only platform
            continue
        checked(status,"clGetDeviceIDs")
        if device_count.value == 0:
            continue
        if device_count.value > 256:
            raise OpenCLError("Unexpected OpenCL GPU count.")
        device_ids=(ctypes.c_void_p*device_count.value)()
        checked(devices(platform,4,device_count.value,device_ids,None),"clGetDeviceIDs")
        for device in device_ids:
            if scalar(device,0x1001) != 0x1002:  # AMD vendor ID; never CPU/NVIDIA/Intel
                continue
            try:
                units=scalar(device,0x1002)  # CL_DEVICE_MAX_COMPUTE_UNITS
                if not 1 <= units <= 65536:
                    raise OpenCLError("Invalid reported OpenCL compute-unit count.")
                name=string(device,0x102B)
                try:
                    board=string(device,0x4038)  # Optional CL_DEVICE_BOARD_NAME_AMD, not a serial
                    name=board or name
                except OpenCLError:
                    pass
                result.append(AMDObservation(len(result),name,units,
                    string(device,0x102D),string(device,0x102F)))
            except OpenCLError:
                failures.append("An AMD device could not be fully queried; its counts were not inferred.")
    if failures and not result:
        raise OpenCLError(failures[0])
    if failures:
        from dataclasses import replace
        result=[replace(item,notes=tuple(failures)) for item in result]
    return result


def build_amd_report(observation, tool, timestamp, *, demo=False):
    if type(observation.compute_units) is not int or observation.compute_units <= 0:
        raise ValueError("Reported OpenCL compute units must be a positive integer.")
    unknown={"documented_total":None,"active":None,"not_enabled":None}
    return {
        "schema_version":1,"tool":tool,"generated_at_utc":timestamp,"mode":"demo" if demo else "measured",
        "device":{"name":observation.name,"vendor":"amd","device_index":observation.index,
                  "cuda_device_index":None,"pci_device_id":None,"compute_capability":None,
                  "driver_version":observation.driver_version,"opencl_version":observation.opencl_version,
                  "chip":None,"model_family":"AMD GPU (OpenCL)","chip_identification":"unavailable"},
        "configuration":{"sm":dict(unknown),"cuda_cores":dict(unknown),
            "compute_units":{"active":observation.compute_units,"documented_total":None,"not_enabled":None},
            "compute_unit_semantics":"OpenCL CL_DEVICE_MAX_COMPUTE_UNITS; driver-reported execution units, not a physical CU/WGP map.",
            "cores_per_sm":None,"comparison_valid":False,"product_reference_cuda_cores":None},
        "evidence":{"active_sms":"not_applicable","active_cuda_cores":"not_applicable",
            "active_compute_units":"opencl_driver","total":"unavailable","not_enabled":"unavailable"},
        "unknown":{"defective_sms":None,"reenableable_sms":None,"reenableable_cuda_cores":None,
            "physical_cus":None,"disabled_compute_units":None,"stream_processors":None},
        "potential":{"additional_cuda_cores":None,"additional_core_percentage":None,"performance_gain_percentage":None,
            "assumption":"No full-die or physical CU/WGP inference is made from the OpenCL count."},
        "activation":{"available":False,"reason":"Re-enabling units is not implemented."},
        "compute_test":{"status":"unsupported","error":"The arithmetic check currently supports NVIDIA GeForce RTX 50 only; AMD inventory does not execute kernels."},
        "topology":{"status":"unavailable","off_positions":None,"note":"Count diagram only. Physical CU/WGP layout, disabled units and stream-processor counts are unknown."},
        "warnings":["Experimental AMD OpenCL reader: limited integrated-GPU inventory validation; discrete Radeon models need community validation.",
            "The OpenCL compute-unit count must not be interpreted as physical CUs, WGPs, shader cores or recoverable units.",*observation.notes],
        "sources":{"opencl_device_info":OPENCL_DOCS},
        "privacy":"Local query only; no serial, UUID, PCI topology, network information, personal path or machine fingerprint is collected.",
    }
