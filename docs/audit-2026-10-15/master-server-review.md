# master-server: bounded offline semantic audit

## Outcome and evidence boundary

The saved native export recovers a manager/callback router, SysV IPC envelopes with protobuf-c payloads, an ETX-framed Klippy JSON client with request/reply correlation, and a separate ETX-framed AI/LiDAR JSON client. Selected print-state and feature gates are traceable. **This is not complete function or semantic coverage, a safety certification, or a tested implementation of either protocol.**

Only existing local exports and the saved `dumps/active-1.3.3.46/rootfs/usr/bin/master-server` ELF were read. No printer contact, SSH, API/network request, serial/device access, live script, vendor executable execution, installation, or shared REA session change occurred. No secret, device identity value, or measured calibration value was read from a device or reproduced. The context's 9,185-file hash binding is acquisition provenance, not a new observation by this review.

Evidence aliases (paths relative to this report):

- **C**: `evidence/native/master-server-decompiled.c`. `C:Lx–Ly` denotes actual numbered export lines, not source line numbers inside log messages.
- **T**: `evidence/native/master-server-functions.tsv`.
- **P**: `evidence/native/extended-analysis-manifest.json`.
- **B**: the saved ELF above. `B:VA` and `B:offset` are exact static byte locations, not REA Evidence IDs or runtime observations.
- **R**: companion `native-ai-review.md`; used only for the explicitly cross-report boundary below.

Independent local SHA-256: `d5cc231a4cf945886fa95dd70c37e52c2414b637b27742732815c4f2604a8d66`; size 828472 bytes. Matches P:L23–L34. ELF header establishes ELF32 little-endian MIPS (`e_machine=8`). P records `MIPS:LE:32:default`, 859 discovered/decompiled functions and repeated p-code errors at `00442560`, missing referenced instruction `00442564`. These counts do not include every executable entry point. A parent-agent offline discovery supplied during this review reports 1,197 original procedure descriptors in the ELF `.pdr` section (32-byte records, first LE32 word is entry address), with 358 descriptor entries absent from the current 859-function export, which also contains extra runtime functions. These figures are parent-supplied context, not independently re-parsed here. The parent is producing a separate `evidence/native-pdr/` export; this report's semantic anchors remain the existing `evidence/native/` export and do not claim to analyze the forthcoming export. The export contains 184 warning comments, including bad-instruction, unreachable-block and jump-table warnings. C function signatures such as protobuf wrappers returning `void` although their callers consume a result are decompiler artifacts; no reconstructed C ABI is asserted.

Evidence classes used throughout:

1. **Recovered call semantics**: explicit exported calls, constants, branches and field accesses; still static pseudocode, not executed behavior.
2. **Parsed metadata**: direct ELF descriptor/field structures with addresses and offsets, independently read without executing the target.
3. **Inferred names**: semantic names derived from embedded source/log strings, argument uses and routing context; `FUN_...`/`LAB_...` remain the original export identifiers.
4. **Unknown paths**: missing function bodies, unresolved indirect calls, incomplete state definitions and numerical/hardware behavior.

## 1. Startup and manager dispatch

`entry=00403b90` hands `_ftext=00403400` to `__libc_start_main` (C:L175–L194). `_ftext` installs signal handlers, initializes shared state/configuration and starts manager threads (C:L18–L63). The objects returned by initializers have a thread identifier followed by a callback pointer; routing code dereferences object `+4`. This is not evidence that all callbacks are already executable function bodies in the export.

| Route origin | Global object | Initializer | Inferred manager; initializer anchors |
|---|---|---|---|
| `0x0b` | `DAT_004c0864` | `0047e28c` | Wi-Fi; C:L45913–L45969 |
| `0x0c` | `DAT_004c0850` | `00468f48` | Audio; C:L35797–L35839 |
| `0x0e` | `DAT_004c086c` | `00404568` | Burn; C:L368–L407 |
| `0x0f` | `DAT_004c0854` | `004836f4` | App; C:L48463–L48506 |
| `0x10` | `DAT_004c084c` | `00476698` | Upgrade; C:L42229–L42271 |
| `0x11` | `DAT_004c085c` | `0047c850` | Web; C:L45216–L45258 |
| `0x12` | `DAT_004c0868` | `00472188` | Display; C:L40328–L40370 |
| `0x13` | `DAT_004c0860` | `00468034` | Appointment; C:L35413–L35455 |
| `0x14` | `_edata` | `00459fb8` | Controller; C:L29792–L29851 |
| `0x15` | `DAT_004c0858` | `00407640` | SysTransfer; C:L1599–L1668 |

