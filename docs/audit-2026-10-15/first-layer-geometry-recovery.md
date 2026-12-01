# First-layer geometry recovery and offline replay

## Outcome and scope

**The actual captured pair independently reproduces inner result 0.** The saved
middleware instructions were executed from `0040ad00` through `0040f548`, with
all ten calls to `0040eba4`, on the original 3033 table points, 3298 printed-scan
points and 519 reduced-Gcode points. Classes are `[0,0,0,0,0,0,0,0,0,2]`;
class percentages are **0%, 10%, 0%**, matching the historical log. Wrapper return
and result-output word are both 0. These percentages are group-class frequencies,
not a percentage of defective points or an independently calibrated failure rate.

The complete middleware geometry and aggregation bodies execute as guest MIPS.
JSON, allocation, memory copying, list linking, log-level and time dependencies
are intercepted. Imported `sqrtf` is replaced **only** by a guest `sqrt.s` primitive
for finite nonnegative input, not the original printer libm implementation. No
geometry, regression, filtering, averaging or decision function is substituted.
This is exact saved-code execution with declared dependency models, not a
whole-system/native-libc or physical optical validation. The outer RPC handler
is statically traced, not executed by this harness.

No network, SSH, serial, device, laser, MCU or vendor process was contacted or
launched. No raw input arrays were copied into the repository. The replay reads
an explicitly supplied private directory and retains only hashes/counts/results.
No Git push was performed; repository integration belongs to the parent task.

## Bound artifact and evidence

- Original ELF: `dumps/active-1.3.3.46/rootfs/usr/bin/cx_ai_middleware`.
- SHA256: `6869c019afe91f83bc4c0e20df575e5f53904ac2be27c893bbe4d08ea1f2129e`.
- [Raw words and instruction decoding](evidence/first-layer-geometry/raw-instructions.txt),
  with manual COP1 field decoding where Capstone rejects valid odd-FPR FP64.
- [Original constants](evidence/first-layer-geometry/constants.json), including raw bytes.
- [Captured replay metadata](evidence/first-layer-geometry/captured-replay.json),
  binding each input basename to its SHA256 without publishing its coordinates.
- [Executable harness](evidence/first-layer-geometry/replay.py),
  [capture driver](evidence/first-layer-geometry/replay_capture.py),
  [synthetic tests](evidence/first-layer-geometry/test_replay.py), and
  [passing test output](evidence/first-layer-geometry/tests.txt).
- Supporting function layout: `evidence/native-pdr/cx_ai_middleware-decompiled.c`.
  Its truncated FP64 `mean` pseudocode is **not** taken as authoritative.

Observed emulator: Unicorn 2.1.4, P5600, CP0 status `0x24400004` (CU1/FR enabled).
Captured replay FCSR reads `0xc0004`: retain its NaN2008/ABS2008 mode rather than
pretending the runtime used legacy NaN mode. The successful capture visits
3,749,784 hooked instruction addresses, including intercepted PLT entries and the
sqrt primitive. That count is not a time measurement and does not reproduce the
historical 112 ms wall-clock duration.

## Actual call contract

`GetFirstFloorDetectNew` at `004054a0` reads string members `scan1_path`,
`scan2_path`, `gcode_path`, checks their existence and passes them respectively
as table/reference scan, printed scan and reduced Gcode to `0040ad00`.
Missing/wrong-type parameters take code 103; absent input paths take code 102.
`0040ad00` calls `0040f548`, writes its integer to the output pointer, and returns
0 regardless of that inner value. The handler therefore serializes transport
success and the separate inner `result`; wrapper success is not a geometry pass.

`0040f548` loads the three JSON inputs. Failure to load them yields respectively
6, 7, or 8. Missing expected `tableN`/`scanN` keys yields -1 (`0xffffffff`). It
processes `min(table-object-length, scan-object-length)` indexed groups, not a
coordinate-nearest matching or a union of keys. An empty table or scan array in
an existing group assigns class 0 without invoking geometry. Malformed nested
array/type conversion is not comprehensively validated here.

## Coordinates, matrices, and arithmetic

