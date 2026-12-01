# Offline network services semantic review

## Outcome and scope

Recovered the web HTTP registration table, WebSocket JSON command dispatch, cloud MQTT-to-command callback chain, consequential file operations, and app-side print/update IPC handoffs. **No remotely exploitable vulnerability is validated by this review.** Several security-relevant code properties are directly visible; exploitability remains conditional on reachability, upstream authorization, library behavior, and incomplete native function boundaries.

Only saved local firmware binaries, pseudocode, function tables, classification, and export logs were used. No printer communication, network probe, vendor-code execution, REA session changes, private backup inspection, or user-configuration reads were performed. Source code references to identity/configuration fields were analyzed without opening their runtime files. Credential/result literals are intentionally omitted.

### Evidence identity and reading convention

`W:L` means line L of `evidence/native/web-server-decompiled.c`; `A:L` means line L of `evidence/native/app-server-decompiled.c`. Addresses identify exported native function entrypoints, not claimed original-source symbols. Paths below are relative to this report unless explicitly absolute.

| Artifact | SHA-256 of saved ELF | Exported/decompiled function entries |
|---|---|---:|
| `dumps/active-1.3.3.46/rootfs/usr/bin/web-server` (repository-relative) | `51dc15d25e26c73a8dd109bef2548e17439f45fd4b485c99198ffd45cedae21e` | 4061 / 4061 |
| `dumps/active-1.3.3.46/rootfs/usr/bin/app-server` (repository-relative) | `237369f4246b054f60023c186e6dea98ab0ce5bf2d238d40571ec874cb1ee230` | 2044 / 2044 |

Both match the corresponding `/usr/bin/…` records in `evidence/firmware-classification.json`: stripped little-endian ELF32 MIPS executables. Hashes were recomputed offline; the prior live binding is inherited from the parent investigation, not refreshed here. Matching `*-functions.tsv` tables and `*-ghidra.log` files were checked. Neither log contains an `ERROR` line. Nevertheless, the exports contain 8 web and 10 app `halt_baddata` occurrences, and consequential functions end after initialization with clearly missing continuation context. Successful decompilation and zero log errors do **not** establish complete function bodies or safe behavior.

The companion JSON contains complete recovered registration/key inventories within the selected dispatch functions, source hashes, line anchors, and explicit gaps. These inventories are not a claim that every runtime route, command, or callee has been discovered.

## 1. Service and UI boundaries

### Web HTTP service

The ELF startup handoff is `entry → FUN_004b1e74` (W:30). `FUN_004b5918` constructs the HTTP object and calls `FUN_00490a3c` (W:75701–75712). The latter initializes the server, registers `FUN_0049c640` on its `HttpService`, and calls the wrapper that invokes `http_server_run` (W:56464–56477; W:56839–56845). These are actual registration/call relationships, not route-string guesses.

The initialization code has backend-dependent HTTP/HTTPS defaults (W:56436–56443); a separate configuration parser recognizes `port`, `http_port`, `https_port`, and `base_url` (W:56296–56366). Its application to the effective listener was not fully recovered. Do not infer the live HTTP port, bind address, firewall exposure, certificate policy, static document root, or proxy policy from this export alone.

### WebSocket UI control channel

`FUN_0049587c` creates a WebSocket service during static initialization (W:59289–59303). Its constructor `FUN_00492e3c` registers `/ping`, installs open/close/message closures, sets HTTP port **9999**, and starts the server through `FUN_00495ed0 → FUN_00491630 → http_server_run` (W:57829–57864; W:59438–59459). This is a code-level port setting, not a newly observed listening socket.

`FUN_004932dc` stores a newly opened connection and sends initial cached state if nonempty (W:57918–57972). `FUN_004935e8` passes the received message and channel state to `FUN_0040dc88 → FUN_0040d4e8` (W:57978–58011; W:429–435). Channel sending wraps `hv::WebSocketChannel::send` (W:476). Frame reassembly, masking, upgrade policy, Origin enforcement, and message-size limits are delegated to **libhv** and were not recovered here. No fixed-length proprietary network header is evidenced in this application message path.

### Cloud/app service

`app-server` startup enters `FUN_0045d6ac` (A:173; A:33439–33459), initializes local messaging and the cloud manager, and calls `FUN_0042f63c`. That routine waits for device/network/deployment state before installing callbacks and starting MQTT (A:12946–13031). These are connection prerequisites, not a per-command authorization decision.

