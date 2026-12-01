# Live print calibration and LiDAR observation — 2026-10-15

## Result

The owner-operated print produced a real end-to-end trace of laser calibration, image-based pressure-advance selection, an optical reference-table scan, first-layer printing, a second optical scan, classifier acceptance and return to printing. The selected pressure advance changed from 0.040 to **0.024**, and independent Klipper telemetry confirms the applied value. The first-layer pipeline reported result **0**, explicitly labelled normal/success by the master service.

This advances the investigation beyond offline wrappers. It does not recover the image-selection mathematics, optical module internals, raw sensor coordinates/images, all failure cases or physical accuracy. In particular, the optical table scan is used in first-layer comparison; this capture does not establish that LiDAR replaces the pressure-probe bed mesh.

## Stop and evidence integrity

At the owner's explicit request, the local STOP flag was created and the observation process exited. Read-back state is `running:false`, finish reason `owner_or_operator_stop_file`, finished 11:39:00 UTC-07:00. The redundant scheduled stop job was removed and a subsequent job list was empty. No printer-control request was sent to end recording or cancel the print.

Private evidence directory:

    C:/Users/db524/Documents/Codex/2026-08-16/i-w/work/live-print-observation-20261015-lidar-01/

- `events.jsonl`: **4,657 records**, including **909 telemetry samples**, **3,656 filtered log events**, 91 heartbeats and one start event.
- First/last received records: **11:23:46.423353–11:38:59.619836 UTC-07:00**, span **913.196483 seconds**.
- SHA-256: `df4c74a29d11ae2f4ea1da564ce728ea206c662209d398ebc0f0ae1361b4a3fd`.
- Native sources retained: master-server 530, middleware 66, app-server 305, display-server 590, Klippy 2,165. Camera log was opened but yielded no retained events.
- Final heartbeat: zero telemetry errors, reconnects, rotations and oversized-fragment resets. It counted 72,316 inspected new log lines, of which 68,660 were filtered. These counters do not prove complete instrumentation or absence of events omitted by filtering/verbosity.
- `analyze_capture.py`, `test_analysis.py`, `analysis.json`, `key-events.txt` retain the offline reduction and source-line anchors. The first incomplete reducer failed its fixture test before implementation; the final fixture test and real-data reduction passed, including equality with final recorder counts.

Every line number below is a physical JSONL record number in `events.jsonl`, not a vendor source line or REA Evidence ID. Times are host receipt times. Embedded native log wall clocks are approximately one hour ahead (median displayed difference 3599.782 seconds); this is a wall-clock convention/timezone discrepancy, not proof of an hour of transport delay. Printer Unix timestamps, host receive time and API eventtime were retained separately. Per-source buffering prevents treating adjacent cross-source records as exact instruction ordering.

## Observed sequence

### 1. Laser calibration: approximately 11:28:24–11:28:40

Master logs `laser exists, state = 1`, starts laser calibration and enters `laser calibration run` (2656–2659). Middleware records calibration step 1 (2689–2690) and step 2 (2700–2701); the master subsequently records result 0 for both and ends the calibration stage (2697–2713). This confirms the two-step command path used in normal operation, not the mathematical meaning or accuracy of those steps.

### 2. Printed pressure-advance pattern and image analysis: 11:28:40–11:31:32

The master explicitly starts `ai flow detect take photo run` (2714–2716), reports target `outer_wall_line_width=0.420000` (2717–2718), and logs part of the generated calibration G-code. This is a commanded target, **not a measured 0.42 mm result**. The full user print file was not acquired.

Klipper telemetry observes **36 distinct positive calibration values**, spanning **0.020–0.090** and covering the 0.002-spaced grid. The chronological pattern is interleaved sweeps with resets, not a single monotonically increasing sequence. For example, one sweep is 0.020,0.032,0.044,0.056,0.068,0.080, followed by another beginning 0.022. `analysis.json` preserves the actual transitions and checks that no value in the stated grid is missing from the observations.

The master sets laser exposure to **9000** and gain **1000**, records repeated light-open/light-close result-0 operations, and invokes image analysis (3474–3545). These are raw device parameter values; their physical exposure/gain units are not established here. No camera frames were captured or independently inspected.

At 11:31:32 the service reports:

    [Flow]ai flow detect time = 31819 ms
    flowImgAiDetect2 result: pressureAdvance=0.024000
    flow detect effective value = 0.024

Anchors: 3582–3590. The master sends `SET_PRESSURE_ADVANCE ADVANCE=0.024` (3607), Klippy reports 0.024 (3596,3630), and independent periodic API telemetry changes to 0.024 (3598). Smooth time remains 0.04. Thus the result is not merely a UI message: the pressure-advance value is observably applied. Selection optimality, line-width/corner-error metric, image preprocessing and confidence are not exposed by these logs.

