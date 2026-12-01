# Complete-table middleware dispatch review (offline)

## Outcome and exact supersession

**All 34 table-selected handler bodies and both missing thread wrappers are now exported and reviewed.** The earlier `native-ai-review.md` accurately described its old export as **9/34** bodies. This report explicitly supersedes that body-availability limitation and the formerly unproven socket-wrapper edge; it does not alter or replace the original report or evidence. The new boundary recovery added 25 handler bodies and two thread bodies to the prior 269-function export, giving **296/296 exported functions decompiled**. This is complete coverage of the known dispatch table, **not complete binary recovery, correct prototypes, numerical-algorithm recovery, or runtime/hardware validation**.

Only the two requested report files are authored by this review. Work stayed offline: saved exports/logs and allowlisted local middleware ELF reads only. No printer SSH/API/network/serial requests, target/vendor execution, new Ghidra run, or shared REA modification. No private keys, device identity values, user files, or measured calibration data were inspected. Code that references such data is not evidence those data were acquired.

### Evidence and identity

Paths below are relative to this directory:

- **N** = `evidence/native-enhanced-v3/cx_ai_middleware-decompiled.c`; `N:335-406` denotes physical export lines, not embedded original-source log line numbers.
- **F**, **R**, **G** = same directory's `cx_ai_middleware-functions.tsv`, `cx_ai_middleware-recovery.tsv`, `cx_ai_middleware-ghidra.log`.
- **J** = same directory's `manifest.json`; first entry binds this input and reports `functions=296 decompiled=296`, MIPS little-endian 32-bit. G:117-128 records recovery/export.
- **B/VA** = direct data/instruction decode in `dumps/active-1.3.3.46/rootfs/usr/bin/cx_ai_middleware`, not target execution or a REA Evidence ID.

Local ELF SHA-256 independently recomputed here: `6869c019afe91f83bc4c0e20df575e5f53904ac2be27c893bbe4d08ea1f2129e`, matching J. The parent acquisition reports it matches the live pre-pause artifact; this review did not repeat any live comparison. The JSON companion also records the new export digest.

The table at **B/VA 004179d0** was independently decoded as 34 little-endian string/code-pointer pairs using ELF load segments, and every target was matched to an N `ADDRESS` marker. R:2-35 records the table-target recovery, R:36-37 the two thread creations. R's `already-defined` rows account for the old nine bodies; `created` marks the other 25 and the two threads. Labels such as `dispatch_handler_31` and `candidate_socket_thread` are analyst labels, not recovered vendor symbols. Table ordinals are **not wire command IDs**.

## 1. Thread edges and state gates

### Previously unproven socket edge: closed statically

```text
00402e80 main -> 00409c90 -> pthread_create(00403ce0)
00403ce0 -> 0040abd0 -> pthread_create(0040a924)
0040a924 -> 00409da0 (socket server)
           -> pthread_self / pthread_detach only after server returns
```

Evidence: N:40-44,3307-3335 (startup); N:407-475 (command worker); N:3788-3818 (thread creation); **N:3682-3692** is now the direct call to the formerly callerless server. Thus the old report's “strong candidate, call edge unproven” is superseded. Detach is after, not before, the server call. Thread creation/bind/accept success, actual clients and delivery remain unobserved. Server body N:3349-3681 retains the old receive/queue/lifecycle caveats; no new live socket test is implied.

### Formerly absent main worker: ubus laser status/subscription

Main explicitly creates and joins **00403824** (N:42-44). Its new body (N:335-402) calls `uloop_init`, `ubus_connect(0)`, registers its event-loop fd, looks up object `laser`, invokes method `status` with callback address **00403bf8**, registers/subscribes the object at `0042d860`, then runs the loop and frees/destroys it. Connect failure returns zero after optional logging. Lookup/subscription failure can still proceed to `uloop_run`; those branches do not establish a working event source.

