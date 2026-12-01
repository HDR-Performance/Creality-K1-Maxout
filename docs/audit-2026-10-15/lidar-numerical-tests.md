# Offline lidarCalib numerical instruction tests

## Outcome and coverage

**Actual saved MIPS instructions ran successfully**, not a Python reimplementation:

- `FUN_00404bd0`: complete entry-to-return execution of its **exactly-six-edge branch**, including original exclusion filtering `00403984`, discontinuity extraction `00404554`, and geometry `00401d8c`.
- `FUN_00401d8c`: separate explicit-six-index geometry primitive, including a degenerate coincident-point case.
- `FUN_00404318`: complete nearest-x / x-z-distance outlier-selection primitive, including previously undecoded odd-FPR instructions.

**14 automated tests pass.** The evidence collector records **15 synthetic cases: 13 normal returns and 2 bounded exploratory failures**. The latter are not numerical successes. This does **not** establish the complete calibration pipeline, scan parsing, preprocessing, RANSAC, alignment, or hardware behavior. `00406e3c` and `0040707c` were not executed. The greater-than-six-edge selector and fewer-than-six-edge fallback do not have validated numerical contracts here.

All evidence is in [`evidence/lidar-numerical/`](evidence/lidar-numerical/). No printer communication, vendor process launch, calibration/private-file access, updater, service, motion, heater, laser, or shared REA session was used.

## Artifact and tools

Target: `dumps/active-1.3.3.46/rootfs/usr/bin/lidarCalib`

SHA-256: `c82abd048d64a9e06d12cc3667c589805122917cff500fef776d7b23483c7d9e`

Unicorn **2.1.4**, Capstone **5.0.6**, pyelftools **0.32**, using the existing `native-mips-venv` environment. [`manifest.json`](evidence/lidar-numerical/manifest.json) records executable, tool DLL/source/metadata, harness, test, collector, and target hashes. Each case in [`outcomes.json`](evidence/lidar-numerical/outcomes.json) includes complete synthetic inputs and a SHA-256 over canonical sorted compact JSON inputs. These are generated coordinates, not device calibration data.

The target file is hash-checked before each emulator instance. Its bytes on disk are never changed. ELF PT_LOAD segments are mapped into isolated emulator RAM, zero-initialized BSS is preserved, and `.rel.plt` **r_offset slots** are redirected to guarded emulator trampolines. This is not a guessed `.got` symbol-order mapping.

Only `_Znwj`, `_ZdlPv`, `memcpy`, and `memmove` are implemented as host memory shims. No floating-point or numerical function is intercepted. Every other external call aborts. Executing outside an executable PT_LOAD range or declared trampoline aborts. Syscalls and all unexpected interrupts abort. Each invocation has a two-second Unicorn timeout, a 200,000-instruction budget, a bounded 2 MiB synthetic heap, and bounded allocation/copy sizes. Instrumented instruction counts include shim trampoline hits; the stopping sentinel is not counted.

## FP64 / NaN2008 and odd FPR resolution

See [`static-instructions.json`](evidence/lidar-numerical/static-instructions.json) and [`abi-probes-final.json`](evidence/lidar-numerical/abi-probes-final.json).

- ELF32 little-endian MIPS, flags `0x70001405`: o32 (`0x1000`) and NaN2008 (`0x400`) are set.
- `.MIPS.abiflags` bytes: `000020020102000600000000000000000100000000000000`.
- Decoding the ABI structure yields ISA32 revision 2, 32-bit GPRs, 64-bit CPR1 registers, FP ABI 6 (FP64), and flags1=1 (odd single-precision register use permitted).
- Executor selects `UC_CPU_MIPS32_P5600`, sets CP0 Status CU1 (bit 29) and FR (bit 26). Readback is `0x24400004`.
- P5600 FCSR initial readback is `0x000c0000`: NaN2008 and ABS2008 state is present. Requesting FCSR=0 does **not** clear it on this model. Therefore the legacy-request P5600 run is not an actual legacy-NaN comparison.
- Both P5600 and 24KF execute the finite outlier case with FR=1. Both FR=0 controls abort on interrupt 20; their final trace reaches `004044ac`. 24KF FCSR readback is zero, so it is only a finite-value control, not the selected ABI-faithful model.
- `00404464`: `ldc1 $f1, 0x78($sp)` loads an independent 64-bit threshold register, not the upper half of `$f0` under FR=1.
- `004044ac` word `0x4620093c`: COP1 opcode 17, D format 17, ft=0, fs=1, cc=1, condition=12. This is **`c.lt.d $fcc1,$f1,$f0`**. Default Capstone reports `.byte` here, but actual Unicorn execution continues through the original instruction. Visitation counters prove both odd-FPR addresses were reached.

The successful finite runs resolve the execution blocker from damaged pseudocode. Special NaN payload propagation, signaling NaNs, and exception behavior are **not** tested or claimed.

## Recovered function contracts and results

### Six-edge geometry and offset branch

`00401d8c` ABI: a1 points-vector pointer, a2 six-index-vector pointer, a3 writable four-double output; a0 is overwritten and unused on this path. Each point has three little-endian doubles, stride 24. Vectors are o32 begin/end/capacity triples of 32-bit pointers.

