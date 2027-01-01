"""Apply published product constraints to the schema derived from ODPS 4.2."""


def apply_product_constraints(schema):
    definitions = schema['$defs']
    product = schema['properties']['product']
    fields = product['properties']
    language = '^[a-z]{2}$'
    country = {'type': 'string', 'pattern': '^[A-Z]{2}$'}
    reference = {'$ref': '#/$defs/StandaloneReference'}

    product.update(required=['details'], patternProperties={'^x-': {}}, additionalProperties=False)
    details = fields['details']
    details.update(minProperties=1, additionalProperties=False)
    identity = details['patternProperties'][language]['properties']
    for name in ('name', 'productID'):
        identity[name]['maxLength'] = 256
    identity['visibility']['enum'].remove('internal')
    identity['recommendedDataProducts']['items']['format'] = 'uri'
    # The attribute table uses one string, and existing templates supply a list.
    identity['outputFileFormats'].update(type=['string', 'array'], items={'type': 'string'})

    definitions['DataHolder']['additionalProperties'] = False
    holder = definitions['DataHolderDetails']['properties']
    holder['addressCountry'].update(country)
    holder['telephone']['pattern'] = r'^\+[1-9][0-9]{1,14}$'

    strategy = definitions['ProductStrategy']
    strategy['required'] = ['contributesToKPI']
    definitions['KPI']['required'] = ['name']
    del strategy['properties']['productKPIs']['items']['required']

    # The license is localized, just like the published license examples.
    license_fields = definitions['License']['properties']['scope']['properties']
    license_fields['restrictions']['maxLength'] = 512
    license_fields['geographicalArea'] = {'oneOf': [country, {'type': 'array', 'items': country}]}
    fields['license'] = {'oneOf': [reference, {
        'type': 'object', 'minProperties': 1, 'additionalProperties': False,
        'patternProperties': {language: {'$ref': '#/$defs/License'}},
    }]}

    for field, group, profile in [('SLA', 'Sla', 'SlaDefinition'), ('dataQuality', 'DataQuality', 'DQDefinition')]:
        config = definitions[group]
        config['required'] = ['declarative']
        config['not'] = {'required': ['$ref']}
        profiles = config['properties']['declarative']
        profiles['required'] = ['default']
        profiles['additionalProperties'] = {
            'oneOf': [reference, {'$ref': f'#/$defs/{profile}'}],
        }
        definitions[profile].setdefault('allOf', []).append({'not': {'required': ['$ref']}})
        fields[field] = {'oneOf': [reference, {'$ref': f'#/$defs/{group}'}]}

    sla = definitions['SlaDefinition']
    sla['type'] = 'object'
    sla['properties']['dimensions']['minItems'] = 1
    sla['properties']['spec']['type'] = ['object', 'array', 'string']
    definitions['SLADimension']['properties']['description'] = {
        'oneOf': [{'type': 'string'}, {'$ref': '#/$defs/Languages'}],
    }

    gateways = definitions['PaymentGateway']
    gateways['required'] = ['default']
    gateways['not'] = {'required': ['$ref']}
    gateways['additionalProperties'] = {'oneOf': [reference, {'$ref': '#/$defs/PaymentGateways'}]}
    definitions['PaymentGateways']['not'] = {'required': ['$ref']}
    fields['paymentGateways'] = {'oneOf': [reference, {'$ref': '#/$defs/PaymentGateway'}]}

    pricing = definitions['PricingPlan']['properties']
    pricing['valueAddedTaxPercentage'].update(minimum=0, maximum=100)
    for name, path in [('access', 'dataAccess'), ('paymentGateway', 'paymentGateways'),
                       ('SLA', 'SLA/declarative'), ('dataQuality', 'dataQuality/declarative')]:
        pricing[name].update(reference)
        pricing[name]['properties'] = {'$ref': {'pattern': f'^#/product/{path}/(?:[^/~]|~[01])+$'}}
