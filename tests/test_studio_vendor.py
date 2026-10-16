import hashlib
import json
from pathlib import Path
import unittest


class VendorTests(unittest.TestCase):
    def test_renderer_matches_approved_pinned_files(self):
        root=Path(__file__).resolve().parent.parent/'web/vendor/three'
        manifest=json.loads((root/'manifest.json').read_text())
        self.assertEqual(manifest['commit'],'0af9729d0c143a86a1d725d6e2c3ad83301f3f34')
        for item in manifest['files']:
            data=(root/item['file']).read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest(),item['sha256'])


if __name__=='__main__':unittest.main()
