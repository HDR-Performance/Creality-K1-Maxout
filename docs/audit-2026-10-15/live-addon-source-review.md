# Live add-on source review — effective userdata software gate

## Result and boundaries

**Selected source semantics advanced; the effective-userdata software gate remains OPEN.** Moonraker route registration/authentication/trusted-client policy, its Klippy bridges, and Obico cloud-to-local control paths were traced from the acquired bytes. This is not an active API test, proof of unauthenticated LAN/cloud control, a complete userdata inventory, a rebuild, or hardware verification. Factory-native findings in `network-services-review.md` are a separate boundary and are not replaced by this report.

This worker remained **offline only**: no SSH, HTTP/API, network probes, serial/device/IPC calls, target imports/execution, private actual config/log/database/print/identity/calibration/key reads, or shared REA changes. Only the two new review artifacts were created in the project. All source was treated as data with standard-library parsing/hash operations. Hash binding is to the parent's acquisition manifest, not an independently repeated live acquisition or proof of which modules the running interpreter loaded.

## Exact acquired-file coverage

- Manifest: `evidence/live-addon-code-20261015-092330/manifest.json`; SHA-256 `5e90a98d8dbb7e13d1843a15fdf35f7c51843b6c6fcc5c42dbe30934e610118c`.
- Exactly **95 manifest entries / 95 unique paths / 95 collected regular files**: 71 Moonraker Python, 23 Obico Python, 1 nginx executable.
- Missing **0**, extra **0**, byte-size mismatches **0**, SHA-256 mismatches **0**; **94/94** Python files AST-parsed successfully.
- Focused semantic evidence spans **22 distinct source files**. AST index: **121 `register_endpoint`**, **4 debug**, **8 special-handler** call sites (**133 total**).

The companion `live-addon-source-gaps.json` enumerates **every collected file** with original absolute device path, actual and manifest bytes/SHA-256, match flags, Python parse status and explicit semantic-review ranges. It also contains every AST-detected registration call site with file/line/hash, callback, request type, transport, auth flag and source-derived RPC naming where determinable. Call-site counts include helpers/wrappers, optional and debug candidates: they are **not unique endpoint counts or observed live route totals**. Other parsed files have registration-index-only coverage, not full semantic review. nginx has identity-only coverage, not native semantic recovery. No acquired vendor source/binary bytes are copied into these reports.

## 1. Moonraker endpoint construction and load policy

- `Server.register_endpoint` aliases the application registration method. Startup loads server/core components; remaining config sections load optional components. Core failures propagate, rather than establishing an intended running server with authorization silently missing. Merely collecting `power`, `mqtt`, `octoprint_compat`, `update_manager`, etc. does not prove they are loaded. [E01]
- `register_endpoint` defaults to `auth_required=True` and all four transport flags: HTTP, WEBSOCKET, MQTT, INTERNAL. It constructs one `APIDefinition`, installs HTTP handlers when allowed, and registers RPC names from that definition. REST enforces allowed request type before calling its callback. JSON-RPC checks method existence, allowed transport and transport-specific screening before callback execution. `INTERNAL` is a host-side API transport, not an independently exposed network listener. [E02–E04]
- Local `/a/b` with one request type becomes RPC `a.b`; multiple request types become `a.get_b` / `a.post_b` / `a.delete_b` as applicable. HTTP-only registrations do not generate RPC names. Configured `route_prefix` prepends HTTP/WebSocket paths; the RPC names derive from the unprefixed definition. Remote Klippy `foo/bar` becomes HTTP `/printer/foo/bar`, RPC `printer.foo.bar`, accepting GET and POST. [E02,E03,E09]
- Source defaults are bind `0.0.0.0`, HTTP port `7125`, HTTPS port `7130`; HTTPS is only started if certificate/key files exist and is additional to HTTP, not an automatic HTTP replacement. Actual configuration/listeners/proxy/firewall reachability are unknown here. `HTTPServer(..., xheaders=True)` is explicit and no `trusted_downstream` is passed in this construction. Since auth consumes `request.remote_ip`, forwarded-header handling and proxy sanitization must be validated against the **installed Tornado and actual topology**, not assumed safe or exploitable from source alone. [E01,E02,E06]
- Important core source-registered controls include `/server/restart`, `/printer/print/{pause,resume,cancel,start}`, `/printer/{restart,firmware_restart}`, file upload/manage APIs and machine reboot/shutdown/service-control APIs. They are not anonymous merely because registered: default authorization applies. Machine registrations were indexed, not a complete review of provider permissions or every handler. Debug registration returns early unless debug is enabled. Static/upload and `/websocket`/`/klippysocket` handlers use separate registration paths. [E01,E02,E04,E07–E10,E13,E14]

