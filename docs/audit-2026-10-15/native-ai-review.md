# Offline native AI / LiDAR IPC review

## Scope, provenance, and conclusion

This review reads the saved Ghidra pseudocode and logs, with a narrowly scoped, read-only decode of the matching local middleware ELF's dispatch table and three data labels. No printer access, network probing, vendor executable launch, hardware operation, or shared REA session change was performed. The only new artifact is this report. No device identities, secret keys/passwords, or measured calibration values are reproduced.

**Outcome:** the available exports establish a local JSON command protocol terminated by byte `0x03`, a string-based command dispatcher, a separate binary serial request/reply protocol, and a shell/stdout bridge into `lidarCalib`. They do **not** establish complete handler coverage or reliable numerical LiDAR semantics. Only **9 of the 34 dispatch targets** have function bodies in the middleware export; the other 25 are real table targets, not recovered implementations. Both thread-wrapper targets are also absent. Successful export is not complete binary coverage.

Evidence aliases below are repository-relative to `docs/audit-2026-10-15/evidence/native/`:

- **M** = `cx_ai_middleware-decompiled.c`; **MT** = `cx_ai_middleware-functions.tsv`; **ML** = `cx_ai_middleware-ghidra.log`.
- **L** = `lidarCalib-decompiled.c`; **LL** = `lidarCalib-ghidra.log`; **A** = `analysis-manifest.json`.
- `M:350–404` means numbered lines in the saved export, not source-code line numbers embedded in log messages.
- **B/VA** identifies directly read local ELF data at the given virtual address; this is supplemental static data evidence, not a pseudocode line or executed observation.

The installed Ghidra 12.1.4 export used `MIPS:LE:32:default` (ML:14–20,126; LL:14–20,139; A:13–41). Local SHA-256 was independently recomputed during this review and matches A:

| Local artifact under `dumps/active-1.3.3.46/rootfs/usr/bin/` | SHA-256 |
|---|---|
| `cx_ai_middleware` | `6869c019afe91f83bc4c0e20df575e5f53904ac2be27c893bbe4d08ea1f2129e` |
| `lidarCalib` | `c82abd048d64a9e06d12cc3667c589805122917cff500fef776d7b23483c7d9e` |

The upstream audit context reports these artifacts matching live `/usr/bin` and immutable `/rom`; this worker did not contact the printer to independently repeat that comparison.

## 1. Actual startup and caller graph

The recovered graph is deliberately discontinuous where exports are missing:

```text
middleware entry 004031d0
  -> __libc_start_main(_ftext=00402e80)                         M:140–156
  -> 00409c90 -> pthread_create(start=00403ce0)                 M:40–45,1229–1253
       -> command worker 00403ce0                             M:336–405
          -> 0040abd0 -> pthread_create(start=LAB_0040a924)     M:350,1695–1720
             [thread wrapper body NOT exported]
             [00409da0 server body exported; call edge unproven]
          -> 0040aa64 queue peek
          -> split ETX / parse JSON / compare control
          -> indirect handler via table at 004179d0
          -> 004046d0 response -> 0040aa98 -> send
          -> 0040a954 queue unlink/free
  -> pthread_create(start=LAB_00403824); join                  M:42–45
       [worker body NOT exported]
```

`00409da0` contains socket initialization, accept/receive, and queue insertion, but **no exported caller directly invokes it**. It is a strong candidate for the missing socket thread wrapper's callee, not a verified call edge. Similarly, `00403360` handles a `laser_plugged` JSON event and serial initialization/deinitialization (M:203–280), but the export does not recover its actual event-source caller or the argument passed to its apparently argumentless `json_tokener_parse()`. Do not claim that startup alone proves a live socket or active laser.

## 2. Local IPC envelope and framing

### Confirmed dispatcher and reply behavior

