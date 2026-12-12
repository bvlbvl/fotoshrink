import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from safe_move import move_to_folder, move_verified


class SafeMoveTests(unittest.TestCase):
    def test_move_conflict_and_restore(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source_dir = root / 'Tag1'
            trash = root / 'Auffang'
            source_dir.mkdir()
            trash.mkdir()
            source = source_dir / 'bild.jpg'
            source.write_bytes(b'original')
            (trash / 'Tag1').mkdir()
            (trash / 'Tag1' / 'bild.jpg').write_bytes(b'existing')
            moved = move_to_folder(source, trash)
            self.assertEqual(moved.name, 'bild_1.jpg')
            self.assertEqual(moved.read_bytes(), b'original')
            self.assertFalse(source.exists())
            move_verified(moved, source)
            self.assertEqual(source.read_bytes(), b'original')
            self.assertEqual((trash / 'Tag1' / 'bild.jpg').read_bytes(), b'existing')

    def test_copy_failure_preserves_original(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / 'source.jpg'
            target = root / 'target.jpg'
            source.write_bytes(b'original')
            with patch('data_store.os.fsync', side_effect=OSError('write error')):
                with self.assertRaises(OSError):
                    move_verified(source, target)
            self.assertEqual(source.read_bytes(), b'original')
            self.assertFalse(target.exists())

    def test_remove_failure_keeps_both_files(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / 'source.jpg'
            target = root / 'target.jpg'
            source.write_bytes(b'original')
            with patch.object(Path, 'unlink', side_effect=PermissionError('locked')):
                with self.assertRaisesRegex(OSError, 'Original nicht entfernt'):
                    move_verified(source, target)
            self.assertEqual(source.read_bytes(), b'original')
            self.assertEqual(target.read_bytes(), b'original')

    def test_restore_never_overwrites_occupied_original_path(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / 'trash.jpg'
            target = root / 'original.jpg'
            source.write_bytes(b'saved')
            target.write_bytes(b'new')
            with self.assertRaises(FileExistsError):
                move_verified(source, target)
            self.assertEqual(source.read_bytes(), b'saved')
            self.assertEqual(target.read_bytes(), b'new')