## 2. HTTP, credentials and trusted-client semantics

**Default != effective policy.** Source defaults: `force_logins=False`, `enable_api_key=True`, `trusted_clients=[]`, `cors_domains=[]`; login-attempt maximum is unset. No hard-coded implicit localhost/LAN trusted range appears in these constructor defaults. Configured trusted clients support individual addresses, CIDRs and validated domain names. Matching checks exact IP, network membership, then cached `socket.getfqdn` equality for configured domains; no independent forward-confirmation step is present in this method. Trusted connections receive a synthetic trusted user and a refreshed expiry. Actual configured ranges/domains/users are intentionally unknown. [E05,E06]

HTTP authentication order in `authenticate_request` is:

1. OPTIONS returns without a user (preflight is not permission to invoke a protected callback).
2. JWT from `Authorization: Bearer`, then fallback `X-Access-Token` or `access_token` query when Authorization is absent. Invalid supplied JWT raises before fallback to trusted clients. Signature, key ID, issuer, audience, token type, user existence, and expiry (when required) are checked.
3. One-shot `token` is consumed, bound to request IP and timed out. An IP mismatch consumes the token but does not authenticate.
4. Enabled `X-Api-Key` matching the saved/generated shared API key returns the reserved API user.
5. If `force_logins` and `len(users)>1` (reserved API user plus at least one ordinary user), reject protected requests rather than trusted-IP fallback. Already-valid JWT/one-shot/API-key authentication precedes this branch: **force_logins is not disable_api_key**.
6. Otherwise try the trusted connection; allow no-user only for `auth_required=False`; else return 401. [E05,E06]

`/access/login`, `/access/refresh_jwt`, `/access/info` explicitly allow unauthenticated entry (HTTP/WS only). Login still validates password/source; refresh validates a refresh JWT. User creation/list/delete, key retrieval/rotation and one-shot issuance are protected registration paths. `/access/api_key` GET returns the shared key, POST rotates/persists it after the normal auth gate; the handler does not itself check `enable_api_key`. Thus that option disables **using** the key as authentication, not this handler's returned value for an otherwise authorized caller. No key value was read or reported. User objects default to an admin group; the common route auth gate is authentication, not evidence of least-privilege roles for each control. [E03,E05,E06]

CORS policy is separate from credential authorization. `check_cors` requires a nonempty configured list, full regex match (configured dots escaped, `*` expanded), or an HTTP(S) origin whose IP matches trusted-client policy after list matching fails. With empty CORS configuration it returns false before trusted-origin fallback. Authorized HTTP handlers use this to add CORS headers; it is not a replacement for authentication and should not be described as a generic network-origin rejection. Same-origin WebSockets are accepted by the underlying handler check; cross-origin requires the computed CORS permission. [E04,E06,E07,E08]

Static-file GETs ending in `.png` or `.jpg` set `auth_required=False`; other static reads and upload inherit authorization. This is a registered-handler exception, not permission to read arbitrary filesystem images. File path/root restrictions were not exhaustively audited. [E02,E04,E13]

