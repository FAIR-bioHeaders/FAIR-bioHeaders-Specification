---
name: caltechdata
description: Search CaltechDATA for research data, software, published records and DOIs. Use to inspect authorised drafts, prepare InvenioRDM metadata, upload or verify files, manage versions, or publish an authorised CaltechDATA deposit.
---

# CaltechDATA

Use the production repository at `https://data.caltech.edu`. Use Caltech
Library's test repository at `https://data.caltechlibrary.dev` for experimental
writes. Check the project's deposit authority, rights, file consent, and
intended access before transferring material.

For FAIR bioHeaders work, consult the
[deposition strategy](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/blob/main/docs/DEPOSITION-STRATEGY.md) and the linked
tracker for the current decision and authority before changing external
repository state.

For a FAIR bioHeaders microPublication-linked dataset, confirm curator consent,
the exact approved package and the deposit route in the
[artifact tracker](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/issues/311).
Leave held material outside the upload workflow.

## API and credentials

Run `python3 "${CLAUDE_SKILL_DIR}/scripts/caltechdata_api.py" METHOD '/api/…'`.
The helper uses the Python standard library. Public reads are anonymous. Add
`--auth` to use the exported, case-sensitive `CaltechData_Token`. For the test
server, use `--test` and, for authenticated calls, a test-issued token exported
as `CaltechData_Test_Token`. The helper sends credentials in HTTPS bearer
headers to the selected CaltechDATA host and follows no redirects. Keep
credentials out of URLs, shell arguments, and logs.

Create personal access tokens under **Applications** on the intended instance.
Upstream InvenioRDM documents `user:email` as the only default selectable OAuth
scope. It governs email disclosure. It does not describe a token's record
permissions. Caltech Library documents draft and edit workflows using personal
access tokens. Verify the user's access and the specific action on the intended
instance. Public reads and user-record listing are insufficient to establish
write or publish permissions.

If the current process did not inherit the token but interactive Zsh exports it,
use this read-only check.

```sh
zsh -ic 'exec python3 "$@"' caltechdata "${CLAUDE_SKILL_DIR}/scripts/caltechdata_api.py" \
  GET '/api/user/records?size=1' --auth >/dev/null
```

Check the exit status. If necessary, compare the same endpoint without `--auth`
to verify that the authenticated request reached a protected surface. A
successful empty list is valid. If the endpoint is unavailable, use an
authorised known draft for a read-only check. Use the test instance and explicit
permission to test a write. Never create a production draft to test a token.

## Records, drafts, and files

Use the native InvenioRDM JSON schema on the raw REST API. Older Caltech Library
examples use DataCite 4.3 as a client-side input. The current Caltech Library
Python package defaults to native InvenioRDM and can convert DataCite 4.3 when
explicitly requested. Keep record identifiers, DOIs, draft IDs, and
parent/version relationships distinct.

| Operation | HTTP method and route |
| --- | --- |
| Search or read published records | `GET /api/records?q=…&size=…` or `GET /api/records/{id}` |
| List managed records or read a known draft | `GET /api/user/records` or `GET /api/records/{id}/draft` |
| Create or update a draft | `POST /api/records` or `PUT /api/records/{id}/draft` with `--json FILE` |
| List published or draft files | `GET /api/records/{id}/files` or `GET /api/records/{id}/draft/files` |
| Initialise one or more draft files | `POST /api/records/{id}/draft/files` with a JSON array such as `[{"key":"data.csv"}]` |
| Upload and commit a draft file | `PUT` to the returned `content` route with `--upload FILE`, then `POST` to its `commit` route |
| Reserve a DOI, when needed and offered by the draft | `POST` to the returned `reserve_doi` route |
| Edit metadata of a published record | `POST /api/records/{id}/draft` to open a draft, update it, and publish the authorised correction |
| Draft a new version | `POST /api/records/{id}/versions`, then use the returned draft ID and inspect its files |
| Publish an authorised draft | `POST /api/records/{id}/draft/actions/publish` for direct publication, or use the required community review flow if applicable |

1. Identify the right record by DOI or repository record ID and check existing
   drafts and versions before creating another. Follow pagination and URL-encode
   query values and filename segments. For DOI lookup, search the native
   `pids.doi.identifier` field and compare exact values.
2. For metadata writes, read the current draft and build a writable JSON body
   that preserves applicable `metadata`, `access`, `files.enabled`, `pids`, and
   supported `custom_fields`. Exclude server-managed response fields such as
   links, timestamps, and revision identifiers. Check the active schema,
   controlled vocabulary IDs, resource type, creators and identifiers, licence,
   and separate record/file access.
3. Use returned API links to discover actual actions. Verify HTTPS and the
   selected CaltechDATA host before extracting an `/api/` path for the helper.
   Use the exact encoded names or returned URLs. For off-host storage links,
   follow documented storage instructions, keeping the CaltechDATA bearer out of
   the off-host request.
4. Inspect the draft and its files after upload. Compare names, byte counts,
   committed status, and returned checksums with local values. For downloads,
   stream to a temporary file and verify exit status, size, and the advertised
   checksum before retaining it.
5. Stop at a verified draft when asked to prepare a deposit. For authorised
   publication, read the resulting public record or review request back. Report
   the record URL, DOI and status as observed. A reserved DOI or pending
   community review does not establish publication.
6. After an ambiguous timeout or interrupted mutation, inspect remote state
   before retrying. For HTTP 400 inspect field errors, for 401 verify host and
   credential, and for 403 verify account role and record permissions. Treat a
   404 on a protected route as ambiguous until the ID and access are checked.
   Honour server retry guidance on 429.

- [Caltech Library API client](https://software.library.caltech.edu/caltechdata_api/)
- [CaltechDATA CLI and token setup](https://software.library.caltech.edu/caltechdata_api/caltechdata_api/cli-documentation-for-users.html)
- [InvenioRDM authentication and scopes](https://github.com/inveniosoftware/docs-invenio-rdm/blob/master/docs/reference/rest_api_index.md)
- [InvenioRDM records and drafts](https://inveniordm.docs.cern.ch/reference/rest_api_drafts_records/)
- [InvenioRDM metadata](https://inveniordm.docs.cern.ch/reference/metadata/)