`00403ce0` obtains a queue node from `0040aa64`, reads a buffer pointer at node offset `+4`, and repeatedly calls `strchr(buffer,3)`. It overwrites each delimiter with NUL, parses the preceding substring with `json_tokener_parse`, and requires a `control` field whose json-c type is `6` (string). It compares that string using `strcmp` against each of `0x22` table entries and invokes the matching function pointer with `(control_string, parsed_root, queue_node)` (M:350–401).

The resulting minimal schema is:

```text
request:  JSON object with string control and handler-specific top-level fields
wire:     serialized JSON bytes + 0x03
response: JSON object { control: same command string, result: handler-owned JSON value }
wire:     serialized JSON bytes + 0x03
```

This is a schema description, not a tested request example. The dispatcher does not explicitly check root type `4` before looking up `control`; json-c's behavior for non-object roots is not established here. The type numbers used in the handlers correspond to json-c's object/string/integer/array/double enum conventions; they are library type checks, not a custom wire tag.

`004046d0` constructs the response object, takes `strlen(serialization) & 0xffff`, copies that many bytes, appends ETX, and calls `0040aa98` with the node's descriptor and length plus one. The trailing NUL used internally is not included in that send length (M:577–602; handler callers e.g. M:694,1223). There is no recovered request sequence number, response numeric message ID, declared wire length, checksum, or authentication field in this common envelope.

Parse failure or missing/non-string `control` logs a warning; no error response is constructed on those paths. Unknown string controls traverse the complete table without a response. A matching comparison does not break the loop, so duplicate table strings would invoke multiple handlers; the decoded table has distinct strings. Parsed objects are released and the queue node is freed after its buffered messages are processed; the worker sleeps 10,000 microseconds per outer pass (M:357–404). Thus supported commands are **string identifiers**, not serial numeric IDs.

### Receive aggregation is not a general stream parser

In `00409da0`, a readable client is handled with `recv(...,0x1000,0)`. Positive chunks are copied to a scratch accumulator; a node is queued only when the **last accumulated byte** is `0x03`. The queue's copied length and stored short length use `accumulated_length & 0xffff`; the allocated payload is that truncated length plus five and is zero-filled (M:1451–1533).

Consequences directly supported by those branches:

- Multiple complete ETX-delimited JSON messages can be queued together and split by `00403ce0`.
- A complete message followed by an incomplete suffix does not immediately enqueue the complete prefix: the receive loop waits for the final byte to become ETX.
- For an unfinished accumulation, another `select` waits with a 10,000-microsecond timeout. Zero return reaches a warning and leaves this client's receive pass without queueing the partial buffer. That buffer is reinitialized on the next readable-client pass; persistent per-client partial-message storage is not visible (M:1458–1460,1542–1578).
- The code searches ETX as a raw byte, not through a JSON-aware token scanner. Embedded NUL ends the C-string search; JSON acceptance details beyond `json_tokener_parse` remain library-dependent.
- The pseudocode exposes a scratch `memset(...,0x500000)` and unchecked accumulated copies. There is no visible accumulator-capacity guard before `memcpy`. Together with 16-bit queue-length truncation, this is a static size-handling concern, **not an exercised overflow or a validated safe maximum**. The enormous synthetic stack address and removed blocks make assembly validation necessary before claiming exploitability.

No live latency, permissible message size, segmentation tolerance, or timeout reliability was tested.

## 3. Socket lifecycle and access boundary

`00409da0` initializes the queue rwlock/list, unlinks `/tmp/ai_server_uds`, sets sockaddr family `1`, copies that path, calls `socket(1,2,0)`, binds with address length `0x6e`, then calls `listen(...,5)` (M:1307–1344). Interpret the numeric socket type using the **target MIPS Linux ABI**, not the analyst host's socket constants; the recovered API pattern is an accept-based local listening socket. It is not evidence of a TCP listening port.

The server uses `select` and a ten-slot client-descriptor array. Accepted descriptors must be positive; the first zero slot is filled. If all slots are occupied it sends a plain-text capacity warning, not the JSON/ETX reply schema (M:1352–1449). The shown full-capacity path does not close that newly accepted descriptor.

