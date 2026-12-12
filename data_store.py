"""Persist profile settings and per-original output records atomically."""

from copy import deepcopy
from pathlib import Path
import hashlib
import json
import os
import tempfile


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile('w', encoding='utf-8', dir=path.parent, delete=False) as handle:
            temporary = handle.name
            json.dump(value, handle, ensure_ascii=False, indent=2)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        if temporary and os.path.exists(temporary):
            os.unlink(temporary)


def original_id(path):
    """Use the normalized absolute path; never identify photos by basename."""
    return os.path.normcase(os.path.realpath(os.fspath(path)))


def file_signature(path):
    """Return a content signature for detecting replacements and edits."""
    digest = hashlib.sha256()
    with Path(path).open('rb') as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def copy_exclusive_verified(source, target):
    """Copy without overwriting; only report success after content verification."""
    source, target = Path(source), Path(target)
    signature = file_signature(source)
    created = False
    try:
        with source.open('rb') as reader, target.open('xb') as writer:
            created = True
            while True:
                block = reader.read(1024 * 1024)
                if not block:
                    break
                writer.write(block)
            writer.flush()
            os.fsync(writer.fileno())
        if file_signature(source) != signature or file_signature(target) != signature:
            raise OSError('Die Datei hat sich beim Kopieren verändert oder die Kopie ist fehlerhaft.')
        return signature
    except Exception:
        if created:
            try:
                target.unlink()
            except OSError:
                pass
        raise


class DataStore:
    def __init__(self, path):
        self.path = Path(path)
        try:
            with self.path.open(encoding='utf-8') as handle:
                self.data = json.load(handle)
        except FileNotFoundError:
            self.data = {'version': 1, 'last_profile': None, 'profiles': {}}
        if (not isinstance(self.data, dict) or self.data.get('version') != 1 or
                not isinstance(self.data.get('profiles'), dict)):
            raise ValueError('Die Fortschrittsdatei hat ein ungültiges Format.')
        for name, profile in self.data['profiles'].items():
            if (not isinstance(name, str) or not name or not isinstance(profile, dict) or
                    not isinstance(profile.get('settings'), dict) or
                    not isinstance(profile.get('originals'), dict)):
                raise ValueError('Ein Profil in der Fortschrittsdatei ist ungültig.')
        last = self.data.get('last_profile')
        if last is not None and (not isinstance(last, str) or last not in self.data['profiles']):
            raise ValueError('Das zuletzt verwendete Profil ist ungültig.')
        if not isinstance(self.data.get('operations', {}), dict):
            raise ValueError('Das Operationsprotokoll ist ungültig.')

    def update(self, operation):
        """Publish in memory only after the atomic on-disk write succeeds."""
        updated = deepcopy(self.data)
        operation(updated)
        write_json(self.path, updated)
        self.data = updated

    def save_profile(self, name, settings):
        name = name.strip()
        if not name:
            raise ValueError('Der Profilname darf nicht leer sein.')
        def change(data):
            profile = data['profiles'].setdefault(name, {'settings': {}, 'originals': {}})
            profile['settings'] = deepcopy(settings)
            data['last_profile'] = name
        self.update(change)

    def save_original(self, profile, source, record):
        key = original_id(source)
        def change(data):
            data['profiles'][profile]['originals'][key] = deepcopy(record)
        self.update(change)

    def records_for_original(self, source):
        key = original_id(source)
        return {name: deepcopy(profile['originals'][key])
                for name, profile in self.data['profiles'].items()
                if key in profile['originals']}

    def save_operation(self, operation_id, operation):
        """Persist recovery information before a file mutation is attempted."""
        def change(data):
            data.setdefault('operations', {})[operation_id] = deepcopy(operation)
        self.update(change)

    def remove_operation(self, operation_id):
        def change(data):
            data.setdefault('operations', {}).pop(operation_id, None)
        self.update(change)
