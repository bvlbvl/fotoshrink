"""Distribution operations with per-output persistence and change checks."""

from copy import deepcopy
from pathlib import Path

from data_store import file_signature, original_id
from image_processing import create_jpeg


class ChangedFileError(Exception):
    """An output or original no longer matches the recorded content."""


class Distribution:
    def __init__(self, store):
        self.store = store

    def record(self, profile, source):
        originals = self.store.data['profiles'][profile]['originals']
        return deepcopy(originals.get(original_id(source), {'signature': None, 'outputs': {}}))

    def apply(self, profile, source, destinations, selected, max_side=2560, quality=80,
              allow_changed=lambda path: False):
        """Apply selected destination IDs; return individual errors, retaining successes.

        Destination IDs must be stable across profile edits. Each result contains
        its concrete path and signature, rather than relying on a filename guess.
        """
        source = Path(source)
        signature = file_signature(source)
        record = self.record(profile, source)
        if record['signature'] and record['signature'] != signature:
            raise ChangedFileError(f'Das Original wurde verändert: {source}')
        record['signature'] = signature
        outputs = record['outputs']
        errors = []
        for destination in list(outputs):
            if destination in selected:
                continue
            item = outputs[destination]
            path = Path(item['path'])
            try:
                if path.exists():
                    current = file_signature(path)
                    if current != item['signature'] and not allow_changed(path):
                        raise ChangedFileError(f'Die Kopie wurde verändert: {path}')
                    # Check again after any user interaction before removing it.
                    if file_signature(path) != current:
                        raise ChangedFileError(f'Die Kopie wurde erneut verändert: {path}')
                    path.unlink()
                del outputs[destination]
                self.store.save_original(profile, source, record)
            except (OSError, ValueError, ChangedFileError) as exc:
                errors.append(str(exc))
        for destination in selected:
            if destination not in destinations:
                errors.append(f'Ziel nicht verfügbar: {destination}')
                continue
            if not destinations[destination]:
                errors.append(f'Kein Zielordner eingestellt: {destination}')
                continue
            item = outputs.get(destination)
            if item and Path(item['path']).is_file():
                continue
            try:
                path = create_jpeg(source, destinations[destination], max_side, quality)
                new_item = None
                try:
                    new_item = {'path': str(path.resolve()), 'signature': file_signature(path),
                                'max_side': max_side, 'quality': quality}
                    outputs[destination] = new_item
                    self.store.save_original(profile, source, record)
                except Exception:
                    # Do not leave an untracked copy after a failed journal write.
                    outputs.pop(destination, None)
                    if path.exists() and new_item and file_signature(path) == new_item['signature']:
                        path.unlink()
                    raise
            except (OSError, ValueError) as exc:
                errors.append(str(exc))
        return errors

    def restore(self, profile, source, previous, allow_changed=lambda path: False):
        """Restore a recorded selection using each output's original settings."""
        desired = previous['outputs']
        current = self.record(profile, source)['outputs']
        keep = {key for key in set(current) & set(desired) if Path(current[key]['path']).is_file()}
        folders = {key: str(Path(item['path']).parent) for key, item in current.items()}
        errors = self.apply(profile, source, folders, keep, allow_changed=allow_changed)
        if errors:
            return errors
        for key, item in desired.items():
            current = self.record(profile, source)['outputs']
            if key in current and Path(current[key]['path']).is_file():
                continue
            folders = {name: str(Path(output['path']).parent) for name, output in current.items()}
            folders[key] = str(Path(item['path']).parent)
            errors.extend(self.apply(profile, source, folders, set(current) | {key},
                                     item['max_side'], item['quality'], allow_changed))
        return errors