On `recv == 0`, it clears the client's slot and fd bit. A matching `close(client_fd)` is not present in that exported branch. Negative receive results warn without the same slot clearing (M:1463–1490). These are bounded observations about this export, not a claim that no cleanup exists anywhere in the binary.

`0040aa98` rejects descriptors below one; otherwise it calls `send` once and returns zero without checking its result or retrying a short write (M:1664–1690). Therefore handler completion/reply-builder return zero is **not delivery confirmation**.

Shutdown path: the signal handler `00403660` cancels the other worker, deinitializes the laser, invokes `00409d5c`, closes logging, and exits. `00409d5c` cancels the command thread and invokes `0040ac9c`; the latter cancels the socket thread and closes only the stored listening descriptor if nonnegative (M:315–331,1258–1266,1725–1736). Client close iteration, queue draining, rwlock destruction, and pathname unlink at shutdown are not shown.

The recovered server body contains no credential inspection, authentication handshake, or explicit chmod/chown. That is not proof of universal accessibility: actual socket permissions, process umask, directory permissions, namespaces, and service startup are runtime/deployment unknowns. Numeric serial authentication commands discussed below are a **different trust boundary**.

## 4. Dispatch table: identifiers versus body coverage

The export references `PTR_s_open_flow_004179d0` but does not print table contents. To avoid guessing command-to-function associations, the matching local ELF was read as data only: ELF32 little-endian program headers mapped VA `004179d0` to file offset `0x179d0`; 34 consecutive pairs of little-endian 32-bit string and code pointers were decoded. The dispatcher supplies the stride and bound (M:385–395). **The table links below are B/VA data findings, not recovered bodies for missing handlers.** Present bodies were checked against the export's ADDRESS markers and MT.

| Index | `control` string | Handler VA | Exported body |
|---:|---|---|---|
| 0 | `open_flow` | `00409adc` | M:1174–1224 |
| 1 | `close_flow` | `00409928` | absent |
| 2 | `get_point_cloud` | `004095f4` | absent |
| 3 | `get_level_value` | `00409394` | absent |
| 4 | `set_point_cloud_level` | `00409204` | M:1119–1170 |
| 5 | `get_point_cloud_level` | `0040914c` | M:1088–1114 |
| 6 | `module_restart` | `00409098` | absent |
| 7 | `set_laser_open` | `00408ee4` | absent |
| 8 | `set_laser_close` | `00408d30` | M:1033–1083 |
| 9 | `set_fill_light_open` | `00408c7c` | M:1003–1028 |
| 10 | `set_fill_light_close` | `00408bc8` | absent |
| 11 | `create_ir_image` | `00408a58` | absent |
| 12 | `get_an_ir_image` | `00408574` | absent |
| 13 | `get_flow_detection` | `004081d8` | absent |
| 14 | `get_select_line` | `00407e34` | M:886–998 |
| 15 | `set_laser_cali_step` | `00407b78` | absent |
| 16 | `set_laser_coor` | `00407a84` | M:847–881 |
| 17 | `get_laser_coor` | `004079bc` | absent |
| 18 | `get_first_floor_detect` | `004073e0` | absent |
| 19 | `get_laser_exposure` | `00407260` | absent |
| 20 | `set_laser_exposure` | `004070d0` | absent |
| 21 | `get_laser_gain` | `00406f50` | absent |
| 22 | `set_laser_gain` | `00406dc0` | absent |
| 23 | `set_laser_point_cloud_mode` | `00406bb4` | absent |
| 24 | `set_laser_roi_area` | `0040695c` | absent |
| 25 | `set_take_over_model` | `00406734` | absent |
| 26 | `get_laser_offset` | `00406070` | absent |
| 27 | `get_laser_offset_0.2mm` | `00405af8` | absent |
| 28 | `get_flow_detection_new` | `00405874` | absent |
| 29 | `get_first_floor_detect_new` | `004054a0` | absent |
| 30 | `get_laser_auto_test_result` | `00405218` | absent |
| 31 | `get_laser_version` | `00404ffc` | absent |
| 32 | `get_laser_offset_two_point` | `00404b00` | M:700–843 |
| 33 | `get_laser_offset_0.2mm_new` | `004047d0` | M:607–696 |

