# LiDAR / image-calibration reconstruction milestone

## Requested outcome

Recover the PA scoring formula, first-layer coordinate transforms and defect thresholds, and the LiDAR module's internal implementation as far as the actual firmware artifacts permit. Independently reproduce the observed run, exercise recovered boundary/error behavior, then update the GitHub project with reviewed publishable code, tests and evidence-backed documentation. A successful normal-result replay alone does not close this milestone.

The existing GitHub repository is public: `HDR-Performance/Creality-K1-Maxout` (verified with authenticated gh). Current local branch is `agent/maxout-dev-image`, with existing untracked OTA-verifier/audit work. No branch reset, staging, commit or push was performed for this milestone. Existing open PR #1 concerns prior OTA/partition findings, not proof of this milestone's completion.

## Evidence already accepted

- Owner-operated live trace: selected PA 0.024 was independently observed in Klipper; first-layer result 0 was labelled normal/success and printing resumed.
- Fixed run inputs: six raw images, six annotated images, six numeric label files, paired ten-group point clouds and reduced G-code reference. All 21 source/local hashes match; images decode and all point arrays parse. Inputs remain private outside the repository.
- Prior native numerical subset: 14 actual-instruction tests were independently rerun and passed. These cover selected lidarCalib six-edge/outlier primitives, not the first-layer classifier or complete offset pipeline.
- Existing OTA-verifier suite: 10 tests independently rerun and passed. This is a regression baseline, not LiDAR-algorithm validation.

## Completion gates

### PA scoring

- [ ] Identify the exact implementation and model selected by the live `flowImgAiDetect2` path, not the generic chamber-camera detector by assumption.
- [ ] Recover image decoding, color order, orientation, crop/resize, detector outputs, annotation/label column meanings and units.
- [ ] Recover region-to-PA assignment, score formula, thresholds, selection/tie behavior, missing/invalid-region handling and all reachable fallback results.
- [ ] Independently replay the captured inputs and obtain 0.024 through the recovered calculation, not by hardcoding a value or fitting an arbitrary formula to one sample.
- [ ] Exercise synthetic/controlled cases at score, geometry and selection boundaries; retain exact native evidence where numerical instructions matter.

### First-layer geometry and decision

- [ ] Recover the actual newer first-layer classifier, including all three input roles and coordinate transforms/units.
- [ ] Recover filtering, correspondence, geometric features, category meanings, percentage denominators, thresholds, equality/tie handling and invalid-data behavior.
- [ ] Replay the paired saved scans and reduced G-code reference to produce the captured result/category outputs.
- [ ] Demonstrate threshold transitions with controlled perturbations and preserve untested domains explicitly.
- [ ] Explain scan/acquisition buffering from code; last-ten size agreement is supporting evidence, not a full buffer-lifetime proof.

### Module internals

- [ ] Establish which packaged/module firmware is actually available and its architecture, layout and command dispatch.
- [ ] Distinguish host-side algorithms, image models, module application, module boot/update protocol and optical hardware/calibration.
- [ ] Bind packaged artifacts to the installed module before treating them as its exact implementation.
- [ ] Recover the relevant sensor/coordinate/control behavior and verify what can be exercised safely offline.
- [ ] If installed firmware or required artifacts are unavailable, report the exact blocker and required additional evidence instead of claiming complete recovery. No hardware readout, read-protection bypass, flash/update, laser activation or speculative vendor execution is authorized by this milestone.

### Integration and publication

- [ ] Parent independently reruns delivered tools on real private inputs and checks assertions, source hashes, branch coverage and negative controls.
- [ ] Separate original-instruction execution, host-library substitution and reconstructed source implementations in every claim.
- [ ] Prepare portable clean implementations with synthetic CI fixtures; keep proprietary binaries, model weights, bulk decompilation, raw images/clouds, G-code, identity/calibration data and credentials out of the public repository.
- [ ] Review the exact staged diff and secret/data boundary; never use blanket staging of the untracked audit/evidence trees.
- [ ] Run affected and full applicable tests, then publish only when the user's requested closure condition is met or a narrower partial publication is explicitly agreed.
- [ ] Verify remote commit/PR contents and CI after publication. Current status is **not published** and **not complete**.

## Active work

Three isolated offline investigations were dispatched: PA scoring, first-layer geometry/thresholds, and module internals. Their eventual summaries are not accepted results until their artifacts and actual execution are checked by the parent. Printer recording remains stopped. No additional printer operations are being performed.