A bounded offline instruction read additionally establishes **00403cac: 0x0c100cd8 = jal 00403360**, with delay slot **00403cb0: 0x02202025 = move a0,s1**, inside the status-callback region beginning at 00403bf8. An adjacent callback-code region has the same call at 00403bd0 and argument move at 00403bd4. This closes a static callback-to-handler call edge, but does not recover the full ubus message-to-JSON conversion or subscriber callback binding. These labels are still not standalone N bodies. Do not infer notification delivery or rely on the printed `00403360(void)` prototype.

`00403360` checks an object with integer `laser_plugged` (N:214-280). Zero calls the initialized getter and deinitializes if active; nonzero invokes initialization with the serial-path argument visible at the caller. This is an event-triggered state path, not unconditional serial initialization simply because main starts.

### Two separate initialized states; not a laser-safety state machine

- **Middleware initialized**: `0040e520` reads `DAT_00430320` (N:5264-5272); most device handlers gate on this first and return integer `0x65` if false, even when arguments are also invalid.
- **Serial initialized**: `0040b840` reads the low-level state; `0040b138` sets `DAT_0042fb10=1` after port setup (N:3970-4138); `0040b77c` clears it on deinit (N:4139-4166). Common transaction `0040bd4c` checks this independently (N:4343-4427).
- **Initialization** `0040cba0` (N:5084-5251) opens/configures serial, checks ID `0x55` and zero status, requests version and identity, sends coordinate selector `1`, and sets `DAT_00430320=1` on a nonnegative coordinate transaction. No physical laser-enable state is proven by this flag. Identity values are excluded.
- **Deinitialization** `0040e4f8` closes serial and clears the middleware flag (N:5252-5263). `module_restart` only sends its serial command; its handler has no visible middleware-flag reset (N:2901-2930).
- **Exception**: `set_laser_cali_step` checks integer `step` in `{1,2}`, then calls serial without the middleware guard (N:2242-2297). The lower serial initialized gate still applies. Pure local/file-processing handlers also have no middleware guard.

Neither successful startup nor these software flags establish laser power, calibration validity, exclusivity across hotplug and command threads, authentication, or safe actuator state. A complete locking/race audit is not claimed.

## 2. Common schema and interpretation

Request is a top-level JSON object with string `control` and command-specific **top-level** fields, serialized with raw byte `0x03` terminator. Dispatcher parses, string-compares all 34 entries, invokes `(control, root, queue_node)` and frees the parsed object (N:407-475). Parse failure, missing/non-string control and unknown control do not construct an error reply. Root-object type is not explicitly checked centrally. Extra request fields are not centrally rejected.

Reply is `{control: same string, result: handler_object}` plus ETX (004046d0, N:648-677). Below, every result description means that nested **handler object**, not the envelope. Therefore the detection command's integer result is at `response.result.result`. `code` is a JSON **integer**. Decompiler character literals e/f/g/h denote integer constants 0x65/0x66/0x67/0x68, not string error names.

Type checks: json-c integer=3, double=2, array=5, string=6. `local_cx/local_cy` require double type explicitly, not an integer promoted merely because JSON Schema calls it a number. A “points” input is not strictly validated as arrays of exact triples: most handlers zero-fill storage, copy only the first three integer members of nested arrays and silently skip wrong/missing elements. Output point-cloud triples are signed 16-bit integers. Input nesting tolerance, narrowing, conditionally present output fields and status rules are explicit in **`ai-dispatch-schemas.json`** (34 entries with individual request/result schemas, serial mappings, gates and line anchors). That companion is an observed-contract catalog, not an executable client or a universal strict validation specification.

Common **status** policy: guard false -> 0x65; invalid required field -> 0x67; nonnegative serial transaction and status byte zero -> 0; nonzero status -> device byte; negative transaction with zero-filled status -> 0x66. **Getter** policy interprets data directly and accepts any nonnegative return; minimum payload lengths are not checked consistently. Some status variables are decompiled as char, so signedness of values >=0x80 remains assembly-unvalidated. Code values here are branch observations, not an authoritative vendor error taxonomy.

