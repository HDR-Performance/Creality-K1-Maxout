# Offline detector / camera review — 2026-10-15

## Outcome and boundary

**Capture control ABI and file handoff recovered; detector/model contract substantially recovered, not numerically or operationally verified.** No printer communication, vendor program execution, library loading, camera access, or inference was performed. Analysis reads only the selected immutable-root firmware and permitted model metadata. No identities, credentials, calibration, print files, or cryptographic material were examined.

Source root: `dumps/active-1.3.3.46/rootfs`. This is the supplied hash-bound acquisition; this pass hashes its selected files but does not reacquire or independently revalidate the live printer binding. New standalone-Ghidra evidence is under [`evidence/native-detector`](evidence/native-detector/). It is **not REA server Evidence** and does not alter shared REA state.

## Evidence and coverage

- `manifest.json`: SHA-256, byte sizes and actual bounded commands for `libai_capture.so` (5,692 bytes), `libshm.so` (6,768), `libncnn_yolov5.so` (2,436,948).
- `camera-manifest.json`: `cam_app` (27,864 bytes), hash and command.
- `recovery-manifest.json`: final detector recovery pass; use this with the current detector output, not the initial pass alone.
- `*-focused.c`, `*-focused.asm`, `*-functions.tsv`: addressed pseudocode, assembly, inventory/selection. Detector export is focused, not a whole-library semantic audit. Small capture/IPC libraries and camera orchestration were exported more broadly to close producer/consumer links.
- `selected-code-data.json`: only selected code-referenced model names, blob names, labels and float constants, plus model-weight hashes. ELF VAs for libraries are **0x10000 below Ghidra import addresses**; camera/engine executable addresses are not rebased this way.
- `model-metadata.json`: format-aware `.param` parsing with hashes, declared/parsed layer counts, graph terminal blobs, inputs and tail records. Weight `.bin` files were hashed, not executed or tensor-decoded.
- Existing evidence reused: `evidence/native-enhanced-v3/ai_engine-decompiled.c`, especially `ai_engine_read_write` at `00401000` and `start_ai_engine` at `00401434`; `ai_capture-decompiled.c` corroborates the shared-library request path.

Ghidra 12.1.4 ran sequential fresh unique projects with `-max-cpu 2`, analysis limit 240 seconds/file, outer deadline 420 seconds/artifact, `-deleteProject`. All final artifact processes returned 0. Logs retain decoder/analysis warnings: successful process/decompiler status does not imply correct types or exhaustive control-flow recovery.

### Important recovery limitation

Initial detector pseudocode stopped after its border-copy call because Ghidra incorrectly inferred a non-returning helper. The final script clears inferred non-return flags and instruction flow overrides in the detector, and restores its body to `00031c00–00032fbf`. This range is independently supported by its exported ELF symbol: value `0x21c00`, size `5056`. The recovered output now includes extraction, proposals, sorting, suppression, coordinate restoration and return. Helper pseudocode still has MIPS floating-register/type artifacts, exception-path confusion and indirect-call uncertainty. It is not source code or a complete numerical specification.

## 1. Real capture data flow

```text
start_ai_engine(camera selector, mode, Results*, count*, annotated-output path)
  -> ai_snapshot(camera selector)
     -> one-byte named POSIX SHM request, semaphore-protected copies
     -> cam_app's frame loop observes request == 1
     -> cam_app writes captured compressed image bytes to selected .jpg file
     -> cam_app sets response 0 on nonnegative write, -3 on negative write
     -> requester observes non-1 response, resets control byte to 0
  -> ai_engine_read_write(selected .jpg path, mode, ...)
     -> cv::imread(path, 1)
     -> detect_yolov5(Mat, vector<Object>, mode string)
     -> get_results(..., Results*, count*, mode string)
     -> draw_objects(...) only when returned count > 0
```

This is **not image pixels transported in the one-byte SHM object**. The image payload crosses a file boundary. Camera producer evidence: `cam_app-focused.c` `_ftext` at `00401240`, initialization around lines 575–610 and request handling around 815–863; file writer `00404f78`. In the same loop, the captured buffer subsequently feeds the JPEG decoder and streaming-buffer path. Those streaming buffers are separate from this request byte; their complete ABI is not recovered here.

| Selector | PID-file path | SHM object name passed to API | Image file |
|---|---|---|---|
| zero | `/var/run/main_ai_image.pid` | `main_ai_image` | `/usr/data/ai_image/main_capture.jpg` |
| nonzero in library | `/var/run/sub_ai_image.pid` | `sub_ai_image` | `/usr/data/ai_image/sub_capture.jpg` |

