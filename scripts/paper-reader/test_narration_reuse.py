import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from lxml import html
from build_field import narration_routes, narration_text
from narration_reuse import digest, fingerprints, load_tracks, write_bundle


class ReuseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = TemporaryDirectory()
        cls.root = Path(cls.temporary.name)
        cls.docs = {paper + '.md': html.fragment_fromstring(
            '<h1>' + paper + '</h1><p>Approved prose.</p>', create_parent='div')
            for paper in ('first-paper', 'second-paper')}
        cls.content = {Path(paper).stem: narration_text(doc) for paper, doc in cls.docs.items()}
        cls.keys = fingerprints(cls.content)
        cls.fixture = cls.root / 'fixture.mp3'
        subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i',
                        'sine=frequency=440:duration=0.4', '-codec:a', 'libmp3lame',
                        str(cls.fixture)], check=True)
        cls.audio = cls.fixture.read_bytes()

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    def setUp(self):
        self.case = self.root / self._testMethodName
        self.case.mkdir()
        self.bundle = self.case / 'source'
        write_bundle(self.bundle, self.keys, {s: self.audio for s in self.keys})

    def test_warm_rebuild_does_not_need_model(self):
        target = self.case / 'export'
        with patch.dict(os.environ, {'PROVENLOOM_REUSE_AUDIO': str(self.bundle),
                                     'PROVENLOOM_EXPORT_AUDIO': str(target)}, clear=True):
            audio = narration_routes(self.docs, self.docs.__getitem__)
        self.assertEqual(len(audio), 2)
        self.assertEqual(load_tracks(target, self.keys), {s: self.audio for s in self.keys})

    def test_prose_changes_invalidate_only_affected_track(self):
        changed = dict(self.content, **{'first-paper': ['Different words.']})
        updated = fingerprints(changed)
        self.assertNotEqual(updated['first-paper'], self.keys['first-paper'])
        self.assertEqual(updated['second-paper'], self.keys['second-paper'])
        self.assertEqual(set(load_tracks(self.bundle, updated)), {'second-paper'})

    def test_partial_rebuild_renders_only_missing_track(self):
        (self.bundle / 'first-paper.mp3').unlink()
        real_run = subprocess.run
        called = []
        def intercept(args, **kwargs):
            if args[0] != 'fixture-python':
                return real_run(args, **kwargs)
            called.append(json.loads(Path(args[3]).read_bytes()))
            (Path(args[4]) / 'first-paper.mp3').write_bytes(self.audio)
        with patch.dict(os.environ, {'PROVENLOOM_REUSE_AUDIO': str(self.bundle),
                                     'PROVENLOOM_NARRATOR_PYTHON': 'fixture-python',
                                     'PROVENLOOM_NARRATOR_MODEL': 'fixture-model'}, clear=True), \
             patch('build_field.subprocess.run', side_effect=intercept):
            audio = narration_routes(self.docs, self.docs.__getitem__)
        self.assertEqual(called, [{'first-paper': self.content['first-paper']}])
        self.assertEqual(len(audio), 2)

    def test_model_or_renderer_profile_change_invalidates_all(self):
        keys = {s: 'old-profile' for s in self.keys}
        self.assertEqual(load_tracks(self.bundle, keys), {})

    def test_checksum_decode_schema_and_path_fail_closed(self):
        first = self.bundle / 'first-paper.mp3'
        first.write_bytes(b'corrupt')
        self.assertEqual(set(load_tracks(self.bundle, self.keys)), {'second-paper'})
        manifest = self.bundle / 'manifest.json'
        data = json.loads(manifest.read_bytes())
        data['tracks']['first-paper']['sha256'] = digest(b'corrupt')
        manifest.write_text(json.dumps(data))
        self.assertEqual(set(load_tracks(self.bundle, self.keys)), {'second-paper'})
        first.unlink()
        first.symlink_to(self.fixture)
        data['tracks']['first-paper']['sha256'] = digest(self.audio)
        manifest.write_text(json.dumps(data))
        self.assertEqual(set(load_tracks(self.bundle, self.keys)), {'second-paper'})
        manifest.write_text('[]')
        self.assertEqual(load_tracks(self.bundle, self.keys), {})

    def test_miss_requires_pinned_model(self):
        with patch.dict(os.environ, {'PROVENLOOM_REUSE_AUDIO': str(self.case / 'missing')}, clear=True):
            with self.assertRaisesRegex(ValueError, 'pinned narrator'):
                narration_routes(self.docs, self.docs.__getitem__)


if __name__ == '__main__':
    unittest.main()
