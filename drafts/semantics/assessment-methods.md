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
          method: urn:example:field-coverage-v1-draft
          assessedAt: '2026-12-09T10:00:00Z'
          summary: >-
            Two of three evaluated fields have proposed or accepted mappings.
            A fourth observed field has only a partial search and is excluded.
```

| Field on a wrapped payload profile | Type | Requirement and use |
|---|---|---|
| `artifact` | Document or reference | Required in a wrapper. Identifies the semantic document being assessed. Access bindings still target the named payload profile. |
| `artifactVersion` | String | Optional. Identifies the version of a referenced artifact. For inline content use its `version`. If both are present, they must match. An immutable reference can also identify the version. |
| `assessment` | Object | Optional. Summarizes results for this artifact, scope and time. Identify the scope in the method, summary or report. Reassess applicability when the artifact or scope changes. |
| `report` | Reference | Optional. Standalone `$ref` to detailed evidence. Producers may use the draft report profile or another report format. [Report schema](schema/assessment-report.json) · [Example report](semantics-examples/assessment-report.json) |

### Assessment fields

| Field in `assessment` | Value | Interpretation |
|---|---|---|
| `method` | URI-reference | Identifies the assessment method and its version. The method defines calculations and weights. Comparisons across methods or scopes require supporting evidence. |
| `assessedAt` | RFC 3339 date-time | When the assessment took place. |
| `summary` | String | Records findings, uncertainty or limitations, such as fields missing a unit. |
| `overallScore` | Integer 0–100 | Summary score calculated by the identified method. |
| `coverage` | Integer 0–100 | Extent to which assessed fields have descriptions or mappings. Sample coverage applies only to observed fields. |
| `mappingConfidence` | Integer 0–100 | Method-based estimate for the assessed mappings. A claim of calibrated probability requires independent evaluation evidence. |
| `semanticCompleteness` | Integer 0–100 | Extent to which fields have the information needed for their use, such as a unit for a measurement. |
| `consistency` | Integer 0–100 | Extent to which assessed descriptions and sources are free of detected contradictions. |
| `structuralValidity` | Enum | `valid` or `invalid` records a syntax and rules check. `notEvaluated` explicitly records that the check was skipped. Omission means no result was supplied. |
| `traceability` | Integer 0–100 | Extent to which evidence or provenance can be identified for the assessed descriptions and mappings. |

All assessment fields are optional. Omit unavailable scores. Zero is a measured result. An assessment alone does not establish semantic correctness or human approval.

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
| ODPS `coverage` | `mappingCoverage` MAY populate `assessment.coverage` only when the method and scope make clear that proposals are included. The three ratios are not interchangeable. |
| Calibration | A claim of calibrated semantic correctness needs an evaluation or calibration method and reference-set identifiers, plus supporting evidence; identifiers alone do not prove calibration. Accurate lexical distance is not semantic calibration. |
| Report consistency | Resolve `artifact.reference` relative to the report. When comparing the report to its enclosing assessment, their method and scope must be consistent. Structural validation need not fetch remote content. |

## Candidate matching methods

The following methods are informative examples. `assessment.method` identifies a method and version by URI-reference; it is not a fixed enumeration and does not mandate a provider, model, vocabulary, threshold or automatic approval.

| Method | Evidence and limits |
|---|---|
| Exact label match | Compare labels after a documented normalization; the normalized labels are equal or unequal. A lexical match identifies candidates, not equivalent meanings. Several concepts can share a label. |
| [Normalized Levenshtein similarity](https://xlinux.nist.gov/dads/HTML/Levenshtein.html) | For normalized strings `a` and `b`, `1 - d(a,b) / max(length(a), length(b))`, where `d` is the minimum number of single-character insertions, deletions and substitutions. Define the result as `1` if both strings are empty. Multiply by 100 if presenting a 0–100 scale. Measures spelling similarity on the normalized strings, not semantic equivalence. An ontology-matching example uses this normalization of edit distance. |
| Embedding cosine similarity | For nonzero text embedding vectors `u` and `v`, `(u · v) / (‖u‖ ‖v‖)`. Record the embedding model, version, input text and preprocessing. Estimates similarity in the model's vector space. The result is typically between -1 and 1; it is not itself a probability of a correct mapping. Similar or related concepts need not be interchangeable. |
| Vocabulary mapping relation | Inspect explicit relations such as SKOS `exactMatch` or `closeMatch` between concepts. A declared relation is semantic evidence with the scope and provenance of its source. An identical label is not a `skos:exactMatch` assertion; SKOS mapping properties relate concepts, not an unnamed JSON field directly to a concept. |

| Assessment practice | Meaning |
| --- | --- |
| Scores and confidence | These formulas do not by themselves define `mappingConfidence`. A candidate may have a lexical score while semantic confidence is unavailable. Record the score and method in the report; omit `mappingConfidence` unless mappings have been assessed. A scope-level confidence is distinct from individual candidate scores. |
| Method and evidence | Record applicable scope, normalization, model and version, candidate scores, vocabulary provenance and review decisions. Document score combinations and thresholds, including handling of missing definitions, ambiguous candidates and unassessed fields. A scored suggestion is not automatically accepted. |
| Evaluation | An LLM's output or self-reported confidence is not automatically calibrated. Support accuracy or probability claims with an independently reviewed reference set and explicit evaluation or calibration method. Scores from different models, versions, methods or scopes are not directly comparable without evidence. |
| References | [Ontology matching proceedings](https://moex.inria.fr/files/reports/ISWC2019-OM-ws.pdf), [Sentence Transformers](https://sbert.net/docs/sentence_transformer/usage/semantic_textual_similarity.html), and [SKOS mapping properties](https://www.w3.org/TR/skos-reference/#mapping). |

## Design rationale

| Reference | Relevance and limits |
| --- | --- |
| [W3C Data Quality Vocabulary](https://www.w3.org/TR/vocab-dqv/) | Separates dimensions, metrics, measurements and provenance; it does not prescribe these ODPS dimensions, calculations or weights. |
| [SHACL](https://www.w3.org/TR/shacl/) | Validates RDF graph constraints; conformance does not establish semantic correctness. |
| [Ontology Alignment Evaluation Initiative](https://oaei.ontologymatching.org/) | Reference-alignment precision and recall are different from confidence estimates in live assessments. |
| [FHIR mapping quality review](https://pmc.ncbi.nlm.nih.gov/articles/PMC13687643/) | Illustrates distinctions between coverage, correctness, terminology accuracy and conformance in a domain-specific research framework; it does not define this ODPS profile. |
