#!/usr/bin/env python3
"""Prepare the v4.3 RC site in a disposable checkout for Middleman."""
from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'source'
DRAFT = ROOT / 'drafts/semantics'
index = SOURCE / 'index.html.md'
text = index.read_text(encoding='utf-8')
text = text.replace('title: Open Data Product Specification 4.2 | Linux Foundation', 'title: Open Data Product Specification v4.3 RC | Linux Foundation')
text = text.replace('  - dataaccess\n', '  - dataaccess\n  - semantics\n', 1)
text = text.replace('  - migration\n', '  - migration43\n', 1)
text = text.replace('content: ODPS 4.2 is the final specification for interoperable, machine-readable data product metadata.', 'content: ODPS v4.3 RC adds Data Semantics and extends Contract profiles.')
text = text.replace('## Version 4.2\n\n> **Final release.** ODPS 4.2 defines the stable schemas, examples, migration guidance, and conformance fixtures for this version of the specification.', '## v4.3 RC\n\n> **Release candidate.** ODPS v4.3 RC adds Data Semantics and extends Contract profiles. [View the released 4.2 specification](https://opendataproducts.org/v4.2/).')
text = text.replace('https://opendataproducts.org/v4.2/schema/odps.yaml', 'schema/odps.yaml').replace('https://opendataproducts.org/v4.2/schema/odps.json', 'schema/odps.json')
text = text.replace('Machine-readable ODPS 4.2 schema definition', 'ODPS v4.3 RC schema definition')
text = text.replace('| Version source | <a href="https://github.com/Open-Data-Product-Initiative/v4.2">ODPS 4.2 on GitHub</a> | Authoritative source repository for ODPS 4.2 |', '| Release candidate source | <a href="https://github.com/Open-Data-Product-Initiative/v4.3RC">ODPS v4.3 RC on GitHub</a> | Source repository for the release candidate |')
text = text.replace('[Migration guide available](#odps-4-1-4-2-migration-guide) | Guidance for upgrading from ODPS 4.1 to 4.2', '[Migrate from 4.2 to 4.3](#odps-4-2-4-3-migration-guide) | Changes to product documents and external profiles')
text = text.replace('https://github.com/Open-Data-Product-Initiative/v4.2/issues', 'https://github.com/Open-Data-Product-Initiative/v4.3RC/issues')
text = text.replace('schema: schema/odps.yaml\nversion: "4.2"\nproduct:', 'schema: https://opendataproducts.org/v4.3RC/schema/odps.yaml\nversion: "4.3"\nproduct:\n  details:\n    en: {name: Orders, productID: orders, visibility: private, status: draft, type: dataset}')
text = text.replace('for example dev or 4.2', 'use "4.3" for this release candidate')
index.write_text(text, encoding='utf-8')
stylesheet = SOURCE / 'stylesheets/screen.css.scss'
stylesheet.write_text(stylesheet.read_text(encoding='utf-8') + '\n' + (DRAFT / 'site-overrides.scss').read_text(encoding='utf-8'), encoding='utf-8')
layout = SOURCE / 'layouts/layout.erb'
text = layout.read_text(encoding='utf-8').replace('Open Data Product Specification 4.2', 'Open Data Product Specification v4.3 RC').replace('ODPS 4.2 is the final specification for interoperable, machine-readable data product metadata.', 'ODPS v4.3 RC adds Data Semantics and extends Contract profiles.').replace('https://opendataproducts.org/v4.2"', 'https://opendataproducts.org/v4.3RC/"')
text = text.replace('https://opendataproducts.org/v4.2/<%= image_path("odps-4.2-og.png") %>', 'https://opendataproducts.org/v4.3RC/<%= image_path("logo-dps-2024.png") %>')
layout.write_text(text, encoding='utf-8')
semantics = (DRAFT / 'data-semantics.md').read_text(encoding='utf-8')
(SOURCE / 'includes/_semantics.md').write_text(semantics, encoding='utf-8')
contracts = (DRAFT / 'contracts.md').read_text(encoding='utf-8')
contracts = contracts.replace('(examples/', '(semantics-examples/')
(SOURCE / 'includes/_datacontract.md').write_text(contracts, encoding='utf-8')
shutil.copyfile(DRAFT / 'migration-4.2-to-4.3.md', SOURCE / 'includes/_migration43.md')
access = SOURCE / 'includes/_dataaccess.md'
access_text = access.read_text(encoding='utf-8').replace('Data Contract profile', 'Contract profile').replace('Data Contract object', 'Contract object')
access.write_text(access_text, encoding='utf-8')
for name in ('odps.json', 'odps.yaml', 'assessment-report.json'):
    shutil.copyfile(DRAFT / 'schema' / name, SOURCE / 'schema' / name)
shutil.copytree(DRAFT / 'examples', SOURCE / 'semantics-examples', dirs_exist_ok=True)

# Publish 4.3 versions of the inherited examples readers copy from the site.
def stage_product_example(path):
    text = path.read_text(encoding='utf-8')
    text = text.replace('/v4.2/schema/odps.', '/v4.3RC/schema/odps.')
    text = re.sub(r"""^version: (["'])4\.2\1$""", 'version: "4.3"', text, flags=re.MULTILINE)
    text = re.sub(r'^      contractVersion:', '      version:', text, flags=re.MULTILINE)
    text = re.sub(r'^      contractURL:', '      url:', text, flags=re.MULTILINE)
    text = text.replace('        - ODPS 4.2\n', '        - ODPS 4.3 RC\n')
    path.write_text(text, encoding='utf-8')


for section in ('details', 'strategy', 'helloworld', 'bareminimum'):
    stage_product_example(SOURCE / 'includes' / f'_{section}.md')
for template in (SOURCE / 'examples/Templates').glob('*.yml'):
    stage_product_example(template)
shutil.copytree(DRAFT / 'examples/contracts', SOURCE / 'examples/DataContract', dirs_exist_ok=True)
