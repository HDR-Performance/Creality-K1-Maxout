# Native recovery retry and parent verification

## Accepted offline results

No printer contact or vendor target execution occurred in this retry. The printer-access pause remains in force.

The completed PDR-directed pass recovered additional procedure bodies in six saved MIPS executables. Each input hash and exported-entry table was independently checked by the parent against the immutable-firmware classification. Complete declared-entry coverage is not complete code or semantic coverage. Historical exports remain separately identifiable.

| Target | Exported entries in PDR pass | Successful decompilations in that pass | PDR entries without exact exported entry |
|---|---:|---:|---:|
| cx_ai_middleware | 627 | 627 | 0 |
| master-server | 1656 | 1656 | 3 |
| upgrade-server | 661 | 661 | 2 |
| display-server | 4246 | 4242 | 6 |
| web-server | 5029 | 5029 | 2 |
| app-server | 3213 | 3213 | 4 |

These entry counts include thunks and are not comparable to older non-thunk-only counts without accounting for the different selection. P-code warnings remain in master-server, and invalid embedded-PNG diagnostics remain in display-server. Zero process errors do not prove correct or exhaustive pseudocode.

Evidence: evidence/native-pdr/manifest.json, per-target function/recovery tables and logs; evidence/parent-verification/evidence-audit.json.

## Four failed display functions were actually retried

A separate fresh Ghidra import seeded the validated PDR entries, then retried only four failed functions with a 90-second per-function deadline. The process returned zero; its manifest and emitted pseudocode, rather than exit status alone, determine the result.

| Entry | Prior result | Retry result |
|---|---|---|
| 00494cc8 | failed | still timed out at 90 seconds |
| 004b3aa0 | failed | decompiled successfully |
| 004bb0f8 | failed | decompiled successfully |
| 00517d18 | failed | decompiled successfully |

The three new outputs are supplementary evidence, not retroactive changes to the original full-batch counts. Function 00494cc8 remains unresolved. A successful decompiler flag is not a semantic or safety acceptance test.

Evidence: evidence/display-retry/manifest.json, display-retry.tsv, display-retry.c and ghidra.log.

## Overlaps examined without destructive boundary edits

The six display overlap neighborhoods were exported as instructions with the containing function's full AddressSet:

- PDR 00420fc0 lies in a discontiguous body owned by function 0042a73c. Its visible two-instruction fragment is `jr ra` with delay-slot store of a1 to offset 8(a0). Thus an absent exact entry is not absent instruction coverage.
- PDR 0054c9e4 lies in the discontiguous body of pdr_4fff8c, with a stack-frame prologue and visible calls. Ownership/alternate-entry interpretation remains unresolved; no function was deleted or split to force discovery counts.
- PDR 0056b210 is eight bytes after existing entry 0056b208, following instructions loading t9 with the later address. The subsequent instructions implement a two-register shift sequence.
- PDR 0056bb70, 0056bba0 and 0056bbd0 are likewise eight bytes into existing functions, following t9 setup. Their visible gp setup and indirect tail jumps are retained. Exact source-level purpose and ABI require further analysis.

Evidence: evidence/display-retry/display-overlap.asm. These observations qualify the meaning of `pdr_not_exported`; they do not close every alternate-entry or shared-tail question.

## Parent reran executable verification

- All 10 Python unittest cases passed in the parent process.
- Original shell provisioning fixture returned exit zero and `provision-test-ok`, using only freshly created local scratch fixtures.
- The verifier was rerun, read-only, against both real extracted OTA packages. All 6 payload images and 261 chunks passed, totaling 271512280 bytes. Every resulting length/SHA-256 matched an independently streamed Ingenic ZIP entry or the separate existing release image.
- All 34 AI command-table entries, unique controls/ordinals and handler export markers were independently checked. All 62 referenced evidence line ranges were valid.

Evidence: evidence/parent-verification/project-checks.json, unittest.txt, ota-independent-summary.json, ota-*.json and evidence-audit.json. These results establish offline tool/data consistency, not publisher signatures, firmware bootability or hardware behavior.

## Generated-evidence sanitization

The credential scan found one vendor-default credential literal in the generated display pseudocode. It was immediately replaced with a redaction marker, without making another plaintext copy. The firmware binary is unchanged. Export line counts/addresses were preserved, and pre/post SHA-256 are recorded in evidence/parent-verification/credential-redaction.json. The sanitized C is not an untouched raw decompiler export. Subsequent audit scanning found the supplied SSH password absent from the checked audit text/code/JSON tree.

## Remaining work

The broad investigation remains incomplete: one display function still times out, some alternate entries and numerical routines remain unresolved, deployment-specific add-ons and installed peripheral identity remain separate boundaries, and reproducible builds, boot authenticity, rollback, recovery and hardware safety are not demonstrated. Native updater/display semantic follow-up and the newly selected published board bootloader artifact are distinct offline workstreams; their findings must not be accepted solely because a worker or process finished.
