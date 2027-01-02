#!/usr/bin/env python3
"""Validate the development envelope and local semantics references without network access."""
import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit
import yaml
from jsonschema import Draft202012Validator, FormatChecker, SchemaError
from jsonschema.validators import validator_for
from referencing import Registry
from referencing.exceptions import NoSuchAnchor, PointerToNowhere, Unresolvable
from referencing.jsonschema import DRAFT202012

HERE = Path(__file__).resolve().parent
SCHEMA = json.loads((HERE / 'schema/odps.json').read_text())
FORMAT_CHECKER = FormatChecker()


@FORMAT_CHECKER.checks('uri-reference')
def valid_uri_reference(value):
    if not isinstance(value, str) or re.search(r'[\s\x00-\x1f\x7f]|%(?![0-9A-Fa-f]{2})', value):
        return False
    try:
        parsed = urlsplit(value)
        _ = parsed.hostname
        return True
    except ValueError:
        return False


def pointer(value, fragment):
    if not fragment:
        return value
    if not fragment.startswith('/'):
        raise ValueError('fragment must be a JSON Pointer')
    for part in fragment[1:].split('/'):
        if '~' in part and re.search(r'~(?![01])', part):
            raise ValueError('invalid JSON Pointer escape')
        part = part.replace('~1', '/').replace('~0', '~')
        value = value[int(part)] if isinstance(value, list) else value[part]
    return value


