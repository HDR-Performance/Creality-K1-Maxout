# LiDAR native result-bridge tests

## What was actually exercised

The saved `cx_ai_middleware` MIPS instructions at 0x00403f84, including its real capture helper at 0x00403f08, ran under Unicorn 2.1.4 with a P5600 CPU model and CU1/FR enabled. The original ELF was not modified; SHA-256 is `6869c019afe91f83bc4c0e20df575e5f53904ac2be27c893bbe4d08ea1f2129e`.

All external calls are intercepted. Synthetic stdout, pipe-open result and pclose status are supplied in emulator memory; no shell command or lidarCalib process is launched. Decimal-to-double conversion uses a narrowly scoped host implementation, not the printer's libc. Logging is suppressed by an intercepted level getter. Unexpected external calls and MIPS syscalls abort; each run has a two-second/20,000-instruction ceiling. ELF load segments are mapped explicitly, and four independently known call anchors check the relocation-derived PLT map.

This is an actual-instruction test of **result acceptance**, not a synthetic-point-cloud calculation test, a full OS/runtime reproduction, an optical experiment or hardware validation. The separate numerical-recovery work must establish those algorithmic properties before claiming them.

## Verified execution

Command, from `evidence/lidar-bridge/`:

    C:/Users/db524/AppData/Local/hermes/profiles/printer-firmware/cache/scratch/native-mips-venv/Scripts/python.exe -B record_results.py

Actual final run: **10 unittest methods passed, 0 failures, 0 errors; 18 independently recorded scenarios**. See `evidence/lidar-bridge/unittest.txt` and `results.json`. A deliberately incomplete harness first failed the finite-pair assertion (`None != 0`); the later capture-observability test also failed before that instrumentation was implemented. One intermediate project-root lookup error was corrected before the passing runs. None of those failures was a printer failure.

## Findings

- A finite nonzero pair `(1.25, -2.5)` is accepted and copied out correctly by the native code. This is the positive control for the recovered argument pointers and floating-point path.
- `(0,0)`, `(0,2)`, `(1,0)` and `(-0.0,2)` are all rejected and leave sentinel caller outputs untouched. Thus this wrapper rejects a zero component, including a potentially legitimate zero correction; the tests do not establish which corrections a real scan should require.
- The same valid nonzero text is accepted when intercepted pclose returns encoded child-exit statuses 256 or 512, -1, or signal-style status 9. The last case is a supplied wait-status value, not a real signaled process. Child status is not an acceptance predicate on this tested path.
- `ERROR: not Detect over` still satisfies the completion-marker substring search when followed by valid nonzero labels. This tests a deliberately contradictory text fixture, not an externally reachable exploit.
- Missing marker, malformed/missing coordinate, empty output, pipe-open failure, and values only before the marker are rejected. These negative controls distinguish the actual branch conditions from an always-successful harness.
- Extreme finite values `(1e100,-1e100)` are accepted on this path. No physical meaning, unit interpretation or actual module measurement is attributed to them; this demonstrates absence of a range rejection here, not absence throughout the system.
- A full 512-byte synthetic capture lacks an in-buffer NUL. The intercepted C-string scan then crosses into adjacent emulator memory before finding a terminator. The actual helper calls the string routine without inserting a terminator based on the read count. This demonstrates the unsafe termination precondition under the fixture; it does **not** demonstrate a real crash, corruption or code execution, nor reproduce the printer libc's vectorized loads.

## Reproducibility and limitations

`results.json` retains input hashes/lengths, injected statuses, actual native returns and output doubles, intercepted calls, instruction counts, package/Python versions and hashes of the harness/tests/runner/log. The point-cloud files named in the intercepted command are synthetic strings only; they are never opened. Original vendor bytes, calibration, configuration and device identity remain untouched.

The numerical engine in `lidarCalib` is a different artifact and boundary. These tests cannot establish coordinate units, registration geometry, filtering, fitting, optical accuracy, exposure behavior, internal module firmware or safety. They do strengthen the earlier static warning that the host wrapper can reject valid-looking zero offsets and accept apparently failed child computation solely from result text. No fix has been applied or hardware test authorized.
