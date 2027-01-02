# Semantics

<a id="data-semantics"></a>
<a id="payload-semantics"></a>

The optional Semantics object (`product.semantics`) describes fields in the records or messages a consumer receives. [Product JSON Schema](schema/odps.json)

## Object attributes

Paths are relative to `product.semantics`. In the table, `{profile}` stands for any payload profile name, such as `default` or `transactions`. An access item can select the transactions profile with `semantics: '#/product/semantics/payloads/transactions'`. The path starts at the product document root, including when the access item or semantics collection is stored in another file. [Referenced transactions annotation](semantics-examples/annotations/transactions.jsonld)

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
        method: exact
        spec: |
          {"@context":{"accountId":"https://example.org/glossary/account-id"}}

      transactions:
        format: application/ld+json
        version: '2.1'
        description: Glossary mappings for posted transactions.
        method: jaccard
        $ref: ./annotations/transactions.jsonld
```

```yaml
product:
  semantics:
    payloads:
      default:
        artifact:
          $ref: ./weather-semantics.json
        assessment:
          method: exact
          assessedAt: '2026-12-09T10:00:00Z'
          mappingConfidence: 78
          coverage: 67
        report:
          $ref: ./assessment-report.json
```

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
| **payloads** | object | — | Required inline. Include a profile named `default`. Add other named profiles for distinct payloads. |
| **payloads.{profile}** | object | — | Required for `default`. Additional profiles are optional and use the same fields. Supply an annotation, reference an external profile, or use `artifact` for an assessed payload. [Payload profile schema](schema/payload-profile.json) |
| **payloads.{profile}.format** | string | `application/json`, `application/yaml`, `text/turtle`, `application/rdf+xml`, `application/ld+json`, `application/n-triples`, `application/trig`, `application/n-quads` | <a id="semantic-document-fields"></a><a id="payload-annotation-formats"></a>Required when declaring annotation metadata, including for a referenced annotation file. For SDK annotations, validate JSON or YAML with the [mapping schema][mapping-schema], compact JSON with the [field list schema][field-schema], and RDF formats (including JSON-LD) with the [SHACL shapes][mapping-shapes]. For another annotation model, use its schema or shapes. [Validation examples](https://github.com/Open-Data-Product-Initiative/odps-knowledge-base/blob/10e9f6e4465454a24420cae60db950b61fc48c0e/faq/semantics.md#validate-the-annotation-in-any-of-the-eight-formats) |
| **payloads.{profile}.method** | string | `exact`, `normalized-levenshtein`, `jaro-winkler`, `jaccard`, `mixed` | Optional. Names the matching algorithm used for this payload. Supply it directly on the profile with or without an assessment. Use `mixed` when the matcher combines methods. |
| **payloads.{profile}.spec** | string | — | Optional. Supplies the annotation inline as text, including for JSON and YAML. SDK JSON uses `mappings[].confidence` in a detailed mapping document and `[].confidence` in a compact field list. Both use 0–100 or `null`. Use at most one of `spec` and `$ref`. Omit both for metadata alone. Supply nonempty text. |
| **payloads.{profile}.version** | string | — | Optional. Identifies the version of this annotation. Supply nonempty text. |
| **payloads.{profile}.description** | string | — | Optional. Summarizes what the annotation describes. Supply nonempty text. |
| **payloads.{profile}.sources** | array of strings | — | Optional. Supply at least one distinct reference. Each entry identifies a source in the resolved Semantics object by its `id` when supplied, otherwise by its `name`. |
| **payloads.{profile}.$ref** | string | Nonempty URI-reference | Optional. With `format`, points to the annotation content in that media type. A standalone `$ref` can also reference an entire ODPS profile. |
| **payloads.{profile}.artifact** | object | — | Required for an assessed profile. Place the annotation fields (`format`, `spec`, `$ref`, `version`, `description`, `sources`) inside `artifact`, or supply a standalone reference. |
| **payloads.{profile}.artifactVersion** | string | — | Optional. Identifies the annotation version. Must match the inline artifact’s `version` when both are supplied. Supply nonempty text. |
| **payloads.{profile}.assessment** | object | — | <a id="assessment"></a><a id="payload-assessment-reports-and-methods"></a><a id="payload-semantics-assessment"></a><a id="assessment-summary-fields"></a>Optional. Summarizes the assessment of this payload. Omit unavailable scores. Zero records a measured result. |
| **payloads.{profile}.assessment.method** | string | `exact`, `normalized-levenshtein`, `jaro-winkler`, `jaccard`, `mixed` | <a id="candidate-matching-methods"></a>Optional. Names the matching algorithm used in this assessment run. Exact compares normalized labels, normalized Levenshtein measures edit distance, Jaro-Winkler weights common prefixes, and Jaccard compares token overlap. Mixed uses the highest available component score. [Choosing a matching method](https://github.com/Open-Data-Product-Initiative/odps-knowledge-base/blob/10e9f6e4465454a24420cae60db950b61fc48c0e/faq/semantics.md#choose-a-matching-method) |
| **payloads.{profile}.assessment.mappingConfidence** | integer | 0–100 | Optional. Records a numeric confidence score for the assessed mappings. Document how the score was estimated in the report. |
| **payloads.{profile}.assessment.assessedAt** | string | RFC 3339 date-time | Optional. Records when the assessment took place. |
| **payloads.{profile}.assessment.summary** | string | — | Optional. Describes the scope, findings or limitations. Supply nonempty text. |
| **payloads.{profile}.assessment.coverage** | integer | 0–100 | Optional. Measures the share of assessed fields described or mapped under the stated coverage calculation. |
| **payloads.{profile}.assessment.overallScore** | integer | 0–100 | Optional. Summarizes the assessment across its stated scope. Document the calculation in the report. |
| **payloads.{profile}.assessment.semanticCompleteness** | integer | 0–100 | Optional. Measures how fully the annotations describe information needed for use, such as measurement units. |
| **payloads.{profile}.assessment.consistency** | integer | 0–100 | Optional. Measures agreement among the assessed descriptions and sources. |
| **payloads.{profile}.assessment.traceability** | integer | 0–100 | Optional. Measures the availability of supporting evidence or provenance. |
| **payloads.{profile}.assessment.structuralValidity** | string | `valid`, `invalid`, `notEvaluated` | Optional. `valid` and `invalid` record the outcome of a structural check. Use `notEvaluated` when the check was skipped. |
| **payloads.{profile}.report** | object | — | Optional. A standalone `$ref` links to detailed assessment evidence. |
| **payloads.{profile}.report.$ref** | string | Nonempty URI-reference | <a id="assessment-report"></a><a id="interoperable-assessment-report-profile"></a><a id="field-and-candidate-scores"></a>Required when `report` is present. Identifies the report document. [RC report schema](schema/assessment-report.json) · [Report format and example in the Knowledge Base](https://github.com/Open-Data-Product-Initiative/odps-knowledge-base/blob/02b6d8622952f35adfd9cbb3049d6b2a3d5f104b/faq/semantics.md#interoperable-assessment-report-profile). |

With the Open Data Products SDK and Open Semantics plugin installed, vocabulary lookups use the workspace SQLite database as a cache. Reusing fresh results for recurring fields reduces vocabulary-service requests and can speed up batch processing. [Cache setup and behavior](https://github.com/Open-Data-Product-Initiative/odps-knowledge-base/blob/10e9f6e4465454a24420cae60db950b61fc48c0e/faq/semantics.md#process-repeated-lookups-with-the-open-semantics-plugin)

[field-schema]: https://raw.githubusercontent.com/Open-Data-Product-Initiative/odps-knowledge-base/e8cd0e92e4e3389fd7b78b39375e66bb851f3905/faq/semantics/field-meanings.schema.json
[mapping-schema]: https://raw.githubusercontent.com/Open-Data-Product-Initiative/open-semantics/v0.1.5/src/open_data_products_semantics/data/semantic-document.schema.json
[mapping-shapes]: https://raw.githubusercontent.com/Open-Data-Product-Initiative/odps-knowledge-base/e8cd0e92e4e3389fd7b78b39375e66bb851f3905/faq/semantics/sdk-payload-mappings.shacl.ttl