The origin-to-object map is recovered from the explicit switch and indirect calls at C:L31737–L31817 (`0045b6dc`), cross-linked to initializer assignments in `_ftext`. Origin `0x0d` is not assigned a route by that switch; its default logs inability to find the source. This is an origin/reply router, not a complete external request command table.

Concrete callback assignments include Display `DAT_006d2818=004690b0`, Web `DAT_006d4058=00476800`, App `DAT_006d5098=0047e450`, and SysTransfer `DAT_004c10a8=00405d98`. Controller returns `&DAT_006ce38c` and writes its callback at `DAT_006ce390=LAB_004579bc`; the latter has no exported function body. Burn similarly stores `LAB_00403d20` and launches `LAB_004042e4` (C:L387–L391). Do not turn those labels into fully recovered functions.

## 2. IPC envelope and protobuf-backed dispatch

### Recovered memory envelope

Burn `00403f54` receives from `DAT_004c03d0`; SysTransfer `00405eec` from `DAT_004c0534`; controller `0045b6dc` from `DAT_004c05c4` (C:L267–L299, L1122–L1153, L30514–L30603). Adjacent stack locals and log arguments support this 32-bit envelope:

```text
+0x00  SysV message type (32-bit long on this target)
+0x04  origin (u32)
+0x08  command (u32)
+0x0c  declared payload length (u32)
+0x10  payload, typically protobuf-c bytes
```

`msgrcv(queue,buffer,0x2010,0,0)` blocks for any message type; queue drains use flags `0x800` and loop until `-1` (C:L237–L251). SysTransfer send `00405d98` uses `msgsnd(queue,buffer,length,0x800)` (C:L1076–L1117). Producer examples set type `1`, origin, command, declared length, copy payload and pass `payload_length+0x10` to a callback (C:L27584–L27595, L30682–L30693, L31718–L31736).

**Length caveat:** SysV `msgsz` excludes `mtype`, but the observed callback argument includes a `0x10` envelope. Some send callbacks pass that argument straight to `msgsnd`. This is an observed convention, not a corrected implementation; minimum-length checks, the extra bytes, exact queue creation keys and every producer/consumer agreement remain unverified. Receivers shown check `received>0`, then trust the declared payload length when calling unpack. Several producers cap copies at `0x2000` but retain the original declared length and callback length. These are review leads, not demonstrated exploits.

### Selected actual command paths

| Consumer / command | Recovered action and payload evidence |
|---|---|
| Burn `00403f54`, `5000` | `00485fc4` unpacks descriptor `004b2840` (ManagerTest), logs dialogue, then frees through `00485fdc`; C:L323–L346, L48893–L48914. |
| SysTransfer `00405eec`, `5000` | Same ManagerTest unpack/free sequence; C:L1152–L1165. |
| Controller `0045b6dc`, `0x1778` | `004860dc` unpacks GcodeCmd; branches through self-test/shared state; resume request `pause_resume/resume`, callback command `0x3ec`, origin `0x14`; C:L30601–L30650. |
| Controller `0x1776` | GcodeCmd unpack, pause-state gating and `pause_resume/pause` request (`0x3eb`, `0x14`); C:L30933–L30977. |
| Controller `0x1390` | GcodeCmdRes unpack, conditional finish cleanup, republish to Display with origin `0x14`, same command, then free; C:L30666–L30696. |
| Controller `0x1966` | Power-loss cancel path constructs `pause_resume/cancel_continue_print` (`0x3f0`, `0x14`); C:L31415–L31428. |
| Web `0047a8ac`, `0x1789` | GcodeCmdRes unpack, constructs ReportAutoLevelRes descriptor `004bb370`, packs through `0049e1a0`, emits Web-facing command `0x721`; C:L44388–L44448. The log calls the incoming result print control; the schema name alone must not override that call context. |
| App receiver, `0x1789` | Analogous conversion to descriptor `004bb370`, outbound command `0x468`, origin `0x0f`; C:L47457–L47493. |

Display receiver (`0046f3b4`) handles completion/control notifications, e.g. `0x1390` with GcodeCmdRes (C:L38970–L39040). Different manager command namespaces and schema reuse prevent equating a field name with a globally unique command meaning. This table is selected traced dispatch, not an exhaustive command list.