## 3. All 34 command bodies: request, result and serial binding

`int` below is explicitly json-c integer, `double` its double type, `A+` a required nonempty outer array, `-` no additional field read/no direct serial mapping. Every row also requires its exact `control` string. Results always have integer `code`; success-only fields are marked `if 0`. “constant” describes completed paths in the pseudocode, not a promise malformed requests terminate safely. Full shape/presence/validation details are in the JSON companion.

| # | control / handler VA | Additional request fields | Nested result beyond code / policy | Serial ID; wrapper VA; outbound payload | Body lines N |
|---:|---|---|---|---|---|
| 0 | `open_flow` / `00409adc` | - | -; status | 0x01; 0040bfd0; none | 3252-3306 |
| 1 | `close_flow` / `00409928` | - | -; status | 0x02; 0040bffc; none | 3197-3251 |
| 2 | `get_point_cloud` / `004095f4` | - | point_cloud:signed-int16 triples[] (always); cloud | 0x04; 0040c054; none | 3097-3196 |
| 3 | `get_level_value` / `00409394` | point_cloud:A+ | -; constant103 | - | 3017-3096 |
| 4 | `set_point_cloud_level` / `00409204` | level:int | -; status | 0x08; 0040c0f8; low8(level) | 2962-3016 |
| 5 | `get_point_cloud_level` / `0040914c` | - | level:int (only code=0); getter | 0x09; 0040c134; none | 2931-2961 |
| 6 | `module_restart` / `00409098` | - | -; status | 0x11; 0040c160; none | 2901-2930 |
| 7 | `set_laser_open` / `00408ee4` | - | -; status | 0x13; 0040c18c; 01 | 2846-2900 |
| 8 | `set_laser_close` / `00408d30` | - | -; status | 0x13; 0040c1cc; 00 | 2791-2845 |
| 9 | `set_fill_light_open` / `00408c7c` | - | -; status | 0x14; 0040c204; 01 | 2761-2790 |
| 10 | `set_fill_light_close` / `00408bc8` | - | -; status | 0x14; 0040c244; 00 | 2731-2760 |
| 11 | `create_ir_image` / `00408a58` | type:int, resolution:int | file_size:int (only code=0); status | 0x56; 0040c27c; low8(type), low8(resolution) | 2673-2730 |
| 12 | `get_an_ir_image` / `00408574` | file_path:string, file_size:int | -; image | 0x57; 0040c2c0; 00 for each chunk | 2527-2672 |
| 13 | `get_flow_detection` / `004081d8` | - | point_cloud:signed-int16 triples[] (only converted count>=0x65); flow | 0x04; 0040c054; none | 2420-2526 |
| 14 | `get_select_line` / `00407e34` | line1:A+, line2:A+, line3:A+ | -; constant103 | - | 2303-2419 |
| 15 | `set_laser_cali_step` / `00407b78` | step:int{1,2} | -; step | 0x05; 0040c0bc; low8(step) | 2218-2302 |
| 16 | `set_laser_coor` / `00407a84` | coor:int | -; status | 0x0e; 0040c588; low8(coor) | 2179-2217 |
| 17 | `get_laser_coor` / `004079bc` | - | coor:int (always); getter_always | 0x0f; 0040c5b8; none | 2148-2178 |
| 18 | `get_first_floor_detect` / `004073e0` | layer1:A+, layer2:A+, layer3:string | -; constant103 | - | 1974-2147 |
| 19 | `get_laser_exposure` / `00407260` | - | exposure:int (always); getter_always | 0x16; 0040c650; none | 1922-1973 |
| 20 | `set_laser_exposure` / `004070d0` | exposure:int | -; status | 0x15; 0040c610; low24(exposure), little-endian | 1867-1921 |
| 21 | `get_laser_gain` / `00406f50` | - | gain:int (always); getter_always | 0x18; 0040c6bc; none | 1815-1866 |
| 22 | `set_laser_gain` / `00406dc0` | gain:int | -; status | 0x17; 0040c67c; low24(gain), little-endian | 1760-1814 |
| 23 | `set_laser_point_cloud_mode` / `00406bb4` | pcMode:int | -; status | 0x06; 0040c52c; low8(pcMode) | 1697-1759 |
| 24 | `set_laser_roi_area` / `0040695c` | x_min:int, x_max:int | -; status | 0x0a; 0040c460; LE16(low16(x_min)), LE16(low16(x_max)) | 1626-1696 |
| 25 | `set_take_over_model` / `00406734` | takeOverModel:int | -; status | 0x0c; 0040c4fc; low8(takeOverModel) | 1558-1625 |
| 26 | `get_laser_offset` / `00406070` | scan_point:A+, gcode_point:string | -; typed_failure | - | 1364-1557 |
| 27 | `get_laser_offset_0.2mm` / `00405af8` | table_point:A+, scan_point:A+, local_cx:double, local_cy:double | -; typed_failure | - | 1206-1363 |
| 28 | `get_flow_detection_new` / `00405874` | flow_table_path:string, flow_line_path:string | -; typed_failure | - | 1142-1205 |
| 29 | `get_first_floor_detect_new` / `004054a0` | scan1_path:string, scan2_path:string, gcode_path:string | result:int (only code=0); firstnew | - | 1043-1141 |
| 30 | `get_laser_auto_test_result` / `00405218` | scan1_path:string, scan2_path:string | -; typed_failure | - | 979-1042 |
| 31 | `get_laser_version` / `00404ffc` | - | version:string (only code=0); getter | 0x03; 0040c028; none | 918-978 |
| 32 | `get_laser_offset_two_point` / `00404b00` | pcExp1000:A+, pcExp2000:A+ | -; typed_failure | - | 771-917 |
| 33 | `get_laser_offset_0.2mm_new` / `004047d0` | table_pc_path:string, scan_pc_path:string | x_offset:double (only code=0), y_offset:double (only code=0); offset | - | 678-770 |

