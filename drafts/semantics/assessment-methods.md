# Payload assessment reports and methods

A [named payload profile](#payload-semantics) can carry evidence about its semantic document. The profile holds the artifact, an optional assessment summary and an optional link to a separate report. The report holds the detailed findings.

## Payload semantics assessment

> The assessment describes a specific artifact and sample. Two of three evaluated fields have proposed or accepted mappings. The report records the fourth field’s partial search.

```yaml
product:
  semantics:
    payloads:
      default:
        artifact:
          $ref: ./weather-semantics.json
        artifactVersion: '1.0'
        report:
          $ref: ./assessment-report.json
        assessment:
          coverage: 67
          method: exact
          assessedAt: '2026-12-09T10:00:00Z'
          summary: >-
            Two of three evaluated fields have proposed or accepted mappings.
            A fourth observed field has only a partial search and is excluded.
```

| Field on a wrapped payload profile | Type | Requirement and use |
|---|---|---|
| `artifact` | Document or reference | Required in a wrapper. Identifies the semantic document being assessed. Access bindings still target the named payload profile. |
| `artifactVersion` | String | Optional. Identifies the version of a referenced artifact. For inline content use its `version`. If both are present, they must match. An immutable reference can also identify the version. |
| `assessment` | Object | Optional. Summarizes results for this artifact, scope and time. Identify the scope in the summary or report. Reassess applicability when the artifact or scope changes. |
| `report` | Reference | Optional. Standalone `$ref` to detailed evidence. Producers may use the draft report profile or another report format. [Report schema](schema/assessment-report.json) · [Example report](semantics-examples/assessment-report.json) |

### Assessment fields

| Field in `assessment` | Value | Interpretation |
|---|---|---|
| `method` | Enum | Candidate matching method used. Choose one value from [Candidate matching methods](#candidate-matching-methods). |
| `assessedAt` | RFC 3339 date-time | When the assessment took place. |
| `summary` | String | Records findings, uncertainty or limitations, such as fields missing a unit. |
| `overallScore` | Integer 0–100 | Summary score for the assessed scope. Document its calculation in the report. |
| `coverage` | Integer 0–100 | Extent to which assessed fields have descriptions or mappings. Sample coverage applies only to observed fields. |
| `mappingConfidence` | Integer 0–100 | Method-based estimate for the assessed mappings. A claim of calibrated probability requires independent evaluation evidence. |
| `semanticCompleteness` | Integer 0–100 | Extent to which fields have the information needed for their use, such as a unit for a measurement. |
| `consistency` | Integer 0–100 | Extent to which assessed descriptions and sources are free of detected contradictions. |
| `structuralValidity` | Enum | `valid` or `invalid` records a syntax and rules check. `notEvaluated` explicitly records that the check was skipped. Omission means no result was supplied. |
| `traceability` | Integer 0–100 | Extent to which evidence or provenance can be identified for the assessed descriptions and mappings. |

All assessment fields are optional. Omit unavailable scores. Zero is a measured result. An assessment alone does not establish semantic correctness or human approval.

## Candidate matching methods

Use one of these case-sensitive values for `assessment.method` in a payload profile or an interoperable assessment report.

| Value | How candidates are scored |
|---|---|
| `exact` | Compares normalized labels for equality. The score is 100 for an exact match and 0 for a mismatch. |
| `normalized-levenshtein` | Counts single-character edits and divides by the length of the longer normalized label. Fewer edits give a higher similarity score. |
| `jaro-winkler` | Scores matching characters and transpositions. A shared prefix can raise the score for already similar labels. |
| `jaccard` | Divides the number of distinct tokens shared by both labels by the number of distinct tokens in either label. |
| `mixed` | Applies all four methods above and takes the highest available component score. Record `mixed` for the run even when a single component wins for a candidate. |

A label score measures lexical similarity. Record model-assisted review in the report’s process phases. Coverage calculations have their own method field under `metrics`.

## Interoperable assessment report profile

The optional [assessment report JSON Schema](schema/assessment-report.json) defines an unreleased JSON report profile; existing reports and other methods remain valid.

| Component | Requirements and interpretation |
| --- | --- |
| Profile and reference | `report` uses a standalone `$ref`; it does not itself declare a media type. Transport metadata or a publishing agreement can specify `application/json`. A validator SHOULD use a trusted local schema instead of automatically fetching an arbitrary `profileSchema` URI. |
| Artifact and scope | Record the artifact, available version, scope, path notation, method and assessment time. Resolve relative `profileSchema` and artifact references against the report. Observed and schema-declared types are separate; do not infer one from the other. The profile does not prescribe the semantic artifact representation. |
| `process` and `context` | Record observable steps, not private reasoning. Context records whether source types and field paths were recorded, redacted or unavailable, and whether payload values were sent to the model. An explicitly empty source list differs from unavailable information. Context fields outside the assessed scope do not enter the coverage denominator; optional `pathNotation` describes context paths when needed. |
| `phases` | Phases are ordered and identified, recording kind, status and whether field results were recorded, redacted or unavailable. `dependsOn` refers only to earlier phases. Method, model and timing may be recorded. Producers MUST represent performed steps and use redacted or unavailable states when appropriate. |
| Searches and candidates | Distinguish `queryOrigin` from `searchMethod`, service from cache when known, and successful empty results from failures or unperformed searches. Query text may be included, redacted or unavailable. An omitted candidate list means identifiers were not recorded; an empty list is explicitly empty. Counts and lists MUST NOT be fabricated for failed or unperformed searches. |
| Evidence and outcomes | Record available concept URIs, source labels and definitions, vocabulary provenance, typed scores and proposed, accepted, rejected, unresolved or unevaluated outcomes. A candidate or proposal is not an accepted mapping; model explanations are evidence, not vocabulary definitions. A recorded acceptance does not itself establish human review. |
| Lexical matching metadata | A report MAY include `confidenceMethod` and `confidenceNormalization` to identify and explain its label-matching method. Candidate and mapping `confidence` MAY be an integer from 0 to 100 or `null`; `discovery.labelSimilarity` MAY be an integer from 0 to 100. The producer MUST document what each score measures. In the current SDK Semantics report these values describe label similarity, not a probability of semantic correctness. Prefer the typed `scores` entries for new interoperable evidence. |
| Candidate `evidence` | A candidate MAY contain an array of source-specific evidence objects, for example labels, definitions and match types. Their internal fields are producer-defined; consumers MUST NOT treat them as verified vocabulary statements without provenance. Do not include sensitive information merely to populate evidence. |
| Mixed scoring | Optional `scoringThreshold` is an integer from 0 to 100. A candidate’s `methodScores` records all four component scores, each 0–100 or `null` when unavailable. `winningMethod` identifies the winning component or is `null`. |
| Mapping selection | A mapping may record `selectionMethod` and `selectionScore` (0–100). The selection method is a component method or `llm` when a model suggested the selected candidate. The report’s `assessment.method` records the matching mode selected for the run. |
| Privacy | Query text, model and review details are optional. Payload values, credentials, private prompts and sensitive query or context text MUST NOT be included merely to satisfy this profile; disclose only what the data owner authorizes. |
| Validation | `process`, `fields` and `metrics` MUST conform to the profile schema and applicable arithmetic. Envelope validation alone does not validate a referenced report, resolve its sources or verify its claims. A partial, failed or unperformed search is not a successful zero-candidate search. |
| `suitability` | An assessment phase MAY record `suitable`, `related_but_unsuitable`, `no_suitable_candidate` or `uncertain`. |
| `semanticRelation` | An assessment phase MAY record `equivalent`, `candidate_narrower`, `candidate_broader`, `different` or `unknown`. Classification and confidence do not prove the relationship or mapping is correct. |
| `relatedCandidateUri` | Identifies a candidate used as review evidence and MUST occur in that phase field result's `candidateUris`; it does not select or accept a mapping. |

## Field coverage method v1

`odps-field-coverage-v1-draft` is an ODPS development method, not an external standard or permanent public identifier.

| Report metric | Details |
|---|---|
| `candidateCoverage` | Retrieval coverage; not a mapping or correctness rate. <br>**Numerator:** Those fields with one or more returned candidates. **Denominator:** Fields whose candidate search is `complete`. |
| `mappingCoverage` | Includes proposals; not an approval or correctness rate. <br>**Numerator:** Those fields marked `proposed` or `accepted`. **Denominator:** Complete-search fields with a mapping status other than `notEvaluated`. |
| `acceptedCoverage` | Recorded acceptances; not automatically a human review rate. <br>**Numerator:** Those fields marked `accepted`. **Denominator:** The same evaluated fields as `mappingCoverage`. |

| Rule | Meaning |
| --- | --- |
| Calculation | A report using this method MUST provide numerator, denominator and integer result for each applicable metric. Count unique field paths within scope. For a nonzero denominator, calculate `floor((200 × numerator + denominator) / (2 × denominator))`, rounding halves upward. Omit a metric with a zero denominator. |
| Exclusions | Exclude partial, failed or unperformed searches from denominators and retain them in the detailed report. Exclude unevaluated mappings from the two mapping denominators. This retrieval-assisted method can exclude valid manual mappings without completed searches; other methods may assess them. |
| Interpretation | Consider denominators and exclusions. Sample results apply only to observed fields; methods and scopes are not automatically comparable. None of these ratios is confidence, precision, recall, semantic correctness or a calibrated probability. |
| ODPS `coverage` | `mappingCoverage` MAY populate `assessment.coverage` only when the report identifies this coverage calculation and its scope, including proposals. The three ratios are not interchangeable. |
| Calibration | A claim of calibrated semantic correctness needs an evaluation or calibration method and reference-set identifiers, plus supporting evidence; identifiers alone do not prove calibration. Accurate lexical distance is not semantic calibration. |
| Report consistency | Resolve `artifact.reference` relative to the report. When comparing the report to its enclosing assessment, their method and scope must be consistent. Structural validation need not fetch remote content. |

## Design rationale

| Reference | Relevance and limits |
| --- | --- |
| [W3C Data Quality Vocabulary](https://www.w3.org/TR/vocab-dqv/) | Separates dimensions, metrics, measurements and provenance; it does not prescribe these ODPS dimensions, calculations or weights. |
| [SHACL](https://www.w3.org/TR/shacl/) | Validates RDF graph constraints; conformance does not establish semantic correctness. |
| [Ontology Alignment Evaluation Initiative](https://oaei.ontologymatching.org/) | Reference-alignment precision and recall are different from confidence estimates in live assessments. |
| [FHIR mapping quality review](https://pmc.ncbi.nlm.nih.gov/articles/PMC13687643/) | Illustrates distinctions between coverage, correctness, terminology accuracy and conformance in a domain-specific research framework; it does not define this ODPS profile. |
