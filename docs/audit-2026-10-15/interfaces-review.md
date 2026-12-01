# Offline interfaces review — 2026-10-15

## Scope and evidence rules

Read-only static audit; no printer/device access, network requests, vendor executable/import execution, firmware flashing, or shared REA session changes. Only this report and `interfaces-gaps.json` are outputs. Private backups, identity stores and saved calibration were excluded. Paths in firmware source are interface names, not evidence those paths exist on a running device.

Absolute evidence roots:

- **A** = `C:/Users/db524/Documents/Codex/2026-08-16/i-w/Creality-K1-Maxout/dumps/active-1.3.3.46/rootfs`
- **B** = `C:/Users/db524/Documents/Codex/2026-08-16/i-w/Creality-K1-Maxout/dumps/rootfs-V1.3.5.19`
- **P** = `C:/Users/db524/Documents/Codex/2026-08-16/i-w/work/K1_Series_Klipper-1.3.3.5`
- **S** = `C:/Users/db524/Documents/Codex/2026-08-16/i-w/work/printer_1.3.3.46_snapshot`
- **K** = `A/usr/share/klipper`.

`A/...:line` is a source anchor; binary offsets are file offsets, not virtual addresses. JSON companion retains hashes, source comparison lists, endpoint registration anchors and parsed MCU dictionaries. Distinguish **source semantics**, **structured binary metadata**, and **strings only** throughout. Nothing here is runtime-verified.

## Outcomes

1. Klippy's concrete local interface is an AF_UNIX stream at `/tmp/klippy_uds`, using JSON records terminated by byte `03`; it is not itself an HTTP server.
2. Public 1.3.3.5 source corresponds closely, but not exactly, to installed 1.3.3.46 `.py` source. All seven packaged MCU images in A are byte-identical to their P counterparts and B counterparts; that does not establish reproducible builds or installed MCU contents.
3. MCU application wire schemas can be recovered directly from embedded zlib JSON, including numeric command IDs. This is stronger evidence than printable command strings. Numeric IDs differ between MCU families.
4. AI/LiDAR has a separate executable and update boundary. Source proves the laser hotplug UBUS call and serial path; `/tmp/ai_server_uds` and middleware operation names remain binary-string candidates, not a recovered complete request/response protocol.

## Klippy IPC: concrete source semantics

`A/etc/init.d/S55klipper_service:246-250` launches Klippy with `-a /tmp/klippy_uds`. `K/klippy/webhooks.py:104-123` binds AF_UNIX/SOCK_STREAM. Lines 225-255 split incoming byte streams on `b'\x03'`, preserving incomplete records; lines 274-276 JSON-encode responses and append the same delimiter.

Request shape: `{"id": <optional>, "method": <string>, "params": <object, default {}>}`. The parser checks dictionary top level, string method and dictionary params, but does not require a JSON-RPC version field (`webhooks.py:41-52`). Replies are `{"id": <same>, "result": <handler result or {}>}` or `{"id": <same>, "error": {"error":"WebRequestError","message":<string>}}`; absent/null ID produces no reply (`:29-36,92-102`). This is a source-derived schema, not a sent request.

Important methods, subject to module loading/configuration:

| Method | Input / output / side effects | Source anchor under K |
|---|---|---|
| `list_endpoints` | Output `{endpoints:[method strings]}` | `klippy/webhooks.py:304,346-347` |
| `shakehands` | Output state, state_message, shakehands_id (= request ID), curtime (= monotonic time) | `klippy/webhooks.py:349-357` |
| `info` | Optional object `client_info`; returns state/build/path information | `klippy/webhooks.py:362-375` |
| `emergency_stop` | Invokes printer shutdown | `klippy/webhooks.py:377-378` |
| `gcode/script` | Required string `script`; runs arbitrary G-code through the interpreter | `klippy/webhooks.py:432-447` |
| `gcode/restart`, `gcode/firmware_restart` | Run respective G-code; not bootloader flashing | same |
| `register_remote_method` | Required object `response_template`, string `remote_method`; connection-scoped registration. Outgoing callbacks combine `{params:kwargs}` with template, whose fields can override params | `klippy/webhooks.py:380-386,406-422` |
| `get_mesh` | Output `{probed_matrix: matrix}`; fallback `[[]]` on read failure | `klippy/extras/bed_mesh.py:140-146` |
| `update_mesh` | Untyped `probed_matrix`, default `[[]]`; mutates mesh/profile and invokes `CXSAVE_CONFIG`; returns matrix. Not read-only | `klippy/extras/bed_mesh.py:147-156` |
| `getAdxl345Status` | Samples accelerometer with dwell; output `{adxl345_is_exist:bool}`. Not merely a cached presence check | `klippy/extras/adxl345.py:185-199` |
| `breakheater` | Sets a heater-wait interruption flag when a heater is busy; does not directly mean heater power off | `klippy/extras/heaters.py:325-335` |
| `pause_resume/pause`, `/resume`, `/cancel` | Run PAUSE/RESUME/CANCEL_PRINT | `klippy/extras/pause_resume.py:127-132` |
| `pause_resume/set_print_first_layer` | Clears both first_layer_stop and print_first_layer; returns `{state:"success"}`. Name does not mean enable | `klippy/extras/pause_resume.py:63-68` |
| `pause_resume/check_continue_print_state` | Returns boolean file_state/eeprom_state; also has recovery-file cleanup / EEPROM-write branches, so not purely observational | `klippy/extras/pause_resume.py:70-105` |
| `getBootLoaderVersion` | Returns `{software_version: value}` from MCU constants, default empty string. Name alone does not establish that value is a genuine bootloader version | `klippy/extras/pause_resume.py:48-52` |

