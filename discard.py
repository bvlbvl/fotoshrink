"""Journalled discard preparation and recovery support."""

from copy import deepcopy
from pathlib import Path
from uuid import uuid4

from data_store import copy_exclusive_verified, file_signature, original_id
from distribution import ChangedFileError
from image_processing import create_jpeg


def prepare_discard(store, source, folder):
    """Create a verified backup and persist the intended operation.

    This preparation does not remove any originals or output files. An
    interrupted operation can therefore always be inspected before resuming.
    """
    if not folder:
        raise ValueError('Kein Auffangordner eingestellt.')
    source, folder = Path(source), Path(folder)
    if not folder.is_dir():
        raise ValueError('Der Auffangordner ist nicht verfügbar.')
    signature = file_signature(source)
    records = store.records_for_original(source)
    for profile, record in records.items():
        if record.get('signature') and record['signature'] != signature:
            raise ChangedFileError(f'Das Original wurde seit der Zuordnung in {profile} verändert.')
    target_folder = folder / source.parent.name
    target_folder.mkdir(exist_ok=True)
    number = 0
    while True:
        suffix = f'_{number}' if number else ''
        target = target_folder / f'{source.stem}{suffix}{source.suffix}'
        try:
            copied_signature = copy_exclusive_verified(source, target)
            break
        except FileExistsError:
            number += 1
    if copied_signature != signature:
        if target.exists() and file_signature(target) == copied_signature:
            target.unlink()
        raise ChangedFileError('Das Original wurde während der Vorbereitung verändert.')
    operation_id = uuid4().hex
    operation = {'type': 'discard', 'phase': 'prepared', 'source': str(source.resolve()),
                 'backup': str(target.resolve()), 'signature': copied_signature,
                 'profiles': deepcopy(records)}
    try:
        store.save_operation(operation_id, operation)
    except Exception:
        # A verified extra copy is safe to leave behind if cleanup fails.
        if target.exists() and file_signature(target) == copied_signature:
            try:
                target.unlink()
            except OSError:
                pass
        raise
    return operation_id, operation


def finish_discard(store, operation_id, allow_changed=lambda path: False):
    """Complete a prepared discard; leave a durable recovery record on failure."""
    operation = deepcopy(store.data['operations'][operation_id])
    source = Path(operation['source'])
    backup = Path(operation['backup'])
    signature = operation['signature']
    if not backup.is_file() or file_signature(backup) != signature:
        raise ChangedFileError('Die Sicherung fehlt oder wurde verändert.')
    checked = {}
    for record in operation['profiles'].values():
        for item in record.get('outputs', {}).values():
            path = Path(item['path'])
            if not path.exists():
                continue
            current = file_signature(path)
            if current != item['signature'] and not allow_changed(path):
                raise ChangedFileError(f'Die Kopie wurde verändert: {path}')
            checked[str(path)] = current
    operation['phase'] = 'removing'
    store.save_operation(operation_id, operation)
    if source.exists():
        if file_signature(source) != signature:
            raise ChangedFileError('Das Original wurde nach der Sicherung verändert.')
        source.unlink()
    operation['phase'] = 'source_removed'
    store.save_operation(operation_id, operation)
    errors = []
    for profile, old_record in operation['profiles'].items():
        record = deepcopy(store.data['profiles'][profile]['originals'].get(
            original_id(source), old_record))
        for destination, item in list(record.get('outputs', {}).items()):
            path = Path(item['path'])
            try:
                if path.exists():
                    if str(path) not in checked or file_signature(path) != checked[str(path)]:
                        raise ChangedFileError(f'Die Kopie wurde erneut verändert: {path}')
                    path.unlink()
                del record['outputs'][destination]
                store.save_original(profile, source, record)
            except (OSError, ChangedFileError) as exc:
                errors.append(str(exc))
    operation['phase'] = 'partial' if errors else 'discarded'
    store.save_operation(operation_id, operation)
    return errors


def undo_discard(store, operation_id):
    """Restore the original and recreate missing copies; retain failed work."""
    operation = deepcopy(store.data['operations'][operation_id])
    source, backup = Path(operation['source']), Path(operation['backup'])
    signature = operation['signature']
    if not backup.is_file() or file_signature(backup) != signature:
        raise ChangedFileError('Die Sicherung fehlt oder wurde verändert.')
    if source.exists() and file_signature(source) != signature:
        raise ChangedFileError(f'Der ursprüngliche Pfad ist bereits belegt: {source}')
    operation['phase'] = 'restoring'
    store.save_operation(operation_id, operation)
    if not source.exists():
        copy_exclusive_verified(backup, source)
    errors = []
    for profile, old in operation['profiles'].items():
        record = deepcopy(store.data['profiles'][profile]['originals'].get(
            original_id(source), {'signature': signature, 'outputs': {}}))
        for destination, item in old.get('outputs', {}).items():
            existing = record['outputs'].get(destination)
            created = None
            created_signature = None
            try:
                if existing and Path(existing['path']).exists():
                    if file_signature(existing['path']) != existing['signature']:
                        raise ChangedFileError(f'Die Kopie wurde verändert: {existing["path"]}')
                    continue
                original_output = Path(item['path'])
                if original_output.exists():
                    if file_signature(original_output) != item['signature']:
                        raise ChangedFileError(f'Der Ausgabepfad ist belegt: {original_output}')
                    record['outputs'][destination] = item
                else:
                    path = create_jpeg(source, original_output.parent, item['max_side'], item['quality'])
                    created = path
                    created_signature = file_signature(path)
                    record['outputs'][destination] = {**item, 'path': str(path.resolve()),
                                                       'signature': created_signature}
                try:
                    store.save_original(profile, source, record)
                except Exception:
                    if created and created.exists() and file_signature(created) == created_signature:
                        created.unlink()
                    record['outputs'].pop(destination, None)
                    raise
            except (OSError, ValueError, ChangedFileError) as exc:
                errors.append(str(exc))
    if not errors:
        if file_signature(backup) != signature:
            raise ChangedFileError('Die Sicherung wurde während der Wiederherstellung verändert.')
        backup.unlink()
        store.remove_operation(operation_id)
    return errors
