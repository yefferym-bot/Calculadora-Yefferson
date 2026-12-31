"""Apply a bounded, hash-checked patch to a ZIP without extracting it."""
import argparse
import base64
import copy
import hashlib
import json
from pathlib import Path, PurePosixPath
import stat
import tempfile
import zipfile


def digest(data):
    return hashlib.sha256(data).hexdigest()


def file_digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate_name(name):
    require(isinstance(name, str) and name and '\\' not in name and '\x00' not in name,
            'Invalid archive path')
    p = PurePosixPath(name)
    require(not p.is_absolute() and ':' not in name and
            all(x not in ('', '.', '..') for x in name.rstrip('/').split('/')),
            'Unsafe archive path: ' + name)


def apply_patch(source, manifest, output):
    source, manifest, output = map(Path, (source, manifest, output))
    require(source.resolve() != output.resolve() and not output.exists(), 'Use a new output path')
    require(manifest.stat().st_size <= 8 * 1024 * 1024, 'Manifest too large')
    patch = json.loads(manifest.read_text(encoding='utf-8'))
    require(set(patch) == {'schema_version', 'base_sha256', 'changes'}, 'Unexpected manifest fields')
    require(patch['schema_version'] == 1 and file_digest(source) == patch['base_sha256'], 'Wrong base ZIP')
    require(isinstance(patch['changes'], list) and 1 <= len(patch['changes']) <= 40, 'Invalid change count')
    replacements = {}
    with zipfile.ZipFile(source) as zin:
        infos = zin.infolist()
        names = [x.filename for x in infos]
        require(len(names) == len(set(names)), 'Duplicate archive entries')
        require(sum(x.file_size for x in infos) <= 256 * 1024 * 1024, 'Uncompressed size limit exceeded')
        for info in infos:
            validate_name(info.filename)
            require(not stat.S_ISLNK(info.external_attr >> 16), 'Symlinks are not supported')
        require(zin.testzip() is None, 'Base ZIP CRC failed')
        for change in patch['changes']:
            fields = {'path', 'before_sha256', 'after_sha256'}
            require(set(change) in (fields | {'content_base64'}, fields | {'append_utf8'}), 'Invalid change fields')
            name = change['path']
            validate_name(name)
            require(name in names and name not in replacements and not zin.getinfo(name).is_dir(), 'Invalid replacement target')
            old = zin.read(name)
            new = (base64.b64decode(change['content_base64'], validate=True) if 'content_base64' in change
                   else old + change['append_utf8'].encode('utf-8'))
            require(len(new) <= 2 * 1024 * 1024, 'Replacement too large')
            require(digest(old) == change['before_sha256'] and digest(new) == change['after_sha256'], 'Entry SHA-256 mismatch')
            require(old != new, 'Empty change')
            replacements[name] = new
        with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
            candidate = Path(tmp) / 'candidate.zip'
            with zipfile.ZipFile(candidate, 'w') as zout:
                zout.comment = zin.comment
                for info in infos:
                    zout.writestr(copy.copy(info), replacements.get(info.filename, zin.read(info)))
            with zipfile.ZipFile(candidate) as check:
                require(check.namelist() == names and check.comment == zin.comment, 'ZIP entry list changed')
                require(check.testzip() is None, 'Candidate ZIP CRC failed')
                for name in names:
                    expected = replacements.get(name, zin.read(name))
                    require(check.read(name) == expected, 'Unexpected difference: ' + name)
            require(not output.exists(), 'Output already exists')
            candidate.replace(output)
    return {'base_sha256': patch['base_sha256'], 'candidate_sha256': file_digest(output),
            'entries': len(names), 'changed': sorted(replacements), 'crc': 'pass', 'output_bytes': output.stat().st_size}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source')
    parser.add_argument('manifest')
    parser.add_argument('output')
    args = parser.parse_args()
    print(json.dumps(apply_patch(args.source, args.manifest, args.output), sort_keys=True))
