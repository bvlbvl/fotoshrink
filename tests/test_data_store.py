import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from data_store import DataStore, copy_exclusive_verified, file_signature


class DataStoreTests(unittest.TestCase):
    def test_verified_copy_never_overwrites_or_removes_source(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / 'source.jpg'
            target = Path(folder) / 'target.jpg'
            source.write_bytes(b'original')
            target.write_bytes(b'existing')
            with self.assertRaises(FileExistsError):
                copy_exclusive_verified(source, target)
            self.assertEqual(target.read_bytes(), b'existing')
            target.unlink()
            with patch('data_store.os.fsync', side_effect=OSError('disk error')):
                with self.assertRaises(OSError):
                    copy_exclusive_verified(source, target)
            self.assertFalse(target.exists())
            self.assertEqual(source.read_bytes(), b'original')
            self.assertEqual(copy_exclusive_verified(source, target), file_signature(source))
            self.assertEqual(target.read_bytes(), b'original')

    def test_signature_detects_file_changes(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'bild.jpg'
            path.write_bytes(b'original')
            before = file_signature(path)
            path.write_bytes(b'veraendert')
            self.assertNotEqual(before, file_signature(path))

    def test_profiles_and_originals_survive_restart(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            store = DataStore(root / 'data.json')
            store.save_profile('Familie', {'source': str(root / 'Quelle')})
            store.save_profile('Reise', {'source': str(root / 'Andere')})
            first = root / 'a' / 'bild.jpg'
            second = root / 'b' / 'bild.jpg'
            store.save_original('Familie', first, {'outputs': ['familie.jpg']})
            store.save_original('Reise', first, {'outputs': ['reise.jpg']})
            store.save_original('Reise', second, {'outputs': ['andere.jpg']})
            loaded = DataStore(root / 'data.json')
            self.assertEqual(loaded.data['last_profile'], 'Reise')
            self.assertEqual(set(loaded.records_for_original(first)), {'Familie', 'Reise'})
            self.assertEqual(loaded.records_for_original(second)['Reise']['outputs'], ['andere.jpg'])

    def test_write_failure_does_not_change_published_data(self):
        with tempfile.TemporaryDirectory() as folder:
            store = DataStore(Path(folder) / 'data.json')
            store.save_profile('A', {'value': 1})
            with patch('data_store.os.replace', side_effect=OSError('disk error')):
                with self.assertRaises(OSError):
                    store.save_profile('A', {'value': 2})
            self.assertEqual(store.data['profiles']['A']['settings']['value'], 1)
            self.assertEqual(DataStore(store.path).data['profiles']['A']['settings']['value'], 1)

    def test_updating_one_profile_keeps_other_profile_progress(self):
        with tempfile.TemporaryDirectory() as folder:
            store = DataStore(Path(folder) / 'data.json')
            store.save_profile('A', {'quality': 80})
            store.save_profile('B', {'quality': 90})
            source = Path(folder) / 'bild.jpg'
            store.save_original('A', source, {'outputs': ['a.jpg']})
            store.save_profile('B', {'quality': 75})
            reopened = DataStore(store.path)
            self.assertEqual(reopened.records_for_original(source)['A']['outputs'], ['a.jpg'])
            self.assertEqual(reopened.data['profiles']['B']['settings']['quality'], 75)

    def test_recovery_operation_is_durable_and_removable(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'data.json'
            store = DataStore(path)
            operation = {'original': 'bild.jpg', 'phase': 'prepared'}
            store.save_operation('123', operation)
            self.assertEqual(DataStore(path).data['operations']['123'], operation)
            with patch('data_store.os.replace', side_effect=OSError('disk error')):
                with self.assertRaises(OSError):
                    store.remove_operation('123')
            self.assertIn('123', DataStore(path).data['operations'])
            store.remove_operation('123')
            self.assertNotIn('123', DataStore(path).data['operations'])

    def test_invalid_store_is_not_silently_overwritten(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'data.json'
            path.write_text('{broken', encoding='utf-8')
            with self.assertRaises(ValueError):
                DataStore(path)
            self.assertEqual(path.read_text(encoding='utf-8'), '{broken')