Indices above are analyst table ordinals, **not transmitted numeric message IDs**. No schema or action is inferred solely from the names of missing-body handlers.

## 5. Recovered handler schemas, validation, and results

Supplemental local ELF data resolves `DAT_00416920` to `code`, and `DAT_00417388` to `coor`; these label resolutions apply to the actual json-c add/get calls, rather than string proximity. Common result handling in the simple device handlers is: test `0040e520` (middleware initialized flag), initialize a receive buffer, call a command wrapper, inspect its return and/or reply byte zero, then send a result object through `004046d0`.

| Handler | Confirmed request / action | Result behavior and bounds |
|---|---|---|
| `00409adc` / `open_flow` | No additional field read; initialized check then `0040bfd0` → serial ID `0x01`. | `code` zero on nonnegative transport and zero status byte; otherwise returned nonzero status, fallback `0x66` if transport failed with zero status, or `0x65` if uninitialized (M:1186–1223). |
| `00409204` / `set_point_cloud_level` | `level` must be integer type `3`; passed to `0040c0f8` → ID `0x08` as **one byte**. | Missing/wrong type `0x67`; uninitialized `0x65`; transport/status failure or success as above. No numeric range check before byte conversion is visible (M:1132–1170;2424–2427). |
| `0040914c` / `get_point_cloud_level` | Initialized check then `0040c134` → ID `0x09`. | On nonnegative return, adds `level` from reply byte zero and `code=0`; otherwise `0x65`/`0x66`. It does not require a positive reply length before reading the zero-filled buffer (M:1098–1113). |
| `00408d30` / `set_laser_close` | Initialized check then `0040c1cc` → ID `0x13`, one-byte zero payload. | Common status-byte handling (M:1045–1082;2473–2486). |
| `00408c7c` / `set_fill_light_open` | Initialized check then `0040c204` → ID `0x14`, one-byte enable payload. | Common status-byte handling (M:1014–1027;2491–2504). |
| `00407a84` / `set_laser_coor` | `coor` must be integer; `0040c588` → ID `0x0e`, one byte. | Type error `0x67`; common initialization/status handling. No range check shown before narrowing (M:860–880;2704–2713). |
| `00407e34` / `get_select_line` | `line1`, `line2`, `line3` arrays; lengths narrowed to 16 bits; nonempty check; only double-type (`2`) elements copied to zero-filled float arrays. | Even the accepted-array branch returns `code=0x67`; no selection algorithm invocation/output is visible. Third array allocation uses line3 length but copy loop uses line1 length, a static mismatch concern. Length queries precede null/type checks (M:919–997). |
| `00404b00` / `get_laser_offset_two_point` | `pcExp1000`, `pcExp2000`: nonempty arrays, lengths narrowed to 16 bits, zero-filled records of three 32-bit slots; copies integer elements from nested arrays, skips bad/missing elements. | No exact triple-length validation or numeric computation call is visible. Invalid outer arrays yield `code=0x67`; accepted outer arrays ultimately yield `0x66`, not offset values. Do not present this as working two-point calibration (M:725–841). |
| `004047d0` / `get_laser_offset_0.2mm_new` | `table_pc_path`, `scan_pc_path` required strings; `access(path,0)` for both; calls `00403f84`. | Type failure `code=0x67`; access/helper failure `0x66`; success `code=0`, `x_offset`, `y_offset` as JSON doubles (M:625–694). See subprocess boundary below. |