The classification table binds web imports/dependencies to `libhv.so`, JSON-C, protobuf-c, OpenSSL, and local message primitives. The app imports Paho MQTT, libcurl, protobuf-c, JSON-C, OpenSSL, OSS SDKs, and local message primitives. `CxyHttpServer.cpp` naming does not by itself establish an inbound HTTP listener: the examined implementation is outgoing libcurl cloud HTTP. No app HTTP route table equivalent to the web table was established.

## 2. Recovered HTTP route dispatch

`FUN_0049c640`, W:63215–63367, installs a preprocessor (`FUN_00460fdc`) and postprocessor (`FUN_004615b4`) and **26 route registrations**. HTTP verb wrappers resolve through `http_method_enum` and `hv::HttpService::AddApi` (W:67535–67679). Read-only ELF program-header mapping resolves the relevant DAT strings as GET, POST, `/get`, `/kv`, and `/sse`; raw offsets/addresses are retained in JSON.

| Verb | Route(s) | Handler / registration anchor |
|---|---|---|
| GET | `/ping`, `/data`, `/html/index.html`, `/paths`, `/get` | Closure registrations W:63262–63280; some closure captures decompile as uninitialized registers and need native recovery |
| GET | `/service` | Closure registration W:63282–63284 |
| POST | `/echo` | Closure registration W:63286–63288 |
| GET | `/wildcard*`, `/async`, `/www.*` | Closure registrations W:63290–63300 |
| GET | `/sleep` | `FUN_00461648`, W:63302–63304 |
| GET | `/setTimeout` | `FUN_00461ae0`, W:63306–63308 |
| GET | `/query` | `FUN_00461d40`, W:63310–63312 |
| POST | `/kv` | `FUN_00461e60`, W:63314–63316 |
| POST | `/json` | `FUN_00461f74`, W:63318–63320 |
| POST | `/form` | `FUN_00462168`, W:63322–63324 |
| POST | `/test` | `FUN_004622f8`, W:63326–63328 |
| POST | `/grpc` | `FUN_0046227c`, W:63330–63332; name alone is not proof of gRPC protocol support |
| DELETE | `/group/:group_name/user/:user_id` | `FUN_00462524`, W:63334–63336; shown handler echoes fields rather than proving real user deletion |
| POST | `/login` | `FUN_004626a0`, W:63338–63340 |
| POST | `/upload` | `FUN_00462914`, W:63342–63344; exported body only initializes a buffer |
| POST | `/upload/{filename}` | Streaming `FUN_00462c40`, W:63346–63348 |
| GET | `/downloads/video/{filename}` | `FUN_00463e24`, W:63350–63352 |
| GET | `/downloads/gcode/{filename}` | `FUN_004640b0`, W:63354–63356 |
| GET | `/sse` | `FUN_00464e40`, W:63358–63360 |
| GET | `/info` | `FUN_00464f20`, W:63362–63364 |

These sample-looking endpoints are included because the executable calls their registration function on the service, not merely because strings are present. Runtime availability remains untested.

### Authentication and cross-origin gates

The HTTP preprocessor sets `Access-Control-Allow-Origin: *`; its OPTIONS path populates allow-methods/allow-headers and returns 204. Other requests call `HttpMessage::ParseBody` and continue (W:30207–30314, `FUN_00460fdc`). The registered postprocessor returns response status (W:30318–30324). Neither recovered routine checks a caller identity.

`/login` checks two nonempty fields against compiled fixed strings and returns a compiled fixed token-like result on success (W:30753–30806, `FUN_004626a0`; values omitted). This is **not** evidence that other routes require that result. The recovered registration and reviewed upload/download handlers contain no demonstrated linkage to this login result. Library/proxy/global policy remains unresolved, so “all routes unauthenticated” is a candidate finding, not a validated conclusion.

The reviewed WebSocket open/message/parser path also shows no credential or Origin gate. The `ModeCode` string branch returns `ok` and bypasses method dispatch (W:315–334); no comparison against an expected code is shown. This branch is not evidence of pairing/authentication. CORS permissiveness alone does not prove a browser-origin attack; browser policy, actual endpoint exposure, and WebSocket handshake enforcement remain separate questions.

## 3. Web command dispatch and consequential handlers

`FUN_0040d4e8` requires a JSON object; ordinary commands require string `method` and object `params` (W:300–347). `set` iterates properties, with special deferral of `opGcodeFile`; `get` iterates properties directly (W:348–403). `FUN_0040d210` selects get versus set dispatch (W:210–237). `FUN_00412758` and `FUN_004129f4` look up the named entry and invoke its callback; the set map is at object offset `+0x18` (W:1860–1965). Unknown keys take the warning/empty-result path shown there.

The constructor `FUN_0040e204` visibly registers 63 literal command entries; the JSON preserves each name, callback, get/set map and registration line. Selected consequential mappings:

| Property | Native callback | Evidence and actual recovered boundary |
|---|---|---|
| `gcodeCmd` | `FUN_0042ce30` | Registration W:1142–1145; W:9191–9216 converts/logs the supplied string, then initializes a message-sized buffer. **Final G-code IPC/engine handoff missing from this body.** |
| `opGcodeFile` | `FUN_0042dee8` | Registration W:1207–1210; W:9336–9515 recognizes `printprt:`, `deleteprt:`, `renameprt:`. Delete invokes `remove`, rename invokes `rename`, each followed by fixed `system("sync")`. |
| `linuxUpgrade` | `FUN_00432898` | Registration W:1558–1561; W:10233–10269 converts a string and tests against an empty literal, then initializes a message-sized buffer. **Final updater handoff missing.** |
| `mcuUpgrade` | `FUN_00432bac` | Registration W:1571–1574; W:10274–10299 converts/logs and initializes a message-sized buffer. **No proven flash action in this recovered body.** |
| `setPosition`, `autohome`, `heatersOff`, `restartKlipper`, `restartFirmware`, `resetSystem`, `setPrinterCfg` | Listed in JSON | Registered control surfaces, not independently proven end-to-end effects. |

For `opGcodeFile`, the deletion test is a starts-at-offset-zero check against either of two configured directory strings; rename checks both path strings against one configured root (W:9413–9424; W:9487–9498). These are positive evidence of checks, not absence of validation. They do not establish canonical containment: traversal, symlink behavior, and exact root values need separate recovery. The `printprt:` branch ends at buffer initialization (W:9376–9390), so a completed print-start chain cannot be claimed from it.

## 4. HTTP file operations and framing

### Upload

`FUN_00462c40` allocates per-request state and branches on parser states 6, 8, 10, and 11 (W:30855–31079). State 6 examines content type and extracts/trim-pairs a multipart `boundary=` value (W:30951–30983), but the exported continuation stops at `memset` (W:31022–31023). Consequently the destination filename/path initialization is **not recovered**.

The state-8 path searches for the boundary, `Content-Disposition`, `Content-Type`, and CRLF-CRLF; it opens the selected destination with `HFile::open(...,"wb")`, then writes via `FUN_004673e0`. It either skips a computed header length, subtracts a computed boundary length plus eight, or writes the supplied chunk unchanged (W:30867–30944). State 10 adjusts a `.tmp`-related filename, calls `rename`, syncs, returns HTTP 200 and frees state; state 11 frees state (W:31026–31079). The displayed rename result is not checked before reporting success.

Candidate robustness issues include C-string searches on a length-delimited chunk, header/boundary splitting across chunks, negative/oversized computed write lengths, and trusting an incompletely recovered destination. The export is insufficient to prove triggerability or an arbitrary-write primitive; recover the missing state-6 native continuation and exact HFile/write semantics first.

### Download

`FUN_00463e24` / `FUN_004640b0` take the substring starting at the final slash of `HttpRequest::Path`, append it to a fixed directory getter, then call `FUN_00464b18` (W:31086–31179). The getters and initialization bind video to `/usr/data/creality/userdata/delay_image/video` and G-code to `/usr/data/printer_data/gcodes` (W:76807, W:76863; W:77153–77158, W:77213–77218). These are program constants, not inspected user directories.

`FUN_00464b18` launches a detached worker (W:31278–31295). `FUN_0046433c` opens the path read-only, emits 404 on failure, derives content type, sets content length, and ends headers (W:31184–31260). Its body then ends after a buffer allocation/clear: the actual streaming loop is not recovered. Final-slash basename extraction is a meaningful limitation on ordinary slash-containing traversal; encoded separators, decoding order, dot segments and symlinks remain libhv/filesystem questions. Do not call this arbitrary file read on these data alone.

## 5. Cloud MQTT authentication, framing, and dispatch

`FUN_00459660` creates a Paho async client and explicitly registers `FUN_00458210` as message callback (A:31532–31579). `FUN_004587b0` subscribes to:

- `v1/devices/me/attributes/response/+` (A:31252)
- `v1/devices/me/rpc/request/+` (A:31270)

`FUN_00459abc` copies a compiled connect-options structure, sets callback/context fields and a string pointer, and calls `MQTTAsync_connect` (A:31617–31652). Exact username/password/TLS field binding and active broker profile are not fully established from these partially typed locals. The configuration builder contains production HTTPS API/MQTT hostnames and non-production alternatives (A:15961–16050); the presence of alternatives does not establish their use. Paho non-SSL-named dependencies raise a transport question but are not by themselves proof that the effective link is plaintext.