Each JSON coordinate goes through `json_object_get_int`, integer-to-**FP32**
conversion, and **FP32 division by 1000.0**. The exact instructions at
`0040f8b8..0040f93c` include `cvt.s.w`, `div.s`, `swc1`; scan conversion repeats
this at `0040fbc4..0040fdc7`. This is not an all-FP64 pipeline. Decimal JSON input
precision beyond the integer conversion is not retained. Numeric units recovered
with certainty are raw integer units /1000; millimetres are the upstream Gcode
coordinate convention/inference, not a unit string embedded in this classifier.

The NumCpp float matrix stores rows, columns, size and data pointer at offsets
`+4,+8,+0xc,+0x14`; `00410c94` computes `(row*columns+column)*4`. Inputs become
N-by-3 row-major matrices. `004116a8` materializes column slices. `004126f8`
concatenates selected X and Z columns to form an N-by-2 X/Z matrix; it does **not**
apply a sensor extrinsic transform.

For each paired group, `0040e948` fits a least-squares line to table **X and Z**:

```
D = n*sum(x*x) - sum(x)*sum(x)
a = (n*sum(x*z) - sum(x)*sum(z)) / D
b = (sum(z)*sum(x*x) - sum(x)*sum(x*z)) / D
```

Those sums and algebra use FP32. `0040e694` evaluates `a*x+b` at scan X values.
`0040e6fc` computes the unsigned perpendicular X/Z line distance
`d = abs(a*x + b - z) / sqrt(a*a + 1)`, again in FP32. The sign test is separate.
The second column of the reassembled X/Z matrix is used as the line ordinate;
it is not the original physical Y coordinate. Scan Y is used only by the later
Gcode bounding-box fallback. There is no full 3D point registration, ICP, plane
fit, scan-to-scan point correspondence, rotation or rigid translation here.
The line's slope/intercept is the local table normalization, not the separate
`lidarCalib` executable's numerical calibration algorithm.

## Per-group classification: recovered predicates

Let `pred=a*x+b`, and define:

```
B = {scan indices with d > float32(0.055) AND z < pred}
H = {scan indices with d >= float32(0.4)}
```

Raw anchors: `0040ed44..0040ed64` uses strict `c.lt.s` for the 0.055 mask;
`0041307c` is array `<`; `00413498` is logical AND; `004131f4` is inclusive
scalar `<=` array. The masks are materially different:

| Condition | Returned group class / side effect |
|---|---|
| B is empty | Use reduced-Gcode box fallback below; class 2 or 20 |
| B nonempty, size(H) < 60 | Compute FP64 mean(d[B]); class 3 if mean < 0.05, otherwise 0 |
| B nonempty, size(H) >= 60 | Class 1, output count=size(H), output height=float32(FP64 mean(d[H])) |

At `0040f370` the cutoff is `sltiu ... 0x3c`; equality 60 takes class 1.
`0040f398..0040f3a8` converts the FP64 mean back to FP32 for the height output.
`0040f3d8..0040f3e4` compares the other mean against FP64 0.05.
The global `mean` body is recovered from actual words at
`00411ad4..00411b10`: load FP32, `cvt.d.s`, `add.d`, unsigned-size integer
conversion through `cvt.d.l`, then `div.d`. Its odd-FPR instruction at `00411b04`
is valid in FR=1; the decompiler's `halt_baddata` is a recovery failure, not an
observed classifier failure.

**Important semantic limits:** B selects one side of the fitted line, but H
includes both sides once B is nonempty. A synthetic test with one negative-side
0.056 point and sixty positive-side 0.4 points still returns class 1/count 60.
For ordinary finite distances, class 3 appears structurally unreachable: every
member of B already exceeds approximately 0.055, so its FP64 mean cannot be less
than 0.05. This is a bounded mathematical inference, not an executed class-3
example or a claim about overflow/NaN/memory-corrupted inputs. Do not assign
unproved physical labels such as under-extrusion or lifted filament to classes.

### No-B fallback and reduced Gcode

Scan X/Y extrema define an expanded inclusive rectangle:

```
min(scan X)-1 <= gcode X <= max(scan X)+1
min(scan Y)-float32(0.3) <= gcode Y <= max(scan Y)+float32(0.3)
```

Any reduced-Gcode row inside this rectangle gives class 2; no row gives class
20 (`0x14`). Gcode Z is loaded/scaled but is not used for this decision.
This is a spatial coverage/expectation gate, not comparison of printed point
height against Gcode Z. The box uses scan extrema, not table extrema.