def check(path):
    errors, unchecked = [], []
    path = path.resolve()
    def load(p):
        return yaml.safe_load(p.read_text(encoding='utf-8'))
    try:
        root = load(path)
    except (OSError, ValueError, yaml.YAMLError) as exc:
        return [f'cannot read product: {exc}'], []
    def shape(value, name=None):
        schema = SCHEMA if name is None else {'$schema': SCHEMA['$schema'], '$defs': SCHEMA['$defs'], '$ref': '#/$defs/' + name}
        for e in Draft202012Validator(schema, format_checker=FORMAT_CHECKER).iter_errors(value):
            errors.append(f"schema {name or 'product'} /{'/'.join(map(str, e.absolute_path))}: {e.message}")
    shape(root)
    if errors:
        return errors, unchecked
    def resolve(value, base, document, stack=(), allow_artifact=False, annotation_format=None):
        while isinstance(value, dict) and set(value) == {'$ref'}:
            ref = value['$ref']
            parsed = urlsplit(ref)
            if parsed.scheme or parsed.netloc:
                unchecked.append(f'remote reference not checked: {ref}')
                return None, base, document
            target = (base.parent / unquote(parsed.path)).resolve() if parsed.path else base
            marker = (str(target), parsed.fragment)
            if marker in stack:
                errors.append(f'reference cycle: {ref}')
                return None, base, document
            if annotation_format or (allow_artifact and parsed.path and target.suffix.lower() not in ('.yaml', '.yml', '.json')):
                fmt = annotation_format or {'.ttl': 'text/turtle', '.jsonld': 'application/ld+json'}.get(target.suffix.lower())
                if parsed.fragment and not annotation_format:
                    errors.append(f'semantic artifact reference cannot have a fragment: {ref}')
                    return None, base, document
                try:
                    content = target.read_text(encoding='utf-8')
                    if parsed.fragment:
                        if fmt not in ('application/json', 'application/ld+json', 'application/yaml'):
                            unchecked.append(f'annotation fragment not checked for {fmt}: {ref}')
                            return None, base, document
                        data = document
                        if parsed.path:
                            data = yaml.safe_load(content) if fmt == 'application/yaml' else json.loads(content)
                        selected = pointer(data, unquote(parsed.fragment))
                        content = yaml.safe_dump(selected) if fmt == 'application/yaml' else json.dumps(selected)
                except (OSError, ValueError, KeyError, IndexError, TypeError, yaml.YAMLError) as exc:
                    errors.append(f'cannot read semantic artifact {ref}: {exc}')
                    return None, base, document
                return ('semantic-artifact', content, fmt, ref), target, document
            try:
                target_doc = document if target == base else load(target)
                value = pointer(target_doc, unquote(parsed.fragment))
                if allow_artifact and parsed.path and target.suffix.lower() in ('.yaml', '.yml', '.json'):
                    is_profile = isinstance(value, dict) and (
                        (('format' in value or '$ref' in value)
                         and value.keys() <= SCHEMA['$defs']['PayloadSemanticDocument']['properties'].keys())
                        or ('artifact' in value
                            and value.keys() <= SCHEMA['$defs']['LegacyAssessedPayloadProfile']['properties'].keys())
                    )
                    if not is_profile:
                        unchecked.append(f'cannot determine whether {ref} is a semantic document or ODPS profile; content not checked')
                        return None, target, target_doc
            except (OSError, ValueError, KeyError, IndexError, TypeError, yaml.YAMLError) as exc:
                errors.append(f'cannot resolve {ref}: {exc}')
                return None, base, document
            base, document, stack = target, target_doc, stack + (marker,)
        return value, base, document
    product = root.get('product', {})
    selected_profiles = {}
    if 'dataAccess' in product:
        access, access_base, access_doc = resolve(product['dataAccess'], path, root)
        if access is not None:
            shape(access, 'DataAccess')
            if errors:
                return errors, unchecked
            for name, entry in access.items():
                item, _, _ = resolve(entry, access_base, access_doc)
                if item is not None:
                    shape(item, 'DataAccessItem')
                    if isinstance(item, dict) and isinstance(item.get('semantics'), str):
                        selected_profiles[name] = item['semantics']
    if 'semantics' not in product:
        for name in selected_profiles:
            errors.append(f'dataAccess.{name}.semantics requires product.semantics.payloads')
        return errors, unchecked
    sem, sem_base, sem_doc = resolve(product['semantics'], path, root)
    if sem is None:
        return errors, unchecked
    shape(sem, 'SemanticObject')
    if errors:
        return errors, unchecked
    entries = sem.get('sources', [])
    sources = {entry.get('id', entry['name']) for entry in entries}
    if len(sources) != len(entries):
        errors.append('duplicate semantic source reference')
    profiles = sem['payloads']
    for name, selected in selected_profiles.items():
        try:
            fragment = unquote(selected[1:], errors='strict')
            if fragment.count('/') != 4:
                raise ValueError('expected a path to one payload profile')
            pointer({'product': {'semantics': sem}}, fragment)
        except (ValueError, KeyError) as exc:
            errors.append(f'dataAccess.{name}.semantics: invalid payload profile path {selected!r}: {exc}')
    def parse_content(content, fmt, label):
        if fmt != "text/turtle":
            unchecked.append(f"{label}: content parsing not performed ({fmt})")
            return
        try:
            import rdflib
        except ImportError:
            unchecked.append(f"{label}: Turtle parser unavailable")
            return
        try:
            rdflib.Graph().parse(data=content, format="turtle")
        except Exception as exc:
            errors.append(f"{label}: invalid Turtle: {exc}")

    def check_annotation(content, fmt, profile, base, label):
        ref = profile.get('schema')
        if ref is None:
            parse_content(content, fmt, label)
            return
        if fmt == 'text/turtle':
            parse_content(content, fmt, label)
        parsed = urlsplit(ref)
        if parsed.scheme or parsed.netloc or parsed.query:
            unchecked.append(f'{label}: annotation schema not checked offline: {ref}')
            return
        target = (base.parent / unquote(parsed.path)).resolve() if parsed.path else base
        if not target.is_file():
            errors.append(f'{label}: annotation schema file not found: {ref}')
            return
        if target.suffix.lower() not in ('.json', '.yaml', '.yml'):
            unchecked.append(f'{label}: annotation schema requires an external validator: {ref}')
            return
        if fmt not in ('application/json', 'application/ld+json', 'application/yaml'):
            unchecked.append(f'{label}: annotation media type not checked with JSON Schema: {fmt}')
            return
        try:
            schema = load(target)
            # Resolve fragments within this document, without fetching external dependencies.
            resource = DRAFT202012.create_resource(schema)
            registry = Registry().with_resource(target.as_uri(), resource)
            uri = target.as_uri() + ('#' + parsed.fragment if parsed.fragment else '')
            selected = registry.resolver().lookup(uri).contents
            if not isinstance(selected, (dict, bool)):
                raise ValueError('expected a JSON Schema object or boolean')
            dialect = Draft202012Validator
            if isinstance(selected, dict) and '$schema' in selected:
                dialect = validator_for(selected, default=None)
                if dialect is None:
                    unchecked.append(f'{label}: unsupported annotation schema dialect: {ref}')
                    return
            dialect.check_schema(selected)
            instance = yaml.safe_load(content) if fmt == 'application/yaml' else json.loads(content)
            rule = dialect({'$ref': uri}, format_checker=FORMAT_CHECKER, registry=registry)
            for issue in rule.iter_errors(instance):
                errors.append(f'{label}: annotation at {issue.json_path} fails {ref}: {issue.message}')
        except (NoSuchAnchor, PointerToNowhere) as exc:
            errors.append(f'{label}: invalid annotation schema fragment: {exc}')
        except Unresolvable as exc:
            unchecked.append(f'{label}: annotation schema dependency not resolved offline: {exc}')
        except (OSError, ValueError, KeyError, IndexError, TypeError, SchemaError, yaml.YAMLError) as exc:
            errors.append(f'{label}: cannot validate annotation against {ref}: {exc}')

    def document(value, base, container, label, payload=False):
        value, base, container = resolve(value, base, container, allow_artifact=True)
        if value is None:
            return
        if isinstance(value, tuple) and value[0] == 'semantic-artifact':
            unchecked.append(f'{label}: no annotation schema declared')
            parse_content(value[1], value[2] or 'unknown', label)
            return
        if payload and isinstance(value, dict) and 'artifact' in value:
            previous_errors = len(errors)
            shape(value, 'PayloadSemanticProfile')
            if len(errors) == previous_errors:
                if 'report' in value:
                    unchecked.append(f'{label}: assessment report not checked')
                artifact = value['artifact']
                if (isinstance(artifact, dict) and 'version' in artifact
                        and 'artifactVersion' in value and artifact['version'] != value['artifactVersion']):
                    errors.append(f'{label}: artifactVersion does not match inline artifact version')
                document(value['artifact'], base, container, label)
            return
        previous_errors = len(errors)
        shape(value, 'PayloadSemanticDocument' if payload else 'SemanticDocument')
        if len(errors) != previous_errors or not isinstance(value, dict):
            return
        if 'schema' not in value:
            unchecked.append(f'{label}: no annotation schema declared')
        if '$ref' in value.get('assessment', {}):
            unchecked.append(f'{label}: assessment report not checked')
        for source in value.get('sources', []):
            if source not in sources:
                errors.append(f'{label}: unknown source {source}')
        if 'spec' in value:
            check_annotation(value['spec'], value['format'], value, base, label)
        elif '$ref' in value:
            annotation, annotation_path, _ = resolve({'$ref': value['$ref']}, base, container, annotation_format=value.get('format', 'unspecified format'))
            if annotation is not None:
                fmt = annotation[2]
                if fmt == 'unspecified format':
                    fmt = {'.json': 'application/json', '.jsonld': 'application/ld+json',
                           '.yaml': 'application/yaml', '.yml': 'application/yaml'}.get(annotation_path.suffix.lower(), fmt)
                check_annotation(annotation[1], fmt, value, base, label)
        else:
            unchecked.append(f'{label}: semantic content not provided')
    for name, value in profiles.items():
        document(value, sem_base, sem_doc, f'payload {name}', payload=True)
    return errors, unchecked


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('product', type=Path)
    args = parser.parse_args()
    errors, unchecked = check(args.product)
    for message in errors:
        print('ERROR:', message)
    for message in unchecked:
        print('NOT CHECKED:', message)
    print('INVALID' if errors else ('ENVELOPE VALID; CHECKS INCOMPLETE' if unchecked else 'VALID'))
    return 1 if errors else 0

if __name__ == '__main__':
    sys.exit(main())