The message callback reads the Paho payload length, creates a variable-sized stack buffer, zeroes it, copies payload bytes, and selects topics containing `request/`; it parses the request suffix with `atoi`, stores it for replies, and invokes a configured callback (A:31189–31215). A suffix-string comparison earlier in the routine changes logging branches; the shown paths rejoin before dispatch (A:31151–31188), so it is **not a demonstrated rejection/authentication gate**.

The callback chain is concrete: `FUN_0042f63c` installs the closure (A:13020–13022); `FUN_004388e8` sets its invoke pointer to `FUN_00439010` (A:16146); invocation through `FUN_0045ba04` (A:32435–32450) reaches `FUN_00439010 → FUN_0042f548 → FUN_0042de74` (A:16383–16398; A:12906–12919). The parser requires JSON object + string `method` + object `params`, dispatching `set` to `FUN_00424350` and `get` to `FUN_0042c5fc` (A:12388–12492). Replies use the stored suffix under `v1/devices/me/rpc/response/` (A:32126–32171).

No per-command signature, nonce/replay check, local user confirmation, or principal/role decision is evidenced in this recovered chain. **The broker's device authentication and publish ACL are the critical upstream trust boundary and are unknown**, not proven absent. No claim of unauthenticated Internet control is justified.

## 6. App file, print and updater handoffs

The JSON inventories direct top-level `params` lookups separately for app set/get handlers, preserving source spelling and repeated lookup sites. These are property recognition sites, not proof that each property performs an action: for example `formatTf` visibly only logs in its selected branch.

- **Print download:** `set.print` checks there is no existing download and that a destination string is nontrivial, builds download parameters from the supplied URL and configured destination, and starts the downloader (A:10041–10164). Download completion `FUN_00422970` constructs local control messages (A:8953–9016); exact downstream print-engine interpretation is outside this review.
- **Raw G-code and file command IPC:** `set.gcodeCmd` obtains the string and its length, packs an `app_control_print` protobuf, copies it into a message envelope, and calls `FUN_0046f5c0` (A:11970–12013). `set.opGcodeFile` similarly sets a different protobuf field and sends the same envelope class (A:10654–10694). The packer asserts `app_control_print__descriptor` and calls `protobuf_c_message_pack` (A:43427–43438). The sink is **SysV `msgsnd`**, not a direct shell/G-code call (A:40396–40434). Visible envelope fields include 1, `0x39`, `0x44e`, and packed length; exact struct meanings/receiving authority need cross-service recovery.
- **Update URL:** `set.upgrade` accepts a string; empty cancels an existing downloader, nonempty copies URL bytes, classifies by presence of `img`, populates upgrade context and calls `FUN_0045fe2c` (A:10766–10835). That routine creates/starts a downloader under a fixed upgrade-directory getter (A:34293–34355). Completion `FUN_0045f6f0` packs `upgrade_info_list`, selects one of two slots based on the earlier classification, and sends an envelope containing `0x10` and `0x3ec` via the same local message sink (A:34112–34199; packer A:43524–43535). This establishes a cloud-to-local updater handoff, **not publisher-signature verification or actual flashing**. See the separate OTA review for downstream work; no OTA safety conclusion is inherited here.
- **Delete:** `deleteLocalFiles` requires an array and string elements; each candidate is compared by `strncmp` against either configured root, then passed to `remove` (A:11581–11636). Prefix checks are present, canonical containment is unproven, and shown response logic can report success without checking `remove`.
- **Rename:** `reNameGcode` requires path/type/name fields, applies type-dependent root-prefix checks, rejects `/` in the new name, builds the destination and calls `rename` (A:11258–11389). Other type values, prefix sibling paths, dot segments and filesystem links need native/control-flow validation. Do not discard the observed slash rejection.
- **Cleanup:** `cleanSpace` values 1/2 build a fixed `rm -rf <directory>/* && sync` command from directory getters (A:11661–11784). `FUN_00470cac` uses `popen` and ignores the `pclose` exit status (A:40938–40958). This confirms a destructive operation boundary, not request-string shell injection through those fixed directory getters. The success branches contain bad-instruction truncation.

### Download transport and response trust

The shared downloader opens a fixed temporary file, configures libcurl URL/header/write callbacks and then downloads (A:2877–2948). It explicitly passes **0** for libcurl options `0x40` and `0x51` (A:2913–2914), conventionally `CURLOPT_SSL_VERIFYPEER` and `CURLOPT_SSL_VERIFYHOST`. This is a statically evidenced TLS-verification disablement in this path; a completed hostile-peer substitution attack was not tested. Cloud API HTTP helpers also disable peer verification in their HTTPS branch (e.g. `FUN_0041939c`, A:6037–6042). No claim is made that every linked SDK uses this policy: another generic request routine has conditional enabled/disabled verification branches (A:59535–59541).

