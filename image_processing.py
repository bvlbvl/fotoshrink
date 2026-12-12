"""JPEG processing primitives for the full application.

These functions do not alter source files or overwrite existing outputs.
"""

from pathlib import Path
import os

from PIL import Image, ImageOps


def create_jpeg(source, destination_folder, max_side=2560, quality=80):
    """Write a resized, oriented JPEG to an exclusively created output path.

    Return the actual path. Remove an incomplete file on failure. The caller is
    responsible for recording the result durably and for subsequent removal.
    """
    source = Path(source)
    destination_folder = Path(destination_folder)
    if not isinstance(max_side, int) or max_side < 1:
        raise ValueError('Die maximale Bildseite muss größer als null sein.')
    if not isinstance(quality, int) or not 1 <= quality <= 100:
        raise ValueError('Die JPEG-Qualität muss zwischen 1 und 100 liegen.')
    if not destination_folder.is_dir():
        raise ValueError('Der Zielordner ist nicht verfügbar.')

    with Image.open(source) as original:
        # MPO contains JPEG images; use its first frame, as the preview does.
        if original.format not in ('JPEG', 'MPO'):
            raise ValueError('Die Datei ist kein unterstütztes JPEG.')
        image = ImageOps.exif_transpose(original)
        image.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
        if image.mode != 'RGB':
            image = image.convert('RGB')
        options = {'quality': quality}
        exif = image.getexif()
        if exif:
            options['exif'] = exif.tobytes()
        for key in ('icc_profile', 'dpi', 'comment'):
            if original.info.get(key):
                options[key] = original.info[key]

        stem = f'{source.stem}_{source.parent.name}'
        suffix = source.suffix
        number = 0
        while True:
            name = f'{stem}{"_" + str(number) if number else ""}{suffix}'
            output = destination_folder / name
            try:
                handle = output.open('xb')
                break
            except FileExistsError:
                number += 1
        try:
            with handle:
                image.save(handle, format='JPEG', **options)
                handle.flush()
                os.fsync(handle.fileno())
        except BaseException:
            try:
                output.unlink()
            except OSError:
                pass
            raise
    return output
