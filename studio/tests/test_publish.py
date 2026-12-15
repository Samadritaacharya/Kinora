import hashlib
from pathlib import Path
import tempfile
import unittest
import publish

class PublishTests(unittest.TestCase):
    def test_release_allowlist(self):
        files = publish.files()
        self.assertEqual(len(files), len(set(name for name, _, _ in files)))
        self.assertFalse(any(name.split('/')[0] in ('assets','output','projects','library','cache','models') for name, _, _ in files))
        self.assertFalse(any(name.endswith(('.png','.mp4','.safetensors','.env')) for name, _, _ in files))

    def test_preserve_existing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            work = root/'repo'; work.mkdir()
            src = root/'source.py'; src.write_text('safe')
            item = ('studio.py', src, hashlib.sha256(src.read_bytes()).hexdigest())
            (work/'README.md').write_text('keep')
            self.assertEqual(publish.prepare(work,[item]),['studio/studio.py'])
            self.assertEqual((work/'studio/studio.py').read_text(),'safe')
            self.assertEqual((work/'README.md').read_text(),'keep')
            publish.prepare(work,[item])
            (work/'studio/studio.py').write_text('other')
            with self.assertRaises(RuntimeError): publish.prepare(work,[item])
            self.assertEqual((work/'studio/studio.py').read_text(),'other')