Header callback `FUN_0041166c` accepts `Content-Disposition` filename data and an OSS CRC64 header (A:2669–2794). `FUN_0041133c` performs plus/percent decoding, not a demonstrated filename allowlist (A:2547–2594). The download routine subsequently constructs a `mv` shell command from filename/path strings and invokes the `popen` helper (A:2981–3016); adjacent ELF strings identify `mv `, space, and single-quote delimiters. It computes and compares CRC64 **after** that command (A:3026–3061). This combination merits priority review for header-controlled path/shell interpretation, but exact C++ concatenation operands, escaping, reachable headers, and native continuation must be confirmed before calling it command execution. CRC64 is not publisher authenticity.

### Memory and sensitive-data candidates

`set.token` clears a 256-byte region at manager offset `+0xd94` and copies the full JSON string length there; `set.jwtToken` does the same at `+0xe94` (A:10182–10232). No length clamp is shown at these sites. They are treated as **credential-setting commands**, not demonstrated authentication comparisons. Oversized accepted strings are a candidate adjacent-object overwrite; exact object allocation, upstream message limits and native instructions need confirmation. No credential values were read from runtime files or included in the reports.

The MQTT callback uses peer-controlled payload length for a stack allocation (A:31193–31197); header parsing likewise computes variable stack sizes from header delimiters, including a closing-quote pointer without a visible null check (A:2756–2767). Candidate stack exhaustion/malformed-header faults remain untested. Separately, compiled log format strings would log credential-bearing fields or entire received messages under selected log levels (e.g. A:10189–10225; W:57990–58003). This is evidence of logging code, not proof of an existing credential leak or readable logs.

## 7. Finding disposition and remaining work

| ID | Disposition | Remaining prerequisite before vulnerability claim |
|---|---|---|
| NET-01 | Candidate missing caller authorization on web/UI paths | Recover libhv/global/proxy/upgrade policy and exact exposure; no live checks authorized |
| NET-02 | Confirmed static fixed-login/result behavior; security impact candidate | Establish whether anything trusts or requires this result; values deliberately omitted |
| NET-03 | Candidate HTTP upload framing/path robustness | Recover missing state-6 destination initialization, native lengths and library contracts |
| NET-04 | Candidate root-prefix file containment weakness | Confirm effective roots, canonicalization/decoding, links, privilege and request reachability |
| NET-05 | Confirmed static TLS verification disablement; attack impact candidate | Confirm deployed curl ABI/path selection and attacker position without contacting printer |
| NET-06 | Candidate response-filename shell/path interpretation | Recover exact command assembly/escaping and end-to-end header/URL control |
| NET-07 | Candidate fixed-region credential-string overwrite | Confirm native copy, object layout and upstream size restrictions |
| NET-08 | Candidate MQTT/header allocation and string-boundary faults | Confirm payload/header caps, native bounds and parsing contracts |
| NET-09 | Unresolved cloud broker authentication/ACL/TLS trust | Recover options/layout/profile construction and broker-side policy evidence offline |
| NET-10 | Partially recovered G-code/update authority handoffs | Recover missing web continuations and receiving IPC command authorization/verification |
| NET-11 | Candidate sensitive payload logging | Establish actual log level, redaction, persistence and access policy from permitted evidence |
| NET-12 | Coverage limitation: exports do not cover all executable semantics | Repair selected function boundaries offline; preserve all p-code/bad-instruction warnings |

### Completion gates

- **Artifact identity:** saved ELF hashes recomputed and matched structured classification; previous live binding not refreshed.
- **Parsed:** function tables, logs, selected ELF strings and registration/key inventories checked.
- **Semantically traced:** HTTP registration, WS JSON dispatch, MQTT callback/JSON dispatch, app G-code/update message packing, file delete/rename/cleanup and selected download trust operations.
- **Partial:** HTTP upload destination, download stream loop, raw web G-code/update continuation, receiver enforcement, exact TLS connect options, cloud ACLs, deployment exposure, canonical filesystem containment.
- **Not performed / prohibited:** printer communication of any kind, vendor execution, exploit attempts, hardware interaction, runtime authentication tests, or reads of user configuration/private identity/calibration backups.

The highest-value next step is narrowly targeted **offline** native instruction/control-flow recovery at the gaps above, not more whole-export reading or an unsolicited printer probe.
