"""Validate local extension resources and create a complete, secrets-free UI ZIP."""
from pathlib import Path
import argparse
import json
import re
import zipfile

PROJECT = Path(__file__).resolve().parents[1]


def sync_background(root):
    """Bundle startup dependencies so worker registration needs one file only."""
    root = Path(root).resolve()
    worker = root / 'background/service-worker.js'
    source = worker.read_text(encoding='utf-8')
    start = '// BEGIN GENERATED WORKER DEPENDENCIES'
    end = '// END GENERATED WORKER DEPENDENCIES'
    bundled = start + '\n' + '\n'.join(
        (root / name).read_text(encoding='utf-8').strip()
        for name in ('shared/config.js', 'shared/site-policy.js')
    ) + '\n' + end + '\n'
    if start in source:
        source = bundled + source.split(end, 1)[1].lstrip('\n')
    else:
        # Remove the former startup import block, retaining the worker body.
        prefix = source.index('const observationUploads=')
        source = bundled + source[prefix:]
    worker.write_text(source, encoding='utf-8')
    # A distinct registration URL replaces the former failing worker without
    # uninstalling the extension or clearing its account/local storage.
    (root / 'background/worker-entry.js').write_text(source, encoding='utf-8')


def validate(root):
    root = Path(root).resolve()
    manifest = json.loads((root / 'manifest.json').read_text(encoding='utf-8'))
    required = {'shared/config.js', 'shared/site-policy.js',
                manifest['background']['service_worker'], manifest['side_panel']['default_path'],
                manifest['options_ui']['page']}
    required.update(manifest.get('icons', {}).values())
    for entry in manifest.get('content_scripts', []):
        required.update(entry.get('js', []))
        required.update(entry.get('css', []))
    for html in root.rglob('*.html'):
        for resource in re.findall(r'(?:src|href)=["\']([^"\']+)["\']', html.read_text(encoding='utf-8')):
            if resource.startswith(('http:', 'https:', 'data:', '#')):
                continue
            target = (html.parent / resource.split('?')[0].split('#')[0]).resolve()
            if target != root and root not in target.parents:
                raise ValueError(f'Resource outside extension: {resource}')
            required.add(target.relative_to(root).as_posix())
    missing = sorted(name for name in required if not (root / name).is_file() or not (root / name).stat().st_size)
    if missing:
        raise ValueError('Missing or empty extension resources: ' + ', '.join(missing))
    files = sorted(path for path in root.rglob('*') if path.is_file())
    forbidden = [p for p in files if p.name.startswith('.env') or p.suffix in {'.pem', '.key'}]
    if forbidden:
        raise ValueError('Secret configuration must not be packaged in the extension')
    return manifest, files


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=PROJECT / 'extension')
    args = parser.parse_args()
    sync_background(args.source)
    manifest, files = validate(args.source)
    output = PROJECT / 'output' / f'Drive2Hire-extension-{manifest["version"]}.zip'
    output.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(output, 'w', zipfile.ZIP_DEFLATED) as archive:
        for file in files:
            archive.write(file, 'Drive2Hire-extension/' + file.relative_to(args.source.resolve()).as_posix())
    with zipfile.ZipFile(output) as archive:
        assert archive.testzip() is None
        assert 'Drive2Hire-extension/shared/config.js' in archive.namelist()
        assert 'Drive2Hire-extension/shared/site-policy.js' in archive.namelist()
    print(f'Validated {len(files)} files; created {output}')


if __name__ == '__main__':
    main()