## 4. Material behavior newly exposed by the missing bodies

1. **No successful algorithm output is visible in several command bodies, despite their names.** `get_level_value` (00409394, N:3017-3096) and `get_select_line` (00407e34, N:2303-2419) return 0x67 after accepted conversions as well as rejected arguments. `get_first_floor_detect` (004073e0, N:1974-2147) loads a third layer from a JSON path but still returns 0x67 and no classification. `get_laser_offset`, `get_laser_offset_0.2mm`, `get_flow_detection_new`, `get_laser_auto_test_result`, and `get_laser_offset_two_point` expose argument/conversion scaffolding followed by 0x66, not a successful numerical result. Treat this as visible control flow, not proof of the vendor's intent, source conditionals, or the absence of any algorithm anywhere else in the binary.
2. **Old `get_flow_detection` is not an established flow classifier.** 004081d8 gets serial point cloud (0x04), converts the payload after a status byte, and tests the helper's apparent scalar count against 0x65. Below that threshold it finally overwrites earlier errors with 0x67. Otherwise it returns `point_cloud` and 0x66 (N:2450-2521). Thus it can return data with a failure code, and an initialization failure does not retain 0x65. There is a removed-block warning at N:2422 and incomplete `json_object_new_int()` prototype at N:2466; the final overwrite is explicit nonetheless.
3. **New first-floor detection has a real local algorithm edge, but the outer success code is not the algorithm outcome.** 004054a0 checks three string paths/existence, then calls **0040ad00 -> 0040f548** (N:1043-1141,3833-3880,5855-6220). 0040ad00 stores the algorithm's integer into an output pointer and returns zero regardless. Therefore `{code:0, result:-1}` or other file-load error results are possible static paths, not transport errors converted to outer 0x66. The inner routine reads scan JSON objects and a gcode-point array, constructs float matrices, calls 0040eba4, aggregates class counts/lists, and returns a decision or error integer. The export shows -1 and file-load error values 6/7/8 as well as decisions 0/1; that is not a complete or physically validated domain taxonomy. Scale constants, estimator semantics and thresholds are not reconstructed here.
4. **IR acquisition is two distinct commands and local file output.** 00408a58 (`create_ir_image`) accepts integer `type` and `resolution`, narrows both to bytes and sends 0x56; zero status returns unsigned LE24 `file_size` from bytes 1..3. 00408574 (`get_an_ir_image`) requires a string `file_path` and positive integer `file_size`, opens with raw flags `0x302`, mode `0x1ff`, repeatedly requests 0x57 with byte zero and writes bytes after the status to that file (N:2527-2730). It returns only code; it does not transmit the image as JSON. No visible path allowlist/canonicalization, regular-file guard, symlink defense, progress guard or final-chunk clipping. `ret=1` gives zero data progress; `ret=0` underflows `(ret-1)&0xffff`; a whole last chunk may overshoot the requested size. Actual malformed-device behavior and exploitable bounds remain untested. File open/write/short-write failures use 0x68. Interpret native open flags on target MIPS, not host constants.
5. **Exposure and gain are 24-bit transport values, not one-byte status getters.** Setters encode low/middle/high bytes; getters combine the first three response bytes as unsigned LE24 and always emit `exposure`/`gain`, zero on failure (N:1760-1973,4832-4889). No units, valid physical ranges, minimum three-byte reply or firmware support guarantee is established. Coordinate getter similarly always emits `coor` (N:2148-2178), whereas level/version fields appear only on nonnegative transport return.
6. **ROI checks operate after narrowing.** The handler 0040695c narrows JSON integers to 16 bits before calling 0040c460; that wrapper then requires first<=second and both<0x641 (N:1626-1696,4722-4745). Do not describe this as rejecting all original negative/out-of-range JSON integers. Other integer setters generally have no visible range/enum checks before byte or 24-bit narrowing.
7. **Existing file-to-LiDAR shell concern is unchanged.** Entry 33 now has N:678-770 anchors; 00403f84 at N:505-616 builds `lidarCalib %s %s`, helper 00403f08 uses `popen`, ignores child exit status and reads stdout once. It requires `Detect over`, `dx_avr= ` and `dy_avr= `; both parsed values must be nonzero to return success. The handler emits two JSON doubles only on success. No malicious input or vendor process was executed. The earlier numerical-decompiler and command-construction limitations still apply; new middleware boundaries do not repair `lidarCalib` algorithms.