Codes are numeric json-c integers. Character literals `'e'`, `'f'`, `'g'` in the decompiler are the corresponding `0x65`, `0x66`, `0x67` constants, **not wire string responses**. Their labels here describe the observed branches, not an authoritative vendor-wide error taxonomy.

No universal strict argument schema is enforced by the common dispatcher. The accepted types, zero defaults, truncations, and transport-status interpretation differ by handler. In particular, a nonnegative serial receive return is not always equivalent to a complete, semantically valid device result.

## 6. Serial framing, numeric IDs, and validation

### Binary frame construction and receive checks

The actual common transaction is `0040bd4c`: initialized check → construct binary frame → `0040afc8` serial write → `0040b860` receive with same command ID → return payload length. It maps not-initialized to `-1`, write failure to `-2`, and any negative receiver result to `-3` (M:2251–2331). The receiver itself distinguishes timeout with `0xfffffffe` and other failures with `0xffffffff`, but that distinction is lost at the transaction layer (M:2219–2233).

Recovered frame layout (M:2281–2299;2137–2170):

| Byte offset | Outbound request | Accepted inbound reply |
|---|---|---|
| 0–1 | `af ff` sync | searches for `af ff` |
| 2–3 | little-endian 16-bit length `payload_size + 2` | decoded little-endian length; payload length is length minus two, masked to 16 bits |
| 4 | `0x01` | required `0x02` (logged as frame source) |
| 5 | low byte of command ID | must match requested command ID |
| 6 onward | payload bytes | copied payload bytes |
| after payload | little-endian 16-bit two's-complement negative byte sum | checks both checksum bytes against negative sum |

The summed bytes run from sync through payload. For outbound payload size `P`, total transmitted length is `(P+8)&0xffff`; the length field is `(P+2)&0xffff`. This is an additive checksum, **not a CRC, cryptographic MAC, or JSON framing**. Frame source values and command IDs are different fields.

`0040b860` reads chunks through `0040ae60(...,0x400,10)` and processes accumulated data when the next read returns less than one. It scans sync, checks source `2`, checks command match, derives payload length and compares against the caller's maximum, copies the candidate payload, then checks the checksum; checksum failure zeroes the caller buffer and returns failure. It does not retry later frames after a source/command/checksum failure on the selected candidate (M:2108–2217). Receive accumulation is clipped to caller capacity and uses 16-bit arithmetic (M:2240–2245).

The export does **not** visibly prove that enough actual received bytes remain for every sync-relative header/payload/checksum read. In particular, the derived payload bound is a destination-capacity comparison, not a complete frame-availability check. Data is copied before checksum validation. These are review concerns, not evidence that malformed device input has been accepted at runtime.

The low-level read uses `select` with the supplied millisecond timeout then `read`; the write uses a single `write`, checks exact byte count, and flushes on mismatch without retry (M:1785–1873). The receiver's empty-read loop has a counter threshold above 800; this is not a verified end-to-end wall-clock timeout because read errors, scheduling, and positive-read paths affect it (M:2113–2117,2219–2245).

### Numeric command catalog from actual wrapper calls

The following are **serial IDs**, recovered from `FUN_0040bd4c` call arguments, not from nearby strings. Payload descriptions are byte layouts only unless a caller establishes their meaning. `none` means a zero-length request payload, not a zero-length reply.