### 3. Optical reference-table scan before first-layer printing: 11:31:33–11:31:39

The master starts `laser quick scanning table run` (3603–3604), sets its coordinate mode, take-over mode 1 and point-cloud level 2, and logs `table scan_time = 960.00` (3608–3623). The time field's units/meaning are not independently established; it is not the measured duration of the entire stage.

The controller records **ten table scan indices, 0–9** (3651–3698). Middleware separately logs **eleven point-cloud retrievals** in this stage, with retrieval times **28–73 ms** and logged `pointCloudSize` **819–948**. Do not equate indexed scan groups and retrieval count: the extra acquisition's role still needs call/buffer tracing.

The recovered matching middleware wrapper treats the logged count as signed-16 coordinate elements and groups them into XYZ triples (`evidence/native-enhanced-v3/cx_ai_middleware-decompiled.c:3157–3185`). Consequently the sizes should not simply be described as that many 3D points. Raw coordinates were not retained in this capture. The table scan ends and the controller explicitly waits for first-layer printing (3702–3704).

### 4. First-layer printing and controlled pause: 11:31:41–11:32:55

Periodic print state changes to printing (3706). Klippy logs its first-layer boundary (3775), the controller records `first_layer_stop=1` and sends its pause-position macro (3780–3782). API state becomes paused at 11:32:27 (3779), and nozzle target changes from 260 to 170 while the bed remains at target 70. These are observations of the owner's normal workflow, not heater commands sent by the recorder.

### 5. First-layer optical scan and classification: 11:32:55–11:33:01

Master enters `first layer detect run` (3815–3817), again sets take-over mode 1/point-cloud level 2 and records ten scan indices 0–9 (3835–3907). Middleware logs **eleven retrievals**, **29–112 ms**, with `pointCloudSize` **909–1059**. The capture supplies counts/timing, not enough geometry to reconstruct a complete scan trajectory or verify scan height.

The actual middleware handler `GetFirstFloorDetectNew` receives table/scan/G-code-reference paths (3896), then the local LaserAi algorithm reports three category percentages (3897–3899) and result 0 in **112 ms** (3900). The master explicitly records `GetAiServerFirstLayerNewResult normal`, result 0 and `first layer detect success` (3913–3920).

The percentages were 0%,10%,0% for printed category labels 1,2,3. **They are not evidence that 10% of the print was defective.** Category meaning, denominators, decision thresholds and physical ground truth remain unverified. What is established is that this run was accepted by the controller and execution continued.

### 6. Resume, module state change and user cancellation

The controller clears the first-layer stop and sends `FIRST_FLOOR_RESUME` around 11:33:53 (3978–3981); API state returns to printing at 11:33:56 (3984). Around that time middleware/master record `laser_plugged=0` and `Serial Port Deinit` (3985–3995). This establishes a software disconnect/deinitialization notification, not proof of a physically unplugged device or an independently diagnosed failure.

The owner then cancelled the test print. API telemetry records both heater targets zero by 11:38:07 (4595) and print state cancelled by 11:38:20 (4614). Final captured state is ready with heater targets zero. No emergency stop, cancellation, shutdown, restart or other printer-control operation was sent by this analysis/recorder.

## Architectural conclusions and remaining boundaries

- The application/master service orchestrates optical calibration and scan phases above Klipper. A missing standalone LASER_CALIBRATION G-code is not absence of the feature. The owner was correct that the normal print workflow exercises it.
- Image-based pressure-advance selection and point-cloud first-layer inspection are separate stages with separate data paths. The live trace supports real use of the newer first-layer classifier, not merely presence of unused handler names.
- A pre-print reference scan and post-first-layer scan, plus a G-code reference, reach the classifier. This is stronger evidence of first-layer comparison than the earlier static graph alone. It is **not** proof of an optical replacement for the pressure-probe leveling mesh or automatic bed compensation.
- The captured run provides observable settings, call sequence, read counts, applied PA and accepted classifier result. It does not recover pixels, raw point-cloud payloads, serial wire traffic, exact geometric transforms, measured line-width series, threshold training/model internals, safety limits or recovery behavior.
- Next offline targets are the actual `flowImgAiDetect2` image-to-PA decision path and the master reference/printed-scan loops, including why each pass makes eleven acquisitions for ten indexed groups. Existing live trace anchors allow focused static analysis without another print or speculative hardware commands. Further raw-data capture would require an explicit narrow privacy/observability plan; no logging or tracing instrumentation was injected into this print.
