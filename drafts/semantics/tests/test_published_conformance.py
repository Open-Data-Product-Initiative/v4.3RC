"""Check product conformance and the documents produced by the Pages build."""
from copy import deepcopy
import json
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest

from jsonschema import Draft202012Validator, FormatChecker
import yaml

DRAFT = Path(__file__).resolve().parents[1]
ROOT = DRAFT.parents[1]
MINIMUM = {
    'schema': 'https://opendataproducts.org/v4.3RC/schema/odps.yaml',
    'version': '4.3',
    'product': {'details': {'en': {
        'name': 'Orders', 'productID': 'orders', 'type': 'dataset',
        'visibility': 'private', 'status': 'draft',
    }}},
}


def product(**fields):
    document = deepcopy(MINIMUM)
    document['product'].update(fields)
    return document


class PublishedConformanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        schema = json.loads((DRAFT / 'schema/odps.json').read_text())
        cls.validator = Draft202012Validator(schema, format_checker=FormatChecker())

    def test_required_identity_and_extension_names(self):
        self.validator.validate(product(**{'x-review': {'owner': 'team'}}))
        for fields in ({}, {'details': {}}, {'details': {'english': {}}}, {'details': {'fi': {}}},
                       {**MINIMUM['product'], 'review': {}}):
            with self.subTest(fields=fields):
                self.assertFalse(self.validator.is_valid({**MINIMUM, 'product': fields}))
        for key, value in [('name', 'a' * 257), ('productID', 'a' * 257), ('visibility', 'internal'),
                           ('recommendedDataProducts', ['bad URL']), ('outputFileFormats', [1])]:
            with self.subTest(key=key):
                doc = product()
                doc['product']['details']['en'][key] = value
                self.assertFalse(self.validator.is_valid(doc))

    def test_external_packages_and_required_defaults(self):
        for field in ('paymentGateways', 'dataQuality', 'SLA'):
            with self.subTest(field=field):
                self.validator.validate(product(**{field: {'$ref': 'profiles.yaml'}}))
                profiles = {'default': {'$ref': 'basic.yaml'}}
                inline = profiles if field == 'paymentGateways' else {'declarative': profiles}
                self.validator.validate(product(**{field: inline}))
                del profiles['default']
                profiles['premium'] = {}
                self.assertFalse(self.validator.is_valid(product(**{field: inline})))
                self.assertFalse(self.validator.is_valid(product(**{field: {'$ref': 7}})))

    def test_strategy_sla_license_pricing_and_holder_fields(self):
        self.validator.validate(product(productStrategy={'contributesToKPI': {'name': 'Cost'}}))
        self.validator.validate(product(SLA={'declarative': {'default': {
            'dimensions': [{'description': {'en': 'Availability'}}]}}}))
        self.validator.validate(product(license={'en': {'scope': {'restrictions': 'a' * 512}}}))
        for fields in [
            {'SLA': {'declarative': {'default': 1}}},
            {'SLA': {'declarative': {'default': {'dimensions': []}}}},
            {'license': {'en': {'scope': {'permanent': 'sometimes'}}}},
            {'license': {'en': {'scope': {'rights': ['undeclared']}}}},
            {'pricingPlans': {'declarative': {'en': [{'access': {}}]}}},
            {'pricingPlans': {'declarative': {'en': [{'valueAddedTaxPercentage': 101}]}}},
            {'dataHolder': {'english': {}}},
            {'dataHolder': {'fi': {'legalName': 'Example', 'addressCountry': 'Finland'}}},
        ]:
            with self.subTest(fields=fields):
                self.assertFalse(self.validator.is_valid(product(**fields)))

    def test_contract_override_and_semantic_binding(self):
        inherited = {'hashType': 'SHA-256', 'checksum': 'a' * 64, 'buildURL': 'https://example.org/build'}
        override = {'$ref': './base.yaml', 'checksum': 'b' * 64}
        for profile in (override, {**inherited, 'checksum': override['checksum']}):
            self.validator.validate(product(contract={'default': profile}))
        for profile in ({'checksum': 'b' * 64}, {**inherited, 'checksum': 'a' * 63 + '\n'}):
            self.assertFalse(self.validator.is_valid(product(contract={'default': profile})))
        access = {'default': {'outputPortType': 'API', 'semantics': {'$ref': '#/product/details'}}}
        self.assertFalse(self.validator.is_valid(product(dataAccess=access)))

    def test_migration_of_referenced_contract_package(self):
        fixtures = ROOT / 'tests/fixtures/schema-conformance'
        doc = yaml.safe_load((fixtures / 'external-packages-product.yml').read_text())
        path = fixtures / doc['product']['contract']['$ref']
        profiles = yaml.safe_load(path.read_text())
        doc.update(version='4.3', schema=MINIMUM['schema'])
        self.validator.validate(doc)
        doc['product']['contract'] = profiles
        self.assertFalse(self.validator.is_valid(doc))
        for profile in profiles.values():
            profile['version'] = profile.pop('contractVersion')
            profile['url'] = profile.pop('contractURL')
        self.validator.validate(doc)

    def test_staged_examples_templates_and_schema_regeneration(self):
        with tempfile.TemporaryDirectory() as folder:
            staged = Path(folder)
            draft = staged / 'drafts/semantics'
            source = staged / 'source'
            shutil.copytree(DRAFT, draft)
            shutil.copytree(ROOT / 'source', source)
            subprocess.run([sys.executable, draft / 'build_schema.py'], check=True)
            subprocess.run([sys.executable, draft / 'prepare_site.py'], check=True)
            for name in ('odps.json', 'odps.yaml', 'assessment-report.json'):
                self.assertEqual((source / 'schema' / name).read_bytes(), (DRAFT / 'schema' / name).read_bytes())
            sections = ('details', 'strategy', 'datacontract', 'sla', 'qa', 'pricing', 'license',
                        'dataaccess', 'semantics', 'dataholder', 'gateways', 'extensions', 'helloworld', 'bareminimum')
            pages = [source / 'index.html.md', *(source / 'includes' / f'_{s}.md' for s in sections)]
            for page in pages:
                for snippet in re.findall(r'^```(?:yaml|yml)\s*\n(.*?)^```', page.read_text(), re.M | re.S):
                    for example in yaml.safe_load_all(snippet):
                        with self.subTest(page=page.name, example=snippet[:45]):
                            if 'schema' in example:
                                self.assertEqual(example['version'], '4.3')
                                self.assertEqual(example['schema'], MINIMUM['schema'])
                                self.validator.validate(example)
                            else:
                                self.validator.validate(product(**example.get('product', example)))
            materialize = runpy.run_path(str(ROOT / 'scripts/validate_spec_alignment.py'))['materialize_placeholder']
            for path in (source / 'examples/Templates').glob('*.yml'):
                with self.subTest(template=path.name):
                    doc = materialize(yaml.safe_load(path.read_text()))
                    self.assertEqual(doc['version'], '4.3')
                    self.validator.validate(doc)