Let A, B, C be arithmetic means of the three successive pairs selected by the six indices. The **observed original instruction formula** is:

1. `B.x - A.x`
2. `C.x - B.x`
3. `((C.x + A.x)/2 + B.x)/2`
4. `B.y - (C.y + A.y)/2`

These equations describe disassembled/executed code, not a substituted implementation. The leaf ignores z. Physical coordinate orientation, units, and downstream naming are not established by this test.

`00404bd0` ABI on the measured branch: a0 writable four-double result, a1 unused context value, a2 input xyz-vector, a3 comparison xyz-vector, original sp+20 pointer to excluded-index vector. It removes explicitly excluded points, finds adjacent **absolute x jumps greater than 0.5**, emits both endpoint indices, and if the index count is six executes `00401d8c`. The comparison vector is not used on this branch. Context=0 is only justified for the recovered paths; it is not a recovered general object layout.

Synthetic x coordinates are `[0,0.1,10,10.1,20,20.1,30,30.1]`, producing indices `[1,2,3,4,5,6]`. Baseline y and z are zero. Setting y at indices 3 and 4 supplies a known signed middle-pair displacement.

| Case | Original four-double result | Instrumented instructions |
|---|---|---:|
| Zero offset | `[10,10,15.05,0]` | 1,911 |
| Middle y +1.25 | `[10,10,15.05,1.25]` | 1,911 |
| Middle y -2.5 | `[10,10,15.05,-2.5]` | 1,911 |
| Insert `[999,888,777]`, explicitly exclude its index | `[10,10,15.05,1.25]` | 1,940 |
| Translate x by -20, middle y +2, varying z | `[10,10,-4.949999999999999,2]` | 1,911 |
| Explicit leaf, six coincident `[3,4,5]` points | `[0,0,3,0]` | 61 |

The outlier exclusion case validates the supplied exclusion list, **not automatic robust outlier detection**. The coincident geometry leaf succeeds because it performs only pair means and differences; it does not establish that the edge-finding branch accepts degenerate clouds.

### Nearest-x outlier selector

`00404318` ABI: a0 returned index-vector storage, a1 unused context, a2 reference xyz-vector, a3 query xyz-vector, original sp+16 pointer to selected-point-vector, original sp+24 double threshold.

For each query point, the function finds the first reference point minimizing `abs(reference.x-query.x)`, computes `abs(reference.z-query.z) + abs(reference.x-query.x)`, and emits the query index/point if **threshold < score**. It ignores y. Equal-distance ties retain the first reference; equality to threshold is not selected. A nonempty reference is a wrapper precondition; the wrapper's empty-reference rejection is not claimed as original behavior.

Measured cases:

- Identity: `[]`.
- All z +1 or -1, threshold 0.5: `[0,1,2]`.
- All z +0.5, threshold 0.5: `[]`.
- Single high-z outlier: `[1]`.
- Empty query with nonempty reference: `[]`.
- Equal-distance x tie chooses the first reference, verified with intentionally different reference z values.

The initial hypothesis incorrectly called this a match selector. `attempt-02.log` retains that failed assertion; raw compare decoding and measured positive-offset output established it is an **outlier selector**. The corrected contract is not hidden by replacing historical evidence.

## Bounded failures and remaining blockers

The collector deliberately records these exploratory calls without assigning valid numerical expectations:

1. Six coincident input points and six coincident comparison points, no discontinuities: no return within budget; abort at instruction **200,001**. Final trace loops through `00404ee4..00404f04` and `00404eb8..00404ec0`. The fewer-edge fallback's assumptions and empty-index handling remain unrecovered. This is not evidence of a live device hang or a proven firmware defect.
2. Empty input point vector: invalid emulated memory read after **152** instructions; final trace ends at `004045b0`, inside discontinuity scanning. Do not label empty clouds supported.

Exact failures/traces are preserved in `outcomes.json`, and tests explicitly require bounded failure plus trace retention rather than treating exceptions as recovered calibration answers. The main pipeline's preprocessing, random-device dependencies, fitting behavior, scanner/scan-table formats, and all fallback branches are outside the measured successful subset.

## Reproduce and test history

From `docs/audit-2026-10-15/evidence/lidar-numerical` under bash:

```bash
'C:/Users/db524/AppData/Local/hermes/profiles/printer-firmware/cache/scratch/native-mips-venv/Scripts/python.exe' collect_evidence.py
```

This runs cases, ABI probes, static extraction, and all numerical tests, then writes JSON outcomes and hashes. Use a terminal-level timeout as well; the recorded run used 30 seconds. No ELF interpreter, QEMU process, printer library, or vendor executable is launched.

`command-final.log`, `final-tests.log`, and `tests.json` retain the final batch. TDD history is retained: `red-01.log` (missing executor), `red-offset.log` / `green-offset-01.log` (new offset entry point), `red-edge.log` / `green-edge.log` (new geometry leaf), `red-coverage.log` / `green-coverage.log` (missing execution counters), and `red-bounded-trace.log` (missing bounded-failure diagnostics). Additional cases assert already-existing original binary behavior, not newly authored numerical implementations.
