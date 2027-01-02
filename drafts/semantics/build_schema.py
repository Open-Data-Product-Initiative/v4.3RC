#!/usr/bin/env python3
"""Derive the v4.3 RC schema from the frozen 4.2 schema."""
import json
from pathlib import Path
import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
base = json.loads((ROOT / 'source/schema/odps.json').read_text())
base['title'] = 'ODPS v4.3 RC'
base['description'] = 'Release candidate schema for ODPS v4.3, based on ODPS 4.2.'
ref = lambda name: {'$ref': '#/$defs/' + name}
string = {'type': 'string', 'minLength': 1}
uri = {'type': 'string', 'format': 'uri-reference', 'minLength': 1}
closed = lambda properties, required=(): {'type': 'object', 'properties': properties, 'required': list(required), 'additionalProperties': False}
reference = closed({'$ref': uri}, ['$ref'])
semantic_formats = ['text/turtle', 'application/rdf+xml', 'application/ld+json', 'application/n-triples', 'application/trig', 'application/n-quads', 'application/json', 'application/yaml']
doc = closed({
    'format': {'type': 'string', 'enum': semantic_formats},
    'version': string,
    'description': string,
    'sources': {'type': 'array', 'items': string, 'minItems': 1, 'uniqueItems': True},
    'spec': string,
    '$ref': {**uri, 'description': 'Location of the annotation content in the declared format.'},
}, ['format'])
doc['not'] = {'required': ['spec', '$ref']}
source = closed({
    'name': string,
    'id': string,
    'type': {
        'type': 'string',
        'description': 'Role of the source system.',
        'enum': ['vocabulary-service', 'semantic-repository'],
    },
    'url': uri,
    'apiURL': uri,
    'description': string,
}, ['name', 'url'])
score = {'type': 'integer', 'minimum': 0, 'maximum': 100}
matching_method = {'type': 'string', 'enum': ['exact', 'normalized-levenshtein', 'jaro-winkler', 'jaccard', 'mixed'], 'description': 'Candidate matching method used for this assessment.'}
assessment = closed({**{name: score for name in ('overallScore', 'coverage', 'mappingConfidence', 'semanticCompleteness', 'consistency', 'traceability')}, 'structuralValidity': {'type': 'string', 'enum': ['valid', 'invalid', 'notEvaluated']}, 'summary': string, 'method': matching_method, 'assessedAt': {'type': 'string', 'format': 'date-time'}})
payload_wrapper = closed({'artifact': ref('SemanticProfile'), 'artifactVersion': string, 'assessment': ref('SemanticAssessment'), 'report': ref('SemanticReference'), 'confidenceMethod': matching_method}, ['artifact'])
profiles = {'type': 'object', 'properties': {'default': ref('PayloadSemanticProfile')}, 'required': ['default'], 'additionalProperties': ref('PayloadSemanticProfile'), 'minProperties': 1}
semantics = closed({'generatedAt': {'type': 'string', 'format': 'date-time'}, 'sources': {'type': 'array', 'minItems': 1, 'uniqueItems': True, 'items': source}, 'payloads': profiles}, ['payloads'])
binding = closed({'operationId': string, 'status': {'type': 'string', 'pattern': '^(?:[1-5][0-9][0-9]|default)$'}, 'mediaType': string, 'semantics': ref('SemanticAccessReference')}, ['operationId', 'semantics'])
bindings = closed({'bindings': {'type': 'array', 'minItems': 1, 'items': binding}}, ['bindings'])
profile_definitions = {
    'SemanticReference': reference,
    'SemanticDocument': doc,
    'SemanticProfile': {'oneOf': [ref('SemanticDocument'), ref('SemanticReference')]},
    'SemanticAssessment': assessment,
    'PayloadSemanticProfile': {'oneOf': [ref('SemanticProfile'), payload_wrapper]},
}
base['$defs'].update(profile_definitions)
base['$defs'].update({'SemanticObject': semantics, 'Semantics': {'oneOf': [ref('SemanticObject'), ref('SemanticReference')]}, 'SemanticAccessReference': reference, 'SemanticAccessBinding': {'oneOf': [ref('SemanticAccessReference'), bindings]}})
# Contract scopes and FLUID extend the existing 4.2 Contract profile.
contract = base['$defs']['Contract']
contract['description'] = 'A contract profile, provided by reference, URL or inline content.'
contract['properties']['id']['description'] = 'Identifier of the contract instance.'
contract['properties']['type']['description'] = 'Specification used to describe the contract.'
contract['properties']['type']['enum'] = ['ODCS', 'DCS', 'FLUID']
contract['properties']['scope'] = {'type': 'string', 'enum': ['data', 'product'], 'description': 'Primary focus of the contract in this product: data or product. An omitted scope is unspecified.'}
contract['properties']['version'] = {'type': 'string', 'description': 'Version of the contract specification named by type, not the version of the contract instance.'}
contract['properties'].pop('contractVersion')
contract['properties'].pop('contractURL')
contract['properties']['url'] = {'type': 'string', 'format': 'uri', 'description': 'URL identifying the contract document or its entry in a contract management system.'}
contract['properties']['spec']['description'] = 'Inline contract content, according to the specification named by type.'
# Optional build reference and integrity metadata identify a build artifact.
contract['properties']['buildURL'] = {'type': 'string', 'format': 'uri', 'description': 'URL of a build artifact associated with this contract.'}
contract['properties']['hashType'] = {'type': 'string', 'enum': ['SHA-256', 'SHA-384', 'SHA-512'], 'description': 'Hash algorithm used for the bytes of the build artifact at buildURL.'}
contract['properties']['checksum'] = {'type': 'string', 'pattern': '^[0-9a-fA-F]+$', 'description': 'Full hexadecimal digest of the build artifact at buildURL.'}
contract['dependentRequired'] = {'hashType': ['checksum', 'buildURL'], 'checksum': ['hashType', 'buildURL']}
contract['allOf'] = [
    {'if': {'properties': {'hashType': {'const': algorithm}}, 'required': ['hashType']},
     'then': {'properties': {'checksum': {'minLength': length, 'maxLength': length}}}}
    for algorithm, length in [('SHA-256', 64), ('SHA-384', 96), ('SHA-512', 128)]
]

base['$defs']['DataAccessItem']['properties']['contract']['description'] = 'Optional reference to a named contract profile associated with this access interface.'
base['$defs']['ContractReference']['description'] = 'Reference from a Data Access profile to a named contract profile.'
base['properties']['version']['examples'] = ['4.3']
base['properties']['product']['properties']['semantics'] = ref('Semantics')
base['$defs']['DataAccessItem']['properties']['semantics'] = ref('SemanticAccessBinding')
(HERE / 'schema/odps.json').write_text(json.dumps(base, indent=4, ensure_ascii=False) + '\n')
(HERE / 'schema/odps.yaml').write_text('# Generated by drafts/semantics/build_schema.py; do not edit.\n' + yaml.safe_dump(base, allow_unicode=True, sort_keys=False, width=120))

# These entry points can be used offline on a referenced file without its product.
for filename, title, root_schema in (
    ('payload-profile.json', 'ODPS 4.3 RC payload profile', ref('PayloadSemanticProfile')),
    ('semantics.json', 'ODPS 4.3 RC payload semantics collection', semantics),
):
    schema = {'$schema': base['$schema'], 'title': title, **root_schema, '$defs': profile_definitions}
    (HERE / 'schema' / filename).write_text(json.dumps(schema, indent=2, ensure_ascii=False) + '\n')
