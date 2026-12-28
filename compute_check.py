"""Optional short arithmetic check. Uses scratch VRAM; never changes GPU configuration."""

from __future__ import annotations

from array import array
import ctypes
import statistics
import sys
import time


PTX = r"""
.version 8.0
.target sm_80
.address_size 64
.visible .entry arithmetic_check(
    .param .u64 result_ptr,
    .param .u64 ids_ptr,
    .param .u32 count,
    .param .u32 rounds
){
    .reg .pred %p<4>;
    .reg .b32 %r<16>;
    .reg .b64 %rd<8>;
    .reg .f32 %f<8>;
    ld.param.u64 %rd0, [result_ptr];
    ld.param.u64 %rd1, [ids_ptr];
    ld.param.u32 %r0, [count];
    ld.param.u32 %r1, [rounds];
    mov.u32 %r2, %ctaid.x;
    mov.u32 %r3, %ntid.x;
    mov.u32 %r4, %tid.x;
    mad.lo.u32 %r5, %r2, %r3, %r4;
    setp.ge.u32 %p0, %r5, %r0;
    @%p0 bra DONE;
    setp.ne.u32 %p1, %r4, 0;
    @%p1 bra MATH;
    mov.u32 %r6, %smid;
    mul.wide.u32 %rd2, %r2, 4;
    add.u64 %rd3, %rd1, %rd2;
    st.global.u32 [%rd3], %r6;
MATH:
    and.b32 %r7, %r5, 255;
    and.b32 %r8, %r5, 511;
    and.b32 %r9, %r5, 1023;
    and.b32 %r10, %r5, 2047;
    cvt.rn.f32.u32 %f0, %r7;
    cvt.rn.f32.u32 %f1, %r8;
    cvt.rn.f32.u32 %f2, %r9;
    cvt.rn.f32.u32 %f3, %r10;
    mov.u32 %r11, 0;
LOOP:
    fma.rn.f32 %f0, %f0, 0f3f800000, 0f3f800000;
    fma.rn.f32 %f1, %f1, 0f3f800000, 0f40000000;
    fma.rn.f32 %f2, %f2, 0f3f800000, 0f40400000;
    fma.rn.f32 %f3, %f3, 0f3f800000, 0f40800000;
    add.u32 %r11, %r11, 1;
    setp.lt.u32 %p2, %r11, %r1;
    @%p2 bra LOOP;
    add.rn.f32 %f4, %f0, %f1;
    add.rn.f32 %f5, %f2, %f3;
    add.rn.f32 %f6, %f4, %f5;
    mul.wide.u32 %rd4, %r5, 4;
    add.u64 %rd5, %rd0, %rd4;
    st.global.f32 [%rd5], %f6;
DONE:
    ret;
}
"""


