# Data Semantics

Use the optional `product.semantics` object to describe fields in the records or messages a consumer receives. When present, it requires a `payloads.default` profile, inline or in the referenced semantics file. [Product JSON Schema](schema/odps.json)

## Payload semantics

This profile identifies the meaning of `accountId` in the default response. Add a named profile when another payload needs a different description. [Data Access bindings](#data-access-bindings)

```yaml
product:
  semantics:
    payloads:
      default:
        format: application/ld+json
        spec: |
          {"@context":{"accountId":"https://example.org/glossary/account-id"}}
```

| Field of `product.semantics` | Requirement |
|---|---|
| `payloads` | Required. Include `default`. Each profile holds a semantic document, a standalone `$ref`, or an `artifact` with optional [assessment and report](#payload-semantics-assessment). |
| `sources` | Optional, nonempty list of source systems. Each requires `name` and `url`. |
| `generatedAt` | Optional RFC 3339 date-time of generation or the most recent generated update. |
| `$ref` | Replaces the entire object. The resolved object follows the same rules. |

### Semantic document fields

| Field | Requirement |
|---|---|
| `format` | Required inline. Use one of the eight [annotation formats](#payload-annotation-formats). |
| `spec` | Optional. The document as a nonempty string, including for JSON and YAML. Omit for metadata alone. |
| `version`, `description` | Optional nonempty strings identifying the document version and describing its content. |
| `sources` | Optional, nonempty list of distinct source references. Each must resolve to one declared source by its `id` if supplied, otherwise by its `name`. |
| `$ref` | Alternative to an inline document. Reference a semantic document or a complete profile of the corresponding kind. |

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

| Field in `sources[]` | Requirement |
|---|---|
| `name`, `url` | Required. A nonempty system name and a nonempty URI-reference to the service or repository. |
| `id` | Optional stable identifier used in document source lists. |
| `type` | Optional source role. Use `vocabulary-service` for term lookup or `semantic-repository` for storing semantic documents. |
| `apiURL`, `description` | Optional machine endpoint (URI-reference) and human-readable description. |

A `$ref` must stand alone. Resolve each relative reference against its containing document, interpret object fragments as JSON Pointers and detect cycles. Resolve source names against the effective semantics object. Report missing local targets as errors when checked, unreachable remote targets as unresolved and unsupported content checks as unevaluated. [Worked examples in the ODPS Knowledge Base](https://github.com/Open-Data-Product-Initiative/odps-knowledge-base/blob/e8cd0e92e4e3389fd7b78b39375e66bb851f3905/faq/semantics.md)