The CLI normalizes numeric arguments greater than 1 back to zero; the library itself branches on zero versus nonzero. Paths above are literals selected by actual call-site branches, not evidence that those files were inspected or exist at runtime.

`libai_capture.so` `ai_snapshot` (`00010a80`) writes byte 1; polls with `usleep(10000)` for at most 150 reads while the byte remains 1; then writes zero and releases its attachment. Its nominal polling-sleep budget is 1.5 seconds, **not a bounded wall-clock timeout**: semaphore waits, scheduling and I/O can add unbounded delay. Poll exhaustion returns -3; generic error paths return -1. Producer -3 and requester timeout -3 are indistinguishable at this boundary. Successful completion returns the observed byte (normally 0).

## 2. Shared-memory ABI

`libshm.so` `ipc_shm_alloc` (`00010cf0`) allocates a **process-local 24-byte handle**, not a shared header:

| Handle offset | 32-bit field inferred from accesses |
|---|---|
| `0x00` | duplicated SHM-name pointer |
| `0x04` | SHM file descriptor |
| `0x08` | mapped byte capacity |
| `0x0c` | mapping pointer |
| `0x10` | named semaphore pointer |
| `0x14` | duplicated semaphore-name pointer |

For capture, mapped capacity is exactly **1 byte**, with no header, length, timestamp, frame number, generation, checksum, or correlation ID in that object. `ipc_shm_alloc(name, size)` passes `name` unchanged to `shm_open`; semaphore name is formatted `/%s`. Thus the semaphore corresponding to `main_ai_image` is `/main_ai_image`; POSIX runtime acceptance/namespace behavior of the unslashed SHM argument was not exercised.

- `shm_alloc` (`00010ab0`): `shm_open(name,0x102,0x1b6)`, `ftruncate(fd,size)`, `mmap(0,size,3,1,fd,0)`. Raw target flag values retained rather than assuming host constants. The mapping is read/write and shared by the conventional target API meanings.
- `sem_alloc` (`00010c38`): `sem_open(name,0x100,0x1b6,1)`; initial count 1 when newly created.
- `ipc_write_data` (`00010f34`) / `ipc_read_data` (`00011018`): semaphore wait, copy at offset zero, semaphore post; lengths exceeding capacity are clamped, yet success returns 0, not bytes copied. This is mutual exclusion around individual copies, **not an atomic request transaction**.
- `ipc_shm_release_part` (`00010ec8`): semaphore close and unmap without unlinking object names, then free handle. Full release (`00010e58`) additionally unlinks both names.

### Static concerns, not runtime-proven incidents

1. `ai_snapshot` reads **one byte** from the decimal PID file before `atoi`; `cam_app` writes the full decimal PID plus NUL. Only the first local-buffer byte is explicitly initialized before that read. PID truncation/termination and therefore liveness checking require repair/validation before treating this as robust.
2. Independent clients can overwrite the single request/response byte, and one client can reset another request. No client correlation or freshness proof is present in this ABI.
3. `write_ai_image_file` opens with raw flags `0x302` (create/truncate/read-write on the target convention), writes once, fsyncs and closes. The caller treats **any nonnegative write count** as success; it does not require the requested image length. File replacement is not an atomic rename, and partial-write/failure/stale-image behavior is not tested.
4. `ftruncate`, semaphore post and several cleanup results are unchecked. The shown SHM release code has no descriptor close; error paths/duplicated-name lifetime deserve a dedicated leak review. Semaphore waits have no deadline in these wrappers.

These are code-grounded review concerns, not proof of exploitability, observed printer faults or physical safety failure.

## 3. Detector and model contract

### Mode selection and graph boundary

`ai_engine_read_write` selects an empty mode string by default and `ywjc` for numeric mode 1. `detect_yolov5` (`00031c00`) checks whether its mode string contains `ywjc`, then actually invokes file-loading helpers on:

- matching mode: `/usr/lib/yolov5/yolov5n-ywjc.param` + `.bin`;
- otherwise: `/usr/lib/yolov5/yolov5n.param` + `.bin`.

Both selected `.param` graphs parse as 173 layers / declared 197 blobs; both input `images` and terminate in `output`, `353`, `367`, exactly the names passed by detector input/extraction call sites. Each head is reshaped with three anchor groups: ordinary graph `1=8,2=3`; `ywjc` graph `1=6,2=3`. Together with proposal code subtracting 5 from the feature width, this supports **3 ordinary classes versus 1 foreign-object class**. It does not establish training provenance or accuracy.