| ID | Wrapper VA | Outbound payload / established meaning | Export anchor |
|---|---|---|---|
| `0x01` | `0040bfd0` | none; called by exported `open_flow` | M:2336–2342 |
| `0x02` | `0040bffc` | none; higher-level meaning not established here | M:2347–2353 |
| `0x03` | `0040c028` | none; initialization caller treats reply as software version | M:2358–2364;3084–3106 |
| `0x04` | `0040c054` | none | M:2369–2375 |
| `0x05` | `0040c0bc` | one byte | M:2399–2411 |
| `0x06` | `0040c52c` | one byte | M:2679–2688 |
| `0x08` | `0040c0f8` | one byte; point-cloud level setter | M:2416–2428;1135–1142 |
| `0x09` | `0040c134` | none; point-cloud level getter | M:2433–2439;1103–1107 |
| `0x0a` | `0040c460` | two LE16 endpoints; requires first ≤ second and both below `0x641` | M:2630–2649 |
| `0x0b` | `0040c4d0` | none | M:2654–2660 |
| `0x0c` | `0040c4fc` | one byte | M:2665–2674 |
| `0x0d` | `0040c55c` | none | M:2693–2699 |
| `0x0e` | `0040c588` | one byte; coordinate selector | M:2704–2713;863–870 |
| `0x0f` | `0040c5b8` | none | M:2718–2724 |
| `0x10` | `0040c328` | none | M:2579–2585 |
| `0x11` | `0040c160` | none | M:2444–2450 |
| `0x12` | `0040c5e4` | none | M:2729–2735 |
| `0x13` | `0040c18c`, `0040c1cc` | one-byte enable/disable selector; close caller recovered | M:2455–2486;1049 |
| `0x14` | `0040c204`, `0040c244` | one-byte enable/disable selector; fill-light-open caller recovered | M:2491–2522;1018 |
| `0x15` | `0040c610` | three bytes, low/middle/high of argument | M:2740–2753 |
| `0x16` | `0040c650` | none | M:2758–2764 |
| `0x17` | `0040c67c` | three bytes, low/middle/high of argument | M:2769–2782 |
| `0x18` | `0040c6bc` | none | M:2787–2793 |
| `0x19` | `0040c354` | three bytes, low/middle/high of argument | M:2590–2603 |
| `0x1a` | `0040c394` | LE16 prefix plus supplied byte span; incomplete inferred call signature | M:2608–2625 |
| `0x1b` | `0040c6e8` | two one-byte arguments | M:2798–2809 |
| `0x1c` | `0040c71c` | none | M:2814–2820 |
| `0x1d` | `0040c748` | none; init caller logs an identity response, values omitted | M:2825–2831;3109–3121 |
| `0x1e` | `0040c774` | none | M:2836–2842 |
| `0x55` | `0040c2fc` | none; init caller checks status zero | M:2568–2574;3021–3023 |
| `0x56` | `0040c27c` | two one-byte arguments | M:2527–2546 |
| `0x57` | `0040c2c0` | one byte | M:2551–2563 |
| `0xa0` | `0040c7a0` | none; authentication routine requests challenge | M:2847–2853;2931–2941 |
| `0xa1` | `0040c7cc` | caller-supplied bytes; authentication routine supplies 32-byte response | M:2858–2864;2954–2958 |

No wrapper for `0x07` appears in this exported range; that is a bounded inventory observation, not proof the device protocol reserves or rejects it. For rows without a recovered higher-level caller, a plausible human-readable command name would be speculation.

`0040c8f0` explicitly calls the challenge and response wrappers and checks reply status zero. `0040c7fc` uses MD5 and SHA-256 on constructed input (M:2869–2898,2903–2987). The exported initialization path `0040cba0` does **not** call `0040c8f0`: it initializes serial, sends ID `0x55`, fetches version and identity, sets coordinate selection, then sets the middleware initialization flag (M:3019–3155). Presence of this routine therefore does not prove mandatory authentication during startup, cryptographic transport protection, or UDS-client authentication. No challenge contents or response material are included here.

## 7. File-based LiDAR request/result bridge

### End-to-end caller path that is actually available

```text
control table entry 33 (B/VA 00417ad8)
 -> 004047d0: type-check table_pc_path / scan_pc_path, access(F_OK)
 -> 00403f84: format command, parse stdout markers
 -> 00403f08: popen(command,"r"), fread, pclose
 -> external lidarCalib via shell [not executed in this review]
    entry 00401770 -> main-like 00401548
    -> 0040707c -> table / scan file readers
 -> 004047d0: result code and optional offset fields
 -> 004046d0 -> 0040aa98 -> send
```

