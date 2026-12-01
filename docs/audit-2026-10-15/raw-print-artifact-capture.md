# Recovered raw inputs from the observed print

## Acquisition result

At the owner's explicit request to capture the missing raw images and point-cloud inputs, a new bounded read-only acquisition recovered **21 run-generated files**, totalling **2,889,037 bytes**. All remote SHA-256 digests match the saved local bytes. All selected files were regular files, stable during reading, and had modification times within the prior observation's printer-time window (with a five-second margin).

No print, motion, laser activation, camera acquisition, service restart, configuration edit or firmware command was issued. These were existing files from the completed owner-operated print. Stored factory/device calibration, configuration, credentials, general `main_capture.jpg` camera imagery and the full user print file were excluded. The reduced G-code reference below is generated geometric input for the inspected test, not the complete print program, and is retained privately.

Private dataset:

    C:/Users/db524/Documents/Codex/2026-08-16/i-w/work/raw-lidar-print-20261015-01/

Openable bundle:

    C:/Users/db524/Documents/Codex/2026-08-16/i-w/work/raw-lidar-print-20261015-01/captured-run.zip

Bundle SHA-256: `c7bb2f8fa9625a4dc972e701201adbf89b337cef05b1c6e72d3503a49a60f9fd`.

The manifest binds this acquisition to the earlier observation SHA-256 `df4c74a29d11ae2f4ea1da564ce728ea206c662209d398ebc0f0ae1361b4a3fd`. Vendor-generated filenames are preserved locally; source paths are allowlisted exactly, with symlink/nonregular/oversized/unstable/out-of-window inputs rejected. The dataset remains outside the distributable repository.

## Contents and real format verification

- **6 raw calibration JPEGs**: `flowdetect_img/FlowIrImage0.jpg` through `FlowIrImage5.jpg`.
- **6 annotated JPEGs**: matching `_draw.jpg` files.
- **6 text label files**: `flowdetect_img/labels/FlowIrImage0.txt` through `FlowIrImage5.txt`, containing **36 records total**, each with six numeric columns.
- **Reference-table scan**: `pointCloud/scan_table_point.temp`, valid JSON with ten groups `table0`–`table9`, containing **3,033 three-component points**.
- **Printed-first-layer scan**: `pointCloud/scan_first_layer_point.temp`, valid JSON with ten groups `scan0`–`scan9`, containing **3,298 three-component points**.
- **Reduced G-code reference**: `pointCloud/gcode_reduction_point.temp`, valid JSON containing **519 three-component reference points**.

All twelve JPEGs fully decoded with Pillow and are **1600×1200**. This verifies readable saved images, not undistorted optics or calibrated pixel units. A representative annotated image was visually inspected: six red rectangular regions surround parts of the printed pattern, with numerical labels/percentages. The six-column text rows have a leading class-like value, coordinate/extent-like fractions and an additional value. Their exact semantics, especially the relationship between the final field and the rendered annotations, are not established merely by resembling a familiar detection-label format. Do not prematurely call the last field measured line width, final PA score or calibrated confidence.

`manifest.json` retains exact source path, size, mtime, role and remote/local hashes. `inspection.json` retains image formats/dimensions and actual label/group/point counts. `capture-correlation.json` retains the independent comparison to the prior live retrieval-size logs.

## New correlation: eleven retrievals versus ten retained groups

For both the reference and printed-layer scans, the ten saved groups' point counts exactly equal the **last ten** of the eleven logged retrieval counts, after applying the recovered wrapper's scalar-count-to-XYZ division by three. This strongly supports an initial acquisition not represented as an additional saved group. It resolves the discrepancy at the count/sequence level; the initial read's precise purpose (priming, stale-frame removal or another role) still requires code tracing. Equal counts alone do not prove byte-for-byte identity to an unrecorded wire response.

## What this enables—and what is still missing

The paired reference/printed scans and reduced G-code points now provide the actual input set for reproducing this run's first-layer classifier result, rather than synthetic inputs alone. Raw and annotated PA images plus per-region text provide the next evidence for mapping the tested PA grid to image-region metrics. Acquisition does not itself recover that mapping or validate the selected value's optimality.

The exact scoring code, thresholds, coordinate transforms/units and model preprocessing still require static recovery and controlled offline execution. Module-internal firmware and raw UART/USB traffic were not captured. These saved JPEGs and decoded host-side point-cloud arrays are not a complete optical-sensor electronics/firmware dump. No additional print is necessary merely to begin analyzing the now-preserved inputs; new observation may still be necessary for intermediate quantities not retained in these files.

The earlier `live-print-lidar-findings.md` accurately describes the original passive log capture as lacking raw payloads. This later acquisition supersedes that data-availability limitation only; it does not retroactively make the original log recorder a full raw sensor capture or close algorithm/accuracy/safety gates.