## Final aggregation

Compute FP32 percentages `p1,p2,p3 = (class-count / processed-group-count)*100`.
Class 0 and class 20 remain in the denominator. Return 1 if any of these hold:

1. Any class-1 FP32 height, promoted to FP64, satisfies `height - 1.8 > 1e-6`.
2. At least two class-1 outputs have integer count >2.
3. `p1 - 10.0 > 1e-6`, `p2 - 50.0 > 1e-6`, or `p3 - 50.0 > 1e-6`.

Otherwise return 0. Exact FP64 constants and raw load sites are retained at
`0041a258..0041a270`; comparison/branch instructions are at
`004100bc..00410180`. The two-count rule is not merely the percentage rule:
two class-1 groups among twenty are exactly 10% but still fail the count gate.
Because a class-1 count is already >=60, the >2 check is redundant for each
valid class-1 individual, but the **two groups** requirement is not redundant.

## Executed boundary tests

The retained batch passes **8 unittest methods**, with synthetic subcases:

- 0.055 vs 0.056 signed offsets: class 2 vs 0 with Gcode present.
- Sixty points at 0.399 vs 0.400: class 0 vs 1; 59 vs 60 points at 0.400:
  class 0 vs 1. Positive-only offsets take the no-B fallback.
- Slope 1: vertical offsets 0.565 vs 0.566 straddle orthogonal distance 0.4;
  a large synthetic Y shift leaves that geometry classification unchanged.
- Exact rectangle X/Y edges included; one raw unit beyond excluded.
- One vs two class-1 groups out of ten; class-2 50% vs 60%; one class-1 mean
  height 1.800 vs 1.801 among ten; two class-1 groups among twenty.
- Mixed-side H membership, missing named groups, JSON-load error slots,
  and existing empty groups.

The harness was introduced test-first: the initial run failed because `replay`
was missing; the next exposed an unimplemented imported `sqrtf`. An initial
hypothesis that an unchanged scan must be class 0 was falsified by native code
(class 2 with Gcode present); the test was corrected against the recovered
fallback contract, not by altering firmware behavior. Additional tests characterize
existing saved-binary behavior; they do not claim a red test for each already
implemented firmware branch. Test output is `tests.txt`.

## Unresolved / excluded boundaries

- Physical origin, axes/handedness and upstream raw-to-world calibration, wire
  protocol, lidar module firmware, and timing are not recovered by this replay.
- The 1e-6 epsilon and class-3 branch are raw-instruction recovered; no
  representable immediately-adjacent epsilon test or finite class-3 example is
  claimed. JSON integer quantization already limits simple offset probes.
- Degenerate examples are observations, not supported measurement inputs:
  one-point and constant-X table fits propagate invalid FP state and still
  returned class 2/final 1 in this emulator. See `degenerate-observations.json`.
  Empty top-level objects encounter an unimplemented imported `strlen` while
  handling an empty-array path; the harness fails closed there. This is not a
  successful empty-dataset replay or proof of the printer's exception behavior.
- Actual json-c parsing edge cases, type coercions, overflow, allocation failure,
  locale, libc errno, exception unwinding, libm NaN payload behavior and nondefault
  FCSR modes are not reproduced. Unknown imports stop execution.
- `group_outputs` count/height fields are meaningful **only for class 1**;
  other classes leave those output slots unchanged.
- Captured scalar log counts corroborate ten saved groups; they do not prove
  the role of an initial extra read, acquire wire/module samples, or make this
  optical ground truth. No previously unproven initial-read role is asserted.

## Reproduction

With a local interpreter containing Unicorn 2.1.4, pyelftools and Capstone, run:

```
python -m unittest discover -s docs/audit-2026-10-15/evidence/first-layer-geometry -v
python docs/audit-2026-10-15/evidence/first-layer-geometry/export_raw.py
python docs/audit-2026-10-15/evidence/first-layer-geometry/replay_capture.py --private-dir PRIVATE_POINTCLOUD_DIRECTORY --output RESULT_METADATA_JSON
```

The capture driver asserts the independently observed expected result/classes and
never emits or persists input arrays. The binary digest is checked before every
replay. No network/install/device access is needed.
