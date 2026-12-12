import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from data_store import DataStore
from distribution import ChangedFileError, Distribution


class DistributionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.source = self.root / 'original.jpg'
        Image.new('RGB', (40, 20)).save(self.source)
        self.a = self.root / 'a'
        self.b = self.root / 'b'
        self.a.mkdir()
        self.b.mkdir()
        self.store = DataStore(self.root / 'data.json')
        self.store.save_profile('P', {})
        self.service = Distribution(self.store)
        self.destinations = {'a': self.a, 'b': self.b}

    def test_multiple_targets_repeat_and_deselect(self):
        self.assertEqual(self.service.apply('P', self.source, self.destinations, {'a', 'b'}), [])
        before = self.service.record('P', self.source)['outputs']
        self.assertEqual(self.service.apply('P', self.source, self.destinations, {'a', 'b'}), [])
        self.assertEqual(self.service.record('P', self.source)['outputs'], before)
        self.assertEqual(self.service.apply('P', self.source, self.destinations, {'b'}), [])
        self.assertFalse(Path(before['a']['path']).exists())
        self.assertTrue(Path(before['b']['path']).exists())
        self.assertTrue(self.source.exists())

    def test_modified_copy_needs_permission(self):
        self.service.apply('P', self.source, self.destinations, {'a'})
        path = Path(self.service.record('P', self.source)['outputs']['a']['path'])
        path.write_bytes(b'changed')
        errors = self.service.apply('P', self.source, self.destinations, set())
        self.assertTrue(errors)
        self.assertTrue(path.exists())
        self.assertEqual(self.service.apply('P', self.source, self.destinations, set(),
                                            allow_changed=lambda _: True), [])
        self.assertFalse(path.exists())

    def test_copy_changed_again_during_confirmation_is_not_removed(self):
        self.service.apply('P', self.source, self.destinations, {'a'})
        path = Path(self.service.record('P', self.source)['outputs']['a']['path'])
        path.write_bytes(b'changed')
        def mutate_and_accept(current):
            current.write_bytes(b'changed again')
            return True
        errors = self.service.apply('P', self.source, self.destinations, set(),
                                    allow_changed=mutate_and_accept)
        self.assertTrue(errors)
        self.assertEqual(path.read_bytes(), b'changed again')

    def test_failed_removal_record_write_remains_recoverable(self):
        self.service.apply('P', self.source, self.destinations, {'a'})
        with patch.object(self.store, 'save_original', side_effect=OSError('disk error')):
            self.assertTrue(self.service.apply('P', self.source, self.destinations, set()))
        self.assertIn('a', self.service.record('P', self.source)['outputs'])
        self.assertEqual(self.service.apply('P', self.source, self.destinations, set()), [])
        self.assertNotIn('a', self.service.record('P', self.source)['outputs'])

    def test_partial_failure_and_retry_does_not_duplicate(self):
        destinations = {'a': self.a, 'b': self.root / 'missing'}
        errors = self.service.apply('P', self.source, destinations, {'a', 'b'})
        self.assertTrue(errors)
        recorded = self.service.record('P', self.source)['outputs']['a']
        destinations['b'].mkdir()
        self.assertEqual(self.service.apply('P', self.source, destinations, {'a', 'b'}), [])
        self.assertEqual(self.service.record('P', self.source)['outputs']['a'], recorded)
        self.assertEqual(len(list(self.a.iterdir())), 1)

    def test_restore_distribution_recreates_removed_and_removes_added(self):
        self.assertEqual(self.service.apply('P', self.source, self.destinations, {'a'}, 17, 71), [])
        previous = self.service.record('P', self.source)
        self.assertEqual(self.service.apply('P', self.source, self.destinations, {'b'}, 20, 80), [])
        self.assertEqual(self.service.restore('P', self.source, previous), [])
        result = self.service.record('P', self.source)['outputs']
        self.assertEqual(set(result), {'a'})
        self.assertEqual((result['a']['max_side'], result['a']['quality']), (17, 71))
        self.assertEqual(list(self.b.iterdir()), [])
        with Image.open(result['a']['path']) as image:
            self.assertEqual(image.size, (17, 9))

    def test_missing_copy_is_recreated_and_changed_original_rejected(self):
        self.service.apply('P', self.source, self.destinations, {'a'})
        Path(self.service.record('P', self.source)['outputs']['a']['path']).unlink()
        self.assertEqual(self.service.apply('P', self.source, self.destinations, {'a'}), [])
        Image.new('RGB', (40, 20), 'red').save(self.source)
        with self.assertRaises(ChangedFileError):
            self.service.apply('P', self.source, self.destinations, {'a'})

    def test_journal_failure_removes_untracked_copy(self):
        with patch.object(self.store, 'save_original', side_effect=OSError('disk error')):
            self.assertTrue(self.service.apply('P', self.source, self.destinations, {'a'}))
        self.assertEqual(list(self.a.iterdir()), [])

    def test_empty_destination_is_not_treated_as_current_directory(self):
        self.assertTrue(self.service.apply('P', self.source, {'a': ''}, {'a'}))
        self.assertEqual(self.service.record('P', self.source)['outputs'], {})
