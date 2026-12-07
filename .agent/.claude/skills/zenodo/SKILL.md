---
name: zenodo
description: Use Zenodo to find published records and DOIs, manage deposit drafts and file uploads through the REST API, verify publication, or prepare .zenodo.json metadata for a GitHub software release.
---

# Zenodo

Choose the workflow from the requested outcome. For a GitHub-integrated release,
check the existing Zenodo version history before creating any manual deposit.
Preserve the project's creator order, existing DOI lineage, and release
authority.

For FAIR bioHeaders work, consult the
[deposition strategy](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/blob/main/docs/DEPOSITION-STRATEGY.md) and the linked
tracker for the current decision and authority before changing external
repository state.

For tagged FAIR bioHeaders software and specification releases, use the recorded
GitHub release integration and check the
[Zenodo ledger](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/issues/299)
for the existing concept and version lineage. Use manual deposits only for
specifically authorised material. Verify publication and community inclusion
separately.

## REST API

Run `python3 "${CLAUDE_SKILL_DIR}/scripts/zenodo_api.py"`. It uses Python's
standard library. Public reads use no token. For private production operations
add `--auth`. The helper reads the exported `Zenodo_Token` environment variable
(case-sensitive) and sends it in an HTTPS bearer header. Keep the token out of
chat, URLs, shell arguments, and logs. For sandbox work use `--sandbox` and, for
authenticated calls, `--sandbox-token-file PATH` with a sandbox-issued token. An
authenticated request uses exactly one host and follows no redirects.

If the current process did not inherit the token and it is exported in
interactive Zsh startup (for example, `~/.zshrc` ), run the helper in that
shell. This read-only request lists at most one owned deposition.

```sh
zsh -ic 'exec python3 "$@"' zenodo "${CLAUDE_SKILL_DIR}/scripts/zenodo_api.py" \
  GET '/api/deposit/depositions?size=1' --auth
```

To check whether a shell has exported the variable, run
`python3 -c 'import os, sys; sys.exit(not os.environ.get("Zenodo_Token"))'` and
check the exit status. If it is unavailable, report the missing environment
variable and use anonymous reads for public records.

| Task | Method and path |
| --- | --- |
| Search published records | `GET /api/records?q=...&size=...&page=...` |
| Read a published version | `GET /api/records/{id}` |
| List owned deposits or inspect a draft | `GET /api/deposit/depositions` or `GET /api/deposit/depositions/{id}` |
| Create a draft | `POST /api/deposit/depositions` with `--json` pointing to a file containing `{}` |
| Update draft metadata | `PUT /api/deposit/depositions/{id}` with `--json metadata-body.json` |
| Upload a file | `PUT` to the returned `links.bucket` path plus a URL-encoded filename, with `--upload FILE` |
| List draft files | `GET /api/deposit/depositions/{id}/files` |
| Publish, reopen for metadata editing, discard edits, or start a new version | `POST /api/deposit/depositions/{id}/actions/{publish,edit,discard,newversion}` using the one requested action |

Quote paths containing query strings. Encode search terms and each filename as a
URL component. Check the scheme and hostname of every returned link before
extracting its path for the helper. For a download, use the file's returned
content link and stream to a temporary file, check exit status, size, and
checksum before keeping it. Follow pagination links when searching for existing
versions.

1. Identify the record by DOI, repository and tag, or deposit ID. Check existing
   drafts before creating another. Record the returned draft ID immediately.
   Draft writes need `deposit:write`; publishing and editing actions need
   `deposit:actions`.
2. For the deposit API, send a JSON object with a top-level `metadata` key. Read
   the current metadata first and preserve fields outside the requested change.
   Check the required fields for the upload type, including title, creators,
   description, access settings, and licence where applicable. Use
   `prereserve_doi` when a DOI is needed inside the files before publication.
3. Read back the draft metadata and compare every intended filename, byte count,
   and server checksum against the local files. A reserved DOI becomes
   registered on publication. A request to prepare a draft or metadata file ends
   at that stage.
4. Publish when the user has authorised publication of that specific deposit or
   release. Read the published record back and report the record URL, version
   DOI, and concept DOI when present. For updated files, follow the new-version
   response's `links.latest_draft` and inspect its ID and inherited files before
   editing. For a metadata correction on a published version, use the edit and
   republish workflow.
5. After a timeout on creation, upload, versioning, or publication, inspect
   remote state before retrying. For HTTP 400 inspect the reported field errors;
   for 401/403 check the environment, scopes, and ownership. For 429 honour the
   server's retry or reset time.

Consult the live endpoint reference for accepted fields, file deletion, version
actions, response schemas, and current limits.
[Zenodo REST API](https://developers.zenodo.org/)

## GitHub release metadata

Inspect the repository root at the intended release commit, including any
existing `.zenodo.json`, `CITATION.cff`, licence, and earlier Zenodo records.
Confirm the repository's Zenodo integration is enabled when archival is
requested. A published GitHub release on an enabled repository triggers
archival; editing the metadata file alone prepares the next release.

Put `.zenodo.json` at the repository root before tagging. Its top level holds
deposit metadata fields directly. For example, set `creators` from the approved
author list, preserve known ORCIDs and affiliations, and set the software
licence from the repository. Include related publications, grants, and community
identifiers only when supported. A software paper's DOI belongs in
`related_identifiers` with the appropriate relation. Keep any existing citation
file consistent.

Parse the file locally with `python3 -m json.tool .zenodo.json` and validate its
structure against the legacy deposit schema linked below. Inspect the file in
the actual tag (`git show TAG:.zenodo.json`). After an authorised release, check
the integration result and match the Zenodo record to the repository, tag,
creators, licence, and version DOI. If the record is missing, inspect the
integration error before creating a separate deposit.
[GitHub release metadata](https://developers.zenodo.org/#add-metadata-to-your-github-repository-release)
·
[Legacy deposit schema](https://github.com/zenodo/zenodo/blob/master/zenodo/modules/deposit/jsonschemas/deposits/records/legacyrecord.json)
