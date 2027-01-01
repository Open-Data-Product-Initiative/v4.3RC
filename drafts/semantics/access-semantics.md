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

| <div style="width:150px">Element name</div> | Type | Options | Description |
|---|---|---|---|
| **semantics** | object | Standalone `$ref` or `bindings` | Optional. For one payload, use a standalone `$ref` such as `#/product/semantics/payloads/default`. Several interfaces can use the same profile. For operation-specific payloads, use `bindings`. |
| **semantics.bindings** | array of objects | One or more entries | Required for operation-specific bindings. Selectors for the same operation must not overlap. Each selected profile must describe every response it covers. Unlisted responses carry no binding. |
| **bindings[].operationId** | string | Nonempty operation ID | Required. Identifies an operation by its unique ID in the interface’s API specification. Check selectors against that specification separately. |
| **bindings[].status** | string | `'100'`–`'599'`, `default` | Optional. Selects a response status. Quote numeric codes in YAML. Use `default` for the API’s named default response. Omission selects all statuses. [HTTP status codes](https://www.rfc-editor.org/rfc/rfc9110.html#section-15) |
| **bindings[].mediaType** | string | Nonempty media type | Optional. Selects a response representation, such as `application/json`. Omission selects all media types. The schema checks for a nonempty string. [HTTP media types](https://www.rfc-editor.org/rfc/rfc9110.html#section-8.3) |
| **bindings[].semantics** | object | Standalone `$ref` | Required. Use a standalone `$ref` to exactly one named profile under `#/product/semantics/payloads/` in the effective product. In a profile name, escape `~` as `~0` and `/` as `~1`. |
