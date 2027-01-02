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
matching_method = {'type': 'string', 'enum': ['exact', 'normalized-levenshtein', 'jaro-winkler', 'jaccard', 'mixed'], 'description': 'Algorithm used to match payload field labels to candidate vocabulary terms.'}
doc = closed({
    'method': matching_method,
    'format': {'type': 'string', 'enum': semantic_formats},
    'version': string,
    'description': string,
    'sources': {'type': 'array', 'items': string, 'minItems': 1, 'uniqueItems': True},
    'spec': string,
    '$ref': {**uri, 'description': 'Location of the annotation content.'},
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
score_descriptions = {
    'overallScore': (
        'Overall result across the stated assessment scope. 0 is the minimum (lowest overall result) '
        'and 100 is the maximum (highest overall result) under the stated calculation. Document the '
        'calculation in the report.'
    ),
    'coverage': (
        'Share of assessed fields described or mapped. 0 is the minimum (no coverage) and 100 is the '
        'maximum (full coverage) under the stated coverage calculation.'
    ),
    'mappingConfidence': (
        'Estimated confidence in the assessed mappings. 0 is the minimum (least confidence) and 100 is '
        'the maximum (greatest confidence) on the stated scale. Document how confidence was estimated '
        'in the report.'
    ),
    'semanticCompleteness': (
        'How fully the annotations supply the information needed to use the payload, such as '
        'measurement units. 0 is the minimum (none of the assessed information is supplied) and 100 is '
        'the maximum (all of it is supplied).'
    ),
    'consistency': (
        'Agreement among the assessed descriptions and sources. 0 is the minimum (least agreement) and '
        '100 is the maximum (full agreement) under the stated criteria.'
    ),
    'traceability': (
        'Availability of supporting evidence or provenance for the assessed mappings. 0 is the minimum '
        '(none of the mappings can be traced) and 100 is the maximum (all of them can be traced).'
    ),
}
assessment = closed({
    **{
        name: {'type': 'integer', 'minimum': 0, 'maximum': 100, 'description': description}
        for name, description in score_descriptions.items()
    },
    'structuralValidity': {'type': 'string', 'enum': ['valid', 'invalid', 'notEvaluated']},
    'summary': string,
    'assessedAt': {'type': 'string', 'format': 'date-time'},
})
assessment['description'] = (
    'Higher scores indicate more of the measured property. Omit an unmeasured score. '
    'Treat an absent score as unknown and preserve a measured zero.'
)
# SemVer 2.0.0 (https://semver.org/). Use ASCII digits and require the full string.
version_number = r'(?:0|[1-9][0-9]*)'
prerelease_id = rf'(?:{version_number}|[0-9]*[A-Za-z-][0-9A-Za-z-]*)'
semver = {
    'type': 'string',
    'pattern': (rf'^{version_number}\.{version_number}\.{version_number}'
                rf'(?:-{prerelease_id}(?:\.{prerelease_id})*)?'
                r'(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?(?![\s\S])'),
    'description': 'Version of this payload annotation according to Semantic Versioning 2.0.0.',
    'examples': ['1.0.0', '2.1.0-rc.1+build.7'],
}
payload_document = closed({
    **doc['properties'],
    'schema': {
        **uri,
        'description': ('Validation rules for the annotation content supplied by spec or $ref, '
                        'such as a JSON Schema or SHACL shapes. Resolve relative references against '
                        'the document containing the payload profile. Omission means no annotation schema declared.'),
        'examples': ['./schemas/account-context.schema.json'],
    },
    'version': semver,
    'assessment': {'oneOf': [ref('SemanticAssessment'), ref('SemanticReference')]},
})
payload_document['anyOf'] = [{'required': ['format']}, {'required': ['$ref']}]
payload_document['not'] = {'required': ['spec', '$ref']}
legacy_wrapper = closed({'artifact': ref('SemanticProfile'), 'artifactVersion': string, 'assessment': ref('SemanticAssessment'), 'report': ref('SemanticReference'), 'method': matching_method}, ['artifact'])
profiles = {'type': 'object', 'properties': {'default': ref('PayloadSemanticProfile')}, 'required': ['default'], 'additionalProperties': ref('PayloadSemanticProfile'), 'minProperties': 1}
semantics = closed({'generatedAt': {'type': 'string', 'format': 'date-time'}, 'sources': {'type': 'array', 'minItems': 1, 'uniqueItems': True, 'items': source}, 'payloads': profiles}, ['payloads'])
profile_definitions = {
    'SemanticReference': reference,
    'SemanticDocument': doc,
    'SemanticProfile': {'oneOf': [ref('SemanticDocument'), ref('SemanticReference')]},
    'SemanticAssessment': assessment,
    'PayloadSemanticDocument': payload_document,
    'LegacyAssessedPayloadProfile': {**legacy_wrapper, 'deprecated': True, 'description': 'Earlier RC wrapper. For new profiles, put annotation and assessment fields on the payload profile itself.'},
    'PayloadSemanticProfile': {'oneOf': [ref('PayloadSemanticDocument'), ref('LegacyAssessedPayloadProfile')]},
}
base['$defs'].update(profile_definitions)
base['$defs'].update({'SemanticObject': semantics, 'Semantics': {'oneOf': [ref('SemanticObject'), ref('SemanticReference')]}})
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
base['$defs']['DataAccessItem']['properties']['semantics'] = {
    'type': 'string', 'format': 'uri-reference',
    'pattern': r"^#/product/semantics/payloads/(?:[A-Za-z0-9._!$&'()*+,;=:@?-]|~[01]|%[0-9A-Fa-f]{2})+(?![\s\S])",
    'description': 'JSON Pointer fragment identifying one payload profile in the resolved product.',
    'examples': ['#/product/semantics/payloads/default', '#/product/semantics/payloads/transactions'],
}
(HERE / 'schema/odps.json').write_text(json.dumps(base, indent=4, ensure_ascii=False) + '\n')
(HERE / 'schema/odps.yaml').write_text('# Generated by drafts/semantics/build_schema.py; do not edit.\n' + yaml.safe_dump(base, allow_unicode=True, sort_keys=False, width=120))

# These entry points can be used offline on a referenced file without its product.
for filename, title, root_schema in (
    ('payload-profile.json', 'ODPS 4.3 RC payload profile', ref('PayloadSemanticProfile')),
    ('semantics.json', 'ODPS 4.3 RC Semantics object', semantics),
):
    schema = {'$schema': base['$schema'], 'title': title, **root_schema, '$defs': profile_definitions}
    (HERE / 'schema' / filename).write_text(json.dumps(schema, indent=2, ensure_ascii=False) + '\n')
