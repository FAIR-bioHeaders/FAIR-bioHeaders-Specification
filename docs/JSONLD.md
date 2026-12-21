# JSON-LD

FHR metadata has a JSON-LD form: the FHR record itself, with FHR's own keys, plus an
`@context` and `@type`. One document is both FHR metadata and linked data. A JSON-LD
processor reads it as schema.org and FAIR-bioHeaders vocabulary statements, and an FHR
tool reads it back to the identical record. `fhr.json` is unchanged: readers set the
JSON-LD keywords aside before schema validation.

- Context: [jsonld/fhr.context.jsonld](../jsonld/fhr.context.jsonld), generated from the
  LinkML model by `scripts/make_jsonld.py`. Do not edit it by hand.
- FAIR-bioHeaders terms (`https://w3id.org/fair-bioheaders/terms#`): [TERMS.md](TERMS.md) and
  [jsonld/terms.ttl](../jsonld/terms.ttl).
- Examples: [example.fhr.jsonld](../examples/example.fhr.jsonld) and
  [minimal.fhr.jsonld](../examples/minimal.fhr.jsonld), written from the JSON examples.
- Design and decisions: [specs/011-jsonld-mapping](../specs/011-jsonld-mapping/plan.md).

```bash
bioheaders convert examples/example.fhr.json example.fhr.jsonld
bioheaders convert example.fhr.jsonld back.json        # the same record again
```

## What the document contains

The writer (rule J7) emits, in this order:

1. `"@context"`: the context object, embedded rather than referenced by URL (see
   [Publication](#publication)).
2. `"@type": "Dataset"` (`schema:Dataset`).
3. Every FHR key of the record, in record order, except extension fields (`x-` keys,
   [FORMAT.md](FORMAT.md) R15), which are left out (J9). Values are unchanged except that nested
   objects gain a first key `@type`:

   | FHR value | `@type` |
   | --- | --- |
   | `taxon` | `Taxon` (`schema:Taxon`) |
   | an item of `metadataAuthor` or `assemblyAuthor` | `Person` when its `nameType` is `Personal` and `Organization` when it is `Organizational` (v0.4); otherwise `Person` (`schema:Person`) when its `uri` is an ORCID iD; `Organization` (`schema:Organization`) when its `uri` is a ROR ID; otherwise `Agent` (`fhr:Agent`, "not classified") |
   | `accessionID` | `PropertyValue` (`schema:PropertyValue`) |
   | an object item of `assemblySoftware` | `SoftwareApplication` (`schema:SoftwareApplication`); a legacy string stays a string |
   | `vitalStats` | `VitalStats` (`fhr:VitalStats`) |

   A `documentation` value that is an absolute `http`, `https` or `ftp` URL (the scheme,
   in any letter case, at the very start, then `//`, a host and no whitespace or control
   character; [FORMAT.md](FORMAT.md) R14) is written under the key `subjectOf`
   (`schema:subjectOf`) in the same position. Anything else stays text under
   `documentation` (`schema:description`), including text with another scheme such as
   `file:///…` or `javascript:…`.
4. Nothing else. Absent optional fields stay absent; no `null` and no empty node is emitted.

From v0.4 an author may state its kind in `nameType`, with the DataCite values `Personal` and
`Organizational`; the writer uses it first and keeps it as the literal `fhr:nameType`. Without
it the type follows the identifier: an ORCID identifies a person and a ROR ID an organization.
A name alone implies neither, so it is typed `fhr:Agent`. FHR 2.x allows only ORCID URIs for
authors; FHR 3.0 (v1.0.0) also allows a ROR identifier.

An ORCID identifies a person, but the FHR 2.x schemas do not couple `nameType` to `uri`:
`nameType: Organizational` with an ORCID iD validates there. This is a known accepted
combination, not an endorsement. FHR 3.0 rejects it: with `nameType: Personal` only an ORCID iD
is allowed and with `Organizational` only a ROR identifier
([SCHEMA-CHANGES-v1.0.md](SCHEMA-CHANGES-v1.0.md)); records that state FHR 2.x keep their
outcome.
For writing, `nameType` decides first (J7), so such a node is `Organization`; the ORCID stays as
`uri`, and a reader sets the `@type` aside, so a round trip preserves both values. The
[FAIR-bioHeaders-Tools#74](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Tools/issues/74)
change ships in fair-bioheaders 0.8.1 and makes the toolkit's typing follow the same
nameType-first rule. Validators must not reject the combination under FHR 2.0.

In v0.3 documents (`schemaVersion` 1), nested objects that FHR left open (`taxon`, author
items, `accessionID`, `vitalStats`) may carry keys that the context does not define, such as
`taxon.checksum`. They stay in the document, so the FHR round trip is exact, but JSON-LD
processors ignore them. The toolkit prints one warning per key, for example
`FHR: JSON-LD: taxon.checksum has no JSON-LD term; linked-data consumers will ignore it`.
In v0.4 (`schemaVersion` `"2.0"`) those four objects are closed
(`additionalProperties: false`), so an undefined key fails schema validation before it reaches
the JSON-LD writer. This warning therefore applies only to v0.3 documents.

### Export context and Bioschemas

The record follows the property choices of the Bioschemas
[Dataset](https://bioschemas.org/profiles/Dataset/1.0-RELEASE),
[Taxon](https://bioschemas.org/profiles/Taxon/1.0-RELEASE),
[ComputationalTool](https://bioschemas.org/profiles/ComputationalTool/1.0-RELEASE) and
[Person](https://bioschemas.org/profiles/Person/0.3-DRAFT) profiles. It claims conformance only
when the Dataset minimum properties are all present. There is no Bioschemas profile for genome
assemblies.

Some minimum properties are not FHR fields. A writer may take them from an **export context**
(`bioheaders convert --export-context FILE`), a small YAML or JSON mapping that is kept outside
the FHR record. Its format is provisional until FAIR-bioHeaders-Specification#56 defines the shared export
context:

```yaml
id: https://example.org/datasets/hs-synthetic        # the dataset's IRI, written as @id
url: https://example.org/genomes/hs-synthetic        # its landing page, written as url
keywords: [genome assembly, Homo sapiens]            # written as keywords
```

All three keys are optional, and other keys are an error. `@id` follows `@type`; `keywords`
and `url` follow the FHR keys. When every Dataset minimum property is present, the writer then
adds `"conformsTo": "https://bioschemas.org/profiles/Dataset/1.0-RELEASE"`
(`dct:conformsTo`). Dataset 1.1 was still a draft on 2026-10-10, so 1.0-RELEASE is the profile
that is checked:

| Bioschemas Dataset minimum | Written from |
| --- | --- |
| `@id` | export context `id` |
| `description` | `documentation`, when it is text (a URL becomes `subjectOf`) |
| `identifier` | `identifier` (non-empty) |
| `keywords` | export context `keywords` |
| `license` | `reuseConditions` |
| `name` | `genome` |
| `url` | export context `url` |

Without an export context, or with an incomplete one, there is no `conformsTo`, and the toolkit
says which properties are missing. The Taxon, ComputationalTool and Person profiles also need
properties that FHR lacks (`taxonRank`, a tool `description`, a person `description` and
`mainEntityOfPage`, and their own `dct:conformsTo`), so they are followed but not claimed.

### Export terms in the canonical form and in other forms

The export terms `@id`, `keywords`, `url` and `conformsTo` are not FHR fields. Their treatment
depends on which reading rule applies, and the difference is intended:

- In the canonical form (J1), the writer may attach them from the export context, and a reader
  sets them aside with a warning. The canonical form is writer output; setting the terms aside
  keeps that output readable as FHR metadata without pretending the terms are FHR values.
- In any other form (J3/J4), they are unknown terms and make the document invalid, and so does a
  root `@id`. Those forms are read by JSON-LD expansion, where there is no writer contract that
  says the terms are export annotations. Dropping them would silently discard data, and a
  document that is really a schema.org export would look like FHR metadata. The reader reports
  them instead.

A canonical document may therefore carry the export terms with a warning, while an expanded or
otherwise non-canonical document that carries the same terms is invalid. A tool that reads an
export-shaped document must remove or map the terms explicitly; it must not rely on J1's
set-aside.

## Embedding in a web page

Put the document in a script element of the landing page:

```html
<script type="application/ld+json">
  … contents of example.fhr.jsonld …
</script>
```

Inside the element, every `<`, `>` and `&` in the JSON text must be written as a `\u`
escape (rule J8 below). Escaping only `</` is not enough. The page's microdata, if any, stays
separate ([MICRODATA.md](MICRODATA.md)) and is escaped as ordinary HTML text.

The toolkit's `bioheaders.jsonld.script_element(document)` writes such an element.

## Publication

- The canonical source of the context is `jsonld/fhr.context.jsonld` on `main`:
  `https://raw.githubusercontent.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/main/jsonld/fhr.context.jsonld`.
- Release copies are addressed as
  `https://w3id.org/fair-bioheaders/fhr/vX.Y.Z/jsonld/fhr.context.jsonld` or by the raw tag URL
  `https://raw.githubusercontent.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/vX.Y.Z/jsonld/fhr.context.jsonld`.
  Releases v0.4.0, v0.4.1, v0.4.2, v0.5.0 and v0.6.0 contain the file, and their contexts are
  identical to the one on `main`; both URLs of each are known context URLs (J1, J3). The w3id
  URL redirects to the copy on the [GitHub Pages site](https://fhref.org/FAIR-bioHeaders-Specification/), which serves it as
  `application/ld+json` with CORS, so JSON-LD processors can load it.
- The vocabulary namespace `https://w3id.org/fair-bioheaders/terms` redirects by content
  negotiation: `Accept: text/turtle` gets `terms.ttl`, `Accept: application/ld+json` gets
  `terms.jsonld`, and anything else gets the HTML documentation page, where each term has an
  anchor (`#checksum`).
- Records still embed the context. Raw GitHub serves files as `text/plain`, which conforming
  JSON-LD processors must refuse to load as a context, and an embedded context also keeps old
  documents' meaning when the context changes and works offline.
- Term IRIs never change. The context changes only additively within one FHR `schemaVersion`.
  `schemaVersion` is the literal `fhr:schemaVersion`; from v0.4 its value is a `"MAJOR.MINOR"`
  string ([SCHEMA-VERSIONS.md](SCHEMA-VERSIONS.md)).

### Files

| File | Contents |
| --- | --- |
| `jsonld/fhr.context.jsonld` | The JSON-LD 1.1 context |
| `jsonld/terms.ttl` | The vocabulary, as Turtle |
| `jsonld/terms.jsonld` | The vocabulary, as JSON-LD (the same triples) |
| `docs/TERMS.md` | The vocabulary's documentation page |

All four are generated by `scripts/make_jsonld.py` from the LinkML model; do not edit them.
`python scripts/make_jsonld.py --check` fails when one is out of date. `terms.ttl` starts with a
comment saying so, with its canonical URL and the release alias pattern; JSON cannot hold
comments, so the context and `terms.jsonld` have none. `scripts/build_pages.py` builds the Pages
site from them and from every release tag (`.github/workflows/jsonld-pages.yml`).

## The schema.org export

The [schema.org export](SCHEMAORG-EXPORT.md) is a separate, one-way profile (feature 013). It
writes the same record as a schema.org graph with a metadata-record `CreativeWork`, a `Grant`, an
`Observation` per statistic, a `CreateAction` for the assembly software and a `ScholarlyArticle`.
It does not change this canonical form. An export document cannot be read back as FHR metadata.

The export writes integers as the canonical form does (J1, [FORMAT.md](FORMAT.md) R13): an integer
outside the finite binary64 range, which a JSON-LD processor cannot convert to a double, is the
same typed literal `{"@value": "<digits>", "@type": "http://www.w3.org/2001/XMLSchema#integer"}`,
with the integer's exact decimal digits, and every other integer stays a JSON number. In the export
such an integer can only be a `vitalStats` statistic, so it is the `value` of its `Observation`
(X4). The fixture `tests/fixtures/schemaorg-export/statistics-huge-integer` covers it. Because the
export is never read back, no reader rule applies to it. The reference writer shares the canonical
writer's Python decimal-conversion limit (J1); fair-bioheaders has no such limit.

## What converting to RDF loses

The JSON-LD document round-trips exactly as FHR metadata. Converting it to RDF triples does not:

- `@set` arrays (the author lists, `identifier`, `genomeSynonym`, `instrument`, `relatedLink`,
  `assemblySoftware`) lose their order; `commandLineOption` is an RDF list and keeps it;
- empty arrays produce no triples;
- a JSON number such as `1.0` becomes `"1"^^xsd:integer`;
- nested keys without a term (above) are dropped.

## Reading rules

Readers turn a JSON-LD document into FHR metadata as follows. The rule ids are stable; the
conformance vectors in [conformance/](../conformance/README.md) cite them. A canonical
document (J1) needs no JSON-LD processor. Rules J3 to J5 read JSON-LD in other forms that use
the FHR context or none: expanded, with value objects or explicit IRIs, or a single record in a
`@graph`. J7 and J8 are writing rules; J9 constrains writers and readers.

- [J1] **Canonical form.** A document is canonical when its root is an object whose `@context`
  is a published FHR context, embedded (equal as parsed JSON to the `@context` value of
  `jsonld/fhr.context.jsonld`, comparing JSON types exactly, so `true` is not `1`) or referenced by a known FHR context URL (the raw-main URL above,
  under either repository name, or the raw tag or w3id URL of a release that contains the
  file, v0.4.0 to v0.6.0 so far; see [Publication](#publication)); when the only keys starting with `@`
  anywhere are that root `@context`, an optional root `@id` and `@type` on any object; and when
  every `@type` value is a string or an array of strings. The one exception is the canonical
  writer's exact-huge-integer value object for R13,
  `{"@value": "<digits>", "@type": "http://www.w3.org/2001/XMLSchema#integer"}`, written for an
  integer literal outside the finite binary64 range; a reader restores that value as the exact
  integer. The reference
  writer and reader inherit Python's decimal-conversion limit (default 4300 digits) for this
  lexical form; a longer literal is outside this implementation's limit and stays a
  Tools/Tools-Python follow-up ([#319](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/issues/319)). A reader sets the
  root `@context` and every `@type` aside. A root `subjectOf` string is the FHR `documentation` value; a document
  with both `documentation` and `subjectOf` is invalid. The export terms `@id`, `keywords`, `url`
  and `conformsTo` at the root are not FHR fields: they are set aside, with a warning (the
  writer-only allowance explained under
  [Export terms in the canonical form and in other forms](#export-terms-in-the-canonical-form-and-in-other-forms)).
  What remains is FHR JSON, including nested keys without a term.
- [J2] Duplicate object keys are invalid, as in JSON.
- [J3] **Other forms.** A document that is not canonical is interpreted by JSON-LD 1.1
  expansion, and the only context it may use is the FHR context. A top-level object (the
  document, or an item of a top-level array) may have a `@context` that is a known FHR context
  URL, which the reader serves from its own copy, or an embedded copy of the FHR context, equal
  as parsed JSON as in J1, or an array whose only item is one of those. A document with no
  context at all (expanded form) is allowed. Any other context makes the document invalid,
  before expansion and whatever it would expand to:
  - a remote or unknown context URL (for example `https://schema.org/`); nothing is fetched;
  - an embedded context that differs from the FHR context in any way, for example one with
    other term definitions, `@vocab`, `@base`, `@import`, `@propagate` or a changed
    `@protected`;
  - the FHR context followed or preceded by another context in an array;
  - a `@context` anywhere below the top level, in a node, a `@graph` item or a value.

  `@nest` is not allowed either: it gives its properties to the enclosing object, so a value
  that a JSON reader does not see at its key would still be read as that field.

  The reason is that a non-FHR context can change what terms mean, so JSON readers and
  JSON-LD readers could read different values from one document. A document written with
  another context must be rewritten in the canonical form, or expanded, before it is read as
  FHR metadata.
- [J4] **One record, every term mapped.** The expanded document must have exactly one top-level
  node object, directly or as the only item of `@graph`. Every property of that node, and of its
  nested nodes, must map to an FHR field in its scope through the reverse of the FHR context: the
  record (24 fields; `subjectOf` is read as `documentation`), the taxon, an author, the
  accession, `vitalStats` or an `assemblySoftware` item. A term that expansion drops (it has no
  IRI), an IRI with no FHR field in its scope, a root `@id` and the export terms are unknown
  terms. They are reported, and the document is invalid; a reader may offer to report them as
  warnings instead, but never drops them silently. This differs from the canonical J1 set-aside
  on purpose: see
  [Export terms in the canonical form and in other forms](#export-terms-in-the-canonical-form-and-in-other-forms).
- [J5] **Values.**
  - An IRI-valued field (`schema`, `relatedLink`, `assemblyProtocol`, a taxon or author `uri`,
    an accession `url`, a software `uri`) accepts `{"@id": ...}` or a string value. A value
    without an accepted link scheme is kept, and reported as [FORMAT.md](FORMAT.md) R14 says.
  - `dateCreated` accepts a value typed `xsd:date` or an untyped string. Any other datatype, on
    any field, is invalid, and so is a value with a language (`@language`) or a base
    direction (`@direction`), alone or together: FHR values are plain strings and cannot keep
    either.
  - A field that takes one value must have exactly one; two values, for example two `genome`
    names, are invalid.
  - Array fields keep document order; `commandLineOption` comes from its `@list`.
  - An `assemblySoftware` whose only value is a string is the legacy software string.
  - A nested node given only by its `@id`, without properties (the flattened form, where the
    node is described elsewhere), is invalid.
  - Every `@type` is set aside. Keys are output in `fhr.json` property order.
- [J6] The resulting metadata must validate against `fhr.json`.
- [J7] **Writing.** A writer emits the document described in
  [What the document contains](#what-the-document-contains), serialised as JSON with two-space
  indentation, non-ASCII characters unescaped and a final newline. For the JSON examples the
  result is byte-identical to `examples/*.fhr.jsonld`. The context makes every IRI-valued
  field an IRI, so a writer refuses a record in which such a field holds a value without an
  accepted link scheme ([FORMAT.md](FORMAT.md) R14), such as `javascript:…` or `file:…`,
  rather than write it as a link.
- [J8] **Embedding in HTML.** Inside a `<script type="application/ld+json">` element
  ([Embedding in a web page](#embedding-in-a-web-page)), a writer must write every `<`, `>` and
  `&` in the JSON text as `\u003c`, `\u003e` and `\u0026`, and should write U+2028 and U+2029
  as `\u2028` and `\u2029`. JSON allows these characters only inside strings, where the
  escapes stand for the same characters, so the document reads back unchanged. Unescaped `<`,
  `>` and `&` can break out of or alter an HTML script element, so escaping only `</` (as
  `<\/`) is not enough. HTML character references such as `&lt;` must not be used, because
  script content is not decoded.
- [J9] **No extension fields.** Extension fields ([FORMAT.md](FORMAT.md) R15: top-level keys
  that start with `x-`) are not part of the JSON-LD form. A writer leaves every one of them out,
  with its value, and reports the keys it left out; it does not map them to any term, so the
  context and vocabulary have none. A document with a root key that starts with `x-` is
  invalid, in the canonical form as in any other (where J4 already makes it an unknown term,
  because the FHR context does not define it and has no `@vocab`). Without this rule a
  canonical reader would keep the key and a JSON-LD processor would drop it, so the two would
  read different records from one document, which J3 rules out. Because writers never emit
  extension values, none of them (an `@context` or `@id` inside a value, or `<`, `>` and `&`
  that J8 escapes) reaches JSON-LD processing or a web page through a writer. A JSON-LD round
  trip therefore drops extension fields; use JSON or YAML to keep them.
