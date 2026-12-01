# K1 Maxout reverse-engineering dossier

## Current scope and status

The owner first paused all printer communication while asleep, then renewed read-only access. Later explicit staged authorization permitted one standard G28 homing request, which completed and was read back independently. The owner then operated a calibrated print while a passive recorder observed selected telemetry and existing log events. That recorder is now stopped at the owner's request. No speculative LiDAR scan, agent-started print, service change, firmware update, configuration-save or reboot was performed. Historical offline/read-only limitations remain historical, not a claim that the authorized homing never occurred.

The investigation is advanced but NOT complete. Inventory, matching hashes, parsed metadata and decompiler success are separate from complete semantic recovery, reproducible builds, and safe replacement firmware. No Maxout image is approved for flashing. The 18-gate completion-ledger.json keeps answered, partial, unresolved and authorization-blocked boundaries explicit; all its cited evidence paths were checked.

## Tool update

The active printer-firmware profile's reverse-engineer-anything skill was updated from upstream version 36 to 42 using the Hermes skill updater. The upstream bundle passed its security scan. Previous local content was backed up under the profile's backups directory, and a local live-embedded-firmware reference was retained alongside v42. Other profiles were not modified.

Updating skill instructions did not upgrade or reconnect the REA analysis backend. The last recorded connected backend identified itself as rea-agents 6.3.0; npm's latest version queried during the update was 6.5.0. Newer instruction examples are not evidence those tools are available in the connected session. The Windows REA native route rejected MIPS ELF; installed standalone Ghidra 12.1.4 successfully provided offline analysis instead, with separate provenance.

A full permitted-root rescan after explicit access renewal found no added/removed paths or recorded immutable/effective hash/metadata/exclusion/error changes relative to the baseline. Firmware metadata still reports 1.3.3.46 and kernel identity 4.4.94. Updating the analyst skill did not establish any printer firmware change. See live-deeper-findings.md and evidence/live-rescan-20261015-092432/comparison.json.

## Acquisition and byte identity

See acquisition-coverage-current.json and file-coverage-current.json for the current export-aware coverage. Original acquisition-coverage-summary.json and file-coverage.json remain as the earlier checkpoint; full manifests are under evidence/.

- Immutable /rom inventory: 10,792 entries, including 9,318 regular files.
- SHA-256 obtained for 9,185 permitted regular files; 133 sensitive/configuration files excluded from content inspection; zero immutable read errors.
- All 9,185 compared files match the saved extracted 1.3.3.46 filesystem byte-for-byte by SHA-256.
- 5,322 matching-path effective code hashes were obtained: 371 differed from immutable files. Another 303 effective reads failed and remain explicit, not silently treated as unchanged.
- 776 additional effective code files were inventoried. All 1,147 added/changed files requested for collection were acquired and independently matched their recorded live hashes; none missing.
- Nine selected OTA/RTOS/kernel/rootfs/eMMC boot regions match their saved decompressed backups. Identity, calibration, userdata, overlay and protected-storage regions were excluded from this block comparison.
- The OTA selector record is newline/NUL-terminated ota:kernel2; current kernel command line selected partition 8. Root selection does not prove rollback behavior or slot health.
- 700 permitted immutable files parse as MIPS ELF32. Metadata classification is not an algorithm audit of all 700 files.

Private acquisition archives and effective-code bytes remain in the sibling work/live-readonly-2026-10-15 directory. Original firmware and existing evidence are preserved. Do not publish generated native pseudocode or vendor blobs as original project source.

## Existing verified reports

- interfaces-review.md / interfaces-gaps.json: Klippy JSON/ETX protocol, source-version comparisons, packaged MCU dictionaries, update-script and LiDAR integration boundaries.
- ota-review.md / ota-gaps.json: shell updater data flow, selector failure propagation, shared overlay and peripheral-update risks, build-image provenance contradictions.
- native-ai-review.md: initial AI middleware and LiDAR native analysis. Its old 9-of-34 handler-body limitation is superseded at acquisition/decompilation level by native-enhanced-v3; semantic review of the new bodies is a separate report.
- evidence/ota-offline-decryption-verification.json: both saved 1.3.3.5 and 1.3.5.19 OTA headers decrypted independently and every archive member passed integrity testing; generated archive key was neither printed nor persisted.

## Completed offline checkpoint and verification

The following reports now exist and were inspected by the parent, with artifact checks retained separately:

- ai-complete-dispatch-review.md / ai-dispatch-schemas.json: all 34 known AI middleware handlers and both previously missing thread bodies reviewed; outer schemas and serial bindings recovered. Numerical correctness and physical safety remain open.
- master-server-review.md / master-server-gaps.json: selected SysV/protobuf orchestration, Klippy/AI transports and state gates; anchored to the older export and explicitly partial.
- network-services-review.md / network-services-gaps.json: HTTP route registrations, WebSocket commands, MQTT dispatch and consequential file/update handoffs. Security candidates are not validated vulnerabilities.
- controller-boot-review.md / controller-boot-gaps.json: native MCU/laser host update protocols, kernel CRC checks and boot/RTOS boundaries; installed controller and actual SoC bootloader policy remain distinct unknowns.
- detector-camera-review.md / detector-camera-gaps.json: capture/SHM ABI, selected model graphs and inference/postprocessing contracts; no inference or camera execution.
- prtouch-native-review.md / prtouch-native-gaps.json: real Cython binding/registration structures and selected sample/trigger logic. Use corrected/focused/init evidence, not the explicitly failed initial rebasing attempt.
- ota-payload-verification.md: strict offline verifier with test-first fixtures, independently extracted real packages and reconstructed-image reference comparisons.
- native-retry-verification.md: parent input/export checks, PDR recovery, three successful retries from four failed display functions, overlap instruction diagnostics and generated-evidence sanitization.