Companion JSON inventories literal `register_endpoint` / `register_mux_endpoint` calls, not a claimed live endpoint list. One apparent implementation mismatch deserves retention: `fan_feedback.py:51-52` registers `get_cx_fan_status`, but `:68-69` declares a no-request-argument function returning a dict rather than calling `web_request.send`. Normal dispatcher supplies a request argument (`webhooks.py:257-260`); if activated unchanged, this appears incompatible. Not runtime-tested.

### First-layer and reporting bridge

`virtual_sdcard.py:208-221` accepts `SDCARD_PRINT_FILE FILENAME=... ISCONTINUEPRINT=... FIRST_FLOOR_PRINT=...`. FIRST_FLOOR_PRINT uses raw `gcmd.get`, not numeric/boolean parsing: absent or actual False disables it; do not assume string `0` is False. At `:803-809`, after count_G1 >= 20, a recognized layer marker triggers `FIRST_FLOOR_PAUSE` and sets first_layer_stop. This is a Klippy scheduling/pause hook, not proof of an AI detection algorithm.

`K/config/K1_MAX_CR4CU220812S11/gcode_macro.cfg:230-234` explicitly comments that LASER_CALIBRATION is application-side/unimplemented there. No direct `ubus`, `lidar`, `laser`, `ai_engine`, `ai_capture` or `cx_ai` call was found in the 119 A Klippy `.py` files searched. This bounded negative does not include compiled wrappers or all native application code.

`K/klippy/extras/tool.py:5-31` proves a different file-based reporting bridge: a thread pings `api.crealitycloud.com` as a connectivity gate, then writes JSON to `/usr/data/creality/userdata/config/pipe.json` only when the file is empty. Fields are reqId (millisecond timestamp string), dn (hard-coded placeholder in source; value intentionally not reproduced), code (first `key`+digits token), and data. The file is a regular file created with touch, not a named FIFO; consumer/locking/HTTP upload implementation is not recovered. No connectivity command was executed in this audit.

## MCU application interface and update boundary

### Transport and packaged schema

Stock K1 Max S11 template `K/config/K1_MAX_CR4CU220812S11/printer.cfg:16-38` maps main `/dev/ttyS7`, nozzle `/dev/ttyS1`, leveling `/dev/ttyS9`, each at 230400 baud and command restart; host MCU uses `/tmp/klipper_host_mcu`. These are stock templates, not a claim about private active configuration.

`K/klippy/msgproto.py:8-35,37-85,117-135` defines identify IDs (response 0, request 1), frame size 5..64 bytes, length/sequence header, CRC16 and sync 0x7e trailer, typed variable-length integer and length-prefixed string encoding. IDs are obtained from the identify dictionary, not fixed across firmware. `serialhdl.py:68-101` requests identify chunks of 40 bytes with matching offsets, then parses the compressed dictionary. This application protocol is separate from mcu_util's boot/update transport.

All seven A `fw/K1/*.bin` contain parsable zlib streams with JSON keys commands/responses/config/enumerations/output/version/build_versions. Offsets and full command/response maps are in companion JSON. Representative offsets:

