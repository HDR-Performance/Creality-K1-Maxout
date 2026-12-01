# Owner-authorized homing observation

## Authorization and boundaries

The owner confirmed physical attendance, a clear bed/travel area and installed build plate, then explicitly requested homing first and a LiDAR bed-level scan only if confidence was sufficient. This renewed scope permits the normal homing operation, not speculative scan motions, heating, configuration saves, service restarts or firmware changes. The requested homing was completed; a LiDAR scan was not started because its safe entrypoint/geometry remains unverified.

## Preflight and action

Pinned-host-key SSH identity checks passed. Moonraker reported ready, print state standby, idle state Idle, no homed axes, and nozzle/bed heater targets zero. Only selected status fields and macro code were inspected; device calibration values were not acquired.

The live `homing_override` calls Creality `_HOME_X` and `_HOME_Y` twice, then `_HOME_Z`, and reloads the default bed-mesh profile. The dependent macros include controlled initial force moves, sensorless X/Y homing/backoff, a center-region move and pressure-probe Z homing. No heating or configuration-save command appeared in the inspected macro sequence. Low-level native probe implementation remains a separate recovery boundary.

Exactly one external G-code request was submitted: POST `/printer/gcode/script` with script `G28`. No G29, BED_MESH_CALIBRATE, LASER_CALIBRATION, manual jog, heating or save command was submitted. Internal G28 X/Y/Z operations come from the existing homing override, not external retries.

## Read-back verification

Evidence: `evidence/authorized-homing-20261015-111140/result.json`; preflight: `evidence/homing-preflight-20261015-110837/status.json`.

- Request completed after 63.65 seconds with HTTP 200 and result `ok`.
- The sampled homed-axis state progressed from empty to x, xy, then xyz.
- Final reported logical position: X 157.977, Y 145.834, Z 6.0, E 0.0.
- Klipper remained ready; print state remained standby. A subsequent independent status GET confirmed homed axes xyz, heater targets zero and idle-timeout state Ready.
- Both heater targets remained zero in every captured sample; no emergency stop was sent.
- Reported homing coordinates include transient out-of-normal-range values during the homing sequence. These are controller-reported coordinates during origin establishment, not camera observations or proof of physical travel beyond the machine.

No optical accuracy, endstop forces, collision clearance, actual nozzle/bed separation or comprehensive mechanical safety is established by API telemetry alone. The operator's view is independent evidence; it was not captured here.

## Why no LiDAR scan followed

The installed help lists pressure-probe/bed-mesh commands but does not expose a verified standalone LiDAR bed-scan G-code entrypoint. The saved vendor PRINT_CALIBRATION macro explicitly describes LASER_CALIBRATION as application-handled/unimplemented at that macro layer. The fully recovered middleware dispatch report additionally records an error-only visible `get_level_value` path. None establishes a safe full-bed optical scan route or its required height, exposure, motion synchronization and cleanup.

A successful home does not close those gaps. Therefore this run stopped after verified homing rather than substituting pressure-probe meshing, invoking application calibration blindly, toggling the laser directly or applying unverified scan movements. The next prerequisite is to trace the application's real scan orchestration and distinguish flow/first-layer calibration from bed-height meshing. No new calibration was saved by an explicit command from this investigation; the existing homing override does load its configured default mesh into runtime state.