Parent execution returned: all 10 Python tests passed; the original local provisioning shell fixture returned provision-test-ok; both real OTA packages independently reverified as 6 matching images, 261 chunks and 271512280 payload bytes. All 34 AI handlers and 62 evidence line ranges passed the parent's structural checks. See evidence/parent-verification/project-checks.json, evidence-audit.json and ota-independent-summary.json. These are offline consistency/fixture tests, not native behavioral or hardware verification.

The PDR pass completed for six native service targets; some exact procedure entries overlap already-exported bodies. One large display function still times out after the separate 90-second retry. Input binaries remain unchanged. One generated vendor-default credential literal was redacted from display pseudocode; line counts/addresses and before/after digests are retained in the sanitization record, rather than preserving another plaintext copy.

## New native and live findings

- upgrade-native-review.md: master/app eligibility and download ownership, native executor, stdout-based success propagation, SWD boundary and cleanup/reboot handoff. Discarded child exit status and shell failure-propagation concerns remain; no failed update was induced.
- display-native-review.md: selected LVGL registrations, UI-to-protobuf commands, print/material/temperature/PID/update gates, and cached status/acknowledgment paths. These are UI checks, not hardware safety guarantees.
- public-bootloader-review.md: actual published board image, SPL paired-slot/root selection, direct-Linux handoff and separate main-U-Boot CRC checks, with raw-image mappings and instruction evidence.
- live-deeper-findings.md: renewed live comparisons show the selected installed SPL and main-U-Boot ranges differ from the published components only in build banners (eight differing bytes per component, none outside banner ranges). Thus recovered code/data are live-bound within those ranges; whole boot-prefix/GPT/environment/ROM/fuse identity is not claimed. Current selector and active kernel header agree with the recovered secondary-slot Linux inputs.
- Live IPC permission metadata and filtered startup MCU-version claims were observed without control messages or controller queries. 95 selected Moonraker/Obico Python/nginx software files were acquired and hash-verified; configuration/private data were excluded.

## Completed owner-operated print observation

live-print-lidar-findings.md documents the stopped passive capture: 909 telemetry samples and 3,656 filtered events, with no observed reconnect or telemetry error. The application selected pressure advance 0.024, which Klipper independently reported as applied; it performed reference-table and printed-first-layer optical scans and accepted classifier result 0. This closes selected normal-workflow observation gaps, not image/geometry algorithm recovery or physical accuracy. The operator—not the agent—started/calibrated/cancelled the print. Raw payloads were absent from that original passive capture.

raw-print-artifact-capture.md documents the subsequent explicitly authorized read-only recovery of 21 run-generated artifacts: six raw images, six annotated images, six label files, paired ten-group point clouds and reduced G-code reference points. All source/local hashes match; all twelve JPEGs decode at 1600x1200. The private dataset now closes that raw-input availability gap, not scoring/geometry/module-firmware recovery. Stored machine calibration, full user print files and general camera photos remain excluded.

## LiDAR isolated test checkpoint

lidar-result-bridge-tests.md records an actual-instruction emulator run of the saved middleware result bridge: 10 unittest methods pass and 18 synthetic-output scenarios are retained under evidence/lidar-bridge/. This verifies selected text/status/zero-offset acceptance behavior with intercepted dependencies, not the lidarCalib point-cloud geometry, optics or hardware. Numerical recovery is the current requested offline follow-up; no laser or motion test is authorized.

## Active milestone

Current requested milestone: offline LiDAR numerical recovery and validation against synthetic data, with the independently tested result bridge kept separate from point-cloud geometry. Previous device-binding, updater and add-on findings remain retained evidence and open gates, not proof of complete firmware recovery. Boot runtime/ROM/fuses, peripheral flash identity and recovery safety remain separate boundaries. No active hardware test or flashing is authorized.

## Unclosed completion gates

1. Full native control-flow and state-machine recovery, including indirect dispatch, dependencies and error paths; not merely exported pseudocode.
2. Bootloader/SPL verification policy, boot selection, watchdog/trial state and proven recovery/rollback.
3. Actual installed peripheral MCU/laser flash identity and implementation versus packaged update images; startup version records are observed claims, not flash attestation.
4. Complete pressure-probe, LiDAR numerical/calibration and detector-model semantics; excluded per-device calibration remains private.
5. Effective add-on software in userdata, third-party service configuration and deployment-specific authentication; factory-root coverage is not a substitute.
6. Exact source/build provenance, reproducible toolchain/kernel/userspace/MCU builds, and byte-equivalent reconstruction where claimed.
7. Publisher-authenticity and signature verification at every update/boot boundary; archive passwords, CRC and MD5 are not authenticity.
8. Independently authorized future hardware safety, thermal shutdown, motion, peripheral-loss and recovery validation. None is permitted by renewed read-only access.

This dossier is a research checkpoint, not complete firmware reconstruction or a safe-flash declaration.
