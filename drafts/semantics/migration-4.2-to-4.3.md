# ODPS 4.2 → 4.3 Migration Guide

## Product header

Set the document header to:

```yaml
schema: https://opendataproducts.org/v4.3RC/schema/odps.yaml
version: "4.3"
```

The [JSON schema](https://opendataproducts.org/v4.3RC/schema/odps.json) and [YAML schema](https://opendataproducts.org/v4.3RC/schema/odps.yaml) both require the root version string `"4.3"`. Keep the product's own `productVersion` and each referenced contract's specification version.

## Contract profiles

Apply these changes to every inline and external ODPS Contract profile. Preserve the values of renamed properties.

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

## Optional Data Semantics

Products can omit Data Semantics entirely. To adopt it, add `product.semantics.productSemantics`, `payloads`, or both. A payload collection requires a `default` profile. A Data Access profile can point to a named payload with a standalone `$ref` or use operation/response bindings. If a 4.2 product already used a custom field called `semantics` at either location, migrate its contents to the documented shape or move the custom data to an extension. [Data Semantics](#data-semantics)

## Check existing product documents

| Area | What to check in a 4.2 document |
|---|---|
| Product identity | Supply `product.details` with at least one two-letter language key. Each translation needs `name`, `productID`, `visibility`, `status` and `type`. Names and IDs are limited to 256 characters. Choose the visibility with the intended audience, such as `organisation` for organisation-wide access. Use valid URLs in `recommendedDataProducts` and strings for individual output formats. |
| Extensions | Prefix custom fields directly under `product` with `x-`. Migrate standard fields into their documented locations. |
| Service levels, quality and payment | Supply the inline `declarative.default` profile for SLA and Data Quality, or reference a complete external package. When present, SLA dimensions must contain at least one entry. Inline payment gateways require `default`, or use a standalone package reference. Check both the referencing document and the referenced profiles. |
| Pricing | Use a VAT percentage from 0 to 100. Link a plan to a named access, payment, SLA or quality profile using the appropriate product JSON Pointer. |
| License and holder | Put license terms under a language key such as `license.en`, or reference the license. Check scope, termination and governance values inside each translation. Use two-letter country codes and international E.164 telephone numbers for the holder. |
| Strategy | A strategy needs a primary KPI with a name. Product KPIs are optional. |

Validate the migrated product with format checking enabled. For a Contract reference with local overrides, resolve the referenced profile relative to the containing file, apply the overrides, then validate the resulting profile. A product-level schema check sees the reference but cannot check an external package's contents. Verify target names and access bindings against the resolved documents. The [worked product example](#hello-world-example) shows the 4.3 shape.
