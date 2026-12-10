"""Reuse only integrity-checked audio matched to the exact narration inputs."""
import hashlib
import json
import platform
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
INPUTS = ('render_narration.py', 'narration_pacing.py', 'prepare_narrator.sh',
          'narrator-requirements.txt')
MAX_MP3 = 32_000_000
SLUG = re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*\Z')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def serial(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()


def fingerprints(content):
    encoder = subprocess.check_output(['ffmpeg', '-version'], timeout=10)
    profile = digest(serial({
        'schema': 1,
        'renderer_inputs': {name: digest((ROOT / name).read_bytes()) for name in INPUTS},
        'encoder': digest(encoder),
        'platform': [platform.system(), platform.machine(), list(sys.version_info[:2])],
    }))
    return {slug: digest(serial([profile, groups])) for slug, groups in content.items()}


def bounded(path, limit):
    if not path.is_file() or path.is_symlink() or not 0 < path.stat().st_size <= limit:
        raise ValueError('Invalid narration bundle member')
    with path.open('rb') as stream:
        data = stream.read(limit + 1)
    if not 0 < len(data) <= limit:
        raise ValueError('Invalid narration bundle size')
    return data


def load_tracks(directory, keys):
    if directory is None or directory.is_symlink():
        return {}
    try:
        manifest = json.loads(bounded(directory / 'manifest.json', 16_384))
        if not isinstance(manifest, dict) or manifest.get('schema') != 1:
            return {}
        records = manifest['tracks']
        if not isinstance(records, dict):
            return {}
    except (OSError, ValueError, KeyError):
        return {}
    verified = {}
    for slug, key in keys.items():
        record = records.get(slug)
        if not SLUG.fullmatch(slug) or not isinstance(record, dict) or record.get('input') != key:
            continue
        try:
            data = bounded(directory / (slug + '.mp3'), MAX_MP3)
            if digest(data) != record.get('sha256'):
                continue
            # A hash confirms identity. Decode also rejects invalid audio in a sealed bundle.
            subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-xerror', '-f', 'mp3',
                            '-i', 'pipe:0', '-map', '0:a:0', '-f', 'null', '-'],
                           input=data, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           check=True, timeout=30)
        except (OSError, ValueError, subprocess.SubprocessError):
            continue
        verified[slug] = data
    return verified


def write_bundle(directory, keys, tracks):
    if set(keys) != set(tracks) or not all(SLUG.fullmatch(slug) for slug in tracks):
        raise ValueError('Narration bundle does not match the approved paper inventory')
    directory.mkdir()
    records = {}
    for slug, data in tracks.items():
        if not 0 < len(data) <= MAX_MP3:
            raise ValueError('Generated narration is empty or oversized')
        (directory / (slug + '.mp3')).write_bytes(data)
        records[slug] = {'input': keys[slug], 'sha256': digest(data)}
    (directory / 'manifest.json').write_bytes(serial({'schema': 1, 'tracks': records}))