Normal `/websocket` can complete its handshake after an authentication failure while `_need_auth=True`. Subsequent protected RPCs are rejected via `BaseRemoteConnection.check_authenticated`. `/server/connection/identify` is explicitly unauthenticated entry but calls `authenticate` with token/key, and raises when authentication is still needed. Login is also a possible public RPC path to authenticate an existing connection. **An open unauthenticated WebSocket is not proof of unauthenticated printer commands.** [E03,E06,E07]

## 3. Klippy and local IPC control boundaries

The primary bridge opens configured `klippy_uds_address` (source default `/tmp/klippy_uds`) and uses JSON with ETX (`0x03`) terminators. It discovers Klippy's `list_endpoints` during initialization, registering all except `list_endpoints`, `gcode/subscribe_output`, `register_remote_method` as authenticated remote definitions. Consequently the actual backend route set depends on the connected Klippy instance and initialization state, not just these files. Script requests forward supplied G-code; object subscriptions are combined and status responses filtered per connection. Print aliases map to Klippy/G-code requests. These source capabilities can have physical effects, but none were invoked. [E09,E10]

**`/klippysocket` is a separate raw bridge:** prepare performs normal request authentication and opens another Klippy UDS connection; messages are forwarded with ETX and replies relayed without the normal JSON-RPC route/method filters. The above `RESERVED_ENDPOINTS` exclusion governs discovery-based REST/RPC registration, not this raw bridge. Any effective policy granting access to this handler grants the raw Klippy protocol capability; UDS availability and authentication still apply. [E08,E09]

The extension Unix server is another distinct boundary: source default `<data_path>/comms/moonraker.sock`, CLI-overridable. It accepts a stream, obtains peer credentials for recording/logging, then constructs `UnixSocketClient`; this code does not reject peer UID/GID. That class inherits `_need_auth=False` and the WEBSOCKET transport type from `BaseRemoteConnection`, so its protocol dispatch does not require the HTTP credential/trusted-client flow. Access is therefore principally socket/parent-directory permissions and service identity, which were not established for that exact active socket. Do not conflate it with Klippy or AI sockets. The parent's separately observed root-owned AI/Klippy 0755, ubus 0666 and SysV queues 0666 are context, not proof of access to this socket or of API auth policy. [E03,E11,E12]

Authenticated agent connections can register remote methods/events and be called through extension request APIs; Obico identifies as an agent and registers `obico_remote_event`. This adds an agent callback path, not an anonymous cloud endpoint in Moonraker. [E07,E11,E17]

**Optional MQTT boundary:** if its component is loaded, `enable_moonraker_api` defaults true, subscribing to an instance API request topic. JSON-RPC restricts allowed transports, while MQTT screening only deduplicates optional timestamps: no HTTP JWT/IP/shared-key check is made in that screening method. Broker access controls/credentials/TLS are consequently a separate authority boundary; TLS defaults false within that optional component. Actual MQTT loading, broker/ACL/TLS configuration or exposure are unknown. [E01,E03,E15]

## 4. Obico local ↔ cloud authority

| Hop | Source behavior | Configuration/runtime limit |
|---|---|---|
| Agent → Moonraker | Defaults `127.0.0.1:7125`, literal HTTP and WS URL builders; sends separate Moonraker API key for HTTP/WS and agent identification. If unset it tries protected GET `access/api_key`. | Bootstrap succeeds only if that request is already authorized, e.g. actual trusted-client policy; it is not an authentication bypass. Configured host need not be loopback; these builders do not provide HTTPS/WSS. [E16,E17] |
| Agent → Obico service | Configurable URL, default `https://app.obico.io`; WS derives `wss` from HTTPS and appends `/ws/dev/`. REST and WS use the configured cloud auth token. Incoming JSON/BSON is passed to the app callback. Startup requires token/link retrieval before building the control model. | No actual token, endpoint setting, account policy, link state or live cloud session was inspected. Client code does not establish server-side account authorization. [E16,E18,E19] |
| Cloud callback → printer | Commands pause/resume/cancel; passthrough target map includes printer, webcam streamer, JPEG poster, downloader, Moonraker API proxy and file operations. | Client dispatcher has no per-message user confirmation or per-action signature check here; trust is in the configured authenticated cloud channel plus local API authorization and downstream safety rules. Not proof arbitrary outsiders can send accepted commands. [E18,E20] |