## 5. Native serial boundary and result interpretation

There are **24 table commands with an explicit serial-wrapper edge** in this review and ten with no direct serial transaction in their visible handler bodies. The table/JSON map the handler calls to wrapper arguments, not by proximity to command names. Distinct controls can share an ID: open/close laser use 0x13 with 1/0, fill light uses 0x14 with 1/0. `get_point_cloud` and old flow detection both use 0x04. String command identity, table ordinal and binary ID are three separate things.

Common transaction **0040bd4c, N:4343-4427**: require serial initialized; construct frame; write via 0040afc8; receive via 0040b860; return payload length. Negative returns are -1 uninitialized serial, -2 write failure, -3 receiver failure (including its more specific timeout). Wrappers decompiled as void are consumed as integers by callers, so the result role is inferred from caller/control flow, not the printed prototype.

Frame bytes are `af ff`, LE16 `(payload_size+2)`, source `01`, low command byte, payload, then LE16 two's-complement negative sum of all preceding bytes. Receive expects source `02`, same command and checksum; source and command are distinct fields (0040b860, N:4177-4342). This is an additive checksum, not CRC/MAC/authentication. The receive destination-capacity check is not proof all frame bytes are available. It copies before final checksum verification; checksum failure clears the output. No runtime request was sent.

Reply layouts differ by command:

