# PA image scoring recovery — 2026-10-15

## Outcome: decision replay recovered; image inference not closed

The actual PA implementation is **`/usr/bin/yolo_attention`**, called as a separate process by master-server. It selects **`best_ll.param` / `best_ll.bin`**, not the ordinary `libncnn_yolov5.so` camera detector's `yolov5n` / `ywjc` branches. No Python PA extension is needed by this recovered path.

The six saved label files independently replay to **0.024** using the recovered selection mathematics. The selected frame is 0; the fitted reversed region index is **1.603644201684345**, which rounds to 2. Original MIPS instructions for the final mapping also produce **0.024** under bounded offline emulation. This is **not** a complete JPEG-to-PA replay: NCNN inference and the vendor OpenCV SVD solver have not been executed. A matching result does not close those gates.

No printer, API, SSH, network probe, serial port or hardware control was used. No Git operation was performed. Original captured files and vendor binaries were not modified. All 18 relevant original files (six raw JPEGs, six annotations, six labels) still match their acquisition-manifest SHA-256 hashes. Raw records, images, weights, and bulk decompilation remain private outside the repository.

## Evidence and identity

Public-safe evidence: [`../../evidence/pa-scoring/`](../../evidence/pa-scoring/).

- `source-bindings.json`: exact artifact identities, graph metadata and procedure VAs.
- `replay_labels.py`: recovered label-decision mathematics, using host logarithm and an analytic two-column least-squares solve, **not vendor SVD**.
- `native_tail.py`: reads the authorized ELF and executes only original final-mapping arithmetic with Unicorn P5600, CU1+FR enabled. The finite scalar `round` dependency is explicitly intercepted; ostream I/O is omitted. No machine-code bytes are embedded in the script.
- `test_replay_labels.py`, `test_native_tail.py`, `test-results.txt`: six passing tests. Tests first failed for missing replay functions, missing mean gates, and an initially incorrect upper clamp; these failures were observed before their implementation/fix.
- `verification.json`: concise execution results and explicit unexecuted dependencies.

Private evidence relative to the enclosing `i-w` directory:

    work/raw-lidar-print-20261015-01/analysis/pa-scoring/

This contains input hash verification, real label replay output, original-instruction visitation, and private `native/` exports/logs. It must not be published. These are standalone Ghidra exports and local execution evidence, not REA-server Evidence IDs. Shared REA targets were not changed.

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| master-server | 828472 | `d5cc231a4cf945886fa95dd70c37e52c2414b637b27742732815c4f2604a8d66` |
| yolo_attention | 2395228 | `b603acc415b45c72ed1a6b30524078d07d240d63aad426d2288811db78ce9f1d` |
| best_ll.param | 15506 | `cb4b958d4d4a828ce3c7b9a6047c7116f631b2632ac9125fe9f6c3bbe13c2ac8` |
| best_ll.bin | 1796080 | `13734c417f2205b8e11b13a5949bc990e18f39abd541ed272262bd3e8ef4b623` |

## 1. Actual caller and implementation

Master's relevant wrapper starts at **0x441368**, ending before 0x443a6c. Its later basic blocks were absent from the earlier usable pseudocode because of unsupported FP64 instructions and inferred control-flow termination. The exact `flowImgAiDetect2 result` / `fail` strings and callers exist in this ELF; absence from a truncated pseudocode search was not absence of implementation.

At **0x443760–0x4437a4**, master formats the command as:

    yolo_attention <flowdetect_img-directory/> <same-directory/>

It invokes command-output collector **0x49715c** with a **3000-byte** output buffer. At **0x443818–0x4438a8** it searches stdout for `End Position`, then parses `End Position = %lf`. The destination was initialized to zero. At **0x4439d4–0x4439e8**, only a strictly positive parsed value takes the success path; otherwise the flow-detect failure path is used. This is a process/stdout contract, not a direct call to an exported Python symbol named `flowImgAiDetect2`.

