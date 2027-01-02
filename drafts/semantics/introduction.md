## Introduction

The Open Data Product Specification (ODPS) is a vendor-neutral, open-source metadata model for describing a data product in machine-readable form. A product definition tells consumers what the product offers, how to access it, and which contracts, quality rules and service levels apply. ODPS draws on existing standards such as Schema.org and practices such as Data Mesh. [About ODPS](https://opendataproducts.org/)

**ODPS 4.3 RC adds payload semantics.** A publisher can describe the fields an interface delivers in `product.semantics.payloads.default`. Use another named profile when the product delivers a different payload. [Payload semantics](#payload-semantics)

**ODPS 4.3 RC extends the named Contract profiles introduced in 4.2.** A product can list FLUID alongside ODCS and DCS contracts. Each profile can identify its scope as `data` or `product` and link to a build artifact with an optional checksum. An inline collection requires a `default` profile. A Data Access profile can reference the contract associated with its interface. When migrating from 4.2, rename `contractVersion` to `version` and `contractURL` to `url` in each ODPS Contract profile, including profiles maintained in external files. [Contracts](#contracts)

**Shared definitions** use `$ref` to point to a component in the same document or in an external file. For example, several products can reference the same service-level profile, and several payload profiles can reference the same annotation file. Readers can follow the reference to the definition that applies. [ODPS Knowledge Base](https://opendataproducts.org/howto/)

**Business intent and governance** are part of the product definition. The `productStrategy` object records why the product exists, its objectives and the KPIs used to measure success. The optional `portfolioPriority` attribute expresses the product’s importance within a portfolio, while `governanceProfile` describes the level of governance applied to it.

The **Data Product Operating Framework** describes the responsibilities, evidence and lifecycle practices for directing, defining, operating and assuring data products. ODPS supplies the machine-readable description of each product within that operating model. [Data Product Operating Framework](https://opendataproducts.org/framework/)

The **Open Data Products SDK** provides a Python library, command-line interface and MCP server for working with ODPS and the wider standards family. Developers and AI agents can use these tools to load, generate, validate, search and publish standards-based artifacts. The specification defines the requirements for an ODPS product description. [Open Data Products SDK](https://opendataproducts.org/sdk/)