There is also a distinct correlation queue: `0045eef4` puts a 32-bit request type followed by JSON text into `DAT_004c05c0` with `msgsnd(...,strlen(text)+5,0x800)`; `0045ef60` calls `msgrcv` selecting a supplied type (C:L31845–L31870). This is not the protobuf manager envelope.

## 3. Klippy transport, response matching and notifications

### Endpoint identity and framing

`00408638` closes/reinitializes state, unlinks the local client path, creates `socket(1,2,0)`, binds a UNIX address and connects to the server, setting fd `DAT_004c0540` and flag `DAT_004c18b0=1` only on success (C:L1894–L1993). On Linux MIPS, socket type constant `2` is STREAM, not the generic Linux/x86 DGRAM value: do not misclassify this target by host constants. The direct facts are the numeric call, bind/connect and byte-stream read/write usage.

Path getters `0049aaec/0049aaf8` return `006e1c30/006e1b30` (C:L58433–L58448); initializer `00498c40` writes `/tmp/klippy_client` and `/tmp/klippy_uds` there (C:L57417–L57418). These are saved program defaults, not observed live endpoints.

`00438ecc(method,params,semantic_command,origin)` builds `{id,method,params}`. The `id` key is independently decoded from B:VA `004b70b0` / offset `0x0b70b0`, bytes `69 64 00`; its integer value is `(tv_sec % 1000)*1000000 + tv_usec`. The node is `0x28` bytes, retaining origin at `+0x0c`, semantic command at `+0x10`, correlation id at `+0x14`, buffer pointer at `+0x18`, send length at `+0x1c`, and linked-list links at `+0x20/+0x24`. It allocates serialized length plus five, appends byte `0x03` and stores send length `serialized_length+1`; list capacity check is `<0x32` (C:L19594–L19686).

`0043936c` sends at most one marked unsent list node per 100000-us iteration, through `00407c14` (C:L19745–L19846). `00407c14` performs a single `write` and requires its result to equal the requested count; it has no recovered partial-write completion loop (C:L1820–L1889). Correlation ids are time-derived, not proven unique across clock changes or same-tick calls.

### Receive semantics and callbacks

`004079c4` uses a 10-second `select`, reads from the stored Klippy fd, and mirrors received bytes to up to eight nonzero descriptors at `006eae80` (C:L1741–L1815). A separate debug-thread launch is gated by a file existence check at `00408a74`, with missing body `LAB_00407e90` (C:L2025–L2082). This does not establish remote debug reachability or authentication.

`00432078` reads chunks up to `0x800`, accumulates in a `0x200000` buffer and only starts splitting when the **last accumulated byte** is ETX. It replaces each ETX with NUL, parses JSON, and looks for an integer id. Missing/noninteger id routes to `0042d7ec`. Integer ids search the locked pending list, copy a matching `0x28` node, inspect error fields, dispatch a result, then unlink/free the node (C:L17687–L17870).

- Semantic command in the unsigned range expression `command-0x1389 < 999` routes serialized reply JSON through `0045eef4`, keyed by semantic command; other replies call `0042c70c(node,json)` (C:L17794–L17799). This is a predicate recovered as written, not a list of every command.
- `0042c70c` branches on node `+0x10`; e.g. `0x40c` invokes `0041ec10(node+0x0c)` (C:L15314–L15335). The origin retained at `+0x0c` feeds reply routing. This is semantic-id dispatch, not arbitrary JSON-selected native function execution.
- `0042d7ec` checks string `method` with substring matching for `process_gcode_response` and `process_status_update`, requires object `params`, and calls `004275f0` or `0042844c` respectively (C:L15891–L15919). Exact-name-only matching is not recovered.

The receive export also exposes potential robustness issues: `chunk[read_length]=0` can index one past the declared `0x800` local when the read fills it; a frame followed by an unfinished frame waits for a final ETX; the entire accumulator is cleared after splitting. These are pseudocode-level findings requiring instruction/bounds confirmation, not tested faults. This parser is not evidence of arbitrary stream fragmentation correctness.

### Startup handshake and subscriptions

`0043972c` initializes the UNIX client and lock/list, launches receiver `00432078` and sender `0043936c`, sets a handshake flag through `0046163c(1)`, then calls `004232c8(1)` and `004232e0(1)` (C:L19851–L19909). The exact full handshake request sequence is not claimed here.

Reply semantic command `0x7d2` must contain object `result`; the handler clears pending requests, calls `0045400c` and `00426f54`, tests shared Klippy state string `ready`, then calls `00462df0` and sets two flags through `00486dc0(1)`/`00486e00(1)` (C:L15623–L15667). Thus successful socket connect alone is not the recovered ready condition.

