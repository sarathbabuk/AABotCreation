"""Inspect Automation Anywhere exports and build an experimental comment bot."""
import argparse
import collections
import copy
import json
import os
import pathlib
import uuid
import zipfile


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def local_path(root, path):
    parts = path.replace('\\', '/').split('/')
    if any(p in ('', '.', '..') or ':' in p for p in parts):
        raise ValueError(f'Invalid manifest path: {path!r}')
    path = root.joinpath(*parts).absolute()
    if os.name == 'nt':
        text = str(path)
        if text.startswith('\\\\'):
            return pathlib.Path('\\\\?\\UNC\\' + text[2:])
        return pathlib.Path('\\\\?\\' + text)
    return path


def walk_nodes(nodes):
    for node in nodes:
        yield node
        yield from walk_nodes(node.get('children', []))
        yield from walk_nodes(node.get('branches', []))


def catalog(root):
    manifest = read_json(root / 'manifest.json')
    actions = collections.Counter()
    errors = []
    nodes = variables = bots = 0
    for entry in manifest['files']:
        path = local_path(root, entry['path'])
        if not path.is_file():
            errors.append(f"Missing file: {entry['path']}")
            continue
        if entry['contentType'] != 'application/vnd.aa.taskbot':
            continue
        try:
            bot = read_json(path)
            bots += 1
            variables += len(bot['variables'])
            for node in walk_nodes(bot['nodes']):
                actions[(node.get('packageName', ''), node.get('commandName', ''))] += 1
                nodes += 1
        except (OSError, ValueError, KeyError, TypeError) as exc:
            errors.append(f"Cannot parse {entry['path']}: {exc}")
    for package in manifest['packages']:
        if not local_path(root, package['path']).is_file():
            errors.append(f"Missing package: {package['path']}")
    return {'manifest_files': len(manifest['files']), 'manifest_packages': len(manifest['packages']),
            'parsed_bots': bots, 'recursive_nodes': nodes, 'variables': variables,
            'actions': [{'package': p, 'action': a, 'count': n} for (p, a), n in actions.most_common()],
            'errors': errors}


