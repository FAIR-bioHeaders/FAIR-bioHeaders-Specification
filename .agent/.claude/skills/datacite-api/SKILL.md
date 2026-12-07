---
name: datacite-api
description: "Verify public DataCite DOI metadata against a specific FAIR bioHeaders release and check concept-to-version relationships."
---

# Verify a release DOI

Read the requested citation and identify the exact release from a tag, commit, versioned manifest or archive receipt. Note whether the citation is for that release or for the project across versions. Use the repository-specific sources below.

Look up each supplied DOI in the unauthenticated [DataCite REST API](https://support.datacite.org/docs/api). Remove an incoming resolver prefix for the request and retain the originally cited value in the receipt. For an already identified DOI, use a direct lookup rather than inferring a match from a search result.

```sh
curl --fail --silent --show-error --max-time 20 "https://api.datacite.org/dois/$DOI"
```

Only supply a verified public DOI to the command. From `data.attributes`, compare `doi`, `titles`, `creators`, `publisher`, `publicationYear`, `version`, `types`, `url`, `state` and relevant `rightsList` entries with the citation and the archive. Follow the DOI resolver and verify the archive record separately. An HTTP error, a missing version field, and a wrong record are different outcomes.

Check `relatedIdentifiers` in both records. A concept's `HasVersion` points to the version DOI and the version's `IsVersionOf` points back to the concept. A chronological `IsNewVersionOf` or `IsPreviousVersionOf` edge describes a different relationship. Record one-sided or absent registry metadata explicitly and cross-check the archive's own version history. Preserve registered historical titles and DOI identities. See [DataCite versioning](https://support.datacite.org/docs/versioning).

Report the expected tag/commit or artifact, DOI role, observed metadata, each observed relationship, landing page, retrieval date and discrepancy or verified outcome. Keep historical and current values in the evidence together. The existing [Zenodo skill](../zenodo/SKILL.md) handles authorised deposit work.

## Repository entry points

Compare the release manifest, tag and documentation with [the deposit strategy](../../../../docs/DEPOSITION-STRATEGY.md) and the [release inventory](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/issues/311). Keep the shared specification lineage separate from toolkit releases and distinguish coverage of a family contract from a standalone archive.

## Attribution

Based on the workflow in [Wentor AI](https://github.com/wentorai/research-plugins), identified in the [source snapshot](https://github.com/molikd/Auto-Empirical-Research-Skills/blob/13131594972d767e25a9d5bc716be76742206beb/skills/43-wentorai-research-plugins/skills/literature/metadata/datacite-api/SKILL.md) (SHA-256 `dc035ccd4bd96660c8b27da7f3e27a58e4ba1700e8e16692e7995f9e54177d24`). Adapted for the repository; see the [upstream MIT terms](LICENSE.upstream).
