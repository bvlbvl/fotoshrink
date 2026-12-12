"""Verified, non-overwriting file moves for original photos."""

from pathlib import Path

from data_store import copy_exclusive_verified, file_signature


def move_verified(source, target):
    """Move to an unused path, retaining the source unless copying is verified.

    If removal fails, both copies remain and the exception identifies the target.
    """
    source, target = Path(source), Path(target)
    signature = copy_exclusive_verified(source, target)
    try:
        if file_signature(source) != signature or file_signature(target) != signature:
            raise OSError('Original oder Kopie wurde vor dem Verschieben verändert.')
        source.unlink()
    except Exception as exc:
        raise OSError(f'Original nicht entfernt; Kopie liegt unter {target}: {exc}') from exc
    return signature


def move_to_folder(source, folder):
    """Move a photo into the matching parent-name subfolder, resolving clashes."""
    source, folder = Path(source), Path(folder)
    if not folder.is_dir():
        raise ValueError('Der Auffangordner ist nicht verfügbar.')
    destination = folder / source.parent.name
    destination.mkdir(exist_ok=True)
    number = 0
    while True:
        suffix = f'_{number}' if number else ''
        target = destination / f'{source.stem}{suffix}{source.suffix}'
        try:
            move_verified(source, target)
            return target
        except FileExistsError:
            number += 1
