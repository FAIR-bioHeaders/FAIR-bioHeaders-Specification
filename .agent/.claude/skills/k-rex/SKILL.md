---
name: k-rex
description: Search and verify public records in K-REx, the K-State Research Exchange at Kansas State University. Use for theses, dissertations, reports and other K-State scholarship, DSpace metadata and identifier lookup, open file discovery, or public OAI-PMH harvesting when available.
---

# K-REx

Use the public K-State Research Exchange at `https://krex.k-state.edu`. Use
anonymous, read-only requests. For a deposit or metadata correction, consult the
K-State Libraries submission guide and identify the applicable signed-in
workflow or library contact.

For FAIR bioHeaders grey literature, check the
[deposition strategy](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/blob/main/docs/DEPOSITION-STRATEGY.md) for routing and use
published record links for readback and citations.

## Find and verify records

Start with DSpace Discovery. Use `--data-urlencode` for search terms, apply a
collection or community UUID with `scope` when known, and use small pages. The
example uses Bash or Zsh with `curl` and `jq`.

```sh
set -o pipefail
krex_api='https://krex.k-state.edu/server/api'
curl -qfsS --max-time 30 --get \
  --header 'Accept: application/hal+json, application/json' \
  --data-urlencode 'query=sediment erodibility' \
  --data 'page=0' --data 'size=5' \
  "$krex_api/discover/search/objects" |
  jq -e '._embedded.searchResult | objects'
```

Read a result's `_embedded.indexableObject` where present, or follow its item
link. Follow HAL `_links.next.href` when needed, confirming the HTTPS host is
`krex.k-state.edu` before requesting it. Omit URI-template expressions or expand
supported parameters before use. A valid empty result and a failed request have
different meanings.

| Task | Public DSpace route under `/server/api` |
| --- | --- |
| Discover available API links | `/` or the API root itself |
| Inspect available filters for a search | `/discover/search` |
| Read an item by UUID | `/core/items/{uuid}` |
| Inspect a container | `/core/communities/{uuid}` or `/core/collections/{uuid}` |
| List an item's bundles | `/core/items/{uuid}/bundles` |
| List a bundle's bitstreams | `/core/bundles/{uuid}/bitstreams` |
| Read bitstream metadata or download open content | `/core/bitstreams/{uuid}` or its returned `content` link |

- Match records by title, authors, date, and identifier. Preserve repeated
  Dublin Core values and author order. Prefer the deposited work's verified DOI
  or Handle for citations and record links. Distinguish the item's UUID, Handle
  and any DOI from file UUIDs, external publication DOIs, and OAI identifiers.
- Inspect `dc.title`, contributor and creator entries, `dc.date.issued`, and
  `dc.identifier.*` as available. Record a DOI only after checking what it
  identifies. Item metadata and download access are independent.
- If the REST API is unreachable, use the repository's public search or a
  Handle/DOI landing page. Report the source actually checked. Do not infer API
  or file accessibility from an indexed search result.

## Retrieve open files

Find the item bundle named `ORIGINAL` when looking for deposited files. Follow
its bitstream links and use the desired file's advertised content link. Confirm
that the response is the expected file and not a login page or redirect. A
restriction on a file does not make the item's metadata private.

For a requested download, write to a temporary file, check the response status,
compare the measured bytes and advertised checksum where available, then keep
the verified file. Report HTTP 401/403 as restricted for the current request and
inspect redirects separately. Leave embargoed or restricted files to the
repository's access workflow.

## Harvest public metadata

DSpace commonly uses `https://krex.k-state.edu/server/oai/request` on this
deployment layout. Treat this as a candidate endpoint until a live
`verb=Identify` request returns the K-REx OAI-PMH XML response. If it fails,
consult the repository instead of treating an indexed legacy URL as current.

Then request `ListMetadataFormats` and use an advertised prefix. Use `GetRecord`
with the exact OAI identifier for a single record. For a larger harvest, use
`ListRecords` or `ListIdentifiers` with a relevant set or date window. Pass each
returned `resumptionToken` unchanged with the same verb and without the initial
filters. Check OAI-PMH XML for errors even on HTTP 200. An OAI datestamp tracks
changes for harvesting and may differ from the publication date.

- [K-REx library guide](https://guides.lib.k-state.edu/k-rex)
- [K-REx submission guide](https://guides.lib.k-state.edu/c.php?g=1289006&p=9466388)
- [DSpace REST contract](https://github.com/DSpace/RestContract)
- [OAI-PMH protocol](https://www.openarchives.org/OAI/openarchivesprotocol.html)
