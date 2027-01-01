# Data Semantics

`product.semantics` is optional. An inline object must contain `productSemantics`, `payloads`, or both.

| Field of `product.semantics` | What it describes |
|---|---|
| `productSemantics` | The meaning of the product as a whole. Supply a semantic document inline or by reference. |
| `payloads` | The meaning of the data the product delivers. Define a named profile for each payload you describe. |
| `sources` | Optional list of one or more source services shared by these descriptions. Each entry requires `name` and `url`. |
| `$ref` | Replaces the whole object with a reference. Supply only `$ref`. The resolved object follows the same requirements. |

## Product semantics

`product.semantics.productSemantics` describes the product independently of its interfaces. For example, a publisher can identify the business concept represented by an accounts product before defining any of its payloads.

> The accounts product identifies customer accounts as its subject.

```yaml
product:
  semantics:
    sources:
      - name: Enterprise glossary
        url: https://example.org/glossary
    productSemantics:
      format: text/turtle
      sources: [Enterprise glossary]
      spec: |
        @prefix ex: <https://example.org/> .
        @prefix dct: <http://purl.org/dc/terms/> .
        ex:Accounts a ex:DataProduct .
        ex:Accounts dct:subject ex:CustomerAccount .
```

## Payload semantics

`product.semantics.payloads` describes the records or messages delivered to consumers. For example, a weather payload can associate its `wind` field with a vocabulary concept.

| Entry under `payloads` | Requirement and use |
|---|---|
| `default` | Required when `payloads` is present, including when the collection is loaded as part of an external semantics object. |
| Additional profile name | Optional. Use a name such as `transactions` for a payload with a distinct meaning. An interface can select this name through its [Data Access binding](#data-access-bindings). |

Each profile can hold a semantic document directly, reference one with `$ref`, or identify the document under `artifact` when attaching [assessment evidence](#payload-semantics-assessment).

> A generated payload profile proposes a concept for one observed field. The JSON structure belongs to the producer.

```yaml
product:
  semantics:
    payloads:
      default:
        format: application/json
        spec: |
          {"mappings": [{"structural_path": "/wind",
            "concept_uri": "urn:example:wind", "decision": "proposed"}]}
```

## Semantic document fields

Use these fields for an inline product or payload description.

| Field | Type | Requirement and use |
|---|---|---|
| `format` | Media type | Required for an inline document. Use one of the eight media types below. [Media type registration](https://www.rfc-editor.org/rfc/rfc6838.html) |
| `spec` | String | Optional. Complete document as text, including for JSON and YAML. Omit it to supply metadata alone. The document’s model or vocabulary defines the meaning of its content. |
| `version` | String | Optional. Identifies the version of this semantic document. The producer chooses the versioning scheme. |
| `description` | String | Optional. Human-readable summary of the document. |
| `sources` | Array of strings | Optional. Supply one or more distinct source references from `product.semantics.sources`. A source identifies supporting evidence. |
| `$ref` | URI-reference | Alternative to an inline document. Supply only `$ref` to identify a semantic document or a complete ODPS profile of the corresponding kind. Reference an ODPS profile to carry its format and source metadata. |

String fields and URI-references in these tables must be nonempty. The schema sets no maximum length.

### Semantic document formats

| Media type for `format` | Format | Typical extension |
|---|---|---|
| `text/turtle` | [Turtle](https://www.w3.org/TR/turtle/), RDF graph | `.ttl` |
| `application/rdf+xml` | [RDF/XML](https://www.w3.org/TR/rdf-syntax-grammar/), RDF graph | `.rdf`, `.owl` |
| `application/ld+json` | [JSON-LD](https://www.w3.org/TR/json-ld11/), linked data in JSON | `.jsonld` |
| `application/n-triples` | [N-Triples](https://www.w3.org/TR/n-triples/), line-oriented RDF graph | `.nt` |
| `application/trig` | [TriG](https://www.w3.org/TR/trig/), RDF dataset | `.trig` |
| `application/n-quads` | [N-Quads](https://www.w3.org/TR/n-quads/), line-oriented RDF dataset | `.nq` |
| `application/json` | [JSON](https://www.rfc-editor.org/rfc/rfc8259.html), producer-defined model | `.json` |
| `application/yaml` | [YAML](https://www.rfc-editor.org/rfc/rfc9512.html), producer-defined model | `.yaml`, `.yml` |

## Shared vocabulary sources

List each system once. A product or payload document can refer to it by name. If the system declares an `id`, use that value for references. Each reference must identify exactly one system.

| Field in `sources[]` | Type | Requirement and use |
|---|---|---|
| `name` | String | Required. System name, for example `Enterprise glossary`. |
| `url` | URI-reference | Required. Human-readable location of the service or repository. |
| `id` | String | Optional. Stable reference for a system whose name may change. |
| `type` | String | Optional. Describes the role of the source system. For example, `vocabulary-service` supplies term lookups and `semantic-repository` stores semantic documents. Publishers choose the label. ODPS defines no fixed list. |
| `apiURL` | URI-reference | Optional. Machine-readable endpoint. Omit credentials from service metadata. |
| `description` | String | Optional. Explains the service’s role. Listing a service makes no claim about vocabulary approval or conformance. |

## Reference resolution and validation

| When | Consumer behavior |
|---|---|
| Resolving a reference | Resolve a relative URI against the document containing it. Preserve each loaded document’s base URI and detect cycles. ODPS object fragments use JSON Pointer. [URI references](https://www.rfc-editor.org/rfc/rfc3986.html) · [JSON Pointer](https://www.rfc-editor.org/rfc/rfc6901.html) |
| Loading an external profile | Resolve its source references against the effective semantics object. [External profile example](semantics-examples/product.yaml) |
| Checking a product | Structural validation can run offline. Report malformed references, missing local files, unknown source references and invalid inline formats as errors when checked. Report unreachable remote resources as unresolved and unsupported content checks as unevaluated. |
| Interpreting a result | Syntax validation checks structure. Semantic correctness, approval and standards conformance require separate evidence. The existing `product.details.<language>.standards` field retains its meaning. |
| Packaging a product | Include local profiles and documents. Preserve or consistently rewrite their relative paths and identify unresolved external dependencies. |