`00462df0` explicitly queues `list_endpoints`, `objects/list`, `register_remote_method`, `gcode/subscribe_output` and `get_mesh`. Registration template names are `shutdown_machine`, `reboot_machine`, `pause_job_queue`, `start_job_queue`, `timelapse_newframe`, `timelapse_saveFrames`, `timelapse_render`; output template method is `process_gcode_response` (C:L33303–L33379). **Registration is recovered; execution of each registered callback is not.** The inspected notification dispatcher above only establishes the two process-response/status branches, not actual shutdown/reboot implementations for these registration names.

`004221b4` constructs an objects subscription with template method `process_status_update` and calls `00438ecc("objects/subscribe",...,0x7d8,0)` (C:L11440–L11448). The full dynamically selected object set is not enumerated here.

`0043936c` detects disconnect/inactivity, clears ready-related flags, waits a second, reconnects, clears pending requests and reinitiates a handshake (C:L19758–L19820). Separate `00433018` contains a 100000-us countdown/resend loop and posts command `0x138e` through the Controller callback on resend (C:L18086–L18158). `0043972c` launches the sender under a log calling it timeout/resend; that does not prove the separate `00433018` loop is launched on this startup path. Legacy newline/G-code queue constructors `00432b70/00432d98` use `0x84` nodes and capacities `<0x1e`/`<0x32` (C:L17910–L18062); keep those distinct from the JSON `0x28` node path.

## 4. AI/LiDAR orchestration and safety/state gates

### Separate AI JSON transport

`0043be3c` unlinks/binds the client path and connects a UNIX `socket(1,2,0)` to the AI server (C:L20911–L20987). Getters `0049ab04/0049ab10` return buffers `006e1a30/006e1930` (C:L58453–L58468), initialized to `/tmp/ai_clent_uds` (literal spelling) and `/tmp/ai_server_uds` (C:L57419–L57420).

`0043c098` sends the JSON serialization and then a separate one-byte ETX send. `0043c110` repeatedly selects/reads until the last byte is ETX, returning `-1` on timeout and `-2` on exhausted buffer (C:L20992–L21057). It assigns `tv_sec=0`, `tv_usec=timeout_argument*1000`; callers pass values such as 15000 and 3000 (C:L21094, L27447). Whether target libc/kernel normalizes these oversized microsecond values is **unknown**; do not report a successfully tested 15-second/3-second timeout. The export does not show robust handling of negative/zero `read`, negative `select`, or partial sends. The sender is decompiled `void` although callers test a return value: return-error propagation is unresolved without instruction-level confirmation.

A fully visible example `0043c248` requests `control="get_an_ir_image"` with `file_path` and `file_size`, parses object reply, logs `control`, and requires object `result` containing integer `code==0` for success (C:L21062–L21180). It does not demonstrate that the response's control string equals the requested one.

Selected explicit control construction (not merely printable string inventory):

| Function | Control / purpose evidence | Export anchors |
|---|---|---|
| `0043c854` | `set_laser_exposure` | C:L21218–L21241 |
| `0043cd74` | `set_laser_gain` | C:L21351–L21374 |
| `0043d814` | `close_flow` | C:L21639–L21660 |
| `0043dd0c` | `set_laser_cali_step` | C:L21770–L21793 |
| `0043e248` | `set_take_over_model` | C:L21908–L21931 |
| `0043e768` | `set_point_cloud_level` | C:L22041–L22064 |
| `0043eca4` | `open_flow` | C:L22179–L22200 |
| `0043f19c` | `get_point_cloud` | C:L22310–L22333 |
| `0043f744` | `set_laser_close` / `set_laser_open` selection | C:L22453–L22482 |
| `004401d0` | `create_ir_image` | C:L22787–L22815 |
| `00440780` | `set_laser_coor` | C:L22934–L22957 |
| `004468a4` exported region | `get_laser_offset_0.2mm_new` | C:L24637–L24650; enclosing region begins L24172 |
| `0044a490` | `get_first_floor_detect_new` | C:L25225–L25239; function starts L24869 |
| `004532d8` | `get_laser_version`; requires successful result code and string version | C:L27415–L27540 |

