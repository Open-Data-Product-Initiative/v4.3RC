import copy
import importlib.util
import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

HERE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('semantics_validate', HERE / 'validate.py')
validator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validator)


class SemanticsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        shutil.copytree(HERE / 'examples', self.root / 'examples')
        self.path = self.root / 'examples/product.yaml'
        self.product = yaml.safe_load(self.path.read_text())
        self.sem_path = self.root / 'examples/semantics/semantics.yaml'
        self.sem = yaml.safe_load(self.sem_path.read_text())

    def tearDown(self):
        self.temp.cleanup()

    def check(self):
        self.path.write_text(yaml.safe_dump(self.product, sort_keys=False))
        self.sem_path.write_text(yaml.safe_dump(self.sem, sort_keys=False))
        return validator.check(self.path)

    def test_example_resolves_external_semantics_and_profile(self):
        self.assertEqual(self.check()[0], [])

    def test_schema_representations_match(self):
        self.assertEqual(json.loads((HERE / 'schema/odps.json').read_text()), yaml.safe_load((HERE / 'schema/odps.yaml').read_text()))

    def test_standalone_schemas_and_onboarding_example(self):
        schema_dir = HERE / 'schema'
        collection = json.loads((schema_dir / 'semantics.json').read_text())
        profile = json.loads((schema_dir / 'payload-profile.json').read_text())
        for schema in (collection, profile):
            Draft202012Validator.check_schema(schema)
            for name, definition in schema['$defs'].items():
                self.assertEqual(definition, validator.SCHEMA['$defs'][name])
        docs = (HERE / 'data-semantics.md').read_text()
        snippet = yaml.safe_load(re.search(r'```yaml\n(.*?)```', docs, re.S)[1])
        semantics = snippet['product']['semantics']
        Draft202012Validator(collection).validate(semantics)
        self.product = {**self.product, **snippet}
        self.assertEqual(self.check()[0], [])
        for payload in semantics['payloads'].values():
            Draft202012Validator(profile).validate(payload)
        self.assertEqual(semantics['payloads']['transactions']['method'], 'jaccard')
        artifact = semantics['payloads']['default']
        self.assertEqual(artifact['method'], 'exact')
        self.assertEqual(json.loads(artifact['spec'])['@context']['accountId'],
                         'https://example.org/glossary/account-id')
        external = self.path.parent / semantics['payloads']['transactions']['$ref']
        self.assertEqual(json.loads(external.read_text())['@context']['transactionId'],
                         'https://example.org/glossary/transaction-id')
        self.assertFalse(Draft202012Validator(collection).is_valid({'productSemantics': {}}))
        formats = profile['$defs']['SemanticDocument']['properties']['format']['enum']
        format_row, = [line for line in docs.splitlines() if line.startswith('| **payloads.{profile}.format** |')]
        options, description = format_row.split('|')[3:5]
        self.assertIn('(#annotation-schemas)', description)
        self.assertCountEqual([value.strip() for value in options.split(',')],
                              [f'`{media_type}`' for media_type in formats])

    def test_declared_annotation_schema_validates_inline_and_referenced_content(self):
        # The profile and its annotation are in different directories. Resolve schema at the profile.
        profile_path = self.sem_path.parent / 'account-profile.yaml'
        annotation = self.root / 'examples/annotations/account.jsonld'
        schema_ref = '../schemas/account-context.schema.json'
        valid = {'@context': {'accountId': 'https://example.org/glossary/account-id'}}
        for external in (False, True):
            for content, expected_valid in ((valid, True), ({'@context': {}}, False)):
                with self.subTest(external=external, content=content):
                    profile = {'format': 'application/ld+json', 'schema': schema_ref}
                    if external:
                        annotation.write_text(json.dumps(content))
                        profile['$ref'] = '../annotations/account.jsonld'
                    else:
                        profile['spec'] = json.dumps(content)
                    profile_path.write_text(yaml.safe_dump(profile))
                    errors, unchecked = self.check()
                    self.assertEqual(not errors, expected_valid, errors)
                    self.assertFalse(any('payload default:' in message for message in unchecked))

    def test_annotation_schema_missing_absent_and_unchecked(self):
        profile = {'format': 'application/json', 'spec': '{}'}
        self.sem['payloads']['default'] = profile
        errors, unchecked = self.check()
        self.assertFalse(errors)
        self.assertIn('payload default: no annotation schema declared', unchecked)
        for value in ('', 10, {'$ref': './schema.json'}, 'a b'):
            with self.subTest(value=value):
                profile['schema'] = value
                self.assertTrue(self.check()[0])
        profile['schema'] = './missing.json'
        self.assertTrue(any('annotation schema file not found' in e for e in self.check()[0]))
        profile['schema'] = 'https://example.org/shapes.ttl'
        errors, unchecked = self.check()
        self.assertFalse(errors)
        self.assertTrue(any('annotation schema not checked offline' in msg for msg in unchecked))

    def test_local_annotation_schema_fragments_and_offline_dependencies(self):
        rules = self.sem_path.parent / 'rules.json'
        rules.write_text(json.dumps({'$defs': {'id': {'type': 'integer'}}}))
        profile = {'format': 'application/json', 'schema': './rules.json#/$defs/id', 'spec': '42'}
        self.sem['payloads']['default'] = profile
        self.assertEqual(self.check()[0], [])
        profile['spec'] = '"account"'
        self.assertTrue(self.check()[0])
        profile['schema'] = './rules.json#missing'
        self.assertTrue(self.check()[0])
        profile['schema'] = './rules.json'
        rules.write_text(json.dumps({'$ref': 'https://example.org/other.schema.json'}))
        errors, unchecked = self.check()
        self.assertFalse(errors)
        self.assertTrue(any('dependency not resolved offline' in msg for msg in unchecked))

    def test_annotation_schema_table_matches_export_formats(self):
        main, section = (HERE / 'data-semantics.md').read_text().split('## Annotation schemas\n')
        for field in ('format', 'schema', 'spec', '$ref'):
            row, = [line for line in main.splitlines() if line.startswith(f'| **payloads.{{profile}}.{field}** |')]
            self.assertIn('(#annotation-schemas)', row)
        formats_by_schema = {}
        for line in section.splitlines():
            if line.startswith('|') and '`' in line:
                _, _, media_types, link, _ = line.split('|')
                schema_link, = re.findall(r'\]\[([^\]]+)\]', link)
                formats_by_schema.setdefault(schema_link, []).extend(re.findall(r'`([^`]+)`', media_types))
        self.assertCountEqual(formats_by_schema['mapping-schema'], ['application/json', 'application/yaml'])
        self.assertEqual(formats_by_schema['field-schema'], ['application/json'])
        formats = validator.SCHEMA['$defs']['PayloadSemanticDocument']['properties']['format']['enum']
        self.assertCountEqual(formats_by_schema['mapping-shapes'], set(formats) - {'application/json', 'application/yaml'})

    def test_assessment_example_is_nested_in_a_valid_semantics_object(self):
        docs = (HERE / 'data-semantics.md').read_text()
        _, assessed_example = re.findall(r'```yaml\n(.*?)```', docs, re.S)
        snippet = yaml.safe_load(assessed_example)
        semantics = snippet['product']['semantics']
        schema = json.loads((HERE / 'schema/semantics.json').read_text())
        Draft202012Validator(schema).validate(semantics)
        profile = semantics['payloads']['default']
        self.assertNotIn('artifact', profile)
        self.assertEqual(profile['$ref'], './weather-semantics.json')
        assessment = profile['assessment']
        self.assertEqual(set(profile), {'$ref', 'assessment'})
        self.assertEqual(assessment, {'$ref': './assessment-report.json'})
        product = {**self.product, **snippet}
        Draft202012Validator(validator.SCHEMA).validate(product)
        standalone = json.loads((HERE / 'schema/payload-profile.json').read_text())
        Draft202012Validator(standalone).validate(profile)
        for target in (profile['$ref'], assessment['$ref']):
            self.assertTrue((HERE / 'examples' / target).is_file())

    def test_payload_matching_method_with_or_without_assessment(self):
        schemas = [Draft202012Validator(json.loads((HERE / 'schema' / filename).read_text()))
                   for filename in ('odps.json', 'semantics.json', 'payload-profile.json')]
        forms = [{'format': 'application/json', 'spec': '{}'},
                 {'format': 'application/json', '$ref': 'annotations.json'},
                 {'format': 'application/json', 'spec': '{}', 'assessment': {'coverage': 80}},
                 {'$ref': 'annotations.json', 'assessment': {'$ref': 'report.json'}}]
        methods = ('exact', 'normalized-levenshtein', 'jaro-winkler', 'jaccard', 'mixed')
        cases = [('method', method, True) for method in methods]
        cases.extend([('method', 78, False), ('method', 'unknown', False),
                      ('confidenceMethod', 'exact', False), ('assessment', {'method': 'exact'}, False)])
        for form in forms:
            for key, value, valid in cases:
                with self.subTest(form=form, key=key, value=value):
                    profile = {**form, key: value}
                    semantics = {'payloads': {'default': profile}}
                    product = {**self.product, 'product': {'semantics': semantics}}
                    for schema, instance in zip(schemas, (product, semantics, profile)):
                        self.assertEqual(schema.is_valid(instance), valid)

    def test_matching_method_on_named_referenced_profile(self):
        profile_path = self.sem_path.parent / 'transaction-profile.yaml'
        self.sem['payloads']['transactions'] = {'$ref': profile_path.name}
        for method, valid in [('jaccard', True), ('unknown', False)]:
            profile_path.write_text(yaml.safe_dump({'format': 'text/turtle', '$ref': 'transactions.ttl',
                                                    'method': method}))
            self.assertEqual(not self.check()[0], valid)

    def test_sdk_generated_semantics_profile_and_assessment_wrapper(self):
        # Captured from the SDK Semantics exporter with stubbed vocabulary search.
        snippet = json.loads((HERE / 'tests/fixtures/sdk-semantics-snippet.json').read_text())
        semantics = snippet['product']['semantics']
        schema = {'$defs': validator.SCHEMA['$defs'], '$ref': '#/$defs/Semantics'}
        check = Draft202012Validator(schema)
        self.assertEqual(list(check.iter_errors(semantics)), [])
        product = yaml.safe_load((HERE.parents[1] / 'tests/fixtures/schema-conformance/valid-contract-access-target.yml').read_text())
        product['product']['semantics'] = copy.deepcopy(semantics)
        self.assertEqual(list(Draft202012Validator(validator.SCHEMA).iter_errors(product)), [])
        artifact = json.loads(semantics['payloads']['default']['spec'])
        self.assertEqual(artifact['mappings'][0]['concept_uri'], 'urn:example:wind')
        self.assertEqual(artifact['mappings'][0]['decision'], 'proposed')
        semantics['payloads']['default'] = {
            'artifact': semantics['payloads']['default'],
            'report': {'$ref': './assessment.json'},
            'method': artifact['confidenceMethod'],
        }
        self.assertEqual(list(check.iter_errors(semantics)), [])
        semantics['payloads']['default']['method'] = ''
        self.assertTrue(list(check.iter_errors(semantics)))

    def test_42_product_without_semantics_valid(self):
        base = yaml.safe_load((HERE.parents[1] / 'tests/fixtures/schema-conformance/valid-contract-access-target.yml').read_text())
        self.assertEqual(list(Draft202012Validator(validator.SCHEMA).iter_errors(base)), [])
        self.product = base
        self.assertEqual(self.check()[0], [])

    def test_payloads_work_with_or_without_access_profiles(self):
        self.assertEqual(self.check()[0], [])
        self.product['product'].pop('dataAccess')
        self.assertEqual(self.check()[0], [])

    def test_invalid_shapes(self):
        doc = {'format': 'application/json'}
        cases = [
            {},
            {'productSemantics': doc},
            {'productSemantics': doc, 'payloads': {'default': doc}},
            {'sources': [{'name': 'Terms', 'url': 'https://example.org'}]},
            {'payloads': {'other': {'format': 'text/turtle', 'spec': 'x'}}},
            {'payloads': {'default': {'format': 'text/turtle', 'spec': 'x', 'file': 'x'}}},
            {'payloads': {'default': {'format': 'text/turtle', 'file': 'x'}}},
            {'sources': {'a': {'name': 'A'}}},
            {'product': {'format': 'text/turtle', 'spec': 'x'}},
            {'payloads': {'default': {'$ref': 'x', 'format': 'text/turtle', 'spec': 'x'}}},
            {'payloads': {'default': {'$ref': 'x', 'assessment': {'$ref': 'report', 'coverage': 67}}}},
            {'payloads': {'default': {'$ref': 'x', 'report': {'$ref': 'report'}}}},
        ]
        for sem in cases:
            with self.subTest(sem=sem):
                self.sem = sem
                self.assertTrue(self.check()[0])

    def test_sources_use_names_or_explicit_ids(self):
        self.sem['payloads']['default'] = yaml.safe_load((self.sem_path.parent / 'account-profile.yaml').read_text())
        self.sem['sources'] = [
            {'name': 'Enterprise glossary', 'url': 'https://example.org/glossary'},
            {'name': 'Vocabulary service', 'url': 'https://example.org/vocab', 'id': 'vocab'},
        ]
        self.sem['payloads']['default']['sources'] = ['Enterprise glossary', 'vocab']
        self.assertEqual(self.check()[0], [])

    def test_sources_require_a_list_and_unambiguous_references(self):
        self.sem = {'payloads': {'default': {'format': 'application/json'}}}
        self.product['product'].pop('dataAccess')
        a = {'name': 'A', 'url': 'https://example.org/a'}
        b = {'name': 'B', 'url': 'https://example.org/b'}
        for sources in ([], {'glossary': a}, [{'url': a['url']}], [{'name': 'A'}],
                        [{**a, 'type': 'unknown'}], [{'name': 'A', 'apiURL': a['url']}], [{'name': 'A', 'url': ''}],
                        [a, {**b, 'name': 'A'}], [a, {**b, 'id': 'A'}],
                        [{**a, 'id': 'glossary'}, {**b, 'id': 'glossary'}]):
            with self.subTest(sources=sources):
                self.sem['sources'] = sources
                self.assertTrue(self.check()[0])

    def test_unknown_source_and_missing_artifact(self):
        self.sem['payloads']['default'] = yaml.safe_load((self.sem_path.parent / 'account-profile.yaml').read_text())
        self.sem['payloads']['default']['sources'] = ['unknown']
        self.sem['payloads']['transactions']['$ref'] = 'missing.ttl'
        errors, _ = self.check()
        for phrase in ('unknown source', 'cannot read semantic artifact'):
            self.assertTrue(any(phrase in e for e in errors), errors)

    def test_spec_is_optional_and_content_not_checked(self):
        self.sem['payloads']['default'] = yaml.safe_load((self.sem_path.parent / 'account-profile.yaml').read_text())
        self.sem['payloads']['default'].pop('spec')
        errors, unchecked = self.check()
        self.assertEqual(errors, [])
        self.assertTrue(any('semantic content not provided' in x for x in unchecked))

    def test_turtle_and_unsupported_format(self):
        self.sem['payloads']['default'] = yaml.safe_load((self.sem_path.parent / 'account-profile.yaml').read_text())
        self.sem['payloads']['default']['spec'] = 'this is not Turtle ;'
        self.assertTrue(any('invalid Turtle' in e for e in self.check()[0]))
        self.sem['payloads']['default']['format'] = 'application/json'
        errors, unchecked = self.check()
        self.assertEqual(errors, [])
        self.assertTrue(any('content parsing not performed' in x for x in unchecked))

    def test_format_options_are_enforced(self):
        self.sem['payloads']['default'] = yaml.safe_load((self.sem_path.parent / 'account-profile.yaml').read_text())
        for media_type in ('text/turtle', 'application/rdf+xml', 'application/ld+json',
                           'application/n-triples', 'application/trig', 'application/n-quads',
                           'application/json', 'application/yaml'):
            with self.subTest(media_type=media_type):
                self.sem['payloads']['default']['format'] = media_type
                self.assertEqual(self.check()[0], [])
        self.sem['payloads']['default']['format'] = 'application/example'
        self.assertTrue(self.check()[0])

    def test_payload_annotation_version_uses_semver(self):
        collection = Draft202012Validator(json.loads((HERE / 'schema/semantics.json').read_text()))
        standalone = Draft202012Validator(json.loads((HERE / 'schema/payload-profile.json').read_text()))
        product_schema = Draft202012Validator(validator.SCHEMA)
        valid = ('0.0.0', '2.1.0', '1.0.0-0', '1.0.0-01a', '1.0.0+007', '2.1.0-rc.1+build.7')
        invalid = ('', '2.1', 'v2.1.0', '01.0.0', '1.00.0', '1.0.01', '1.0.0-01',
                   '1.0.0-rc..1', '1.0.0+', '1.0.0\n', '1.0.١', 1, None)
        for version in (*valid, *invalid):
            profile = {'$ref': './transactions.ttl', 'version': version}
            semantics = {'payloads': {'default': {'$ref': './default.ttl'}, 'transactions': profile}}
            product = {**self.product, 'product': {'semantics': semantics}}
            with self.subTest(version=version):
                for schema, value in ((standalone, profile), (collection, semantics), (product_schema, product)):
                    self.assertEqual(schema.is_valid(value), version in valid)

    def test_direct_turtle_reference_and_malformed_turtle(self):
        self.assertEqual(self.check()[0], [])
        (self.root / 'examples/semantics/transactions.ttl').write_text('invalid turtle ;')
        self.assertTrue(any('invalid Turtle' in e for e in self.check()[0]))

    def test_annotation_reference_in_external_profile_uses_declared_format_and_base(self):
        profile = self.sem_path.parent / 'account-profile.yaml'
        payload = {'format': 'text/turtle', 'version': '2.1.0', '$ref': './annotation.data'}
        profile.write_text(yaml.safe_dump(payload))
        annotation = profile.parent / 'annotation.data'
        annotation.write_text('<urn:tx> <urn:kind> <urn:transaction> .')
        self.assertEqual(self.check()[0], [])
        annotation.write_text('invalid Turtle ;')
        self.assertTrue(any('invalid Turtle' in e for e in self.check()[0]))
        annotation.unlink()
        self.assertTrue(any('cannot read semantic artifact' in e for e in self.check()[0]))
        payload['$ref'] = 'https://example.org/annotation.data'
        profile.write_text(yaml.safe_dump(payload))
        errors, unchecked = self.check()
        self.assertEqual(errors, [])
        self.assertTrue(any('remote reference not checked' in item for item in unchecked))

    def test_referenced_json_is_annotation_content(self):
        annotation = self.sem_path.parent / 'annotation.json'
        annotation.write_text('{"$ref":"missing-file.json"}')
        self.sem['payloads']['default'] = {'format': 'application/json', '$ref': annotation.name}
        errors, unchecked = self.check()
        self.assertEqual(errors, [])
        self.assertIn('payload default: content parsing not performed (application/json)', unchecked)

    def test_all_schema_entry_points_reject_two_content_locations(self):
        inline = {'format': 'application/ld+json', 'spec': '{}'}
        external = {'format': 'application/ld+json', '$ref': 'annotations/transactions.jsonld',
                    'version': '2.1.0', 'description': 'Posted transactions.'}
        def validate_entry_points(profile):
            semantics = {'payloads': {'default': profile}}
            product = {**self.product, 'product': {'semantics': semantics}}
            for name, value in [('odps', product), ('semantics', semantics), ('payload-profile', profile)]:
                schema = json.loads((HERE / 'schema' / (name + '.json')).read_text())
                yield Draft202012Validator(schema).is_valid(value)
        for profile in [inline, external, {'format': 'text/turtle'}, {'$ref': './profile.yaml'}]:
            self.assertTrue(all(validate_entry_points(profile)), profile)
        self.assertFalse(any(validate_entry_points({**inline, **external})))

    def test_json_and_yaml_artifact_references_report_not_checked(self):
        for extension, content in [('json', '{"concept": "Account"}'), ('yaml', 'concept: Account\n')]:
            with self.subTest(extension=extension):
                artifact = self.root / 'examples/semantics' / ('meaning.' + extension)
                artifact.write_text(content)
                self.sem['payloads']['transactions'] = {'$ref': './' + artifact.name}
                errors, unchecked = self.check()
                self.assertEqual(errors, [])
                self.assertTrue(any('content not checked' in x for x in unchecked))

    def test_cycle_and_unresolved_remote(self):
        profile = self.root / 'examples/semantics/account-profile.yaml'
        profile.write_text('$ref: ./account-profile.yaml\n')
        self.assertTrue(any('cycle' in e for e in self.check()[0]))
        self.sem['payloads']['default'] = {'$ref': 'https://example.org/profile.yaml'}
        errors, unchecked = self.check()
        self.assertEqual(errors, [])
        self.assertTrue(any('remote reference' in x for x in unchecked))

    def test_access_selects_existing_payload_by_path(self):
        access = self.product['product']['dataAccess']
        self.assertEqual(access['default']['semantics'], '#/product/semantics/payloads/default')
        self.assertEqual(access['transactionExport']['semantics'], '#/product/semantics/payloads/transactions')
        self.assertEqual(self.check()[0], [])
        access['default']['semantics'] = '#/product/semantics/payloads/transactions'
        self.assertEqual(self.check()[0], [])
        access['default']['semantics'] = '#/product/semantics/payloads/Transactions'
        self.assertTrue(any('invalid payload profile path' in error and 'Transactions' in error
                            for error in self.check()[0]))
        del self.product['product']['semantics']
        self.assertIn('dataAccess.default.semantics requires product.semantics.payloads', self.check()[0])

    def test_external_access_item_selects_payload_in_product(self):
        folder = self.path.parent / 'access'
        folder.mkdir()
        (folder / 'profiles.yaml').write_text('default: {$ref: ./export.yaml}')
        self.product['product']['dataAccess'] = {'$ref': './access/profiles.yaml'}
        item = folder / 'export.yaml'
        item.write_text("outputPortType: file\nsemantics: '#/product/semantics/payloads/transactions'\n")
        self.assertEqual(self.check()[0], [])
        item.write_text("outputPortType: file\nsemantics: '#/product/semantics/payloads/missing'\n")
        self.assertTrue(any('invalid payload profile path' in error and 'missing' in error
                            for error in self.check()[0]))
        self.product['product']['semantics'] = {'$ref': 'https://example.org/profiles.yaml'}
        errors, unchecked = self.check()
        self.assertEqual(errors, [])
        self.assertIn('remote reference not checked: https://example.org/profiles.yaml', unchecked)

    def test_inline_collection_with_escaped_profile_path(self):
        self.product['product']['semantics'] = {'payloads': {
            'default': {'format': 'application/json'},
            'sales/US ~ net': {'format': 'application/json'},
        }}
        access = self.product['product']['dataAccess']['transactionExport']
        access['semantics'] = '#/product/semantics/payloads/sales~1US%20~0%20net'
        self.assertEqual(self.check()[0], [])
        access['semantics'] = '#/product/semantics/payloads/default%2Fformat'
        self.assertTrue(any('invalid payload profile path' in error for error in self.check()[0]))

    def test_access_profiles_reject_invalid_selections(self):
        schema = Draft202012Validator(validator.SCHEMA)
        target = {'$ref': '#/product/semantics/payloads/default'}
        selectors = {'bindings': [{'operationId': 'getAccount', 'semantics': target}]}
        for with_payloads in (True, False):
            product = copy.deepcopy(self.product)
            if not with_payloads:
                del product['product']['semantics']
            access = product['product']['dataAccess']
            for name in ('default', 'transactions'):
                access[name] = {'outputPortType': 'API', 'vendorExtension': 'example'}
                self.assertTrue(schema.is_valid(product))
                for old_value in (target, selectors, '', ['default'], None, 'default',
                                  '#/product/dataAccess/default', '#/product/semantics/payloads/',
                                  '#/product/semantics/payloads/default/spec', '#/product/semantics/payloads/a~2'):
                    with self.subTest(with_payloads=with_payloads, name=name, value=old_value):
                        access[name]['semantics'] = old_value
                        self.assertFalse(schema.is_valid(product))
                del access[name]['semantics']

    def test_each_assessment_score_documents_its_scale(self):
        docs = (HERE / 'data-semantics.md').read_text().splitlines()
        assessment = validator.SCHEMA['$defs']['SemanticAssessment']
        for field, rule in assessment['properties'].items():
            if rule['type'] == 'integer':
                with self.subTest(field=field):
                    row, = [line for line in docs if line.startswith(f'| **payloads.{{profile}}.assessment.{field}** |')]
                    self.assertIn(rule['description'], row)
                    self.assertIn(f"{rule['minimum']} is the minimum", rule['description'])
                    self.assertIn(f"{rule['maximum']} is the maximum", rule['description'])
        parent, = [line for line in docs if line.startswith('| **payloads.{profile}.assessment** |')]
        self.assertIn(assessment['description'], parent)

    def test_assessment_scores_and_optional_values(self):
        wrapper = {'format': 'text/turtle', '$ref': './transactions.ttl', 'assessment': {}}
        self.sem['payloads']['transactions'] = wrapper
        self.assertEqual(self.check()[0], [])
        for field in ('overallScore', 'coverage', 'mappingConfidence', 'semanticCompleteness', 'consistency', 'traceability'):
            for value in (0, 100):
                with self.subTest(field=field, value=value):
                    wrapper['assessment'] = {field: value}
                    self.assertEqual(self.check()[0], [])
            for value in (-1, 101, 1.5, '50', None, True):
                with self.subTest(field=field, value=value):
                    wrapper['assessment'] = {field: value}
                    self.assertTrue(self.check()[0])
        wrapper.pop('assessment')
        self.assertEqual(self.check()[0], [])

    def test_assessment_structure_and_references(self):
        wrapper = {'artifact': {'$ref': './transactions.ttl'}, 'assessment': {}}
        self.sem['payloads']['transactions'] = wrapper
        for value in ('valid', 'invalid', 'notEvaluated'):
            wrapper['assessment'] = {'structuralValidity': value}
            self.assertEqual(self.check()[0], [])
        for assessment in ({'structuralValidity': 'unknown'}, {'structuralValidity': None},
                           {'assessedAt': 'yesterday'}, {'method': 'exact'},
                           {'report': {'$ref': 'report.json', 'description': 'bad'}},
                           {'reportUrl': 'report.json'}, {'unknown': 1}):
            with self.subTest(assessment=assessment):
                wrapper['assessment'] = assessment
                self.assertTrue(self.check()[0])
        wrapper['assessment'] = {'assessedAt': '2026-11-28T10:00:00Z'}
        wrapper['report'] = {'$ref': 'report.json'}
        self.assertEqual(self.check()[0], [])
        wrapper['report'] = {'$ref': 'report.json', 'description': 'bad'}
        self.assertTrue(self.check()[0])
        wrapper['report'] = {'$ref': 'report.json'}
        wrapper['assessment']['report'] = {'$ref': 'report.json'}
        self.assertTrue(self.check()[0])
        del wrapper['assessment']['report']
        wrapper['artifact']['assessment'] = {}
        self.assertTrue(self.check()[0])

    def test_assessed_external_profile_resolves_relative_annotation(self):
        profile = self.root / 'examples/semantics/assessed-profile.yaml'
        profile.write_text(yaml.safe_dump({'format': 'text/turtle', '$ref': './transactions.ttl', 'version': '1.0.0',
                                           'assessment': {'coverage': 80}}))
        self.sem['payloads']['transactions'] = {'$ref': './assessed-profile.yaml'}
        self.assertEqual(self.check()[0], [])
        (self.root / 'examples/semantics/transactions.ttl').write_text('invalid turtle ;')
        self.assertTrue(any('invalid Turtle' in e for e in self.check()[0]))

    def test_assessment_report_is_explicitly_not_checked(self):
        self.sem['payloads']['transactions'] = {
            '$ref': './transactions.ttl',
            'assessment': {'$ref': './assessment-report.json'},
        }
        errors, unchecked = self.check()
        self.assertEqual(errors, [])
        self.assertTrue(any('assessment report not checked' in x for x in unchecked))

    def test_legacy_wrapper_version_and_required_artifact(self):
        self.sem['payloads']['transactions'] = {'artifact': {'format': 'text/turtle', 'version': '1', 'spec': '@prefix ex: <https://example.org/> .'}, 'assessment': {'coverage': 50}}
        self.assertEqual(self.check()[0], [])
        self.sem['payloads']['transactions']['artifactVersion'] = '2'
        self.assertTrue(any('artifactVersion does not match' in e for e in self.check()[0]))
        self.sem['payloads']['transactions']['artifactVersion'] = '1'
        self.assertEqual(self.check()[0], [])
        self.sem['payloads']['transactions'].pop('artifact')
        self.assertTrue(self.check()[0])


if __name__ == '__main__':
    unittest.main()