def run_compute_test(index: int, expected_active_sms: int) -> dict:
    """Check every output value; separately report the runtime SM IDs sampled."""
    started = time.monotonic()
    if sys.platform == "win32":
        cuda = ctypes.WinDLL("nvcuda.dll", winmode=0x00000800)
    else:
        cuda = ctypes.CDLL("libcuda.so.1")
    ptr = ctypes.c_void_p
    u32, i32, u64 = ctypes.c_uint, ctypes.c_int, ctypes.c_uint64

    def api(name, types):
        fn = getattr(cuda, name)
        fn.argtypes, fn.restype = types, i32
        return fn

    def check(code, name):
        if code:
            raise RuntimeError(f"{name} failed (CUDA status {code}); compute check incomplete.")

    init = api("cuInit", [u32])
    get_device = api("cuDeviceGet", [ctypes.POINTER(i32), i32])
    create_context = api("cuCtxCreate_v2", [ctypes.POINTER(ptr), u32, i32])
    destroy_context = api("cuCtxDestroy_v2", [ptr])
    load_module = api("cuModuleLoadData", [ctypes.POINTER(ptr), ptr])
    unload_module = api("cuModuleUnload", [ptr])
    get_function = api("cuModuleGetFunction", [ctypes.POINTER(ptr), ptr, ctypes.c_char_p])
    allocate = api("cuMemAlloc_v2", [ctypes.POINTER(u64), ctypes.c_size_t])
    free = api("cuMemFree_v2", [u64])
    copy_to_host = api("cuMemcpyDtoH_v2", [ptr, u64, ctypes.c_size_t])
    event_create = api("cuEventCreate", [ctypes.POINTER(ptr), u32])
    event_destroy = api("cuEventDestroy_v2", [ptr])
    event_record = api("cuEventRecord", [ptr, ptr])
    event_sync = api("cuEventSynchronize", [ptr])
    event_elapsed = api("cuEventElapsedTime", [ctypes.POINTER(ctypes.c_float), ptr, ptr])
    context_sync = api("cuCtxSynchronize", [])
    launch = api("cuLaunchKernel", [ptr, u32, u32, u32, u32, u32, u32, u32, ptr, ctypes.POINTER(ptr), ctypes.POINTER(ptr)])
    check(init(0), "cuInit")
    device, context, module = i32(), ptr(), ptr()
    output, ids = u64(), u64()
    begin, end, kernel = ptr(), ptr(), ptr()
    count, rounds, block_size = 1 << 20, 128, 256
    blocks = count // block_size
    try:
        check(get_device(ctypes.byref(device), index), "cuDeviceGet")
        check(create_context(ctypes.byref(context), 0, device), "cuCtxCreate")
        ptx = ctypes.create_string_buffer(PTX.encode("ascii"))
        check(load_module(ctypes.byref(module), ctypes.cast(ptx, ptr)), "cuModuleLoadData")
        check(get_function(ctypes.byref(kernel), module, b"arithmetic_check"), "cuModuleGetFunction")
        check(allocate(ctypes.byref(output), count * 4), "cuMemAlloc")
        check(allocate(ctypes.byref(ids), blocks * 4), "cuMemAlloc")
        check(event_create(ctypes.byref(begin), 0), "cuEventCreate")
        check(event_create(ctypes.byref(end), 0), "cuEventCreate")
        n_value, rounds_value = u32(count), u32(rounds)
        parameters = (ptr * 4)(ctypes.cast(ctypes.byref(output), ptr), ctypes.cast(ctypes.byref(ids), ptr),
                               ctypes.cast(ctypes.byref(n_value), ptr), ctypes.cast(ctypes.byref(rounds_value), ptr))

        def execute():
            check(launch(kernel, blocks, 1, 1, block_size, 1, 1, 0, None, parameters, None), "cuLaunchKernel")

        for _ in range(2):
            execute()
        check(context_sync(), "cuCtxSynchronize")
        timings = []
        for _ in range(7):
            check(event_record(begin, None), "cuEventRecord")
            execute()
            check(event_record(end, None), "cuEventRecord")
            check(event_sync(end), "cuEventSynchronize")
            elapsed = ctypes.c_float()
            check(event_elapsed(ctypes.byref(elapsed), begin, end), "cuEventElapsedTime")
            timings.append(elapsed.value)
        results, sm_ids = array("f", [0]) * count, array("I", [0]) * blocks
        if results.itemsize != 4 or sm_ids.itemsize != 4:
            raise RuntimeError("The compute check requires 32-bit native array elements.")
        result_buffer = (ctypes.c_float * count).from_buffer(results)
        ids_buffer = (u32 * blocks).from_buffer(sm_ids)
        check(copy_to_host(ctypes.cast(result_buffer, ptr), output, count * 4), "cuMemcpyDtoH")
        check(copy_to_host(ctypes.cast(ids_buffer, ptr), ids, blocks * 4), "cuMemcpyDtoH")
        mismatches, examples = 0, []
        for position, observed in enumerate(results):
            expected = (position & 255) + (position & 511) + (position & 1023) + (position & 2047) + 10 * rounds
            if observed != expected:
                mismatches += 1
                if len(examples) < 8:
                    examples.append({"element": position, "expected": expected, "observed": observed if -1e20 < observed < 1e20 else "nonfinite_or_extreme"})
        sampled_ids = sorted(set(sm_ids))
        return {
            "status": "passed" if mismatches == 0 else "failed",
            "method": "FP32 arithmetic: 4 accumulators, 128 rounds, 1048576 results checked against exact integer-valued expectations",
            "values_checked": count, "rounds_per_thread": rounds,
            "mismatches": mismatches, "mismatch_examples": examples,
            "runtime_sm_ids": sampled_ids,
            "expected_active_sms": expected_active_sms,
            "sm_sample_count_matches_active_count": len(sampled_ids) == expected_active_sms,
            "runtime_sm_ids_are_physical_positions": False,
            "timed_samples": len(timings), "median_kernel_ms": round(statistics.median(timings), 6),
            "kernel_times_ms": [round(item, 6) for item in timings],
            "elapsed_seconds": round(time.monotonic() - started, 3),
            "peak_performance_comparison": "not_applicable",
            "factory_test_comparison": "unavailable",
            "disabled_units_tested": False,
        }
    finally:
        # Best-effort cleanup inside our own temporary CUDA context.
        for handle in (begin, end):
            if handle.value:
                event_destroy(handle)
        for buffer in (output, ids):
            if buffer.value:
                free(buffer)
        if module.value:
            unload_module(module)
        if context.value:
            destroy_context(context)
