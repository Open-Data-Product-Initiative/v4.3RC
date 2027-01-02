# Payload assessment reports and methods

## Payload semantics assessment

To record an assessment, put the semantic document under `artifact` in the [named payload profile](#payload-semantics). Keep the summary on that profile. Link detailed field results through `report`.

```yaml
product:
  semantics:
    payloads:
      default:
        artifact:
          $ref: ./weather-semantics.json
        assessment:
          method: exact
          coverage: 67
        report:
          $ref: ./assessment-report.json
```

| <div style="width:150px">Element name</div> | Type | Options | Description |
|---|---|---|---|
| **artifact** | object | Semantic document or standalone `$ref` | Required. Identifies the annotation being assessed. |
| **artifactVersion** | string | Nonempty text | Optional. Identifies the annotation version. Must match the inline artifact’s `version` when both are supplied. |
| **confidenceMethod** | string | `exact`, `normalized-levenshtein`, `jaro-winkler`, `jaccard`, `mixed` | Optional. Identifies the method used to score labels in the artifact. |
| **assessment** | object | Assessment fields below | Optional. Summarizes results for this artifact and scope. |
| **report** | object | Standalone `$ref` | Optional. Links to detailed assessment evidence. |

### Assessment summary fields

| <div style="width:150px">Element name</div> | Type | Options | Description |
|---|---|---|---|
| **method** | string | `exact`, `normalized-levenshtein`, `jaro-winkler`, `jaccard`, `mixed` | Optional. Records the candidate matching mode selected for the run. [Method guidance](#candidate-matching-methods) |
| **assessedAt** | string | RFC 3339 date-time | Optional. Records when the assessment took place. |
| **summary** | string | Nonempty text | Optional. Describes the scope, findings or limitations. |
| **coverage** | integer | 0–100 | Optional. Measures the share of assessed fields described or mapped under the stated coverage calculation. |
| **overallScore** | integer | 0–100 | Optional. Summarizes the assessment across its stated scope. Document the calculation in the report. |
| **mappingConfidence** | integer | 0–100 | Optional. Estimates confidence in the assessed mappings. Document the estimation method in the report. |
| **semanticCompleteness** | integer | 0–100 | Optional. Measures how fully the annotations describe information needed for use, such as measurement units. |
| **consistency** | integer | 0–100 | Optional. Measures agreement among the assessed descriptions and sources. |
| **traceability** | integer | 0–100 | Optional. Measures the availability of supporting evidence or provenance. |
| **structuralValidity** | string | `valid`, `invalid`, `notEvaluated` | Optional. Records the result of a structural check or that the check was skipped. |

Omit unavailable scores. Zero records a measured result.

## Candidate matching methods

The case-sensitive values for `assessment.method` and `confidenceMethod` are `exact`, `normalized-levenshtein`, `jaro-winkler`, `jaccard` and `mixed`. A mixed run records `mixed` even when one component wins. Coverage calculations have their own identifier in report metrics. [Choosing a method and interpreting scores](https://github.com/Open-Data-Product-Initiative/odps-knowledge-base/blob/10e9f6e4465454a24420cae60db950b61fc48c0e/faq/semantics.md#choose-a-matching-method)

## Interoperable assessment report profile

The optional RC report profile requires `reportType`, `reportVersion`, `profileSchema`, `artifact`, `scope`, `assessment`, `process`, `fields` and `metrics`. In this report, both `assessment.method` and `assessment.assessedAt` are required. Other linked report formats may define their own requirements.

Validate the report separately using the [report JSON Schema](schema/assessment-report.json) and the [field coverage and consistency rules](https://github.com/Open-Data-Product-Initiative/v4.3RC/blob/main/drafts/semantics/methods/field-coverage-v1.md). Record performed phases, distinguish failed searches from empty results, and disclose only authorized evidence. [Example JSON report](semantics-examples/assessment-report.json) · [Reading an assessment report](https://github.com/Open-Data-Product-Initiative/odps-knowledge-base/blob/10e9f6e4465454a24420cae60db950b61fc48c0e/faq/semantics.md#read-a-report)
