# ODPS 4.2 → 4.3 Migration Guide

## Contract profiles

To migrate an ODPS 4.2 product, update its `version` and schema reference to the v4.3 RC schema, then apply these changes to every inline and external ODPS Contract profile. Preserve the values of renamed properties.

> Example: updating an existing Contract profile.

```yaml
# ODPS 4.2
contract:
  default:
    type: ODCS
    contractVersion: '3.1.0'
    contractURL: https://example.org/contracts/orders.yaml

---
# ODPS 4.3
contract:
  default:
    type: ODCS
    version: '3.1.0'
    url: https://example.org/contracts/orders.yaml
```

| Change | Migration action |
|---|---|
| `contractVersion` → `version` | Rename when present. The value remains the version of the contract specification identified by `type`. |
| `contractURL` → `url` | Rename when present. The URL can continue to identify the contract document or its management entry. |
| Contract `id` | No value change is required. The release candidate describes it as a contract identifier rather than specifically a UUID. |
| Contract `type` | Existing `ODCS` and `DCS` values remain valid. `FLUID` is an additional optional value. |
| `scope` | New and optional: `data` or `product` identifies the primary focus. If omitted, scope is unspecified. |
| `buildURL`, `hashType`, `checksum` | New and optional. If using integrity metadata, provide `buildURL`, `hashType` and `checksum` together; `buildURL` can also be used alone. |
| Named profiles and `$ref` | No structural change: an inline collection still requires `default`, and existing profile and package references remain valid. The rename applies inside referenced ODPS profiles and packages as well. |
| Data Access reference | No structural change. The release candidate describes the reference as associating a Contract profile with an interface; review any workflow that assumes the reference alone establishes governance. |
| Inline `spec` | No structural change. It can hold content interpreted according to the contract specification. Do not rename fields inside the embedded contract unless that contract's own specification requires it. |

### Updating an earlier 4.3 Semantics draft

Set the access item's `semantics` attribute to the full profile path, for example `semantics: '#/product/semantics/payloads/transactions'`. If upgrading from an earlier RC, unwrap the old `$ref` object or expand the bare profile name to this path. Remove operation-level `bindings`. If an interface delivers several distinct payloads, omit the optional attribute or describe each separately addressable interface in its own access item.

Earlier drafts allowed `productSemantics`. Remove that field from inline and external semantics objects. Keep product-wide descriptions in the product metadata or its linked documentation. Move a description to `payloads.default` only if it describes the delivered payload. Omit `semantics` when there is no payload description.

Convert each named entry in `product.semantics.sources` to a list item. Include its `name` and `url`, adding the service URL if the earlier entry omitted it. Update document source references to use the service name, or set the optional `id` to the former map key to preserve existing references.

To migrate an assessed payload from an earlier RC, move the annotation fields out of `artifact` onto the payload profile beside `assessment`. For an annotation file, supply its location in `$ref`. Its `format` is optional. Move a linked report from `report.$ref` to `assessment.$ref`. If the old payload contains both an inline summary and a report link, keep the summary in the referenced report where its format permits, or retain the legacy profile until those details are reconciled. When migrating `artifactVersion` or an earlier flat `version`, supply a SemVer string in `version` (for example, `2.1.0` for `2.1`). If the old `artifact.$ref` selects an ODPS profile, resolve that profile first and preserve the base of its relative references. The RC also accepts the earlier wrapper for existing products.

If supplied, `sources[].type` must be `vocabulary-service` or `semantic-repository`. Omit it if the source has another role. Rename `payloads.<name>.confidenceMethod` to `payloads.<name>.method`, keeping its value. If an earlier RC product used an inline `assessment.method` to record the annotation matcher, move that value to the payload profile’s `method`. If both fields exist and differ, check which matcher produced the annotation. Keep numeric mapping confidence in `assessment.mappingConfidence`.

The `1.1-draft` assessment report links to the annotation through `artifact.reference`. When upgrading a [1.0-draft report](https://raw.githubusercontent.com/Open-Data-Product-Initiative/v4.3RC/a46bd844947ea27217bc20018f3fff797ac21409/drafts/semantics/schema/assessment-report.json), move the known annotation matcher to the payload profile’s `method`, remove `assessment.method` and the report-level `confidenceMethod`, and update `reportVersion` and `profileSchema`. A coverage URI cannot identify the annotation matcher. Keep coverage calculation identifiers in `metrics.<metric>.method`.
