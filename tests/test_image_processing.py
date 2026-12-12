import tempfile
import unittest
from pathlib import Path

from PIL import Image

from image_processing import create_jpeg


class ImageProcessingTests(unittest.TestCase):
    def test_mpo_jpeg_exports_first_image(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / 'photo.jpg'
            Image.new('RGB', (40, 20), 'red').save(
                source, format='MPO', save_all=True,
                append_images=[Image.new('RGB', (40, 20), 'blue')])
            before = source.read_bytes()
            output = create_jpeg(source, root, 20)
            self.assertEqual(source.read_bytes(), before)
            with Image.open(output) as image:
                self.assertEqual(image.format, 'JPEG')
                self.assertEqual(image.size, (20, 10))
                self.assertGreater(image.getpixel((0, 0))[0], 200)

    def test_orientation_resize_metadata_and_collision(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source_dir = root / 'Urlaub'
            target = root / 'Ziel'
            source_dir.mkdir()
            target.mkdir()
            source = source_dir / 'Bild.JPG'
            image = Image.new('RGB', (400, 200), 'red')
            exif = image.getexif()
            exif[274] = 6
            exif[270] = 'Testaufnahme'
            image.save(source, exif=exif)
            before = source.read_bytes()
            occupied = target / 'Bild_Urlaub.JPG'
            occupied.write_bytes(b'vorhanden')

            result = create_jpeg(source, target, 100, 80)

            self.assertEqual(result.name, 'Bild_Urlaub_1.JPG')
            self.assertEqual(occupied.read_bytes(), b'vorhanden')
            self.assertEqual(source.read_bytes(), before)
            with Image.open(result) as output:
                self.assertEqual(output.size, (50, 100))
                self.assertNotIn(274, output.getexif())
                self.assertEqual(output.getexif()[270], 'Testaufnahme')

    def test_small_images_not_enlarged_and_invalid_inputs_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / 'small.jpg'
            Image.new('RGB', (20, 10)).save(source)
            output = create_jpeg(source, root, 2560, 80)
            with Image.open(output) as image:
                self.assertEqual(image.size, (20, 10))
            with self.assertRaises(ValueError):
                create_jpeg(source, root, 2560, 101)


if __name__ == '__main__':
    unittest.main()
