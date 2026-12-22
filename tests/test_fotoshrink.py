import tempfile
import unittest
from pathlib import Path
from types import MethodType, SimpleNamespace
from unittest.mock import Mock
from PIL import Image
from data_store import DataStore
from fotoshrink import App, ReviewState, find_photos, load_photo, validate_settings, save_settings, load_settings


class ReviewTests(unittest.TestCase):
    def test_consecutive_discards_advance_to_next_photo(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source, trash = root / 'source', root / 'trash'
            source.mkdir()
            trash.mkdir()
            photos = [source / f'photo{i}.jpg' for i in range(1, 7)]
            for photo in photos:
                Image.new('RGB', (40, 20)).save(photo)
            store = DataStore(root / 'data.json')
            store.save_profile('Test', {})
            app = SimpleNamespace(source=str(source), discard_folder=str(trash),
                                  store=store, profile_name='Test', targets=[], recursive=False,
                                  history=[], status=Mock(), show_current=Mock(), allow_changed=Mock(),
                                  confirm_key='SPACE', discard_key='D')
            for method in ('open_source', 'sync_records', 'discard', 'move'):
                setattr(app, method, MethodType(getattr(App, method), app))
            app.open_source(app.source)
            app.move(1)
            widget = SimpleNamespace(winfo_toplevel=lambda: app)
            event = SimpleNamespace(widget=widget, state=0, keysym='d')
            for current, following in zip(photos[1:], photos[2:] + photos[:1]):
                self.assertEqual(app.state_data.photos[app.state_data.index], current)
                App.keypress(app, event)
                self.assertFalse(current.exists())
                self.assertEqual(app.state_data.photos[app.state_data.index], following)
            App.keypress(app, event)
            self.assertEqual(app.state_data.photos, [])
            self.assertEqual(app.state_data.index, 0)

    def test_keyboard_with_numlock_and_control(self):
        calls = []
        app = SimpleNamespace(targets=[{'key': 'F'}], confirm_key='SPACE', discard_key='D',
                              toggle=lambda key: calls.append(key), confirm=lambda: calls.append('confirm'),
                              discard=lambda: calls.append('discard'), move=lambda step, **kwargs: calls.append(step),
                              fit=lambda: calls.append('fit'))
        widget = SimpleNamespace(winfo_toplevel=lambda: app)
        for key in ('f', 'Right', 'space', 'd', '0'):
            self.assertEqual(App.keypress(app, SimpleNamespace(widget=widget, state=0x8, keysym=key)), 'break')
        self.assertEqual(calls, ['F', 1, 'confirm', 'discard', 'fit'])
        App.keypress(app, SimpleNamespace(widget=widget, state=0x4, keysym='f'))
        self.assertEqual(len(calls), 5)

    def test_single_target_shortcut_confirms_immediately(self):
        app = SimpleNamespace(targets=[{'key': 'F'}], confirm_key='SPACE', discard_key='D',
                              state_data=ReviewState([Path('photo.jpg')]), refresh=Mock(), confirm=Mock())
        app.toggle = MethodType(App.toggle, app)
        widget = SimpleNamespace(winfo_toplevel=lambda: app)
        App.keypress(app, SimpleNamespace(widget=widget, state=0, keysym='f'))
        self.assertEqual(app.state_data.selected, {'F'})
        app.confirm.assert_called_once_with()

    def test_multiple_target_shortcut_still_waits_for_confirmation(self):
        app = SimpleNamespace(targets=[{'key': 'F'}, {'key': 'R'}], confirm_key='SPACE', discard_key='D',
                              state_data=ReviewState([Path('photo.jpg')]), refresh=Mock(), confirm=Mock())
        app.toggle = MethodType(App.toggle, app)
        widget = SimpleNamespace(winfo_toplevel=lambda: app)
        App.keypress(app, SimpleNamespace(widget=widget, state=0, keysym='f'))
        self.assertEqual(app.state_data.selected, {'F'})
        app.confirm.assert_not_called()

    def test_settings_round_trip(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'config' / 'einstellungen.json'
            data = {'source': 'Fotos', 'resolution': 2560, 'discard_key': 'D',
                    'discard_folder': 'Auffang', 'confirm_key': 'SPACE',
                    'targets': [{'name': name, 'key': key, 'folder': name}
                                for name, key in [('Familie', 'F'), ('Reise', 'R'), ('Beste', 'B')]]}
            save_settings(path, data)
            self.assertEqual(load_settings(path), data)
            data['resolution'] = 2048
            save_settings(path, data)
            self.assertEqual(load_settings(path)['resolution'], 2048)

    def test_variable_targets_and_umlauts_round_trip(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'settings.json'
            data = {'source': 'Bilder/Grüße', 'resolution': 2560, 'discard_key': 'D',
                    'discard_folder': 'Aussortiert', 'confirm_key': 'SPACE',
                    'targets': [{'name': 'Schöne Grüße', 'key': 'S', 'folder': 'München'}]}
            for count in (0, 1, 4):
                data['targets'] = [{'name': 'Grüße', 'key': key, 'folder': 'München'}
                                   for key in 'SABC'[:count]]
                save_settings(path, data)
                self.assertEqual(load_settings(path), data)

    def test_find_photos_natural_and_nonrecursive(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name in ('Foto10.JPG', 'Foto2.jpeg', 'ignored.png'):
                (root / name).touch()
            (root / 'sub').mkdir()
            (root / 'sub' / 'Foto1.jpg').touch()
            self.assertEqual([p.name for p in find_photos(root)], ['Foto2.jpeg', 'Foto10.JPG'])

    def test_recursive_search_excludes_destination_subtrees(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name in ('Fotos', 'Ausgabe', 'Ausgabe/nested', 'Auffang'):
                (root / name).mkdir()
            for name in ('Fotos/Foto10.jpg', 'Fotos/Foto2.jpg', 'Ausgabe/a.jpg',
                         'Ausgabe/nested/b.jpg', 'Auffang/c.jpg'):
                (root / name).touch()
            photos = find_photos(root, True, [root / 'Ausgabe', root / 'Auffang'])
            self.assertEqual([p.name for p in photos], ['Foto2.jpg', 'Foto10.jpg'])

    def test_selection_and_progress_are_per_photo(self):
        state = ReviewState([Path('a.jpg'), Path('b.jpg')])
        self.assertFalse(state.confirm())
        state.selected.update(('F', 'R'))
        self.assertTrue(state.confirm())
        self.assertEqual(state.index, 1)
        self.assertEqual(state.selected, set())
        state.move(-1)
        self.assertEqual(state.selected, {'F', 'R'})
        self.assertEqual(len(state.records), 1)
        state.confirm()
        self.assertEqual(len(state.records), 1)

    def test_settings_validate_conflicts_and_resolution(self):
        targets = [{'name': 'Familie', 'key': 'f', 'folder': ''},
                   {'name': 'Reise', 'key': 'r', 'folder': ''}]
        self.assertEqual(validate_settings('2560', targets, 'd', 'SPACE'), 2560)
        with self.assertRaises(ValueError):
            validate_settings('2560', targets, 'F', 'SPACE')
        with self.assertRaises(ValueError):
            validate_settings('0', targets, 'D', 'SPACE')

    def test_discarded_photo_has_no_selected_target(self):
        state = ReviewState([Path('a.jpg'), Path('b.jpg')])
        state.records[Path('a.jpg')] = frozenset({'__discarded__'})
        state.move(1)
        state.move(-1)
        self.assertEqual(state.selected, set())

    def test_preview_applies_exif_orientation(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'photo.jpg'
            image = Image.new('RGB', (40, 20))
            exif = image.getexif()
            exif[274] = 6
            image.save(path, exif=exif)
            preview, size = load_photo(path)
            self.assertEqual(size, (20, 40))
            self.assertEqual(preview.size, size)


if __name__ == '__main__':
    unittest.main()