The middleware-to-process boundary is **textual shell arguments and stdout**, not a recovered LiDAR socket or binary IPC channel. `00403f84` formats `lidarCalib %s %s` into a 256-byte command buffer, with no argument quoting/escaping in this function (M:451–458). `00403f08` uses `popen(...,"r")`, reads once into the caller buffer, calls `pclose` but discards its status, and truncates at the last newline found (M:409–429). The caller pre-zeroes a 512-byte stdout buffer and requests up to its full size. A full-size read need not leave a terminating NUL for subsequent `strstr`/logging; neither returned byte count nor exit status is checked here.

Only existence checks and JSON string typing precede shell interpolation in the available handler. No path allowlist, shell-metacharacter filtering, regular-file check, or canonicalization is shown. This is a **static command-construction trust-boundary concern**, not a demonstrated injection or remote exploit: actual caller access, accepted deployed paths, and missing surrounding code were not exercised. Whitespace in paths and command/output truncation are also plausible failure modes. No malicious payload was constructed or submitted.

### Text result contract and its limitations

After a successful `popen` helper return, `00403f84` requires the substring `Detect over`, then searches from there for `dx_avr= ` and `dy_avr= ` and parses each with `%lf`. Both output doubles start at zero. It returns success and writes the two caller outputs only if **both are nonzero**; otherwise returns `-1` (M:495–541). A missing marker or failed parse leaves a zero and cannot succeed through this path. A mathematically valid zero correction would therefore be rejected by this wrapper. No explicit finite/range test appears; this is not a claim about the numerical domain of valid calibration.

The LiDAR executable entry at `00401770` passes `00401548` to `__libc_start_main` (L:107–123). That main-like routine checks argument count below three, prints usage and returns `-1`; otherwise it constructs strings from the first two supplied paths, calls `0040707c`, prints `Detect over`, then the two expected result labels and timing text, and returns zero (L:33–91). **The printing calls' floating-point data flow is not recovered reliably**: both are represented as the same spurious `double param_1`. The markers and surrounding call graph corroborate the text protocol, but not equality of the two outputs or a real extra floating-point command-line argument.

### Input parsing and computation boundary

`0040707c` calls table reader `00402c98` and grouped scan reader `00403108`; the latter calls `00402e24` (L:3553–3567;1300–1333). The table reader opens the file, copies contents to a string buffer, searches brackets, and sends substrings to `00401a8c` (L:1153–1198). The scan reader similarly opens/loads the second file; the grouped parser searches indexed groups, then bracketed points, feeding the same point parser (L:1203–1333). The main computation constructs the `scan` label at data VA `004083d4` before calling the scan reader (L:3560–3564; supplemental local LiDAR ELF data resolves that label).

`00401a8c` uses `sscanf("[%lf, %lf, %lf%c",...)`, requires four conversions and a nonzero third coordinate, divides coordinates by an unresolved data constant and appends a point (L:287–308). It does not compare the captured fourth character against a closing bracket in the shown function. The surrounding bracket search constrains extraction, but this is not a strict JSON parser or a complete formal file grammar. Scale constants and measured calibration values are deliberately not reproduced.

The recovered top-level computation preprocesses the table data, builds boundaries using coordinate differences, selects a longest span, loops over scan groups, filters zero results, aggregates accepted components, and writes a pair of doubles or zeros to an output object (L:3565–3667). However, calls and return values across the numerical routines are damaged. In particular `00406e3c` calls `00403b08`, `00406640`, `00403e08`, `00404318`, and `00404bd0`, then its export ends in `halt_baddata()` (L:3452–3506). This is a decompiler truncation marker, **not evidence that the real program necessarily halts there**. Accurate geometry, estimator semantics, units, quality gates, safety limits, and physical validity are unresolved.

## 8. Decompiler warnings and missing signatures: material limitations

