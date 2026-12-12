import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

import fotoshrink


class GuiFlowTests(unittest.TestCase):
    def test_mpo_jpg_export_and_advance_with_space(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source, target = root / 'source', root / 'target'
            source.mkdir()
            target.mkdir()
            photo = source / 'photo1.jpg'
            Image.new('RGB', (40, 20), 'red').save(
                photo, format='MPO', save_all=True,
                append_images=[Image.new('RGB', (40, 20), 'blue')])
            Image.new('RGB', (40, 20)).save(source / 'photo2.jpg')
            with patch.object(fotoshrink, 'settings_path', return_value=root / 'settings.json'):
                try:
                    app = fotoshrink.App()
                except tk.TclError as exc:
                    self.skipTest(f'Tk nicht verfügbar: {exc}')
                try:
                    app.withdraw()
                    app.targets = [{'id': 'a', 'name': 'Ziel', 'key': 'F', 'folder': str(target)}]
                    app.rebuild_targets()
                    app.source = str(source)
                    app.store.save_profile(app.profile_name, app.current_settings())
                    app.open_source(app.source)
                    app.state_data.selected = {'F'}
                    event = type('Event', (), {'widget': app.canvas, 'state': 0, 'keysym': 'space'})()
                    app.keypress(event)
                    outputs = list(target.iterdir())
                    self.assertEqual(len(outputs), 1)
                    with Image.open(outputs[0]) as result:
                        self.assertEqual(result.format, 'JPEG')
                        self.assertGreater(result.getpixel((0, 0))[0], 200)
                    self.assertEqual(app.state_data.index, 1)
                finally:
                    app.close()

    def test_distribution_discard_and_undo_on_temporary_photos(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source_folder, target, trash = (root / name for name in ('source', 'target', 'trash'))
            for path in (source_folder, target, trash):
                path.mkdir()
            photo = source_folder / 'photo.jpg'
            Image.new('RGB', (40, 20)).save(photo)
            with patch.object(fotoshrink, 'settings_path', return_value=root / 'settings.json'):
                try:
                    app = fotoshrink.App()
                except tk.TclError as exc:
                    self.skipTest(f'Tk nicht verfügbar: {exc}')
                try:
                    app.withdraw()
                    app.targets = [{'id': 'a', 'name': 'Ziel', 'key': 'F', 'folder': str(target)}]
                    app.rebuild_targets()
                    app.source, app.discard_folder = str(source_folder), str(trash)
                    app.store.save_profile(app.profile_name, app.current_settings())
                    app.open_source(app.source)
                    app.state_data.selected = {'F'}
                    app.confirm()
                    self.assertEqual(len(list(target.iterdir())), 1)
                    self.assertTrue(photo.exists())
                    app.open_source(app.source)
                    self.assertIn(photo, app.state_data.records)
                    self.assertEqual(app.state_data.selected, {'F'})
                    app.discard()
                    self.assertFalse(photo.exists())
                    self.assertEqual(list(target.iterdir()), [])
                    app.undo()
                    self.assertTrue(photo.exists())
                    self.assertEqual(len(list(target.iterdir())), 1)
                    app.undo()
                    self.assertTrue(photo.exists())
                    self.assertEqual(list(target.iterdir()), [])
                finally:
                    app.close()

    def test_progress_is_loaded_after_restart(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source, target = root / 'source', root / 'target'
            source.mkdir()
            target.mkdir()
            photo = source / 'photo.jpg'
            Image.new('RGB', (40, 20)).save(photo)
            with patch.object(fotoshrink, 'settings_path', return_value=root / 'settings.json'):
                try:
                    app = fotoshrink.App()
                except tk.TclError as exc:
                    self.skipTest(f'Tk nicht verfügbar: {exc}')
                app.withdraw()
                app.targets = [{'id': 'a', 'name': 'Ziel', 'key': 'F', 'folder': str(target)}]
                app.rebuild_targets()
                app.source = str(source)
                app.store.save_profile(app.profile_name, app.current_settings())
                app.open_source(app.source)
                app.state_data.selected = {'F'}
                app.confirm()
                app.close()
                restored = fotoshrink.App()
                try:
                    restored.withdraw()
                    self.assertIn(photo, restored.state_data.records)
                    self.assertEqual(restored.state_data.selected, {'F'})
                finally:
                    restored.close()