`PassthruExecutor` resolves a target in that map, then uses `getattr(target, func)` and caller-supplied args/kwargs, with bounded reference deduplication, not a per-function allowlist. `MoonrakerApi.__getattr__` manufactures a proxy for an arbitrary method/path name and selects local `api_get` / `api_post` by requested verb. Thus the authority is wider than the three named print commands: available local Moonraker GET/POST APIs (subject to local auth, routes and handler-specific checks) can be proxied. Printer jog/home/temperature construct `G0`/`G28`/`SET_HEATER_TEMPERATURE` G-code and send `printer.gcode.script`; no local axes validation is implemented in the shown TODO paths. Do not infer arbitrary OS code execution merely from dynamic Python method resolution. [E17,E18,E20]

Downloader accepts the supplied URL, follows redirects, sanitizes the filename, downloads bytes, uploads to Moonraker, updates the cloud record and starts the returned local file when the printer is not busy. That is an explicit **cloud → file write → print-start** control chain; URL host/scheme allowlisting or publisher/content authenticity checks are not implemented in this shown path. Separate file-operation start compares metadata modification-time signature before print start; that comparison is not a content signature. [E20]

## 5. HTTP/WS tunnel, media and privacy boundaries

The cloud callback passes `http.tunnelv2` kwargs to `LocalTunnel.send_http_to_local_v2` and `ws.tunnel` to its WS method. Tunnel source defaults are HTTP `127.0.0.1:80`; configured destination can differ. Both calculate `urljoin(base_url, path)` on server-provided input without enforcing path-only input or the configured authority. **Absolute or scheme-relative inputs can replace the authority at source level**; no exploit traffic was sent and whether the cloud accepts/forwards such input is unknown. HTTP forwarding passes supplied method/params/data/headers, disables redirects and returns status/body/headers/cookies to cloud; the camera substring blacklist only applies to HTTP and is not an origin allowlist. WS performs analogous joining/conversion and relays data with no corresponding blacklist. No Moonraker key is automatically injected by the tunnel itself. The local route/proxy's effective authentication and headers still matter. [E16,E18,E21]

Outbound status/settings can include print status, file display metadata, temperatures, webcam descriptors, presets, agent version, platform and installed-plugin metadata. Snapshots/events go to cloud REST paths; viewing/watch flags change posting cadence. Janus signaling is forwarded and Python orchestration references media/data-channel helpers, but neither full peer/media authorization nor native Janus/ffmpeg semantics is closed here. A comment about deduplication across data channels does not prove an inbound data-channel command path; this review establishes inbound cloud WS dispatch only. [E18,E19,E23,E24,E26]

`capture_jpeg` explicitly uses `verify=False` for snapshot requests, including the remotely callable JPEG poster snapshot helper. This is a concrete certificate-verification exception on the **camera-fetch hop**, not proof that cloud REST/WS verification is disabled. Shared WS wraps `websocket-client` without explicit insecure SSL options here; requests cloud calls also have no explicit `verify=False`. Installed dependency/CA/environment policy and configured schemes are not established by the selection. [E19,E22,E24]

Credential-bearing **source logging sinks** were identified without reading credentials or logs: Obico app logs parsed configuration sections at INFO (and DEBUG); cloud debug cURL rendering includes all request headers; Moonraker's invalid-JWT log interpolates the supplied token. These imply sensitive-data retention risk if executed with credentials/logging enabled, not demonstrated log disclosure. Private logs must remain excluded from further broad acquisition. [E06,E18,E19,E25]

