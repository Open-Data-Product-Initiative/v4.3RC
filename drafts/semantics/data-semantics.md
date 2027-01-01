# Data Semantics

Use the optional `product.semantics` object to describe fields in the records or messages a consumer receives. When present, it requires a `payloads.default` profile, inline or in the referenced semantics file. [Product JSON Schema](schema/odps.json)

## Payload semantics

The default profile describes one field, `accountId`. It names the glossary used, versions the annotation, and links the matching result to a report. The `transactions` profile shows how to reference an annotation maintained in a separate file. [Data Access bindings](#data-access-bindings)

```yaml
product:
  semantics:
    generatedAt: '2026-12-15T10:30:00Z'
    sources:
      - name: Banking glossary
        url: https://example.org/glossary/
        type: vocabulary-service
        apiURL: https://example.org/glossary/api
    payloads:
      default:
        artifact:
          format: application/ld+json
          version: '1.0'
          description: Glossary mapping for the account identifier.
          sources: [Banking glossary]
          spec: |
            {"@context":{"accountId":"https://example.org/glossary/account-id"}}
        confidenceMethod: exact
        assessment:
          method: exact
          assessedAt: '2026-12-15T10:25:00Z'
          coverage: 100
          summary: The one field assessed, accountId, has a proposed glossary mapping.
        report:
          $ref: https://example.org/reports/accounts-1.0.json
      transactions:
        artifact:
          $ref: https://example.org/semantics/transactions.jsonld
        artifactVersion: '2.1'
```

| <div style="width:150px">Element name</div> | Type | Options | Description |
|---|---|---|---|
| **semantics** | object | Inline collection or standalone `$ref` | Optional. Describes the payloads delivered by the product. |
| **payloads** | object | Named profiles | Required inline. Define the payload descriptions here. |
| **payloads.default** | object | Document, reference, or assessed profile | Required in `payloads`. Describes the default payload. Add named profiles for other payloads. [Assessment and report](#payload-semantics-assessment) |
| **sources** | array of objects | One or more distinct entries | Optional. Lists the [source systems](#shared-vocabulary-sources) used by the payload descriptions. |
| **generatedAt** | string | RFC 3339 date-time | Optional. Records when the semantics collection was generated or last regenerated. |
| **$ref** | string | Nonempty URI-reference | Required for an external collection. Supply it alone. The referenced collection must contain `payloads.default`. |

### Semantic document fields

| <div style="width:150px">Element name</div> | Type | Options | Description |
|---|---|---|---|
| **format** | string | `application/json`, `application/yaml`, `text/turtle`, `application/rdf+xml`, `application/ld+json`, `application/n-triples`, `application/trig`, `application/n-quads` | Required inline. Identifies the serialization of the annotation. [Schemas by format](#payload-annotation-formats) |
| **spec** | string | Nonempty text | Optional. Contains the annotation itself. Encode JSON and YAML annotations as text. Omit for metadata alone. |
| **version** | string | Nonempty text | Optional. Identifies the version of this annotation. |
| **description** | string | Nonempty text | Optional. Summarizes what the annotation describes. |
| **sources** | array of strings | One or more distinct references | Optional. Each entry identifies a declared source by its `id` when supplied, otherwise by its `name`. |
| **$ref** | string | Nonempty URI-reference | Required in the reference form. Supply it alone to point to an annotation file or a complete payload profile. |

For a referenced ODPS file, validate its contents with the [semantics collection schema](schema/semantics.json) or [single payload profile schema](schema/payload-profile.json).

### Payload annotation formats

Use the media type that matches the annotation file or inline `spec`. The links below validate the **Open Semantics SDK mapping model**. For an annotation written in another model, use that model’s schema or shapes. [Validation examples](https://github.com/Open-Data-Product-Initiative/odps-knowledge-base/blob/e8cd0e92e4e3389fd7b78b39375e66bb851f3905/faq/semantics.md#validate-the-annotation-in-any-of-the-eight-formats)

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

With the Open Data Products SDK and Open Semantics plugin installed, vocabulary lookups use the workspace SQLite database as a cache. Reusing fresh results for recurring fields reduces vocabulary-service requests and can speed up batch processing. [Cache setup and behavior](https://github.com/Open-Data-Product-Initiative/odps-knowledge-base/blob/e8cd0e92e4e3389fd7b78b39375e66bb851f3905/faq/semantics.md#process-repeated-lookups-with-the-open-semantics-plugin)

### Shared vocabulary sources

| <div style="width:150px">Element name</div> | Type | Options | Description |
|---|---|---|---|
| **name** | string | Nonempty text | Required. Names the source system, for example `Enterprise glossary`. |
| **url** | string | Nonempty URI-reference | Required. Identifies the location of the service or repository. |
| **id** | string | Nonempty text | Optional. Supplies a stable identifier for use in a document’s source list. |
| **type** | string | `vocabulary-service`, `semantic-repository` | Optional. Identifies a term lookup service or a repository of semantic documents. |
| **apiURL** | string | Nonempty URI-reference | Optional. Identifies the endpoint for programmatic access. |
| **description** | string | Nonempty text | Optional. Describes the source system. |

A `$ref` must stand alone. Resolve each relative reference against its containing document, interpret object fragments as JSON Pointers and detect cycles. Resolve source names against the effective semantics object. Report missing local targets as errors when checked, unreachable remote targets as unresolved and unsupported content checks as unevaluated. [Worked examples in the ODPS Knowledge Base](https://github.com/Open-Data-Product-Initiative/odps-knowledge-base/blob/e8cd0e92e4e3389fd7b78b39375e66bb851f3905/faq/semantics.md)