`best_ll.param` parses as 213 layers / declared 249 blobs, input `in0`, outputs `out0/out1/out2`; it is **not selected by the reviewed detector branch**, and its contract does not match those blob names. This is a bounded call-path conclusion, not proof it is unused elsewhere. Its complete numerical/model semantics remain unverified.

### Preprocessing proved or bounded by code

- `imread(...,1)` supplies a decoded color OpenCV image rather than a raw sensor tensor.
- Detector reads Mat rows/columns/data; scales the longer side to **320**, preserves aspect ratio, and truncates the computed shorter dimension to integer.
- Calls pixel-resize/conversion helper `0003cf78` with numeric conversion selector **`0x10002`**. BGR-to-RGB is consistent with the NCNN convention, but exact channel-order implementation is **not fully traced in this pass**; retain this as an inference, not a proved tensor ordering.
- Pads each dimension upward to a multiple of **64**. Padding is split approximately equally, with remainder on the opposite side; border helper `00038200` receives border type 0 and float fill **114.0**.
- Subsequent normalization call `0003729c` is supplied null mean pointer and three equal factors **0.003921568859368563** (float32 approximately 1/255). This establishes the call-site normalization contract; a full independently reconstructed NCNN pixel/resize/normalization implementation is not verified.

### Inference and postprocessing

Recovered detector code creates a network/extractor, submits `images`, extracts three heads, and calls proposal helper `000305b0` at strides **8, 16, 32** with these code-loaded anchor pairs:

| Stride | Anchors |
|---|---|
| 8 | `(10,13), (16,30), (33,23)` |
| 16 | `(30,61), (62,45), (59,119)` |
| 32 | `(116,90), (156,198), (373,326)` |

- Proposal helper traverses anchors/grid cells, uses a logistic helper (`00030180`, expf of negative input), scans class scores and appends 24-byte Object records. Constant **0.25** is referenced by its objectness and combined-score comparison sites. This is not a threshold guessed from a model name or isolated string.
- Exact proposal coordinate/logit arithmetic is **not certified**: MIPS floating-register recovery introduces implausible casts and split-double expressions in pseudocode. Do not reuse that pseudocode as a mathematically equivalent detector.
- `00030314` sorts proposals descending by probability at Object offset `0x14`.
- The recovered detector inlines **class-aware** suppression: compares class fields, calculates intersection/union area and suppresses on IoU **greater than float32 0.44999998807907104** (approximately 0.45).
- Selected boxes are mapped back by subtracting padding and dividing by resize scale, then clipped to original image boundaries. Full edge-case equivalence, rounding, NaNs, invalid dimensions and empty extraction behavior remain unverified.
- Loader and extractor return/error handling is not proven adequate. No claim is made that model-load success, tensor dimensions or inference completion were tested.

### Results and labels

`get_results` (`00030a38`) converts internal **24-byte Objects** (`x,y,w,h,class,probability`) to a **24-byte Results record** (`class,probability,x,y,w,h`), and caps returned count at **20**. The caller must provide adequate storage; this routine has no explicit caller-capacity argument. It copies fields, not label strings.

Actual branch-selected label-pointer tables, also used for drawing, resolve to:

- ordinary classes 0/1/2: **`nozzle-blob`, `spaghetti`, `stringing`**;
- `ywjc` class 0: **`foreign_object`**.

This mapping is supported by code-selected pointer ranges and structured model class width, not a free-text string inventory. Drawing pseudocode mis-types the integer class field as tiny floating values; those are a decompiler artifact, not unusual class probabilities. Rendering/model label agreement is static evidence only.

## 4. Gates left open

| Gate | Status |
|---|---|
| Selected local artifact identity | hashed; manifest retained |
| Capture producer/requester and file handoff | statically traced |
| One-byte SHM + local handle ABI | statically recovered |
| Selected model graph inputs/heads/class widths | parsed and cross-checked with code |
| Threshold/anchor/label call-site constants | recovered with selected addressed data |
| Complete inference engine, numerical decoder and preprocessing equivalence | **unverified / partial** |
| Streaming memfd ABI, sensor/driver behavior, JPEG decoder correctness | **not fully traced** |
| Concurrent-client correctness, timeout robustness, file atomicity | **not runtime verified** |
| Model weight semantics, accuracy, false positives/negatives, latency | **unverified** |
| Print pause/resume correctness or physical safety guarantees | **unverified and out of scope for this offline pass** |

Machine-readable follow-up ledger: [`detector-camera-gaps.json`](detector-camera-gaps.json). This work does not support a claim of complete AI/camera reverse engineering or deployment readiness.