- Status-only setters/simple actions consume reply byte 0 as status.
- Point cloud and IR data follow a leading status byte; point-cloud payload is copied through **0040c080, N:4472-4490** into 16-bit elements and grouped into triples. The helper is printed as void although callers use its return as a scalar count; exact MIPS return/signature must be validated before reimplementation. Partial-triplet remainder handling is truncation in the caller, not a validated data-quality rule.
- Coordinate/level/version and gain/exposure getters treat initial reply bytes as data, not a common status field.
- Zero-filled buffers and tests for `ret>=0`, instead of sufficient payload length, can turn short replies into zeros/successful-looking values. Image underflow/progress behavior and point-cloud lengths particularly need assembly-backed bounds review.

Initialization/authentication wrappers outside these table calls remain separate: the previously found challenge/response code does not prove mandatory authentication on startup, a protected serial transport, or UDS-client authentication. No authentication material was read or derived in this review. Common send-once behavior remains: 0040aa98, N:3757-3787 does not verify full send success; handler reply construction is not delivery confirmation.

## 6. Warnings, residual unknowns and completion gates

**The new export is not warning-free.** J's empty `errors` array and zero exit are not a complete log-warning filter. G:50-56 contains R_MIPS_COPY runtime-copy relocation failures; **G:121-127** records unresolved FP varnodes for 00411a58, 00414ae4, 004152bc, 00415314 and 00415f18. G:128 reports 296 successful decompilations; both facts coexist. The new bodies also contain removed-unreachable-block warnings at N:2422 and N:3099-3101; server warnings persist at N:3351 onward. No instruction-complete control-flow validation is implied by a completed decompilation.

| Gate | This review establishes | Not established |
|---|---|---|
| Byte identity | Local middleware ELF digest matches enhanced manifest; same 34-entry table | Fresh printer/live recheck during sleep |
| Known-table coverage | 34/34 bodies + two missing thread bodies; exact control-to-address and wrapper mapping | All executable bytes/functions, hidden/other entry points, all callbacks |
| Schema coverage | Every known command's outer field types, observable result fields, gates and serial IDs; explicit tolerant conversion and failure-only paths | Complete json-c library coercion/edge behavior, safe message/input sizes, ABI-correct numerical arguments |
| Static thread graph | Command->socket wrapper->server; main->ubus worker; selected callback instruction edge | Successful startup/socket/ubus operation, complete subscriber binding, races/cancellation safety |
| Computation | Newly visible first-floor algorithm call/result boundary; other handlers' visible failure-only scaffolding | Geometry, physical units, estimator validity, FP/signature correctness, complete `lidarCalib` recovery |
| Runtime/hardware | None; deliberately offline | Laser/camera state, serial acceptance, permissions, file side effects, calibration/print safety |

The old report's IPC framing, socket-size/lifecycle risks, shell trust boundary, floating-point/prototype warnings and hardware limitations remain applicable except where explicitly updated above. **Superseded**: old missing-25-handler inventory and absent-two-thread-body limitation; old socket-server caller “unproven” statement. **Not superseded**: complete-native-API/binary claims, reliable numerical compatibility, actual safety or live behavior. Remaining callback labels and numerical routines need a separate bounded offline ABI/assembly pass, not printer access while the user is asleep.

## 7. Artifact verification

The companion JSON was parsed and checked against independently decoded B/VA table entries: 34 unique controls, indices 0..33, exact handler addresses, 34 exported bodies, two thread wrappers, and all referenced line ranges/function markers. Serial wrapper command IDs and type-check/call evidence were cross-checked against the saved export. Original report/evidence bytes were left untouched. These are static-document integrity checks, not protocol execution or numerical tests.