| Image family | Dictionary offset | MCU metadata | Build-version evidence |
|---|---:|---|---|
| bed0_100/110_G21 | 0x94ec | gd32e230x8, 72 MHz | `1.3.0.40-5-g6977eaff-dirty-...` |
| mcu0_110/120_G32 | 0x6868 | gd32f303xe, 120 MHz | same revision prefix |
| noz0_110_G30 | 0x6878 | gd32f303xb, 120 MHz | `1.3.1.2-4-gf6287322-dirty-20230718_134546-ubuntu` |
| noz0_120_G30 | 0x6878 | gd32f303xb, 120 MHz | `1.3.0.40-5-g6977eaff-dirty-20230711_100254-ubuntu` |
| noz0_110_S06 | 0x7f24 | stm32g071xx, 64 MHz | `v0.11.0-194-g0fe53d73` |

Concrete schema examples: GD32 command 47 is `config_hx711s oid=%c hx711_count=%c`, 45 is `query_hx711s oid=%c times_read=%hu`, 48 is `run_dirzctl oid=%c direct=%c step_us=%u step_cnt=%u`, 39 is `config_pres_prtouch oid=%c use_adc=%c pres_cnt=%c swap_pin=%u sys_time_duty=%u`. S06 instead assigns config_hx711s=35, query_hx711s=33 and run_dirzctl=36 and lacks the prtouch command family. Preserve per-image dictionaries; never copy numeric IDs between families. Dictionary recovery establishes declared schemas, not implementation correctness or electrical safety.

### Public MCU source: implementation versus declarations

`P/src/dirzctl.c:133-153` implements run_dirzctl: zero step count sets a stop flag; otherwise it configures direction, converts step_us to half-period clock ticks, doubles the step count for transitions and schedules the timer. `P/src/hx711s.c:128-140` implements query_hx711s by assigning the read count, setting the sample-start flag and rescheduling its timer. These corroborate selected MCU command semantics in public source, without proving instruction-level equivalence to packaged firmware.

In contrast, `P/src/prtouch_v2_compile.c:16-27` declares the prtouch command formats, and `:29-76` supplies sendf format declarations through a helper using zero-initialized locals; this file does **not** contain those command handler implementations. It is interface scaffolding, not a recovered pressure-probe algorithm. `P/src/command.c:28-31` stores a conditional 32-byte software_version object in `SV_SECTION`; the nearby dictionary firmware-version declaration is commented out. This further limits the meaning of the `getBootLoaderVersion` endpoint's dictionary lookup.

### Boot/update workflow, from source rather than usage strings

`A/etc/init.d/S13mcu_update` is the authoritative script boundary:

- `:22-53`: `mcu_util -i <tty> -c` handshake and `-g` get version. Script interprets 0=success, 1=timeout, 2=error (`:12-14`).
- `:70-107`: selects exactly one `<hardware-prefix>*.bin` in model firmware directory. Version example `mcu0_110_G32-mcu0_000_000`. It compares only three-character slices at offset 18 (`:97-99`), not a full semantic version ordering. Invalid underscore layout, FORCE selection, or unequal slices requests update; this is not anti-rollback validation.
- `:110-143`: `mcu_util -i <tty> -s` starts application; `-u -f <image>` performs update.
- `:145-238`: recognized board/model gates and serial-device existence gates. Main/bed/nozzle handshakes are independent. FORCE environment values select mcu0, bed0, noz0.
- `:242-329`: successful update records the selected filename stem as the version, rather than independently re-reading flashed contents. Writes `/tmp/.mcu_version`, object keys mcu0/bed0/noz0 (when attempted), each with serial and version strings. Failures may yield empty or unknown version strings.

This proves host invocation/selection semantics only. Authentication/signature checks, erase ranges, bootloader addressing, flash write alignment, checksum coverage, retries and power-failure guarantees reside in native updater/MCU code and remain unresolved. Firmware first words look compatible with ARM vector tables; those words alone do not establish flash partition boundaries. Do not treat command restart as a firmware-image update.

`A/etc/init.d/S57klipper_mcu:6-20,23-35` starts `/usr/bin/klipper_mcu -r`; stop writes `FORCE_SHUTDOWN` to host pseudo-terminal twice before stopping the process. This is a distinct Linux-host MCU boundary, not one of the three serial-board image flash operations.

## AI/LiDAR integration and independent updater

**Source-proven:** `A/etc/udev/rules.d/60-serial.rules:15-16,35` invokes cx_ai_crypto on ttyACM devices, assigns `/dev/serial/by-id/creality-laser`, and runs laser_status.sh; remove also invokes that script. No cryptographic handshake semantics are inferred from the executable name.