The old master branch that invokes one image at a time and parses `Detect over` with class-priority filtering is **not** the captured directory-based path. Do not use its label-0/label-1 rules to explain this run.

`yolo_attention` entry/main **0x4116fc** requires argc 3. The branch selected by the directory name containing `img` calls OpenCV glob, decodes each input in color (`imread(...,1)`), invokes detector **0x414cd4**, writes its labels/annotations via **0x4140b0**, and finally calls **get_GaussianFitFun_results at 0x412f70**. Directory glob is collected before the drawing loop. Do not run the vendor command directly on the preserved acquired directory: a repeated invocation can encounter existing generated files and label output uses append mode. A future image replay needs a fresh private staging directory with only the six original inputs.

The executable's declared dynamic dependencies include OpenCV 3.4 core/imgproc/imgcodecs/highgui/videoio, libgomp, pthread, C++ runtime, libm, libgcc and libc. Its NCNN implementation is linked into the executable; it does not call the generic camera detector library.

## 2. Model, full-frame preprocessing and regions

Detector **0x414cd4** actually passes `/usr/lib/yolov5/best_ll.param` and `.bin` to its model loaders. It submits blob **`in0`** and extracts **`out0`, `out1`, `out2`**. These names are code-selected, not filename-based guesses. The model parses as **213 layers / 249 declared blobs**. Each terminal head concatenates 18 detection channels and 3 auxiliary channels, giving **21 channels**: three anchors, one class, plus one auxiliary scalar per anchor.

Recovered preprocessing call sites:

1. Decode the complete JPEG as a color Mat. There is **no detected-rectangle crop before model inference** in this path.
2. Resize the longer side to **320**, preserve aspect ratio and truncate the shorter dimension to integer.
3. Pixel conversion selector **0x10002** is passed to NCNN's pixel-resize helper. BGR-to-RGB is consistent with NCNN's convention; the full helper/channel-order implementation is not independently replayed here.
4. Pad each dimension upward to a multiple of **64**, split padding between opposite sides, fill **114.0**.
5. Null mean and three float32 scale factors **0.003921568859368563** (approximately 1/255).
6. Restore box coordinates by subtracting padding, dividing by resize scale, and clipping endpoints to source dimensions minus one.

The rectangles are **model-predicted bounding boxes**, not individually cropped geometric line-width samples. No conversion from pixels to millimetres was recovered in this scoring path. Target outer-wall width 0.42 is not an optical measurement.

### Proposal scores and threshold

Proposal decoder **0x413b30** calls logistic helper **0x411ff0**:

    sigmoid(t) = 1 / (1 + expf(-t))
    detection_probability = sigmoid(objectness) * sigmoid(best_class_logit)
    auxiliary_score = sigmoid(auxiliary_head_value_for_this_anchor)

A proposal is accepted when **detection_probability >= float32 0.25**. Auxiliary score is a **different** model output from detection probability. Its learned training target/physical meaning is not established by the binary; calling it measured width, confidence, roughness or corner error would overstate the evidence.

Code-selected anchor pairs are:

| Stride | Anchors |
|---:|---|
| 8 | (10,13), (16,30), (33,23) |
| 16 | (30,61), (62,45), (59,119) |
| 32 | (116,90), (156,198), (373,326) |

Proposals are sorted by detection probability and same-class suppression compares an overlap/union calculation against **float32 0.44999998807907104**, suppressing on a strict greater-than result. The decompiled intersection-Y calculation deserves instruction-level verification; this pass does **not** certify a generic textbook IoU replacement as byte-equivalent.

### Additional label-stage filters