1. **Middleware is not warning-free.** A:20 has an empty `errors` array, but ML:119–125 records unresolved floating-point varnodes while decompiling `00411a58`, `00414ae4`, `004152bc`, `00415314`, and `00415f18`. The manifest's error filter must not be interpreted as no warnings. `00409da0` additionally has unreachable-block-removal warnings (M:1273–1277). Integer socket/JSON control flow is usable with those caveats; whole-program numerical correctness is not established.
2. **LiDAR has both pcode errors and widespread truncations.** A:31–41 and LL:67–77,121,137 report missing referenced instructions at `00404460`, `0040679c`, `004067ec`. The corresponding missing instruction addresses are `00404464`, `004067a0`, `004067f0`. LL:113–138 also records many unresolved floating-point varnodes, including routines actually on the recovered path (`00403220`, `00403b08`, `004052ac`, `00406e3c`). These are analysis limitations, not runtime crash observations.
3. **Missing middleware bodies are central, not peripheral.** MT contains 269 auto-discovered functions (MT:2–270; ML:126), but 25/34 actual table targets and thread start labels `00403824`, `0040a924` are not ADDRESS-marked bodies. The main event channel, many device schemas, IR image transfer, older/newer detection paths, and some result formats cannot be traced from these exports. This prevents claiming a complete native API recovery.
4. **Prototypes cannot be copied as source contracts.** Examples: `00403360(void)` calls `json_tokener_parse()` without an input (M:205–215); `0040cba0(void)` is called with a serial device path and calls `0040b138()` without its displayed filename argument (M:266;2994;3019); wrapper functions displayed as returning `void` are consumed as integers by actual callers (e.g. `0040bfd0`, M:1190 versus 2338–2342); `0040c394` displays an incomplete `0040bd4c` call with another argument assigned to synthetic stack storage (M:2623–2624). These indicate absent/mis-inferred calling signatures, not legitimate no-argument or void-return contracts.
5. **LiDAR C++/floating-point ABI recovery is especially weak.** Main has an unexpected leading double; `0040707c` has a hidden-result-looking pointer and unclear argument roles; `00406e3c` is declared with four arguments but a top-level call prints three; numerical call results appear through unchanged floating variables or parameter values (L:35,75–79,3513,3629;3456). Exact signatures, hidden return conventions, FP register propagation, and missing instructions must be resolved in an isolated offline disassembly pass before implementing numerical compatibility.

## 9. Evidence-backed risks and open verification gates

| Question | Static answer | Still unverified |
|---|---|---|
| Local IPC framing/schema | ETX-delimited JSON, string `control`, common `result` envelope; handler fields above | Live clients, permissions, segmentation/size compatibility, malformed-input behavior |
| Command identifiers/dispatch | Full 34-entry string/pointer data table; nine exported handler bodies | Implementations and signatures of remaining handlers; complete API inventory |
| Binary serial framing/IDs | Sync, LE length, source, command, additive checksum; wrappers and caller-proven meanings above | Device response lengths, unsupported IDs, replay/concurrency behavior, actual device acceptance |
| Socket lifecycle | Exported init/select/accept/receive/send/cancel/close branches | Missing thread-wrapper call edge, startup success, descriptor cleanup outside export |
| LiDAR requests/results | Existing string paths → shell/stdout → markers/double parsing → JSON result | Robust error handling, exit status meaning, finite output, numerical correctness |
| Input and bounds validation | Specific type checks, defaults, narrowing and gaps identified | Exploitability, actual caller trust, safe maxima, ABI-correct stack layout |
| Hardware semantics | No hardware behavior observed | Laser state, image capture, measured offsets, calibration validity, print safety |

**Do not use this report as a hardware-command recipe or a validated protocol implementation.** The next evidence-producing work, if separately authorized, should remain offline: recover missing table-target and thread-wrapper function boundaries, correct MIPS calling signatures/FP decoding, and inspect assembly around size checks and parser truncations. Runtime/hardware validation is a separate gate and was intentionally not attempted here.
