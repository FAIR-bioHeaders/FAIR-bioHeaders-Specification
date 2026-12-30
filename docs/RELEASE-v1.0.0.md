# v1.0.0 new major contracts for FHR, FHP and FHGFF3

## Scope

| Type | Version | File | SHA-256 |
| --- | --- | --- | --- |
| FHR | `3.0` | `fhr.json` | `97f03f0046f6624df92544072098590617e94eb9874bfbb8f4188f5e8274d540` |
| FHP | `2.0` | `fhp.json` | `01a08142e48fe18893278f7602763c82c6b08644b5670bff2e040a85c1e62bf3` |
| FHGFF3 | `2.0` | `fhgff3.json` | `976d195f302dc9acaf86335106a58681c699afd6aa7b0528ce64b2f6f1a7a052` |
| FHT | `1.0`, bytes unchanged since v0.7.0 | `fht.json` | `082b0790b7878940c4496c97d7485e32c65de8ba75ecc080e53f04fb44251a43` |
| FHGM model contract | `0.1`, bytes unchanged since v0.8.0 | `model-contracts/fhgm/0.1/fhgm-model.schema.json` | `56c0a5a91e9e56c50c0919a375505c01f52bce5f1792841c40b87b1cd18e9336` |

[SCHEMA-CHANGES-v1.0.md](SCHEMA-CHANGES-v1.0.md) explains every changed
constraint and how to migrate a file. Files that cite an earlier release keep
their outcome (V2, V3).

- `authoringRelease` stays v0.6.0 until a released toolkit registers v1.0.0.
- FHGM 0.1 accepts FHGFF3 `1.1` and `1.2` carriers only. Keep FHGM carriers on
  FHGFF3 `1.2`; FHGFF3 `2.0` comes with model contract 0.2 (#334).

## Effect of the merge

The unversioned raw-main schema URLs serve the new majors as soon as this
change is on `main`. A reader that applies V8 checks a raw-main citation with
an earlier major against v0.8.0 and warns. A reader without V8 that fetches the
live schema checks it against the new major and can reject it. Engine 0.11.0,
which applies V8, therefore follows this release as closely as possible.

The published Python toolkit (0.14.1) reads its bundled schemas, not the live
ones, so its verdicts do not change with this merge. It rejects v1.0.0 records
until a later toolkit release registers them.

## Order

1. Review the exact final commit. It clears `preRelease`, dates the changelog
   and `CITATION.cff`, and adds the v1.0.0 context URL. Before any public tag,
   run every check in a private clone with a private `v1.0.0` tag.
2. A maintainer tags that commit `v1.0.0`. The tag comes before the merge, as
   for v0.8.0: the checks on the final commit need it, and it does not change
   the raw-main URLs. Tags are never moved.
3. Refresh the engine's bundled contracts from the public tag and prepare
   engine 0.11.0.
4. A maintainer merges this change and creates the GitHub Release, close to the
   engine 0.11.0 release.
5. Read the archive record; verify its files against the tag. Record only the
   DOI that the archive issued.
6. Check that the w3id.org links for `v1.0.0` return the tagged files. The FHR,
   FHP, FHGFF3 and FHT links already redirect by pattern.
7. The Python toolkit release that registers v1.0.0 follows.