At **0x4140b0**, boxes are sorted ascending by X. Widths **greater than 150 pixels** are removed (150 is retained). For adjacent boxes whose X difference is **less than 50 pixels**, both class 0 and both auxiliary scores in inclusive **[0,0.5]**, one box is erased. The shown comparison retains the lower auxiliary score; equality erases the current/right box. This counterintuitive rule is recorded as static recovery, **not native-tested**. Do not silently replace it with confidence-based duplicate removal. Equal-X ordering from `std::sort` and equal-probability ordering have not been tested.

## 3. Six-column labels and the two annotations

Internal Object layout is **28 bytes**:

    float x, y, width, height; int class; float probability, auxiliary_score;

Label writing at **0x414660–0x41476c** and adjacent instructions emits:

    class (x + width/2)/1600 (y + height/2)/1200 width/1600 height/1200 auxiliary_score

The denominators are **hard-coded 1600 and 1200**, not read from the current image dimensions. The acquired JPEG dimensions agree with them. Rows are output in the filtered left-to-right order. The last column is auxiliary_score, **not the percentage confidence**.

At **0x41485c–0x41489c**, the text format is:

    rect <auxiliary_score with 6 decimals> <100 * detection_probability with 1 decimal>%

Thus the decimal after `rect` and the percentage genuinely refer to different quantities. The saved annotation visually corroborates this distinction. Label text does not save detection_probability. Reconstructing all filtering and annotation decisions from the labels alone is therefore impossible: suppressed proposals and probabilities were not retained.

## 4. Exact recovered label-decision mathematics

`get_GaussianFitFun_results` appends `labels/`, enumerates `.txt` files, extracts the image number and places filenames in order using a static dictionary **"0"→0 ... "5"→5** initialized at **0x411354**. This does not rely on filesystem enumeration order for the normal six names. It reads **column 6** as double from each label row.

For each frame r:

    mean[r] = sum(auxiliary_scores[r]) / count(auxiliary_scores[r])

It selects the **first maximum mean** (strict improvement, so equal means retain the earlier ordered frame). The selected mean must be **strictly positive** and **at least double 0.3**. The selected frame index must be in **[0,6)**. These are mean-score gates, not probability/confidence thresholds for each rectangle.

The selected frame's score vector is reversed **in place** by **GaussianFitFunSolve at 0x41274c**, making the region indices right-to-left. It returns -1 if fewer than three scores are supplied. For n values after reversal:

    x[i] = i, for i = 0 .. n-1
    z[i] = log(score[i]) + x[i]^2 / 18
    [a,b] = least_squares([1,x], z), using OpenCV solve method 4 (SVD)
    u = b * 18 * 0.5
    if not (u >= 0): u = 0
    if u >= n: u = n - 1
    k = C round(u)       # halfway cases away from zero
    PA = 0.020 + (frame_index * 6 + k) * 0.002

This is a **fixed-variance log-Gaussian fit**, not an argmax of the six values and not a freely estimated Gaussian width. It uses the whole selected row. Arithmetic constants are code-referenced at **0x5e43d0–0x5e4408**.

**Important edge:** the upper clamp tests **u >= n**, not u > n-1. For six scores, u=5.8 remains 5.8 and rounds to 6. A test covers this recovered behavior; the Python replay initially clamped too early and failed that test. For an ordinary six-box row with left-to-right label index j, fitted index k corresponds to reversed j=5-k, giving the nominal mapping `PA=0.020+0.012*r+0.002*k`. This formula is software region-to-PA mapping, not a calibrated physical correspondence or independent accuracy proof.

## 5. Captured-run replay and actual execution

All six label files contain six rows, 36 records total. Reconstructed maximum-mean selection chooses **frame 0**. The double mean exceeds the 0.3 gate. Reversing that frame's saved auxiliary scores and fitting as above gives:

    fitted index:   1.603644201684345
    rounded index:  2
    selected PA:    0.024

The full means and inputs remain in private `label-replay-result.json`; no raw captured label rows are copied into public evidence. The answer agrees with the independently observed master result and applied Klipper telemetry, rather than substituting the observation as the replay output.