def generate(root, spec, output):
    name = spec.get('name', '')
    comments = spec.get('comments')
    if not name or len(name) > 80 or any(c not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-' for c in name):
        raise ValueError('name must contain 1-80 ASCII letters, digits, underscores or hyphens')
    if not isinstance(comments, list) or not comments or not all(isinstance(x, str) and x for x in comments):
        raise ValueError('comments must be a nonempty list of nonempty strings')
    m = read_json(root / 'manifest.json')
    # Derive node, metadata, and package version from an actual exported bot.
    for entry in m['files']:
        if entry['contentType'] != 'application/vnd.aa.taskbot':
            continue
        bot = read_json(local_path(root, entry['path']))
        node = next((n for n in walk_nodes(bot['nodes']) if n.get('packageName') == 'Comment' and n.get('commandName') == 'Comment' and len(n.get('attributes', [])) == 1 and n['attributes'][0].get('name') == 'comment' and n['attributes'][0].get('value', {}).get('type') == 'STRING' and 'string' in n['attributes'][0]['value']), None)
        package = next((p for p in bot['packages'] if p['name'] == 'Comment'), None)
        if node and package:
            break
    else:
        raise ValueError('No usable Comment example found')
    pkg = next(p for p in m['packages'] if p['name'] == package['name'] and p['version'] == package['version'])
    target = 'Automation Anywhere\\Bots\\CodexPrototype\\' + name
    bot_out = {'triggers': [], 'nodes': [], 'variables': [], 'packages': [package], 'properties': bot['properties'], 'workItemTemplateName': None}
    for comment in comments:
        n = copy.deepcopy(node)
        n['uid'] = str(uuid.uuid4())
        n['attributes'][0]['value']['string'] = comment
        bot_out['nodes'].append(n)
    file_entry = copy.deepcopy(entry)
    file_entry.update(path=target, newPath=None, manualDependencies=[], scannedDependencies=[], manualDependenciesNewPaths=[], scannedDependenciesNewPaths=[], description='', author='', excluded=False)
    result_manifest = {'files': [file_entry], 'packages': [pkg], 'globalValues': []}
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        raise FileExistsError(f'Refusing to overwrite {output}')
    with zipfile.ZipFile(output, 'x', compression=zipfile.ZIP_DEFLATED, allowZip64=True) as z:
        z.writestr('manifest.json', json.dumps(result_manifest, ensure_ascii=False, separators=(',', ':')))
        z.writestr(target.replace('\\', '/'), json.dumps(bot_out, ensure_ascii=False, separators=(',', ':')))
        z.write(local_path(root, pkg['path']), pkg['path'].replace('\\', '/'))
    return target


def validate_zip(path):
    errors = []
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        if len(names) != len(set(names)):
            errors.append('Duplicate archive entries')
        bad = z.testzip()
        if bad:
            errors.append(f'Corrupt archive entry: {bad}')
        m = json.loads(z.read('manifest.json'))
        for entry in m['files']:
            name = entry['path'].replace('\\', '/')
            if name not in names:
                errors.append(f'Missing bot/file: {name}')
                continue
            if entry['contentType'] == 'application/vnd.aa.taskbot':
                b = json.loads(z.read(name))
                for key in ('triggers', 'nodes', 'variables', 'packages', 'properties'):
                    if key not in b:
                        errors.append(f'Missing {key} in {name}')
                declared = {(p['name'], p['version']) for p in m['packages']}
                for p in b.get('packages', []):
                    if (p['name'], p['version']) not in declared:
                        errors.append(f"Package not in manifest: {p['name']} {p['version']}")
        for p in m['packages']:
            if p['path'].replace('\\', '/') not in names:
                errors.append(f"Missing package: {p['path']}")
    return errors


def generate_runtime(root, output, name='CodexRuntimeProof', message_text='Automation Anywhere generated bot ran successfully.'):
    if not name or len(name) > 80 or any(c not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-' for c in name):
        raise ValueError('name must contain 1-80 ASCII letters, digits, underscores or hyphens')
    if not isinstance(message_text, str) or not message_text or len(message_text) > 1000:
        raise ValueError('message must contain 1-1000 characters')
    m = read_json(root / 'manifest.json')
    samples = {}
    for entry in m['files']:
        if entry['contentType'] != 'application/vnd.aa.taskbot':
            continue
        bot = read_json(local_path(root, entry['path']))
        for n in walk_nodes(bot['nodes']):
            key = (n.get('packageName'), n.get('commandName'))
            if key == ('String', 'assign') and key not in samples:
                attrs = n.get('attributes', [])
                variable = next((v for v in bot['variables'] if v.get('name') == n.get('returnTo', {}).get('variableName') and v.get('type') == 'STRING'), None)
                if variable and len(attrs) == 1 and attrs[0].get('name') == 'sourceString' and 'string' in attrs[0].get('value', {}):
                    samples[key] = (copy.deepcopy(n), copy.deepcopy(variable), bot)
            if key == ('MessageBox', 'messageBox') and key not in samples:
                attrs = {a['name']: a for a in n.get('attributes', [])}
                if all(x in attrs for x in ('title', 'content', 'scrollLines', 'closeMsgBox', 'timeOut')) and 'expression' in attrs['content'].get('value', {}):
                    samples[key] = (copy.deepcopy(n), None, bot)
        if len(samples) == 2:
            break
    if len(samples) != 2:
        raise ValueError('Could not find required String and MessageBox examples')
    assign, variable, source = samples[('String', 'assign')]
    message, _, message_source = samples[('MessageBox', 'messageBox')]
    variable.update(name='sProofMessage', description='', input=False, output=False)
    variable['defaultValue'] = {'type': 'STRING', 'string': ''}
    assign['uid'] = str(uuid.uuid4())
    assign['attributes'][0]['value'] = {'type': 'STRING', 'string': message_text}
    assign['returnTo']['variableName'] = 'sProofMessage'
    message['uid'] = str(uuid.uuid4())
    attrs = {a['name']: a for a in message['attributes']}
    attrs['title']['value'] = {'type': 'STRING', 'string': 'Codex runtime proof'}
    attrs['content']['value'] = {'type': 'STRING', 'expression': '$sProofMessage$'}
    attrs['timeOut']['value'] = {'type': 'NUMBER', 'number': '10'}
    packages = [next(copy.deepcopy(p) for p in b['packages'] if p['name'] == name) for b, name in ((source, 'String'), (message_source, 'MessageBox'))]
    manifest_packages = [next(p for p in m['packages'] if p['name'] == x['name'] and p['version'] == x['version']) for x in packages]
    target = 'Automation Anywhere\\Bots\\CodexPrototype\\' + name
    template = next(e for e in m['files'] if e['contentType'] == 'application/vnd.aa.taskbot')
    file_entry = copy.deepcopy(template)
    file_entry.update(path=target, newPath=None, manualDependencies=[], scannedDependencies=[], manualDependenciesNewPaths=[], scannedDependenciesNewPaths=[], description='', author='', excluded=False)
    bot_out = {'triggers': [], 'nodes': [assign, message], 'variables': [variable], 'packages': packages, 'properties': source['properties'], 'workItemTemplateName': None}
    if isinstance(output, pathlib.Path):
        if output.exists():
            raise FileExistsError(f'Refusing to overwrite {output}')
        output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, 'x', compression=zipfile.ZIP_DEFLATED, allowZip64=True) as z:
        z.writestr('manifest.json', json.dumps({'files': [file_entry], 'packages': manifest_packages, 'globalValues': []}, separators=(',', ':')))
        z.writestr(target.replace('\\', '/'), json.dumps(bot_out, separators=(',', ':')))
        for p in manifest_packages:
            z.write(local_path(root, p['path']), p['path'].replace('\\', '/'))
    return target


def generate_copy(root, output, name, source_path, destination_path):
    if not isinstance(name, str) or not name or len(name) > 80 or any(c not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-' for c in name):
        raise ValueError('Invalid bot name')
    for path in (source_path, destination_path):
        if not isinstance(path, str) or not path.strip() or len(path) > 500 or any(c in path for c in '*?\r\n'):
            raise ValueError('Specify one source file and one destination file path without wildcards.')
    m = read_json(root / 'manifest.json')
    found = None
    for entry in m['files']:
        if entry['contentType'] != 'application/vnd.aa.taskbot':
            continue
        bot = read_json(local_path(root, entry['path']))
        for n in walk_nodes(bot['nodes']):
            if n.get('packageName') != 'File' or n.get('commandName') != 'copyFiles':
                continue
            attrs = {a['name']: a for a in n.get('attributes', [])}
            if attrs.get('sourceFilePath', {}).get('value', {}).get('expression') != 'file://$sSourceFile$' or attrs.get('destinationPath', {}).get('value', {}).get('expression') != '$sDestinationFile$':
                continue
            variables = [next((v for v in bot['variables'] if v.get('name') == var and v.get('type') == 'STRING'), None) for var in ('sSourceFile', 'sDestinationFile')]
            package = next((p for p in bot['packages'] if p['name'] == 'File'), None)
            if all(variables) and package and 'isOverwrite' in attrs:
                found = (entry, bot, n, variables, package)
                break
        if found:
            break
    if not found:
        raise ValueError('No compatible file-copy example found in the export.')
    entry, source_bot, sample, variables, package = found
    node = copy.deepcopy(sample)
    node['uid'] = str(uuid.uuid4())
    next(a for a in node['attributes'] if a['name'] == 'isOverwrite')['value'] = {'type': 'BOOLEAN', 'boolean': False}
    variables = copy.deepcopy(variables)
    for variable, path in zip(variables, (source_path, destination_path)):
        variable.update(description='', input=False, output=False, readOnly=False, defaultValue={'type': 'STRING', 'string': path})
    package = copy.deepcopy(package)
    pkg = next(p for p in m['packages'] if p['name'] == package['name'] and p['version'] == package['version'])
    target = 'Automation Anywhere\\Bots\\CodexPrototype\\' + name
    file_entry = copy.deepcopy(entry)
    file_entry.update(path=target, newPath=None, manualDependencies=[], scannedDependencies=[], manualDependenciesNewPaths=[], scannedDependenciesNewPaths=[], description='', author='', excluded=False)
    bot_out = {'triggers': [], 'nodes': [node], 'variables': variables, 'packages': [package], 'properties': source_bot['properties'], 'workItemTemplateName': None}
    with zipfile.ZipFile(output, 'x', compression=zipfile.ZIP_DEFLATED, allowZip64=True) as z:
        z.writestr('manifest.json', json.dumps({'files': [file_entry], 'packages': [pkg], 'globalValues': []}, separators=(',', ':')))
        z.writestr(target.replace('\\', '/'), json.dumps(bot_out, ensure_ascii=False, separators=(',', ':')))
        z.write(local_path(root, pkg['path']), pkg['path'].replace('\\', '/'))
    return target


def generate_brd(root, brd_source, output, name=None):
    from brd_synthesizer import parse_brd_into_structure
    from aa_generator import generate_bot_package
    if isinstance(brd_source, pathlib.Path):
        text = brd_source.read_text(encoding='utf-8-sig')
    else:
        text = str(brd_source)
    struct = parse_brd_into_structure(text, requested_name=name)
    return generate_bot_package(root, struct, output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    c = sub.add_parser('catalog')
    c.add_argument('export', type=pathlib.Path)
    c.add_argument('--output', type=pathlib.Path)
    g = sub.add_parser('generate')
    g.add_argument('export', type=pathlib.Path)
    g.add_argument('spec', type=pathlib.Path)
    g.add_argument('output', type=pathlib.Path)
    v = sub.add_parser('validate')
    v.add_argument('archive', type=pathlib.Path)
    runtime = sub.add_parser('runtime-proof')
    runtime.add_argument('export', type=pathlib.Path)
    runtime.add_argument('output', type=pathlib.Path)
    brd = sub.add_parser('generate-brd')
    brd.add_argument('export', type=pathlib.Path)
    brd.add_argument('brd', type=pathlib.Path)
    brd.add_argument('output', type=pathlib.Path)
    brd.add_argument('--name', type=str, default=None)
    args = parser.parse_args()
    if args.command == 'catalog':
        report = catalog(args.export)
        text = json.dumps(report, indent=2, ensure_ascii=False)
        if args.output:
            args.output.write_text(text + '\n', encoding='utf-8')
        else:
            print(text)
        if report['errors']:
            raise SystemExit(1)
    elif args.command == 'generate':
        print('Created:', args.output, '\nBot path:', generate(args.export, read_json(args.spec), args.output))
    elif args.command == 'runtime-proof':
        print('Created:', args.output, '\nBot path:', generate_runtime(args.export, args.output))
    elif args.command == 'generate-brd':
        print('Created:', args.output, '\nBot path:', generate_brd(args.export, args.brd, args.output, name=args.name))
    else:
        errors = validate_zip(args.archive)
        print('\n'.join(errors) if errors else 'Archive integrity and basic manifest checks passed.')
        if errors:
            raise SystemExit(1)


if __name__ == '__main__':
    main()
