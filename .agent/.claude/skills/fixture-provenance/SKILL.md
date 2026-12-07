---
name: fixture-provenance
description: Audit or document fixture provenance, source rights, transformations and exact byte identities. Use for conformance vectors, examples, synthetic test inputs and handoff receipts.
---

# Record fixture provenance

Work from the fixture named in the request or acceptance criterion. Find its existing manifest, source receipt and ownership decision first. Reuse them if they identify the same bytes. Keep protected fixtures and frozen handoffs in place and follow their controlling instructions.

## Identify the inputs

- Record the fixture path or package member, its purpose, and whether it is synthetic, copied, or derived. For an external input, record the authoritative identifier and version, source filename or member path, source URL or immutable revision, and observed retrieval date when available. For a synthetic input, record the generator revision, parameters, seed or literal recipe as applicable.
- Record the author or source attribution, the evidence for reuse rights, and any access or redistribution conditions. Identify unresolved rights as pending. Record terms separately for source bytes, metadata and any collection. Use existing licence decisions and preserve published notices.
- Identify the exact byte stream before hashing. Use the algorithm required by the existing receipt. For a new file-identity receipt, SHA-256 and a measured byte count work across formats. Label compressed files, decompressed streams, individual archive members and extracted payloads separately when more than one is relevant. Count and hash the observed file itself.

For example, on a system with `shasum`, using `fixture` as the path variable:

```sh
wc -c < "$fixture"
shasum -a 256 < "$fixture"
```

On PowerShell, use `(Get-Item -LiteralPath $fixture).Length` and `Get-FileHash -LiteralPath $fixture -Algorithm SHA256`. Check errors and confirm the intended file or member was read before comparing values.

## Account for transformations

Keep original bytes and record any authorised transformation as a separate step. Record the command, tool version or artifact identity, parameters, input and output identities, and whether the operation changed headers, payload, encoding, line endings or compression. Keep reproducible commands and paths that the intended audience can use.

Use [fair-bioheaders](../fair-bioheaders/SKILL.md) for toolkit operations. Label the byte stream and result for both the physical SHA-256 receipt and the embedded FAIR bioHeaders SHA-512/256 check. Record schema validity, payload integrity, supplied-parent identity and any feature or biological checks separately. If derivation is asserted, require evidence of the transformation or curator decision that supports it. A parent digest match establishes candidate identity.

## Deliver the receipt

For each fixture, give the source evidence, version, rights, transformation, exact input/output measurements, test purpose, pinned tools/contracts and observed results. Compare against the expected receipt and report confirmed, mismatch or unverified for each required value. Name the missing evidence or owner for unresolved items. Keep private paths and restricted inputs out of public receipts. Update the owning manifest only when the task authorises it.
