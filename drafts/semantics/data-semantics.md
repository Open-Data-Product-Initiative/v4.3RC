# Data Semantics

<a id="semantics"></a>
<a id="payload-semantics"></a>

In ODPS, **payload semantics** describe what the fields in delivered data mean. For example, an API might return `{"accountId": "A123"}`. A consumer can see that `accountId` is a string, but the name alone leaves open which kind of account it identifies. A semantic annotation can link `accountId` to the glossary definition of a billing account. A person reading the documentation and an application processing the record can both follow that link to the same definition.

The [Open Data Products SDK](https://opendataproducts.org/sdk) offers the open-source Open Semantics plugin for annotating product payloads.

The optional `product.semantics` object can be defined inline or referenced as a whole with a standalone `$ref`. An inline definition has three top-level fields.

- **`payloads`** (required) holds the annotation profiles. Include `default` and add named profiles for other payloads.
- **`sources`** (optional) lists shared vocabularies or repositories. Each entry has a `name` and a `url`.
- **`generatedAt`** (optional) records when the Semantics collection was generated.

![Inline product.semantics contains required payloads and optional sources and generatedAt. Each payload profile can include an annotation and an optional assessment.](images/data-semantics-structure.png)

Within a payload profile, supply the annotation inline with `spec` or point to its file with `$ref`. An optional `assessment` holds a summary or links to a report through `assessment.$ref`. Each Data Access item can point to the profile for the payload it delivers.

[Worked example in the Knowledge Base: define a payload profile and select it from Data Access](https://github.com/Open-Data-Product-Initiative/odps-knowledge-base/blob/084e0e4251006757b5c2f40055853c5de40b42c5/faq/semantics.md#define-a-payload-profile-and-select-it-from-data-access)

## Object attributes

Field paths below are relative to `product.semantics`. Replace `{profile}` with a payload profile name.

```yaml
product:
  semantics:
    sources:
      - name: Banking glossary
        url: https://example.org/glossary/

    payloads:
      default:
        format: application/ld+json
        schema: ./schemas/account-context.schema.json
        version: '1.0.0'
        description: Glossary mapping for the account identifier.
        method: exact
        spec: |
          {"@context":{"accountId":"https://example.org/glossary/account-id"}}

      transactions:
        format: application/ld+json
        version: '2.1.0'
        description: Glossary mappings for posted transactions.
        method: jaccard
        $ref: ./annotations/transactions.jsonld
```

```yaml
product:
  semantics:
    payloads:
      default:
        $ref: ./weather-semantics.json
        assessment:
          $ref: ./assessment-report.json
```

| <div style="width:150px">Element name</div> | Type | Options | Description |
|---|---|---|---|
| **product.semantics** | object | — | Optional. Describes the delivered payloads inline or through a standalone `$ref`. |
| **$ref** | string | Nonempty URI-reference | Required when referencing an external collection. Supply this field alone. Resolve relative paths from the containing document and JSON Pointer fragments within the target. Flag cycles and missing local files. Mark unchecked remote targets as unresolved. [Collection schema](schema/semantics.json) |
| **generatedAt** | string | RFC 3339 date-time | Optional. Records when the semantics collection was generated or last regenerated. |
| **sources** | array of objects | — | <a id="shared-vocabulary-sources"></a>Optional. List at least one distinct vocabulary system used by the payloads. Each entry requires `name` and `url`. |
| **sources[].name** | string | — | Required. Names the source system, for example `Enterprise glossary`. Supply nonempty text. |
| **sources[].url** | string | Nonempty URI-reference | Required. Identifies the location of the service or repository. |
| **sources[].id** | string | — | Optional. Supplies a stable identifier for use in a document’s source list. Supply nonempty text. |
| **sources[].type** | string | `vocabulary-service`, `semantic-repository` | Optional. `vocabulary-service` identifies a term lookup service. `semantic-repository` identifies a repository of semantic documents. |
| **sources[].apiURL** | string | Nonempty URI-reference | Optional. Identifies the endpoint for programmatic access. |
| **sources[].description** | string | — | Optional. Describes the source system. Supply nonempty text. |
| **payloads** | object | — | Required in an inline collection. Include `default`. Add named profiles for other payloads. All profiles use the same attributes. |
| **payloads.{profile}** | object | — | Required for each entry in `payloads`. Describes that payload’s annotation and optional assessment. [Payload profile schema](schema/payload-profile.json) |
| **payloads.{profile}.format** | string | `application/json`, `application/yaml`, `text/turtle`, `application/rdf+xml`, `application/ld+json`, `application/n-triples`, `application/trig`, `application/n-quads` | <a id="semantic-document-fields"></a><a id="payload-annotation-formats"></a>Required when the profile has no `$ref`, including metadata-only profiles. Optional for a referenced annotation file. [Annotation schemas](#annotation-schemas) |
| **payloads.{profile}.schema** | string | Nonempty URI-reference | Optional. Identifies the validation rules for the annotation in `spec` or the file at `$ref`. Resolve a relative URI against the document containing this profile. If omitted, report “no annotation schema declared”. Report validation as passed only after checking the annotation against the declared rules. [Annotation schemas](#annotation-schemas) |
| **payloads.{profile}.method** | string | `exact`, `normalized-levenshtein`, `jaro-winkler`, `jaccard`, `mixed` | <a id="candidate-matching-methods"></a>Optional. Matching algorithm used in payload analysis to match fields to vocabulary terms when creating the annotation. [Method definitions](https://github.com/Open-Data-Product-Initiative/odps-knowledge-base/blob/084e0e4251006757b5c2f40055853c5de40b42c5/faq/semantics.md#choose-a-matching-method) |
| **payloads.{profile}.spec** | string | — | Optional. Nonempty inline annotation text in the declared format. Mutually exclusive with `$ref`. Omit both for metadata alone. [Annotation schemas](#annotation-schemas) |
| **payloads.{profile}.version** | string | SemVer 2.0.0 | Optional. When present, the payload annotation version **MUST** follow [Semantic Versioning 2.0.0](https://semver.org/spec/v2.0.0.html). Use `MAJOR.MINOR.PATCH`, e.g. `2.1.0`. For a stable annotation, increment **MAJOR** for incompatible mapping changes, **MINOR** for compatible additions, and **PATCH** for compatible corrections. Prerelease and build suffixes are allowed, e.g. `2.1.0-rc.1+build.7`. |
| **payloads.{profile}.description** | string | — | Optional. Summarizes what the annotation describes. Supply nonempty text. |
| **payloads.{profile}.sources** | array of strings | — | Optional. Supply at least one distinct reference. Each entry identifies a source in the resolved Semantics object by its `id` when supplied, otherwise by its `name`. |
| **payloads.{profile}.$ref** | string | Nonempty URI-reference | Optional. Points to an annotation file. Set `format` to identify its media type explicitly. A `$ref` supplied alone can also point to an entire ODPS payload profile. [Annotation schemas](#annotation-schemas) |
| **payloads.{profile}.assessment** | object | — | <a id="assessment"></a><a id="payload-assessment-reports-and-methods"></a><a id="payload-semantics-assessment"></a><a id="assessment-summary-fields"></a>Optional. Supply an inline summary or a standalone reference to a report. Higher scores indicate more of the measured property. Omit an unmeasured score. Treat an absent score as unknown and preserve a measured zero. |
| **payloads.{profile}.assessment.$ref** | string | Nonempty URI-reference | <a id="assessment-report"></a><a id="interoperable-assessment-report-profile"></a><a id="field-and-candidate-scores"></a>Required for a referenced report. Supply this field alone inside `assessment`. [Optional ODPS report schema](schema/assessment-report.json) · [Example report](semantics-examples/assessment-report.json) · [Report guide](https://github.com/Open-Data-Product-Initiative/odps-knowledge-base/blob/084e0e4251006757b5c2f40055853c5de40b42c5/faq/semantics.md#interoperable-assessment-report-profile) |
| **payloads.{profile}.assessment.mappingConfidence** | integer | 0–100 | Optional. Estimated confidence in the assessed mappings. 0 is the minimum (least confidence) and 100 is the maximum (greatest confidence) on the stated scale. Document how confidence was estimated in the report. |
| **payloads.{profile}.assessment.assessedAt** | string | RFC 3339 date-time | Optional. Records when the assessment took place. |
| **payloads.{profile}.assessment.summary** | string | — | Optional. Describes the scope, findings or limitations. Supply nonempty text. |
| **payloads.{profile}.assessment.coverage** | integer | 0–100 | Optional. Share of assessed fields described or mapped. 0 is the minimum (no coverage) and 100 is the maximum (full coverage) under the stated coverage calculation. |
| **payloads.{profile}.assessment.overallScore** | integer | 0–100 | Optional. Overall result across the stated assessment scope. 0 is the minimum (lowest overall result) and 100 is the maximum (highest overall result) under the stated calculation. Document the calculation in the report. |
| **payloads.{profile}.assessment.semanticCompleteness** | integer | 0–100 | Optional. How fully the annotations supply the information needed to use the payload, such as measurement units. 0 is the minimum (none of the assessed information is supplied) and 100 is the maximum (all of it is supplied). |
| **payloads.{profile}.assessment.consistency** | integer | 0–100 | Optional. Agreement among the assessed descriptions and sources. 0 is the minimum (least agreement) and 100 is the maximum (full agreement) under the stated criteria. |
| **payloads.{profile}.assessment.traceability** | integer | 0–100 | Optional. Availability of supporting evidence or provenance for the assessed mappings. 0 is the minimum (none of the mappings can be traced) and 100 is the maximum (all of them can be traced). |
| **payloads.{profile}.assessment.structuralValidity** | string | `valid`, `invalid`, `notEvaluated` | Optional. `valid` and `invalid` record the outcome of a structural check. Use `notEvaluated` when the check was skipped. |

## Annotation schemas

For the JSON-LD context in the example above, `schema` points to the [account context JSON Schema](semantics-examples/schemas/account-context.schema.json). For annotations created by the Open Semantics plugin, the table identifies the validation rules for each output format. For annotations built with another vocabulary or mapping model, use that model’s schema or shapes. [Validation examples](https://github.com/Open-Data-Product-Initiative/odps-knowledge-base/blob/084e0e4251006757b5c2f40055853c5de40b42c5/faq/semantics.md#validate-the-annotation-in-any-of-the-eight-formats)

| Annotation content | Media type | Schema or shapes |
|---|---|---|
| Full mapping document | `application/json`, `application/yaml` | [Mapping document JSON Schema][mapping-schema] |
| Compact list of field meanings | `application/json` | [Field list JSON Schema][field-schema] |
| RDF graph of payload mappings | `text/turtle`, `application/rdf+xml`, `application/ld+json`, `application/n-triples` | [Payload mapping SHACL shapes][mapping-shapes] |
| RDF dataset containing payload mappings | `application/trig`, `application/n-quads` | Apply the [payload mapping SHACL shapes][mapping-shapes] to the graph containing the annotation. |

[field-schema]: https://raw.githubusercontent.com/Open-Data-Product-Initiative/odps-knowledge-base/e8cd0e92e4e3389fd7b78b39375e66bb851f3905/faq/semantics/field-meanings.schema.json
[mapping-schema]: https://raw.githubusercontent.com/Open-Data-Product-Initiative/open-semantics/v0.1.5/src/open_data_products_semantics/data/semantic-document.schema.json
[mapping-shapes]: https://raw.githubusercontent.com/Open-Data-Product-Initiative/odps-knowledge-base/e8cd0e92e4e3389fd7b78b39375e66bb851f3905/faq/semantics/sdk-payload-mappings.shacl.ttl
