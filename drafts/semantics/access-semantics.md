## Data Access bindings

The optional `product.dataAccess.<profile>.semantics` field selects a [named payload description](#payload-semantics) for the interface or for individual API responses.

> The accounts API selects a payload profile for the successful JSON response of each operation.

```yaml
product:
  dataAccess:
    default:
      outputPortType: API
      specsURL: https://example.org/openapi.yaml
      semantics:
        bindings:
          - operationId: getAccount
            status: '200'
            mediaType: application/json
            semantics:
              $ref: '#/product/semantics/payloads/default'
          - operationId: listTransactions
            status: '200'
            mediaType: application/json
            semantics:
              $ref: '#/product/semantics/payloads/transactions'
```

| Field on a Data Access profile | Type | Requirement and use |
|---|---|---|
| `semantics` | Reference or bindings object | Optional. For one payload, use a standalone `$ref` such as `#/product/semantics/payloads/default`. Several interfaces can use the same profile. For operation-specific payloads, use `bindings`. |
| `semantics.bindings` | Array | Supply one or more entries. Selectors for the same operation must not overlap. Each selected profile must describe every response it covers. Unlisted responses carry no binding. |
| `bindings[].operationId` | String | Required. Identifies an operation by its unique ID in the interface’s API specification. Check selectors against that specification separately. |
| `bindings[].status` | String | Optional. A quoted HTTP status from `'100'` to `'599'`, or `default` for the API’s named default response. Omission selects all statuses. [HTTP status codes](https://www.rfc-editor.org/rfc/rfc9110.html#section-15) |
| `bindings[].mediaType` | String | Optional. Selects a response representation, such as `application/json`. Omission selects all media types. The schema checks for a nonempty string. [HTTP media types](https://www.rfc-editor.org/rfc/rfc9110.html#section-8.3) |
| `bindings[].semantics` | Reference | Required. Use a standalone `$ref` to exactly one named profile under `#/product/semantics/payloads/` in the effective product. In a profile name, escape `~` as `~0` and `/` as `~1`. |
