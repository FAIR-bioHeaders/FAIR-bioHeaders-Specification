---
name: fair-bioheaders
description: Select a FAIR bioHeaders contract and create, validate, verify, convert, assess, or strip provenance headers with the installed bioheaders toolkit. Use for genome FASTA or GFA, protein or transcriptome FASTA, GFF3 annotation headers, or when checking embedded metadata, checksums, and recorded parent-file links.
---

# FAIR bioHeaders

## Check the toolkit and contract

- Use the project's pinned toolkit and environment. Run `bioheaders --version`
  and `bioheaders COMMAND --help` for the operations you will use. If the CLI
  is unavailable, use a project-approved environment or install the verified
  package version into an isolated environment when in scope.
- Read `schema` and `schemaVersion` from an existing header or choose a
  released contract from the specification for new metadata. Verify the match
  between header family, contract, installed toolkit and requested output in
  the version-appropriate capability matrix. Distinguish a schema release,
  a schema version and a toolkit version. Keep an existing contract citation
  unless the user asks for a migration.
- Identify the family from the record and its purpose. FHR covers genome FASTA
  or GFA, FHP covers protein FASTA, FHT covers transcriptome FASTA, and FHGFF3
  covers an annotation header in GFF3. A FASTA extension alone doesn't
  distinguish its family. Check typed HTML, JSON-LD and native FHGM model
  support independently. Use experimental contracts only when expressly
  requested and supported by the selected tool.

## Work with metadata and files

1. Start from exact source files and supplied or verified metadata. Preserve
   author roles, identifiers, dates, source versions and masking evidence.
   Record missing or conflicting values and resolve required fields before
   combining. Use approved extension fields where appropriate. Preserve the
   original inputs and write new outputs.
2. Create metadata in YAML or JSON against the selected contract. Where the
   installed CLI supports `bioheaders metadata`, check its supported input
   forms, field meanings and header families. Let `combine` write the
   embedded header and its SHA-512/256 checksum. If metadata or payload changes,
   create a fresh combined file and verify it.
3. Use `validate` for the selected metadata contract and `verify` for the
   embedded header and exact-byte checksum. For standalone metadata validation,
   check whether the selected CLI and schema require a checksum. Use
   `verify-links --require-all` when supported and every recorded parent
   must be checked. Report matched, unmatched and unchecked parent references.
   A match establishes the supplied parent file's identity. Coordinate or
   biology validation requires its own evidence.
4. For downstream tools that reject embedded headers, verify the original
   first, write a stripped copy and compare the payload to the original
   unheaded bytes where available. Check the supported indexing workflow
   before replacing or regenerating indexes. For metadata conversion, check
   the family/output pair and confirm which fields the target can represent.

Example command forms for a genome FASTA. Use analogous forms only where the
installed CLI supports the relevant family and operation.

```sh
bioheaders combine metadata.yaml genome.fa -o genome.fhr.fa
bioheaders verify genome.fhr.fa
bioheaders convert genome.fhr.fa extracted.json
bioheaders strip genome.fhr.fa genome.plain.fa
```

When asked to assess header quality, inspect `bioheaders assess --help` for
supported inputs. Report the toolkit version, checked contract, input and
output identities, and the verification outcomes relevant to the request.
Record schema validation, checksum verification, parent matching and any
feature/model checks individually.

- [Format and specification](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/blob/main/docs/FORMAT.md)
- [Published specification releases](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/releases)
- [Tools-Python capability matrix](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Tools-Python/blob/main/docs/CAPABILITY-MATRIX.md)
- [Toolkit package and release history](https://pypi.org/project/fair-bioheaders/)
- [Source workflow](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Tools-Python/tree/main/plugins/fair-bioheaders/skills/fair-bioheaders)

## Repository scope

Use the published version registry and the matching example and conformance suites. Label staged drafts distinctly from released contracts. Follow the commands and pins in [AGENTS.md](../../../../AGENTS.md).
