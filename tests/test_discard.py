import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image

from data_store import DataStore, file_signature
from discard import finish_discard, prepare_discard, undo_discard
from distribution import ChangedFileError, Distribution


class DiscardPreparationTests(unittest.TestCase):
    def test_discard_and_undo_across_profiles(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / 'bild.jpg'
            Image.new('RGB', (40, 20)).save(source)
            trash = root / 'trash'
            trash.mkdir()
            store = DataStore(root / 'data.json')
            distribution = Distribution(store)
            for name in ('A', 'B'):
                store.save_profile(name, {})
                destination = root / name
                destination.mkdir()
                self.assertEqual(distribution.apply(name, source, {'target': destination}, {'target'}), [])
            old_records = store.records_for_original(source)
            operation_id, operation = prepare_discard(store, source, trash)
            self.assertEqual(finish_discard(store, operation_id), [])
            self.assertFalse(source.exists())
            self.assertTrue(Path(operation['backup']).exists())
            for record in old_records.values():
                self.assertFalse(Path(record['outputs']['target']['path']).exists())
            self.assertEqual(undo_discard(store, operation_id), [])
            self.assertTrue(source.exists())
            self.assertFalse(Path(operation['backup']).exists())
            for record in store.records_for_original(source).values():
                self.assertTrue(Path(record['outputs']['target']['path']).exists())

    def test_modified_copy_blocks_discard_before_original_is_removed(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / 'bild.jpg'
            Image.new('RGB', (40, 20)).save(source)
            trash, destination = root / 'trash', root / 'target'
            trash.mkdir()
            destination.mkdir()
            store = DataStore(root / 'data.json')
            store.save_profile('A', {})
            Distribution(store).apply('A', source, {'target': destination}, {'target'})
            copy = Path(store.records_for_original(source)['A']['outputs']['target']['path'])
            copy.write_bytes(b'changed')
            operation_id, operation = prepare_discard(store, source, trash)
            with self.assertRaises(ChangedFileError):
                finish_discard(store, operation_id)
            self.assertTrue(source.exists())
            self.assertEqual(copy.read_bytes(), b'changed')
            self.assertTrue(Path(operation['backup']).exists())

    def test_partial_undo_can_be_retried(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / 'bild.jpg'
            Image.new('RGB', (40, 20)).save(source)
            trash, destination = root / 'trash', root / 'target'
            trash.mkdir()
            destination.mkdir()
            store = DataStore(root / 'data.json')
            store.save_profile('A', {})
            Distribution(store).apply('A', source, {'target': destination}, {'target'})
            operation_id, operation = prepare_discard(store, source, trash)
            self.assertEqual(finish_discard(store, operation_id), [])
            destination.rmdir()
            self.assertTrue(undo_discard(store, operation_id))
            self.assertTrue(source.exists())
            self.assertTrue(Path(operation['backup']).exists())
            destination.mkdir()
            self.assertEqual(undo_discard(store, operation_id), [])
            self.assertTrue(source.exists())

    def test_preparation_preserves_original_and_all_profile_records(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / 'bild.jpg'
            source.write_bytes(b'original')
            trash = root / 'trash'
            trash.mkdir()
            store = DataStore(root / 'data.json')
            for name in ('A', 'B'):
                store.save_profile(name, {})
                store.save_original(name, source, {'signature': file_signature(source), 'outputs': {}})
            operation_id, operation = prepare_discard(store, source, trash)
            self.assertEqual(source.read_bytes(), b'original')
            self.assertEqual(Path(operation['backup']).read_bytes(), b'original')
            self.assertEqual(set(operation['profiles']), {'A', 'B'})
            self.assertEqual(DataStore(store.path).data['operations'][operation_id], operation)

    def test_original_changed_since_distribution_is_not_moved(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / 'bild.jpg'
            source.write_bytes(b'original')
            trash = root / 'trash'
            trash.mkdir()
            store = DataStore(root / 'data.json')
            store.save_profile('A', {})
            store.save_original('A', source, {'signature': file_signature(source), 'outputs': {}})
            source.write_bytes(b'new')
            with self.assertRaises(ChangedFileError):
                prepare_discard(store, source, trash)
            self.assertEqual(source.read_bytes(), b'new')
            self.assertEqual(list(trash.iterdir()), [])

    def test_journal_failure_preserves_original(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / 'bild.jpg'
            source.write_bytes(b'original')
            trash = root / 'trash'
            trash.mkdir()
            store = DataStore(root / 'data.json')
            with patch.object(store, 'save_operation', side_effect=OSError('disk error')):
                with self.assertRaises(OSError):
                    prepare_discard(store, source, trash)
            self.assertEqual(source.read_bytes(), b'original')
