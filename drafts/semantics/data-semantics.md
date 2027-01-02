# Payload semantics

<a id="data-semantics"></a>

Use the optional `product.semantics` object to describe fields in the records or messages a consumer receives. When present, it requires a `payloads.default` profile, inline or in the referenced semantics file. [Product JSON Schema](schema/odps.json)

Use `spec` for an inline annotation or `$ref` for the file containing it. Put `format`, `version`, and `description` directly on the profile in either case. Here the two payloads share a glossary.

```yaml
product:
  semantics:
    sources:
      - name: Banking glossary
        url: https://example.org/glossary/

    payloads:
      default:
        format: application/ld+json
        version: '1.0'
        description: Glossary mapping for the account identifier.
        spec: |
          {"@context":{"accountId":"https://example.org/glossary/account-id"}}

      transactions:
        format: application/ld+json
        version: '2.1'
        description: Glossary mappings for posted transactions.
        $ref: ./annotations/transactions.jsonld
```

An access item can select the transactions profile with `semantics: '#/product/semantics/payloads/transactions'`. The path starts at the product document root, including when the access item or semantics collection is stored in another file. [Referenced transactions annotation](semantics-examples/annotations/transactions.jsonld)

| <div style="width:150px">Element name</div> | Type | Options | Description |
|---|---|---|---|
| **semantics** | object | Inline collection or standalone `$ref` | Optional. Describes the payloads delivered by the product. |
| **payloads** | object | Named profiles | Required inline. Define the payload descriptions here. |
| **payloads.default** | object | Document, reference, or assessed profile | Required in `payloads`. Describes the default payload. Add named profiles for other payloads. [Matching method and mapping confidence](#assessment) |
| **sources** | array of objects | One or more distinct entries | Optional. Lists the [source systems](#shared-vocabulary-sources) used across the payload annotations. A source may apply to one or more payloads. |
| **generatedAt** | string | RFC 3339 date-time | Optional. Records when the semantics collection was generated or last regenerated. |
| **$ref** | string | Nonempty URI-reference | Required for an external collection. Supply it alone. The referenced collection must contain `payloads.default`. |

## Semantic document fields

| <div style="width:150px">Element name</div> | Type | Options | Description |
|---|---|---|---|
| **format** | string | `application/json`, `application/yaml`, `text/turtle`, `application/rdf+xml`, `application/ld+json`, `application/n-triples`, `application/trig`, `application/n-quads` | Required when declaring annotation metadata. Identifies the serialization of inline or referenced content. [Schemas by format](#payload-annotation-formats) |
| **spec** | string | Nonempty text | Optional. Supplies the annotation inline as text, including for JSON and YAML. Use at most one of `spec` and `$ref`. Omit both for metadata alone. |
| **version** | string | Nonempty text | Optional. Identifies the version of this annotation. |
| **description** | string | Nonempty text | Optional. Summarizes what the annotation describes. |
| **sources** | array of strings | One or more distinct references | Optional. Each entry identifies a declared source by its `id` when supplied, otherwise by its `name`. |
| **$ref** | string | Nonempty URI-reference | Optional. With `format`, points to the annotation content in that media type. A standalone `$ref` can also reference an entire ODPS profile. |

For a referenced ODPS file, validate its contents with the [semantics collection schema](schema/semantics.json) or [single payload profile schema](schema/payload-profile.json).

## Assessment

<a id="payload-assessment-reports-and-methods"></a>
<a id="payload-semantics-assessment"></a>

To add an assessment to a payload profile, put its annotation under `artifact`. Use `assessment.mappingConfidence` for a score across the assessed mappings. The [linked report](#interoperable-assessment-report-profile) can record confidence for each field and candidate.

```yaml
product:
  semantics:
    payloads:
      default:
        artifact:
          $ref: ./weather-semantics.json
        confidenceMethod: exact
        assessment:
          method: exact
          mappingConfidence: 78
          coverage: 67
        report:
          $ref: ./assessment-report.json
```

<a id="assessment-summary-fields"></a>

| <div style="width:150px">Element name</div> | Type | Options | Description |
|---|---|---|---|
| **artifact** | object | Semantic document or standalone `$ref` | Required. Identifies the annotation being assessed. |
| **artifactVersion** | string | Nonempty text | Optional. Identifies the annotation version. Must match the inline artifact’s `version` when both are supplied. |
| **confidenceMethod** | string | `exact`, `normalized-levenshtein`, `jaro-winkler`, `jaccard`, `mixed` | Optional. Identifies the method used to score labels in the artifact. |
| **assessment** | object | Assessment fields below | Optional. Summarizes results for this artifact and scope. |
| **assessment.method** | string | `exact`, `normalized-levenshtein`, `jaro-winkler`, `jaccard`, `mixed` | Optional on the payload profile. Required in the [RC assessment report](#interoperable-assessment-report-profile). Identifies the matching method used for this run. [Method guidance](#candidate-matching-methods) |
| **assessment.mappingConfidence** | integer | 0–100 | Optional. Estimates confidence in the assessed mappings. Document the estimation method in the report. |
| **assessment.assessedAt** | string | RFC 3339 date-time | Optional on the payload profile. Required in the RC assessment report. Records when the assessment took place. |
| **assessment.summary** | string | Nonempty text | Optional. Describes the scope, findings or limitations. |
| **assessment.coverage** | integer | 0–100 | Optional. Measures the share of assessed fields described or mapped under the stated coverage calculation. |
| **assessment.overallScore** | integer | 0–100 | Optional. Summarizes the assessment across its stated scope. Document the calculation in the report. |
| **assessment.semanticCompleteness** | integer | 0–100 | Optional. Measures how fully the annotations describe information needed for use, such as measurement units. |
| **assessment.consistency** | integer | 0–100 | Optional. Measures agreement among the assessed descriptions and sources. |
| **assessment.traceability** | integer | 0–100 | Optional. Measures the availability of supporting evidence or provenance. |
| **assessment.structuralValidity** | string | `valid`, `invalid`, `notEvaluated` | Optional. Records the result of a structural check or that the check was skipped. |
| **report** | object | Standalone `$ref` | Optional. Links to detailed assessment evidence. |
| **report.$ref** | string | Nonempty URI-reference | Required when `report` is present. Identifies the report document. |

Omit unavailable scores. Zero records a measured result.

### Candidate matching methods

Method values are case-sensitive. A mixed run records `mixed` even when one component wins. Coverage calculations have their own identifier in report metrics. [Choosing a method and interpreting scores](https://github.com/Open-Data-Product-Initiative/odps-knowledge-base/blob/10e9f6e4465454a24420cae60db950b61fc48c0e/faq/semantics.md#choose-a-matching-method)

## Payload annotation formats

Use the media type that matches the annotation file or inline `spec`. The links below validate the **Open Semantics SDK mapping model**. For an annotation written in another model, use that model’s schema or shapes. [Validation examples](https://github.com/Open-Data-Product-Initiative/odps-knowledge-base/blob/10e9f6e4465454a24420cae60db950b61fc48c0e/faq/semantics.md#validate-the-annotation-in-any-of-the-eight-formats)

| `format` (allowed value) | Annotation format | SDK mapping schema |
|---|---|---|
| `application/json` | JSON | [Mapping document][mapping-schema] · [Compact field list][field-schema] |
| `application/yaml` | YAML (JSON-compatible data) | [JSON Schema][mapping-schema] |
| `text/turtle` | Turtle | [SHACL shapes][mapping-shapes] |
| `application/rdf+xml` | RDF/XML | [SHACL shapes][mapping-shapes] |
| `application/ld+json` | JSON-LD | [SHACL shapes][mapping-shapes] |
| `application/n-triples` | N-Triples | [SHACL shapes][mapping-shapes] |
| `application/trig` | TriG (annotation graph) | [SHACL shapes][mapping-shapes] |
| `application/n-quads` | N-Quads (annotation graph) | [SHACL shapes][mapping-shapes] |

[field-schema]: https://raw.githubusercontent.com/Open-Data-Product-Initiative/odps-knowledge-base/e8cd0e92e4e3389fd7b78b39375e66bb851f3905/faq/semantics/field-meanings.schema.json
[mapping-schema]: https://raw.githubusercontent.com/Open-Data-Product-Initiative/open-semantics/v0.1.5/src/open_data_products_semantics/data/semantic-document.schema.json
[mapping-shapes]: https://raw.githubusercontent.com/Open-Data-Product-Initiative/odps-knowledge-base/e8cd0e92e4e3389fd7b78b39375e66bb851f3905/faq/semantics/sdk-payload-mappings.shacl.ttl

For SDK JSON annotations, the detailed mapping document requires `mappings[].confidence` (integer or null) and the compact field list requires `[].confidence` (number or null). Both use a 0–100 scale. [Detailed mapping schema][mapping-schema] · [Compact field list schema][field-schema]

With the Open Data Products SDK and Open Semantics plugin installed, vocabulary lookups use the workspace SQLite database as a cache. Reusing fresh results for recurring fields reduces vocabulary-service requests and can speed up batch processing. [Cache setup and behavior](https://github.com/Open-Data-Product-Initiative/odps-knowledge-base/blob/10e9f6e4465454a24420cae60db950b61fc48c0e/faq/semantics.md#process-repeated-lookups-with-the-open-semantics-plugin)

## Shared vocabulary sources

| <div style="width:150px">Element name</div> | Type | Options | Description |
|---|---|---|---|
| **name** | string | Nonempty text | Required. Names the source system, for example `Enterprise glossary`. |
| **url** | string | Nonempty URI-reference | Required. Identifies the location of the service or repository. |
| **id** | string | Nonempty text | Optional. Supplies a stable identifier for use in a document’s source list. |
| **type** | string | `vocabulary-service`, `semantic-repository` | Optional. Identifies a term lookup service or a repository of semantic documents. |
| **apiURL** | string | Nonempty URI-reference | Optional. Identifies the endpoint for programmatic access. |
| **description** | string | Nonempty text | Optional. Describes the source system. |

Resolve a relative `$ref` against the document containing it. Use JSON Pointer for fragments within structured objects and detect cycles when resolving profiles. Resolve source names against the effective semantics object. Report missing local targets as errors when checked, unreachable remote targets as unresolved and unsupported content checks as unevaluated. [Worked examples in the ODPS Knowledge Base](https://github.com/Open-Data-Product-Initiative/odps-knowledge-base/blob/10e9f6e4465454a24420cae60db950b61fc48c0e/faq/semantics.md)

## Interoperable assessment report profile

The following paths are relative to the root of the linked report. Use `fields[].mapping.confidence` for the selected mapping and `fields[].candidates[].confidence` for each candidate considered.

| <div style="width:150px">Element name</div> | Type | Options | Description |
|---|---|---|---|
| **reportType** | string | `odps-semantic-assessment-report` | Required. Identifies this report profile. |
| **reportVersion** | string | `1.0-draft` | Required. Identifies the report version. |
| **profileSchema** | string | Nonempty URI-reference | Required. Identifies the report schema. |
| **artifact** | object | `reference`, `version` | Required. Identifies the assessed annotation by reference. Its version is optional. |
| **scope** | object | `kind`, `description`, `pathNotation` | Required. Identifies the assessed fields and how their paths are written. |
| **assessment** | object | `method`, `assessedAt` | Required. Records the matching method and assessment time. Both fields are required. |
| **process** | object | `context`, `phases` | Required. Records inputs and processing steps. |
| **fields** | array of objects | One entry per assessed field | Required. Records field paths, searches and mapping decisions. |
| **metrics** | object | `candidateCoverage`, `mappingCoverage`, `acceptedCoverage` | Required. Records coverage for each applicable measure. |
| **confidenceMethod** | string | `exact`, `normalized-levenshtein`, `jaro-winkler`, `jaccard`, `mixed` | Optional. Identifies the method used to score candidate labels. |
| **confidenceNormalization** | string | Nonempty text | Optional. Describes how labels were normalized before scoring. |
| **scoringThreshold** | integer | 0–100 | Optional. Records the threshold used for automatic selection. |

### Field and candidate scores

| <div style="width:150px">Element name</div> | Type | Options | Description |
|---|---|---|---|
| **fields[].mapping.confidence** | integer or null | 0–100 or `null` | Optional. Confidence recorded for the selected field-to-concept mapping. |
| **fields[].mapping.selectionMethod** | string | `exact`, `normalized-levenshtein`, `jaro-winkler`, `jaccard`, `llm` | Optional. Identifies how the mapping was selected. |
| **fields[].mapping.selectionScore** | integer | 0–100 | Optional. Score used in that selection. |
| **fields[].candidates[].confidence** | integer or null | 0–100 or `null` | Optional. Confidence recorded for this candidate. |
| **fields[].candidates[].methodScores** | object | `exact`, `normalized-levenshtein`, `jaro-winkler`, `jaccard` | Optional. When supplied, includes all four scores. Each is an integer from 0 to 100 or `null`. |
| **fields[].candidates[].winningMethod** | string or null | `exact`, `normalized-levenshtein`, `jaro-winkler`, `jaccard`, `null` | Optional. Identifies the winning component method when available. |
| **fields[].candidates[].discovery[].labelSimilarity** | integer | 0–100 | Optional. Records label similarity for a particular search result. |
| **fields[].candidates[].scores** | array of objects | Scores with kind, scale and method | Optional. Records individual measurements and whether each was calibrated. |
| **fields[].candidates[].evidence** | array of objects | Evidence records | Optional. Records supporting evidence for this candidate. |

Validate the report separately using the [report JSON Schema](schema/assessment-report.json) and the [field coverage and consistency rules](https://github.com/Open-Data-Product-Initiative/v4.3RC/blob/main/drafts/semantics/methods/field-coverage-v1.md). Record performed phases, distinguish failed searches from empty results, and disclose only authorized evidence. [Example JSON report](semantics-examples/assessment-report.json) · [Reading an assessment report](https://github.com/Open-Data-Product-Initiative/odps-knowledge-base/blob/10e9f6e4465454a24420cae60db950b61fc48c0e/faq/semantics.md#read-a-report)
