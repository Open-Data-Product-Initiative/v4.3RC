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

| Field on a wrapped payload profile | Requirement |
|---|---|
| `artifact` | Required. Inline semantic document or standalone reference. |
| `artifactVersion` | Optional nonempty string. Must match the inline artifact's `version` when both are supplied. |
| `confidenceMethod` | Optional [matching method](#candidate-matching-methods) used to score labels in the artifact. |
| `assessment` | Optional summary for this artifact and scope. All fields below are optional in the product. |
| `report` | Optional standalone `$ref` to detailed evidence. |

| Field in `assessment` | Allowed value and meaning |
|---|---|
| `method` | [Candidate matching method](#candidate-matching-methods) selected for the run. |
| `assessedAt`, `summary` | RFC 3339 date-time and nonempty text describing scope, findings or limitations. |
| `coverage` | Integer 0–100. Share of assessed fields described or mapped under the stated coverage calculation. |
| `overallScore`, `mappingConfidence` | Integers 0–100. Overall assessment and estimated confidence in mappings, respectively. Document how each supplied score was calculated. |
| `semanticCompleteness`, `consistency`, `traceability` | Integers 0–100. Measure information needed for use, agreement among descriptions, and availability of supporting evidence, respectively. |
| `structuralValidity` | `valid`, `invalid`, or `notEvaluated`. |

Omit unavailable scores. Zero records a measured result.

## Candidate matching methods

The case-sensitive values for `assessment.method` and `confidenceMethod` are `exact`, `normalized-levenshtein`, `jaro-winkler`, `jaccard` and `mixed`. A mixed run records `mixed` even when one component wins. Coverage calculations have their own identifier in report metrics. [Choosing a method and interpreting scores](https://github.com/Open-Data-Product-Initiative/odps-knowledge-base/blob/e8cd0e92e4e3389fd7b78b39375e66bb851f3905/faq/semantics.md#choose-a-matching-method)

## Interoperable assessment report profile

The optional RC report profile requires `reportType`, `reportVersion`, `profileSchema`, `artifact`, `scope`, `assessment`, `process`, `fields` and `metrics`. In this report, both `assessment.method` and `assessment.assessedAt` are required. Other linked report formats may define their own requirements.

Validate the report separately using the [report JSON Schema](schema/assessment-report.json) and the [field coverage and consistency rules](https://github.com/Open-Data-Product-Initiative/v4.3RC/blob/main/drafts/semantics/methods/field-coverage-v1.md). Record performed phases, distinguish failed searches from empty results, and disclose only authorized evidence. [Example JSON report](semantics-examples/assessment-report.json) · [Reading an assessment report](https://github.com/Open-Data-Product-Initiative/odps-knowledge-base/blob/e8cd0e92e4e3389fd7b78b39375e66bb851f3905/faq/semantics.md#read-a-report)