Some long exported regions include missing/poorly partitioned internal entries; the enclosing function address is not proof of the original source helper boundary. No numerical calibration coefficients or stored calibration records are extracted here. R:L5–L7 and L48–L67 independently report the middleware's ETX/string-control dispatcher; this report establishes the master-side constructor/transport calls, not complete downstream AI-engine, serial or LiDAR algorithm semantics.

### Recovered gates, not guarantees

- **Klippy state:** `00426a30` compares `shutdown`, `startup`, `error`, `ready`. Shutdown sets shared Klippy state `0`, device state `5`, clears print state and a ready-related flag; error similarly sets Klippy state `2`; startup sets state `1`; ready clears the handshake/error flag and sets state `3` (C:L13005–L13149). Setter names other than the logs are inferred. Device-state setter `00460ce0` logs and delegates to `00487134`; getter `00460d8c` reads a shared snapshot (C:L32356–L32389). These are not a complete enum reconstruction.
- **Resume:** Controller `0x1778` checks shared snapshot and self-test state, and only calls `pause_resume/resume` on a branch with snapshot field `1` and device state getter result `2`; another self-test branch changes `DAT_006cd270` from `3` to `4` (C:L30621–L30648). The log identifies a non-suspended rejection. Do not replace every snapshot local with a guessed safety meaning.
- **Print preparation:** the exported AppModeSdPrint preparation region waits on `WAIT_TEMP_END`, then distinguishes normal versus power-loss startup and explicitly calls `system("/usr/bin/laser_power.sh on")` before AI setup (C:L16322–L16355). This is recovered dangerous orchestration, **not a command executed by this audit**. Camera-online/preference branches follow (C:L16356–L16368).
- **Laser eligibility:** branches require no cancellation (`DAT_004c3920==0`), model id `0x3ec`, a nonzero preparation/config flag, laser availability and at least one flow/first-floor preference before calling `0044d234`. Missing laser reports fault `0x1f9`; unsuccessful calibration reports `0x1fa`; flow start additionally requires successful calibration, availability and flow preference, then calls `0044d0cc(1,...)`; failure reports `0x1f8` (C:L16655–L16782). These are feature/sequence checks; they are not proof of electrical interlocks, laser power limits, collision clearance or thermal protection.
- **Foreign object gate:** detection abnormality sets preparation state `3`, device state `2`, reports `0x68`, then waits for preparation state `4` to resume or cancellation to abort; resumed state returns to `1` (C:L17400–L17440). The explicit user-resume branch means detection is not a non-overridable stop.
- **Cleanup:** common preparation exit calls `system("/usr/bin/laser_power.sh off")`, then `00487d20(100)` (C:L17473–L17488). Exported normal cleanup is not proof of cleanup after signals/crashes or all early exits. Power-loss startup sends a `gcode/script` containing `SDCARD_PRINT_FILE ... ISCONTINUEPRINT=True` (C:L17452–L17458).
- **Busy guard:** flow `0044d0cc`, calibration `0044d234`, and scanning `0044d3fc` reject when `DAT_006cc249` is nonzero; otherwise set it, call `00441368`, `0044c640`, or `00443a6c` respectively, then clear it (C:L25771–L25918). No atomic test-and-set or lock is visible in these guards, so mutual exclusion under all threads is not proved.
- **Indirect callback:** `0044ce4c` reads an array command, advances a caller-held index and invokes `param_1[1]`. For `LASER_CALIBRATION` it invokes the callback, performs `0044c640`, and posts a result via `0045eef4(...,0x1389)`; the other branch calls `0043b794` then the indirect callback. Ghidra explicitly could not recover the jump table at `0044cf08` (C:L25741–L25765). Callback signatures and target ownership remain partial.

## 5. Parsed protobuf-c descriptors and schema evidence

A read-only aligned scan of B found **51 structurally decoded message-descriptor candidates** with magic `0x28aaeef9`. This is a bounded count of these structures, not every protobuf entity or file descriptor. All candidates' name pointers and field arrays were readable. For the containing first PT_LOAD, `VA = 0x00400000 + file_offset` for the locations below. The 32-bit descriptor layout used is magic `+0`, name/short-name/C-name/package pointers `+4/+8/+12/+16`, message struct size `+20`, field count `+24`, field array pointer `+28`; fields have 48-byte stride with name/tag/label/type/quantifier-offset/member-offset/nested-descriptor at `+0/+4/+8/+12/+16/+20/+24`.