`A/usr/bin/laser_status.sh:21-47` selects exactly one `/usr/share/laser/fw/*.bin`, creates `/tmp/.laser_updating`, invokes `laser_ota_util /dev/serial/by-id/creality-laser <image>`, then removes the flag. Return 0 means no update and report; 1 means update success and no report; other returns report failure state. That convention is unlike S13's success=0 convention.

`laser_status.sh:52-85` proves concrete UBUS operations `ubus call laser set_state '{"laser_plugged": 1}'` on the report branch of add and the same call with 0 on remove. It derives a power-enable pin from USB topology and writes a laser object containing power_en_pin; no saved values were read. On add it may invoke laser_power.sh off until `/tmp/load_done` exists. `A/etc/init.d/S70cx_ai_middleware:6-24` waits while the update flag exists, then launches cx_ai_middleware; no timeout appears in this wait loop. This is startup coordination, not a proven cross-process exclusive lock.

**Binary strings only:** A/usr/bin/cx_ai_middleware is ELF32, little-endian, e_machine=8 (MIPS). Its strings include `/dev/serial/by-id/creality-laser` at 0x16404, `lidarCalib %s %s` at 0x166d8 and `/tmp/ai_server_uds` at 0x17ae0. Candidate operation strings at 0x17728..0x179b4 include open_flow, close_flow, get_point_cloud, get_level_value, set/get_point_cloud_level, module_restart, set_laser_open/close, fill-light open/close, create/get IR image, get_flow_detection[_new], get_first_floor_detect[_new], exposure/gain, ROI, point-cloud mode, offsets and version. Exact strings and offsets are retained in JSON. These are not independently proven accepted IPC methods, framing rules, field types, status meanings or units. In particular do not conflate this candidate socket with Klippy's byte-03 framing.

ai_capture contains `ai_snapshot` and main/sub image process references; ai_engine contains an imported C++ ai_engine_read_write symbol and main/sub capture image path strings. This does not recover detector modes, class labels, confidence thresholds, image formats or algorithm behavior. No image/calibration files were opened.

## Source and cross-version correspondence

Byte comparison of A's 119 `.py` files against P: 110 identical, 5 different (klippy.py, chelper/__init__.py, extras/custom_macro.py, extras/prtouch.py, extras/virtual_sdcard.py), 4 absent from P (extras/dirzctl.py, extras/filter.py, extras/hx711s.py, extras/metadata.py). Public-only source files also exist; list is in JSON. All 119 A `.py` files match S exactly. This comparison does not validate `.pyc` equivalence or prove native wrappers match adjacent source.

Visible differences include a heartbeat helper in klippy.py whose thread-start block is commented out, disabled automatic chelper compilation in A, and custom macro/print-loop differences. `K/klippy/extras/prtouch_v2.py:6-17` actually imports native prtouch_v1/v2 wrappers and selects by pr_version; readable legacy prtouch.py is not sufficient to reconstruct that deployed native path. Host compiled modules need their own ABI/semantic/rebuild verification.

A versus B: 113 of A's `.py` files identical; five different and one absent (the exact statuses for toolhead.py, extras/bed_mesh.py, extras/custom_macro.py, extras/statistics.py, extras/virtual_sdcard.py and kinematics/corexy.py are retained in companion JSON). All seven A MCU image files match both P and B at the same filenames. Native mcu_util, cmd_mcu, klipper_mcu, cx_ai_middleware, ai_capture and laser_ota_util match A/B byte-for-byte; ai_engine and lidarCalib do not. Identical middleware does not imply identical behavior with changed libraries/resources.

B's S13mcu_update adds persistent `/usr/data/creality/userdata/config/mcu_version.json`, keeps temporary version output, changes handshake order and adds a model gate. It copies temporary versions only when main/nozzle objects exist and versions are nonempty. B's S55klipper_service selects additional configuration families based on hardware-version prefixes and can force-copy other configs after printer.cfg version changes. These are package script deltas, not evidence an upgrade was performed or a device model was identified.

## Remaining gaps and safe next evidence

See the JSON gap ledger for explicit closure evidence. Priority unknowns: AI socket framing and schemas; UBUS laser provider method policies; serial LiDAR protocol and OTA authentication/ranges; mcu_util boot protocol and board bootloader implementations; native prtouch wrappers; exact source commits/build flags and reproducible firmware/native builds; deployed `.pyc` correspondence; detector/shared-library algorithms; native web/app/master service endpoint schemas. No complete HTTP/WebSocket protocol is claimed from Klippy or middleware strings. Static source and packaged dictionaries advance interface recovery, but do not establish full firmware replacement readiness.