`native_tail.py` then executed **17 original instruction visits** around **0x41398c–0x4139d4** on the hash-bound yolo_attention ELF. It uses Unicorn 2.1.4's P5600 and CU1+FR; CP0 Status read back **0x24400004**. Original FP64 multiply/add constants yield **0.024**. It does **not** execute the original log, SVD, model or caller. The round call is replaced by an explicitly declared finite scalar host equivalent; call delay-slot argument loading and final arithmetic delay slot are executed from original bytes separately. This bounded test is not whole-function emulation.

The final unified local test run passed **6/6** tests, including reverse-index fit, exact 0.3 gate, below-gate failure, nonpositive-mean failure, first equal-mean selection, the upper-clamp edge, and native mapping (some assertions share a test). See `test-results.txt`. No model accuracy or physical printer test is implied.

## 6. Failures, ties and closure ledger

| Question / branch | Evidence / remaining gate |
|---|---|
| Actual caller, executable and selected model | Recovered from addressed call sites and graph; no generic-camera substitution |
| Six-label replay to 0.024 | Real execution passed; original final mapping arithmetic corroborates |
| Mean ties | First ordered maximum; synthetic replay tested |
| Region rounding ties | C round call recovered; finite scalar shim used; vendor libm tie behavior not executed |
| Empty/missing labels directory | opendir failure prints an error; empty collection reaches unsafe/unchecked accesses in shown code; **not executed** |
| Unknown/duplicate filename keys | Dictionary lookup can insert a default index; missing/extra files can leave empty slots or overwrite entries; **not supported by replay** |
| Missing fields / malformed numeric lines | Sixth double is indexed without a proven length guard; **not executed** |
| Selected mean <=0 | `ERROR INPUT !!`; reconstructed guard tested |
| Selected mean <0.3 | `ERROR Max value !!`; reconstructed guard tested, equality accepted |
| Selected frame outside 0..5 | `ERROR MEAN list !!`; static only |
| Fewer than three selected scores | Fit returns -1; caller prints `End Position = -1`; static only |
| Zero/negative individual scores, NaN/Inf | Log/SVD/nonfinite behavior **not certified**; do not equate host exceptions to vendor handling |
| Model load/extract error, bad JPEG/shape, allocation failure | Not fault-tested; error propagation remains open |
| NMS, width/neighbor filters, equal-X/probability cases | Static recovery only; exact native branch tests remain open |
| CLI/output collector failure, missing result marker, parse failure | Master failure path statically located; not whole-caller fault-tested |
| Pixel preprocessing and all 213 model layers | **Not numerically replayed** |
| Learned auxiliary score's training/physical semantics | Unknown; model predicts a score, not independently measured millimetres |
| Vendor SVD equality / near-half-boundary selection | **Not executed**; analytic host solve is not a bit-equivalence proof |
| Geometric accuracy / optimal PA / physical safety | Not established by this work |

The local numerical venv has Unicorn, Capstone and pyelftools, but no NCNN/OpenCV/NumPy/Pillow inference stack. A local PATH search returned no `qemu-mipsel` or `qemu-mipsel-static`; `wsl.exe --list --quiet` returned no distribution names. No runtime installation or network download was attempted. The supplied executable requires MIPS OpenCV 3.4 and a statically linked NCNN runtime; simply loading its ELF on Windows or substituting the generic detector is not a valid replay. Recovering/hosting the actual preprocessing, quantized model execution, output tensors and postprocessing remains necessary for **independent image-to-value closure**.

Ghidra's default 32-bit import truncated at odd-FPR FP64 instructions and inferred nonreturning helpers. A private fresh MIPS64/32-address o32 view plus forced function bodies recovered the missing arithmetic/control flow, but that import reached its analysis time budget and retains p-code warnings. Only corroborated call sites/instructions are used here; its wholesale pseudocode and ABI types are not accepted as original source. No bulk exports belong in the public project.