The companion JSON retains selected descriptor evidence and explicit unknowns; the schema highlights below are not a complete serialized descriptor inventory. Conventional protobuf-c enum interpretation is `label 0=required, 1=optional, 2=repeated`; types include `0=int32, 6=uint32, 10=float, 11=double, 12=bool, 14=string, 15=bytes, 16=message`. **Bytes are not strings** even when native code treats their length/pointer contents as textual commands. ABI offsets are not wire offsets, and default-value pointers are not decoded as device values.

| Message | Descriptor VA / file offset | Field-array VA | Parsed schema highlights |
|---|---|---|---|
| ManagerTest | `004b2840` / `0xb2840` | `004b2890` | tag 1 required string `dialogue`; wrapper corroboration C:L48893–L48914 |
| GcodeCmd | `004b27c0` / `0xb27c0` | `004b2810` | tag 1 optional bytes `cmdStr`, quantifier offset 12, member offset 16; C:L48920–L48957 |
| GcodeCmdRes | `004b270c` / `0xb270c` | `004b2760` | tag 1 required uint32 `result`, tag 2 optional bytes `resStr`; C:L48963–L49000 |
| AxisPara | `004b25f0` / `0xb25f0` | `004b264c` | optional int32 X/Y/Z/E, tags 1–4; wrapper C:L49006 onward |
| WebControlPrint | `004b9bf4` / `0xb9bf4` | `004b9d04` | 49 fields; tag 14 bytes `gcodeCmd`, tag 17 int32 `heatersOff`, tag 38 int32 `restartKlipper`, tag 45 message `aiPre` -> `004be608` |
| DisControlPrint | `004bb574` / `0xbb574` | `004bb6cc` | 61 fields; tag 86 `aiPre` -> `004be608`, tag 110 int32 `laserCalibration`; sparse tag ranges are retained, not renumbered |
| AppControlPrint | `004bcb24` / `0xbcb24` | `004bcbec` | 29 fields; tag 18 `aiPre` -> `004be608`, tags 21/22/23 int32 `autoLeveling`/`withSelfTest`/`enableSelfTest` |
| AiControlPrefer | `004be608` / `0xbe608` | `004be680` | 11 optional fields: int32 sw(1), detection(2), pausePrint(3), firstFloor(4), pastaTime(5); float pastaTruth(6); int32 dataCollect(7); float sundriesTruth(8); int32 flowDetect(9), optimalHeight(10), aiMode(11) |
| ReportAutoLevelRes | `004bb370` / `0xbb370` | `004bb3d0` | optional int32 result/num/pointX/pointY/value tags 1–5; actual repacking use C:L44427–L44445 |

The generated wrapper assertions explicitly name `Base/Proto/MasterServer.pb-c.c`, `gcode_cmd__descriptor` and `gcode_cmd_res__descriptor`. These corroborate metadata interpretation, but do not recover original `.proto` comments, source syntax declaration, units, valid ranges, application defaults, constraints, all pack/unpack callers, or the firmware's intended meanings. A preference schema proves fields exist, not that every interface sets them or every actuator path enforces them.

## 6. Residual unknowns and next offline work

`master-server-gaps.json` is the structured gap ledger. Its status is deliberately `partial_offline_semantics`, with no runtime/hardware claims.

Priority gaps:

1. Repair/disassemble the offline `00442560/00442564` region and review containing function boundaries; preserve existing exports. No repair was attempted here.
2. Recover actual bodies for thread/callback labels (especially controller `004579bc`, worker `0045eaf8`, debug `00407e90`, and Burn labels). Existing initializer pointer values do not establish their code semantics.
3. Reconstruct all queue creation keys, message-size agreements, ingress validation and origin/command authorization; selected dispatch paths are not an exhaustive table or an access-control audit.
4. Confirm suspicious framing and bounds behavior against instructions, and resolve AI sender return convention plus `select` error/timeout behavior. No fuzzing, target execution or live protocol tests were performed.
5. Resolve registered shutdown/reboot/timelapse callback execution, all shared-state enum meanings and transition ownership; distinguish legacy newline timeout machinery from the JSON path.
6. Trace AI/LiDAR command implementations and physical state constraints through middleware, engine, serial/MCU and kernel paths. Native labels and parsed schema do not establish numerical correctness or physical safety.

Completed gates: saved-byte identity recomputed; existing exports inspected; selected call/branch semantics recovered; protobuf descriptor metadata parsed. Not completed: all functions discovered, all handlers semantically traced, all IPC schemas/command mappings recovered, runtime observation, behavioral rebuild or hardware safety verification. Printer access remains prohibited; all proposed follow-up above is offline only.
