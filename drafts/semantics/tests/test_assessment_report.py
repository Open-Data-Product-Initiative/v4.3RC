"""Interoperable assessment report draft and common coverage method."""
import copy
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

HERE = Path(__file__).resolve().parents[1]
SCHEMA = HERE / 'schema/assessment-report.json'
EXAMPLE = HERE / 'examples/assessment-report.json'
spec = importlib.util.spec_from_file_location('assessment_report', HERE / 'assessment_report.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class AssessmentReportTests(unittest.TestCase):
    def setUp(self):
        self.report = json.loads(EXAMPLE.read_text())
        self.schema = json.loads(SCHEMA.read_text())

    def test_schema_and_example_validate(self):
        Draft202012Validator.check_schema(self.schema)
        self.assertEqual(module.check(self.report), [])
        self.assertEqual(self.report['metrics']['candidateCoverage']['value'], 67)
        self.assertEqual(self.report['metrics']['mappingCoverage']['value'], 67)
        self.assertEqual(self.report['metrics']['acceptedCoverage']['value'], 33)
        self.assertEqual((EXAMPLE.parent / self.report['profileSchema']).resolve(), SCHEMA.resolve())
        self.assertTrue((EXAMPLE.parent / self.report['artifact']['reference']).is_file())

    def test_method_options_are_listed_in_each_attribute_row(self):
        rows = (HERE / 'data-semantics.md').read_text().splitlines()
        methods = self.schema['$defs']['matchingMethod']['enum']
        for attribute in ('payloads.default.assessment.method', 'payloads.default.confidenceMethod',
                          'assessment.method', 'confidenceMethod'):
            with self.subTest(attribute=attribute):
                row, = [line for line in rows if line.startswith(f'| **{attribute}** |')]
                options = row.split('|')[3]
                self.assertCountEqual([value.strip() for value in options.split(',')],
                                      [f'`{method}`' for method in methods])

    def test_semantics_attribute_tables_cover_the_schema(self):
        doc = (HERE / 'data-semantics.md').read_text()
        semantics, report = doc.split('## Assessment report\n')
        collection = json.loads((HERE / 'schema/semantics.json').read_text())
        defs = collection['$defs']
        expected = {'product.semantics', '$ref', 'payloads.default', 'payloads.default.report.$ref'}
        expected.update(collection['properties'])
        expected.update('sources[].' + key for key in collection['properties']['sources']['items']['properties'])
        for schema in (defs['SemanticDocument'], defs['PayloadSemanticProfile']['oneOf'][1]):
            expected.update('payloads.default.' + key for key in schema['properties'])
        expected.update('payloads.default.assessment.' + key for key in defs['SemanticAssessment']['properties'])
        self.assertCountEqual(re.findall(r'^\| \*\*([^*]+)\*\* \|', semantics, re.M), expected)
        for section in (semantics, report):
            # One uninterrupted Markdown table, including all attribute rows.
            self.assertEqual(len(re.findall(r'(?m)(?:^\|[^\n]*\n)+', section)), 1)
        report_rows = re.findall(r'^\| \*\*([^*]+)\*\* \|', report, re.M)
        self.assertCountEqual([key for key in report_rows if '.' not in key], self.schema['properties'].keys())

    def test_report_scoring_rows_identify_the_schema_field(self):
        doc = (HERE / 'data-semantics.md').read_text()
        section = doc.split('## Assessment report\n', 1)[1]
        paths = re.findall(r'^\| \*\*([^*]+)\*\* \|', section, re.M)
        self.assertIn('fields[].mapping.confidence', paths)
        self.assertIn('fields[].candidates[].confidence', paths)
        for path in paths:
            with self.subTest(path=path):
                node = self.schema
                for key in path.split('.'):
                    node = node['properties'][key.removesuffix('[]')]
                    if key.endswith('[]'):
                        node = node['items']
                    if '$ref' in node:
                        node = self.schema['$defs'][node['$ref'].split('/')[-1]]

    def test_matching_methods_in_product_and_report(self):
        product_schema = json.loads((HERE / 'schema/odps.json').read_text())
        payload = Draft202012Validator(product_schema['$defs']['SemanticAssessment'])
        report = Draft202012Validator(self.schema)
        methods = ['exact', 'normalized-levenshtein', 'jaro-winkler', 'jaccard', 'mixed']
        for method in methods + ['urn:example:field-coverage-v1-draft', 'llm', 'Mixed', None]:
            with self.subTest(method=method):
                self.report['assessment']['method'] = method
                self.assertEqual(payload.is_valid({'method': method}), method in methods)
                self.assertEqual(report.is_valid(self.report), method in methods)
                with_confidence = copy.deepcopy(self.report)
                with_confidence['assessment']['method'] = 'exact'
                with_confidence['confidenceMethod'] = method
                self.assertEqual(report.is_valid(with_confidence), method in methods)
        self.assertTrue(payload.is_valid({}))
        del self.report['assessment']['method']
        self.assertFalse(report.is_valid(self.report))

    def test_profile_schema_reference_is_not_fetched(self):
        report = copy.deepcopy(self.report)
        report['profileSchema'] = 'https://example.invalid/unavailable-schema.json'
        self.assertEqual(module.check(report), [])

    def test_sdk_semantics_report_and_lexical_score_bounds(self):
        # Captured from the SDK Semantics assessment builder with stubbed search.
        path = HERE / 'tests/fixtures/sdk-semantics-assessment.json'
        report = json.loads(path.read_text())
        # The captured SDK report predates the fixed matching-method enum.
        self.assertTrue(module.check(report))
        report['assessment']['method'] = report['confidenceMethod']
        self.assertEqual(module.check(report), [])
        candidate = report['fields'][0]['candidates'][0]
        candidate['discovery'][0]['labelSimilarity'] = 85
        self.assertEqual(module.check(report), [])
        candidate['confidence'] = 101
        self.assertTrue(module.check(report))
        candidate['confidence'] = None
        report['fields'][0]['mapping']['confidence'] = -1
        self.assertTrue(module.check(report))

    def test_mixed_method_report_preserves_component_and_selection_scores(self):
        report = self.report
        report['assessment']['method'] = 'mixed'
        report['scoringThreshold'] = 90
        field = report['fields'][0]
        field['mapping'].update(selectionMethod='jaro-winkler', selectionScore=96)
        candidate = field['candidates'][0]
        candidate['methodScores'] = {'exact': 0, 'normalized-levenshtein': 67, 'jaro-winkler': 96, 'jaccard': 0}
        candidate['winningMethod'] = 'jaro-winkler'
        self.assertEqual(module.check(report), [])
        for target, key, invalid in [(candidate, 'winningMethod', 'mixed'),
                                     (candidate['methodScores'], 'exact', 101),
                                     (field['mapping'], 'selectionScore', -1),
                                     (report, 'scoringThreshold', 101)]:
            with self.subTest(key=key):
                previous = target[key]
                target[key] = invalid
                self.assertTrue(module.check(report))
                target[key] = previous

    def test_related_candidate_suitability_is_traced_and_must_be_a_phase_candidate(self):
        report = copy.deepcopy(self.report)
        phase = next(p for p in report['process']['phases'] if p['id'] == 'assessment')
        result = phase['fieldResults'][0]
        result['suitability'] = 'related_but_unsuitable'
        result['semanticRelation'] = 'candidate_narrower'
        result['relatedCandidateUri'] = result['candidateUris'][0]
        result['outcome'] = {'status': 'unresolved'}
        self.assertEqual(module.check(report), [])
        result['outcome'] = {'status': 'proposed', 'conceptUri': result['candidateUris'][0]}
        self.assertTrue(module.check(report))
        result['outcome'] = {'status': 'unresolved'}
        result['relatedCandidateUri'] = 'https://example.org/concepts/not-present'
        self.assertTrue(any('related candidate is not listed' in error for error in module.check(report)))
        result['relatedCandidateUri'] = result['candidateUris'][0]
        result['suitability'] = 'suitable'
        self.assertTrue(module.check(report))

    def test_failure_not_counted_as_zero_or_success(self):
        report = copy.deepcopy(self.report)
        report['fields'][2]['search'] = {'status': 'failed'}
        report['metrics'] = module.coverage_metrics(report['fields'])
        self.assertEqual(report['metrics']['candidateCoverage']['denominator'], 2)
        self.assertEqual(report['metrics']['candidateCoverage']['value'], 100)
        self.assertEqual(module.check(report), [])
        report['fields'][2]['search']['candidateCount'] = 0
        self.assertTrue(module.check(report))

    def test_zero_denominator_is_absent_not_zero(self):
        fields = copy.deepcopy(self.report['fields'])
        for f in fields:
            f['search'] = {'status': 'notSearched'}
        self.assertEqual(module.coverage_metrics(fields), {})
        report = copy.deepcopy(self.report)
        report['fields'] = fields
        report['metrics'] = {}
        report['process']['phases'] = [{'id': 'no-search', 'kind': 'other', 'status': 'notRun', 'resultsStatus': 'recorded', 'fieldResults': []}]
        self.assertEqual(module.check(report), [])
        report['metrics']['candidateCoverage'] = {'method': 'odps-field-coverage-v1-draft', 'numerator': 0, 'denominator': 0, 'value': 0}
        self.assertTrue(module.check(report))

    def test_missing_datetime_format_checker_is_reported(self):
        original = module.FORMAT_CHECKER
        try:
            module.FORMAT_CHECKER = FormatChecker(formats=[])
            self.assertTrue(any('date-time format checker unavailable' in error for error in module.check(self.report)))
        finally:
            module.FORMAT_CHECKER = original

    def test_non_finite_score_values_are_rejected(self):
        report = copy.deepcopy(self.report)
        report['fields'][1]['candidates'][0]['scores'][0]['scale']['maximum'] = float('inf')
        self.assertTrue(module.check(report))

    def test_cli_rejects_duplicate_keys_and_nonfinite_json(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'report.json'
            for invalid in ('{"x": 1, "x": 2}', '{"x": NaN}'):
                path.write_text(invalid)
                result = subprocess.run([sys.executable, str(HERE / 'assessment_report.py'), str(path)], capture_output=True, text=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('cannot read report', result.stderr)

    def test_invalid_and_unsubstantiated_claims_are_rejected(self):
        cases = []
        duplicate = copy.deepcopy(self.report)
        duplicate['fields'][1]['path'] = duplicate['fields'][0]['path']
        cases.append(duplicate)
        wrong_metric = copy.deepcopy(self.report)
        wrong_metric['metrics']['mappingCoverage']['value'] = 100
        cases.append(wrong_metric)
        missing_candidate = copy.deepcopy(self.report)
        missing_candidate['fields'][0]['mapping']['conceptUri'] = 'urn:absent'
        cases.append(missing_candidate)
        invalid_count = copy.deepcopy(self.report)
        invalid_count['fields'][0]['search']['candidateCount'] = 0
        cases.append(invalid_count)
        invalid_uri = copy.deepcopy(self.report)
        invalid_uri['assessment']['method'] = 'not a uri'
        cases.append(invalid_uri)
        invalid_time = copy.deepcopy(self.report)
        invalid_time['assessment']['assessedAt'] = 'yesterday'
        cases.append(invalid_time)
        missing_model_semantics = copy.deepcopy(self.report)
        missing_model_semantics['fields'][0]['candidates'][0]['scores'] = [{'kind':'modelEstimate','value':90,'scale':{'minimum':0,'maximum':100},'method':'urn:example:method','calibrated':True}]
        cases.append(missing_model_semantics)
        lexical_probability = copy.deepcopy(self.report)
        lexical_probability['fields'][1]['candidates'][0]['scores'] = [{'kind':'lexicalSimilarity','value':90,'scale':{'minimum':0,'maximum':100},'method':'urn:example:lexical','calibrated':True,'calibration':{'method':'urn:example:calibration','referenceSet':'urn:example:reference'}}]
        cases.append(lexical_probability)
        for report in cases:
            with self.subTest(report=report):
                self.assertTrue(module.check(report))

    def test_only_accepted_proposed_are_not_automatically_human_reviewed(self):
        report = copy.deepcopy(self.report)
        report['fields'][0]['review'] = {'status': 'notReviewed'}
        report['metrics'] = module.coverage_metrics(report['fields'])
        self.assertEqual(module.check(report), [])
        self.assertEqual(report['metrics']['acceptedCoverage']['value'], 33)

    def test_half_rounding_and_unevaluated_mapping_scope(self):
        fields = [
            {'path': '/' + str(i), 'search': {'status': 'complete', 'candidateCount': 1 if i == 0 else 0},
             'mapping': {'status': 'unresolved' if i < 2 else 'notEvaluated'}}
            for i in range(8)
        ]
        metrics = module.coverage_metrics(fields)
        self.assertEqual(metrics['candidateCoverage']['value'], 13)
        self.assertEqual(metrics['candidateCoverage']['denominator'], 8)
        self.assertEqual(metrics['mappingCoverage']['denominator'], 2)
        self.assertEqual(metrics['mappingCoverage']['value'], 0)

    def test_staged_site_includes_report_schema_and_example(self):
        root = HERE.parents[1]
        with tempfile.TemporaryDirectory() as temp:
            staged = Path(temp)
            shutil.copytree(root / 'source', staged / 'source')
            shutil.copytree(HERE, staged / 'drafts/semantics')
            subprocess.run([sys.executable, str(staged / 'drafts/semantics/prepare_site.py')], check=True)
            self.assertEqual(json.loads((staged / 'source/schema/assessment-report.json').read_text()), self.schema)
            self.assertEqual(json.loads((staged / 'source/semantics-examples/assessment-report.json').read_text()), self.report)
            self.assertEqual((staged / 'source/semantics-examples' / self.report['profileSchema']).resolve(), (staged / 'source/schema/assessment-report.json').resolve())
            self.assertTrue((staged / 'source/semantics-examples' / self.report['artifact']['reference']).is_file())
            self.assertTrue((staged / 'source/semantics-examples/weather-semantics.json').is_file())
            semantics = (staged / 'source/includes/_semantics.md').read_text()
            self.assertEqual([line for line in semantics.splitlines() if line.startswith('# ')],
                             ['# Semantics'])
            self.assertIn('## Object attributes\n', semantics)
            self.assertIn('schema/assessment-report.json', semantics)
            self.assertIn('semantics-examples/assessment-report.json', semantics)
            self.assertNotIn('  - assessment-methods', (staged / 'source/index.html.md').read_text())

    def test_process_stages_capture_inputs_and_intermediate_results(self):
        phases = self.report['process']['phases']
        self.assertEqual([p['kind'] for p in phases], ['exactSearch', 'querySuggestion', 'exactSearch', 'candidateAssessment'])
        self.assertEqual(phases[1]['fieldResults'][0]['suggestedTerms'][0]['value'], 'wind speed')
        self.assertEqual(phases[2]['dependsOn'], ['suggestions'])
        self.assertEqual(phases[2]['fieldResults'][0]['searches'][0]['candidateUris'], ['https://example.org/concepts/wind-speed'])
        self.assertEqual(module.check(self.report), [])

    def test_process_rejects_dangling_dependencies_unknown_fields_and_fake_empty_failures(self):
        cases = []
        duplicate = copy.deepcopy(self.report)
        duplicate['process']['phases'][1]['id'] = duplicate['process']['phases'][0]['id']
        cases.append(duplicate)
        forward = copy.deepcopy(self.report)
        forward['process']['phases'][0]['dependsOn'] = ['suggestions']
        cases.append(forward)
        unknown = copy.deepcopy(self.report)
        unknown['process']['phases'][0]['fieldResults'][0]['path'] = '/not-in-scope'
        cases.append(unknown)
        failed_as_empty = copy.deepcopy(self.report)
        search = failed_as_empty['process']['phases'][0]['fieldResults'][0]['searches'][0]
        search['status'] = 'failed'
        search['candidateCount'] = 0
        cases.append(failed_as_empty)
        not_searched = copy.deepcopy(self.report)
        not_searched['fields'][0]['search'] = {'status': 'notSearched'}
        not_searched['metrics'] = module.coverage_metrics(not_searched['fields'])
        cases.append(not_searched)
        count_too_small = copy.deepcopy(self.report)
        count_too_small['fields'][1]['search']['candidateCount'] = 1
        cases.append(count_too_small)
        wrong_outcome = copy.deepcopy(self.report)
        wrong_outcome['process']['phases'][3]['fieldResults'][0]['outcome']['conceptUri'] = 'https://example.org/concepts/unknown'
        cases.append(wrong_outcome)
        for report in cases:
            with self.subTest(report=report):
                self.assertTrue(module.check(report))

    def test_query_can_be_redacted_but_not_falsely_marked_included(self):
        report = copy.deepcopy(self.report)
        query = report['process']['phases'][0]['fieldResults'][0]['searches'][0]['query']
        query.clear()
        query['status'] = 'redacted'
        self.assertEqual(module.check(report), [])
        query['status'] = 'included'
        self.assertTrue(module.check(report))

    def test_phase_failure_and_candidate_counts_are_not_silently_complete(self):
        report = copy.deepcopy(self.report)
        phase = report['process']['phases'][2]
        phase['fieldResults'][0]['status'] = 'failed'
        self.assertTrue(module.check(report))
        phase['status'] = 'partial'
        phase['fieldResults'][0]['status'] = 'partial'
        phase['fieldResults'][0]['searches'][0]['candidateCount'] = 0
        self.assertTrue(module.check(report))

        report = copy.deepcopy(self.report)
        report['process']['phases'][2]['error'] = {'source': 'vocabulary', 'code': 'timeout'}
        self.assertTrue(module.check(report))

    def test_context_can_use_fields_outside_the_assessed_scope(self):
        report = copy.deepcopy(self.report)
        report['process']['context']['fieldPaths'].append('/context-only')
        self.assertEqual(module.check(report), [])

    def test_unavailable_context_sources_are_not_an_empty_source_list(self):
        report = copy.deepcopy(self.report)
        context = report['process']['context']
        context['sourcesStatus'] = 'unavailable'
        context.pop('sources')
        self.assertEqual(module.check(report), [])
        context['sourcesStatus'] = 'recorded'
        self.assertTrue(module.check(report))

    def test_observed_and_declared_data_types_are_distinct(self):
        report = copy.deepcopy(self.report)
        report['fields'][0]['dataTypes']['declared'] = ['integer', 'number']
        self.assertEqual(report['fields'][0]['dataTypes']['observed'], ['number'])
        self.assertEqual(module.check(report), [])


if __name__ == '__main__':
    unittest.main()
