"""Automation Anywhere A360 Model Trainer & Profiler.
Ingests Control Room export ZIPs (for learning/training purposes only)
and compiles a persistent, self-contained Action Knowledge Model & JAR Package Store.
In real-time production, the generator uses ONLY this learned model.
"""
import copy
import io
import json
import os
import pathlib
import shutil
import zipfile

from aa_tool import local_path

HERE = pathlib.Path(__file__).resolve().parent
PACKAGE_STORE = HERE / "package_store"
MODEL_CATALOG_PATH = HERE / "model_catalog.json"


def walk_nodes(nodes):
    for node in nodes:
        yield node
        yield from walk_nodes(node.get('children', []))
        yield from walk_nodes(node.get('branches', []))


def train_from_export(export_path_str_or_path, update_existing=True):
    """Train / profile a model from an Automation Anywhere export ZIP or directory.
    Learns action schemas, attributes, package versions, and caches JAR binaries.
    Uses local_path (Windows \\?\ prefix) to prevent MAX_PATH path-too-long errors.
    """
    raw_path = pathlib.Path(str(export_path_str_or_path)).resolve()
    PACKAGE_STORE.mkdir(parents=True, exist_ok=True)

    catalog = {
        'model_version': '2.0.0',
        'training_sources': [],
        'packages': {},
        'actions': {},
        'patterns': {
            'common_steps': [],
            'standard_variables': []
        }
    }
    if update_existing and MODEL_CATALOG_PATH.is_file():
        try:
            catalog = json.loads(MODEL_CATALOG_PATH.read_text(encoding='utf-8'))
        except Exception:
            pass

    source_name = raw_path.name
    if source_name not in catalog['training_sources']:
        catalog['training_sources'].append(source_name)

    is_zip = raw_path.is_file() and raw_path.suffix.lower() == '.zip'

    if is_zip:
        with zipfile.ZipFile(raw_path, 'r') as z:
            manifest_data = json.loads(z.read('manifest.json').decode('utf-8-sig'))

            # 1. Profile and store packages
            for pkg in manifest_data.get('packages', []):
                pname = pkg['name']
                pver = pkg['version']
                jar_name = pkg['path']
                catalog['packages'][pname] = {
                    'name': pname,
                    'version': pver,
                    'jar': jar_name,
                    'settingsAttributes': []
                }
                target_jar = PACKAGE_STORE / jar_name
                if not target_jar.exists() and jar_name in z.namelist():
                    target_jar.write_bytes(z.read(jar_name))

            # 2. Profile taskbots and actions
            bot_files = [f for f in manifest_data.get('files', []) if f.get('contentType') == 'application/vnd.aa.taskbot']
            for bf in bot_files:
                path_in_zip = bf['path'].replace('\\', '/')
                if path_in_zip not in z.namelist():
                    continue
                try:
                    bot = json.loads(z.read(path_in_zip).decode('utf-8-sig'))
                    profile_bot(bot, catalog)
                except Exception:
                    pass

    else:
        # Directory export: use local_path to bypass Windows MAX_PATH limits
        manifest_file = local_path(raw_path, 'manifest.json')
        if not manifest_file.is_file():
            raise FileNotFoundError(f"No manifest.json found in {raw_path}")
        manifest_data = json.loads(manifest_file.read_text(encoding='utf-8-sig'))

        for pkg in manifest_data.get('packages', []):
            pname = pkg['name']
            pver = pkg['version']
            jar_name = pkg['path']
            catalog['packages'][pname] = {
                'name': pname,
                'version': pver,
                'jar': jar_name,
                'settingsAttributes': []
            }
            src_jar = local_path(raw_path, jar_name)
            target_jar = PACKAGE_STORE / jar_name
            if not target_jar.exists() and src_jar.is_file():
                shutil.copy2(src_jar, target_jar)

        bot_files = [f for f in manifest_data.get('files', []) if f.get('contentType') == 'application/vnd.aa.taskbot']
        for bf in bot_files:
            try:
                bpath = local_path(raw_path, bf['path'])
                if bpath.is_file():
                    bot = json.loads(bpath.read_text(encoding='utf-8-sig'))
                    profile_bot(bot, catalog)
            except Exception:
                pass

    # Save trained model catalog
    MODEL_CATALOG_PATH.write_text(json.dumps(catalog, indent=2, ensure_ascii=False), encoding='utf-8')
    return {
        'training_sources': catalog['training_sources'],
        'packages_count': len(catalog['packages']),
        'actions_count': len(catalog['actions']),
        'cached_jars': len(list(PACKAGE_STORE.glob('*.jar')))
    }


def profile_bot(bot, catalog):
    """Extract action signatures, variable conventions, and step patterns."""
    for var in bot.get('variables', []):
        vname = var.get('name', '')
        vtype = var.get('type', '')
        if vname and vtype:
            existing = next((v for v in catalog['patterns']['standard_variables'] if v['name'] == vname), None)
            if not existing:
                catalog['patterns']['standard_variables'].append({
                    'name': vname,
                    'type': vtype,
                    'input': var.get('input', False),
                    'output': var.get('output', False)
                })

    for node in walk_nodes(bot.get('nodes', [])):
        pkg = node.get('packageName')
        cmd = node.get('commandName')
        if not pkg or not cmd:
            continue
        key = f"{pkg}.{cmd}"

        if key == 'Step.step':
            for a in node.get('attributes', []):
                if a.get('name') == 'title':
                    t = a.get('value', {}).get('string')
                    if t and t not in catalog['patterns']['common_steps']:
                        catalog['patterns']['common_steps'].append(t)

        if key not in catalog['actions']:
            attr_names = [a.get('name') for a in node.get('attributes', []) if a.get('name')]
            cleaned_node = {k: v for k, v in node.items() if k not in ('children', 'branches', 'uid')}
            catalog['actions'][key] = {
                'package': pkg,
                'command': cmd,
                'attributes': attr_names,
                'sample': cleaned_node,
                'has_return': bool(node.get('returnTo') or node.get('returns'))
            }


def get_trained_catalog():
    """Load the persistent trained model catalog. Fails gracefully with fallback."""
    if MODEL_CATALOG_PATH.is_file():
        try:
            return json.loads(MODEL_CATALOG_PATH.read_text(encoding='utf-8'))
        except Exception:
            pass
    return None
