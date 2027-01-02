# Semantics

<a id="data-semantics"></a>
<a id="payload-semantics"></a>

The optional Semantics object (`product.semantics`) describes fields in the records or messages a consumer receives. [Product JSON Schema](schema/odps.json)

The accounts and transactions payloads share a glossary.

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

## Object attributes

Paths in the table start at `product.semantics`.

| <div style="width:150px">Element name</div> | Type | Options | Description |
|---|---|---|---|
| **product.semantics** | object | — | Optional. Describes the delivered payloads inline or through a standalone `$ref`. |
| **$ref** | string | Nonempty URI-reference | Required for an external collection. Supply it alone. Resolve relative references against the containing document and JSON Pointer fragments within the target. Detect cycles and flag missing local targets. Mark unchecked remote targets as unresolved. The resolved collection requires `payloads.default`. [Collection schema](schema/semantics.json) |
| **generatedAt** | string | RFC 3339 date-time | Optional. Records when the semantics collection was generated or last regenerated. |
| **sources** | array of objects | — | <a id="shared-vocabulary-sources"></a>Optional. List at least one distinct vocabulary system used by the payloads. Each entry requires `name` and `url`. |
| **sources[].name** | string | — | Required. Names the source system, for example `Enterprise glossary`. Supply nonempty text. |
| **sources[].url** | string | Nonempty URI-reference | Required. Identifies the location of the service or repository. |
| **sources[].id** | string | — | Optional. Supplies a stable identifier for use in a document’s source list. Supply nonempty text. |
| **sources[].type** | string | `vocabulary-service`, `semantic-repository` | Optional. `vocabulary-service` identifies a term lookup service. `semantic-repository` identifies a repository of semantic documents. |
| **sources[].apiURL** | string | Nonempty URI-reference | Optional. Identifies the endpoint for programmatic access. |
| **sources[].description** | string | — | Optional. Describes the source system. Supply nonempty text. |
| **payloads** | object | — | Required inline. Define the payload descriptions here. |
| **payloads.default** | object | — | Required. Every named profile uses the fields shown under `payloads.default`. Supply an annotation, reference an external profile, or use `artifact` for an assessed payload. [Payload profile schema](schema/payload-profile.json) |
| **payloads.default.format** | string | `application/json`, `application/yaml`, `text/turtle`, `application/rdf+xml`, `application/ld+json`, `application/n-triples`, `application/trig`, `application/n-quads` | <a id="semantic-document-fields"></a><a id="payload-annotation-formats"></a>Required when declaring annotation metadata, including for a referenced annotation file. For SDK annotations, validate JSON or YAML with the [mapping schema][mapping-schema], compact JSON with the [field list schema][field-schema], and RDF formats (including JSON-LD) with the [SHACL shapes][mapping-shapes]. For another annotation model, use its schema or shapes. [Validation examples](https://github.com/Open-Data-Product-Initiative/odps-knowledge-base/blob/10e9f6e4465454a24420cae60db950b61fc48c0e/faq/semantics.md#validate-the-annotation-in-any-of-the-eight-formats) |
| **payloads.default.spec** | string | — | Optional. Supplies the annotation inline as text, including for JSON and YAML. SDK JSON uses `mappings[].confidence` in a detailed mapping document and `[].confidence` in a compact field list. Both use 0–100 or `null`. Use at most one of `spec` and `$ref`. Omit both for metadata alone. Supply nonempty text. |
| **payloads.default.version** | string | — | Optional. Identifies the version of this annotation. Supply nonempty text. |
| **payloads.default.description** | string | — | Optional. Summarizes what the annotation describes. Supply nonempty text. |
| **payloads.default.sources** | array of strings | — | Optional. Supply at least one distinct reference. Each entry identifies a source in the resolved Semantics object by its `id` when supplied, otherwise by its `name`. |
| **payloads.default.$ref** | string | Nonempty URI-reference | Optional. With `format`, points to the annotation content in that media type. A standalone `$ref` can also reference an entire ODPS profile. |
| **payloads.default.artifact** | object | — | <a id="assessment"></a><a id="payload-assessment-reports-and-methods"></a><a id="payload-semantics-assessment"></a><a id="assessment-summary-fields"></a>Required for an assessed profile. Place the annotation fields (`format`, `spec`, `$ref`, `version`, `description`, `sources`) inside `artifact`, or supply a standalone reference. |
| **payloads.default.artifactVersion** | string | — | Optional. Identifies the annotation version. Must match the inline artifact’s `version` when both are supplied. Supply nonempty text. |
| **payloads.default.confidenceMethod** | string | `exact`, `normalized-levenshtein`, `jaro-winkler`, `jaccard`, `mixed` | Optional. Identifies the method used to score labels in the artifact. |
| **payloads.default.assessment** | object | — | Optional. Summarizes results for this artifact and scope. Omit unavailable scores. Zero records a measured result. |
| **payloads.default.assessment.method** | string | `exact`, `normalized-levenshtein`, `jaro-winkler`, `jaccard`, `mixed` | <a id="candidate-matching-methods"></a>Optional. Records the selected matching method. Exact compares normalized labels, normalized Levenshtein measures edit distance, Jaro-Winkler weights common prefixes, and Jaccard compares token overlap. Mixed uses the highest available component score. [Choosing a matching method](https://github.com/Open-Data-Product-Initiative/odps-knowledge-base/blob/10e9f6e4465454a24420cae60db950b61fc48c0e/faq/semantics.md#choose-a-matching-method) |
| **payloads.default.assessment.mappingConfidence** | integer | 0–100 | Optional. Estimates confidence in the assessed mappings. Document the estimation method in the report. |
| **payloads.default.assessment.assessedAt** | string | RFC 3339 date-time | Optional. Records when the assessment took place. |
| **payloads.default.assessment.summary** | string | — | Optional. Describes the scope, findings or limitations. Supply nonempty text. |
| **payloads.default.assessment.coverage** | integer | 0–100 | Optional. Measures the share of assessed fields described or mapped under the stated coverage calculation. |
| **payloads.default.assessment.overallScore** | integer | 0–100 | Optional. Summarizes the assessment across its stated scope. Document the calculation in the report. |
| **payloads.default.assessment.semanticCompleteness** | integer | 0–100 | Optional. Measures how fully the annotations describe information needed for use, such as measurement units. |
| **payloads.default.assessment.consistency** | integer | 0–100 | Optional. Measures agreement among the assessed descriptions and sources. |
| **payloads.default.assessment.traceability** | integer | 0–100 | Optional. Measures the availability of supporting evidence or provenance. |
| **payloads.default.assessment.structuralValidity** | string | `valid`, `invalid`, `notEvaluated` | Optional. `valid` and `invalid` record the outcome of a structural check. Use `notEvaluated` when the check was skipped. |
| **payloads.default.report** | object | — | Optional. A standalone `$ref` links to detailed assessment evidence. |
| **payloads.default.report.$ref** | string | Nonempty URI-reference | Required when `report` is present. Points to the [assessment report](#assessment-report). |

> Example of an assessed payload with a linked report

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

With the Open Data Products SDK and Open Semantics plugin installed, vocabulary lookups use the workspace SQLite database as a cache. Reusing fresh results for recurring fields reduces vocabulary-service requests and can speed up batch processing. [Cache setup and behavior](https://github.com/Open-Data-Product-Initiative/odps-knowledge-base/blob/10e9f6e4465454a24420cae60db950b61fc48c0e/faq/semantics.md#process-repeated-lookups-with-the-open-semantics-plugin)

[field-schema]: https://raw.githubusercontent.com/Open-Data-Product-Initiative/odps-knowledge-base/e8cd0e92e4e3389fd7b78b39375e66bb851f3905/faq/semantics/field-meanings.schema.json
[mapping-schema]: https://raw.githubusercontent.com/Open-Data-Product-Initiative/open-semantics/v0.1.5/src/open_data_products_semantics/data/semantic-document.schema.json
[mapping-shapes]: https://raw.githubusercontent.com/Open-Data-Product-Initiative/odps-knowledge-base/e8cd0e92e4e3389fd7b78b39375e66bb851f3905/faq/semantics/sdk-payload-mappings.shacl.ttl

## Assessment report

<a id="interoperable-assessment-report-profile"></a>
<a id="field-and-candidate-scores"></a>

Paths start at the report root. `[]` denotes an array entry. [Report JSON Schema](schema/assessment-report.json) · [Example JSON report](semantics-examples/assessment-report.json)

| <div style="width:150px">Element name</div> | Type | Options | Description |
|---|---|---|---|
| **reportType** | string | `odps-semantic-assessment-report` | Required. Identifies this report profile. |
| **reportVersion** | string | `1.0-draft` | Required. Identifies the report version. |
| **profileSchema** | string | Nonempty URI-reference | Required. Identifies the [report schema](schema/assessment-report.json), including nested process and evidence fields. [Worked report](https://github.com/Open-Data-Product-Initiative/odps-knowledge-base/blob/10e9f6e4465454a24420cae60db950b61fc48c0e/faq/semantics.md#read-a-report) |
| **artifact** | object | `reference`, `version` | Required. Identifies the assessed annotation by reference. Its version is optional. |
| **scope** | object | `kind`, `description`, `pathNotation` | Required. Identifies the assessment population, describes it, and states how field paths are written. `kind` accepts `observedSample`, `completeSchema`, or `declaredSet`. |
| **assessment** | object | `method`, `assessedAt` | Required. Records the matching method and assessment time. Both fields are required. |
| **assessment.method** | string | `exact`, `normalized-levenshtein`, `jaro-winkler`, `jaccard`, `mixed` | Required. Records the selected matching method, including `mixed` when a component wins. Exact compares normalized labels, normalized Levenshtein measures edit distance, Jaro-Winkler weights common prefixes, and Jaccard compares token overlap. Mixed uses the highest available component score. |
| **assessment.assessedAt** | string | RFC 3339 date-time | Required. Records when the assessment took place. |
| **process** | object | `context`, `phases` | Required. Records inputs and processing steps, including failed searches. Disclose only authorized evidence. |
| **fields** | array of objects | — | Required. Records field paths, searches and mapping decisions. Include one entry per assessed field. |
| **metrics** | object | `candidateCoverage`, `mappingCoverage`, `acceptedCoverage` | Required. Records the shares of fields with candidates, with a mapping, or with an accepted mapping. Each measure provides its method, numerator, denominator and value. [Calculation rules](https://github.com/Open-Data-Product-Initiative/v4.3RC/blob/main/drafts/semantics/methods/field-coverage-v1.md) |
| **confidenceMethod** | string | `exact`, `normalized-levenshtein`, `jaro-winkler`, `jaccard`, `mixed` | Optional. Identifies the method used to score candidate labels. |
| **confidenceNormalization** | string | — | Optional. Describes how labels were normalized before scoring. Supply nonempty text. |
| **scoringThreshold** | integer | 0–100 | Optional. Records the threshold used for automatic selection. |
| **fields[].mapping.confidence** | integer or null | 0–100 or `null` | Optional. Confidence recorded for the selected field-to-concept mapping. |
| **fields[].mapping.selectionMethod** | string | `exact`, `normalized-levenshtein`, `jaro-winkler`, `jaccard`, `llm` | Optional. Identifies how the mapping was selected. |
| **fields[].mapping.selectionScore** | integer | 0–100 | Optional. Score used in that selection. |
| **fields[].candidates[].confidence** | integer or null | 0–100 or `null` | Optional. Confidence recorded for this candidate. |
| **fields[].candidates[].methodScores** | object | `exact`, `normalized-levenshtein`, `jaro-winkler`, `jaccard` | Optional. When supplied, includes all four scores. Each is an integer from 0 to 100 or `null`. |
| **fields[].candidates[].winningMethod** | string or null | `exact`, `normalized-levenshtein`, `jaro-winkler`, `jaccard`, `null` | Optional. Identifies the winning component method when available. |
| **fields[].candidates[].discovery[].labelSimilarity** | integer | 0–100 | Optional. Records label similarity for a particular search result. |
| **fields[].candidates[].scores** | array of objects | — | Optional. Each measurement records its kind, value, scale, method and calibration status. |
| **fields[].candidates[].evidence** | array of objects | — | Optional. Records supporting evidence for this candidate. |