## 6. Remaining gates / next evidence

The companion JSON records G01–G09: effective redacted configuration and loaded-route policy; nginx/proxy/dependency behavior and network reachability; dynamic Klippy/backend endpoint set; exact IPC permissions; actual Obico link/server-side authorization; full code/dependency/launch inventory; native nginx/media recovery; complete handler semantics/build/hardware/recovery verification; and logging policy. No action requested here renews this worker's device access. Any parent-authorized read-only follow-up remains the parent's responsibility and must exclude credential values.

The source selection is intentionally partial. For example file-manager loads a `secrets` component not present in these selected files; this is an **acquisition coverage gap**, not evidence the live install lacks it or fails. The source selection must not be imported to "test" these paths: startup can write config, start services, link cloud and invoke device control.

## Evidence index

Paths below are original acquired device paths. Ranges are inclusive original source line numbers; SHA-256 is over the complete collected file bytes. Repeated references to one file preserve the same identity. Full coverage and registration details are machine-readable in the companion JSON.

| ID | File | Lines | SHA-256 |
|---|---|---|---|
| E01 | `/usr/data/moonraker/moonraker/moonraker/server.py` | 59–125, 265–330 | `bb7c3b202baf096771e4f3f49fdd1422064ad723287b55769428e7ac643ff374` |
| E02 | `/usr/data/moonraker/moonraker/moonraker/components/application.py` | 192–327, 344–418 | `3c6c043bc9e389c65e7d3e9d09c4dbe21b18165fac560d6b07fe7d7cf31090fc` |
| E03 | `/usr/data/moonraker/moonraker/moonraker/common.py` | 182–312, 334–442, 769–850 | `9c6ea1b0cf7317a2a372246ff92f41ebb61acacae5e6245ba7c6be390119c213` |
| E04 | `/usr/data/moonraker/moonraker/moonraker/components/application.py` | 487–587, 589–602, 683–763, 940–957 | `3c6c043bc9e389c65e7d3e9d09c4dbe21b18165fac560d6b07fe7d7cf31090fc` |
| E05 | `/usr/data/moonraker/moonraker/moonraker/components/authorization.py` | 124–270, 310–367, 393–433 | `83f3a1db63a33918ebecf3ef4909d45568bd2cc024d2e3c63075a14825bb2387` |
| E06 | `/usr/data/moonraker/moonraker/moonraker/components/authorization.py` | 433–599, 628–708, 756–934 | `83f3a1db63a33918ebecf3ef4909d45568bd2cc024d2e3c63075a14825bb2387` |
| E07 | `/usr/data/moonraker/moonraker/moonraker/components/websockets.py` | 48–105, 290–340 | `95142a7a38785dcdf4deea0442a95e30dbaf04879429afbd32137f5eb5280d3c` |
| E08 | `/usr/data/moonraker/moonraker/moonraker/components/websockets.py` | 345–408, 428–492 | `95142a7a38785dcdf4deea0442a95e30dbaf04879429afbd32137f5eb5280d3c` |
| E09 | `/usr/data/moonraker/moonraker/moonraker/components/klippy_connection.py` | 45–105, 187–229, 321–340, 387–397, 440–484, 605–617 | `b358a925aa2bed2ff3592978a478dd355c626bde5bb6d5bdeba00f6c25f2c20a` |
| E10 | `/usr/data/moonraker/moonraker/moonraker/components/klippy_apis.py` | 35–125, 127–140 | `2f8e39c92519afb90977ffb75e0b4e1d1803ae24ba1e1aa7430aeb8cf4298b1f` |
| E11 | `/usr/data/moonraker/moonraker/moonraker/components/extensions.py` | 31–60, 83–152, 160–217 | `cf12fad355b6afba7cccb1afc2294634c3e799904cc8a02cec83c359bd10fb9d` |
| E12 | `/usr/data/moonraker/moonraker/moonraker/server.py` | 680–705 | `bb7c3b202baf096771e4f3f49fdd1422064ad723287b55769428e7ac643ff374` |
| E13 | `/usr/data/moonraker/moonraker/moonraker/components/file_manager/file_manager.py` | 109–158 | `a4bc7348613558fe98c282cb9c82b1c8014a3ac48e7223b339bac6f0729b893d` |
| E14 | `/usr/data/moonraker/moonraker/moonraker/components/machine.py` | 126–160 | `54ee58881eb787a770a8c58323737257b5e934ee04a03a81c707721a2f2e9c26` |
| E15 | `/usr/data/moonraker/moonraker/moonraker/components/mqtt.py` | 316–336, 390–390, 421–448, 772–793 | `6be318d0846644f104d8ea18222e4aa5c15e8b86057696e00f24ccb48ae44595` |
| E16 | `/usr/data/moonraker-obico/moonraker_obico/config.py` | 14–63, 213–271, 409–411 | `8e6fb54a940633e047d742e1618e46c0df7b9070176a84362eba286a9d8606d8` |
| E17 | `/usr/data/moonraker-obico/moonraker_obico/moonraker_conn.py` | 69–144, 213–284, 370–403 | `360dae128a6daa52b9e5993d135d2f84650a5f1ffb92901cfebc587b1a853fe7` |
| E18 | `/usr/data/moonraker-obico/moonraker_obico/app.py` | 78–145, 381–418 | `c7cb724fa9a3feb98637c965a1a222c1f5c8208c1d4152aa147cb090804caab3` |
| E19 | `/usr/data/moonraker-obico/moonraker_obico/server_conn.py` | 25–84, 100–113, 116–181 | `42e568c566617a80c35eda7ec55af15bbcc1e23012bee392159bfb46d375fcd7` |
| E20 | `/usr/data/moonraker-obico/moonraker_obico/passthru_targets.py` | 19–57, 62–117, 120–217, 219–251 | `28dae6a87b55a35c9c62003d9c00e4e955a359f51b51d92e953a5d0c4f21c8e3` |
| E21 | `/usr/data/moonraker-obico/moonraker_obico/tunnel.py` | 18–145 | `7fb4de9de2fa242b740e655cc020447dc8190c2e6f8af01073c50650bd517253` |
| E22 | `/usr/data/moonraker-obico/moonraker_obico/ws.py` | 15–94 | `c10a7250ca11d46dd34d959463bf986cc0e56d0e7e32b2c670fa25e1d7611c4c` |
| E23 | `/usr/data/moonraker-obico/moonraker_obico/printer.py` | 108–180 | `3fc35f4f0da8f86477a1a9e9c34672526fb6e28cd0e98812ec14ca70cda2e478` |
| E24 | `/usr/data/moonraker-obico/moonraker_obico/webcam_capture.py` | 25–62, 110–145 | `f38ef16ab8ece8f87004b61edf29a885f635f7426ed04a757ff17caec8d86de2` |
| E25 | `/usr/data/moonraker-obico/moonraker_obico/lib/curlify.py` | 15–51 | `0c232789d0740eb1f9925406d8c909555f32d653809ed279be968c6196b7289f` |
| E26 | `/usr/data/moonraker-obico/moonraker_obico/webcam_stream.py` | 24–29, 87–100, 118–123, 150–167 | `16ff80eae6b6bf764ecd2bc0a8275347550f68325ea3976b5d522104163a687a` |

## Verification performed

- Local manifest/file-set reconciliation and complete selected-byte SHA-256/size comparison passed with no missing, extra, mismatched or duplicate manifest paths.
- All selected Python files parsed as data, without target imports or execution; registration inventory generated deterministically with AST walking, not runtime introspection.
- Evidence paths/ranges validated against exact collected file line bounds. Companion JSON counts and endpoint source locations are checked by the offline generator.
- No runtime, native semantic, source provenance, build or hardware/recovery verification is claimed.
