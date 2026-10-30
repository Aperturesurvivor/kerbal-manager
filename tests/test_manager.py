import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from kerbal.catalog import Catalog, compatible
from kerbal.ckan import CKAN, parse_changes
from kerbal.engine import Engine, now
from kerbal.files import ManagerError, copy_profile, independent_copy, managed_root, profile_fingerprint, stage_restore


def game(root):
    root.mkdir(parents=True)
    (root / "GameData/Squad").mkdir(parents=True)
    (root / "GameData/Squad/stock.cfg").write_text("stock")
    (root / "GameData/OriginalMod").mkdir()
    (root / "GameData/OriginalMod/value.cfg").write_text("original")
    (root / "readme.txt").write_text("Version 1.12.5\n")
    (root / "buildID.txt").write_text("build id = 03190\n")
    (root / "saves/career").mkdir(parents=True)
    (root / "saves/career/persistent.sfs").write_text("career data")
    (root / "settings.cfg").write_text("original settings")
    return root


def metadata(root):
    file = root / "catalog.json"
    mods = [{"identifier": "ModuleManager", "name": "Module Manager", "version": "4.2.3", "ksp_version_min": "1.8", "ksp_version_max": "1.12"}, {"identifier": "Waterfall", "name": "Waterfall Core", "version": "0.11.0", "ksp_version_min": "1.8", "ksp_version_max": "1.12", "depends": [{"name": "ModuleManager"}]}]
    file.write_text(json.dumps({"available_modules": {m["identifier"]: {"module_version": {m["version"]: m}} for m in mods}}))
    return file


class FilesTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.root = Path(self.temp.name)
        # These fixtures contain a handful of bytes; test the production space guard separately.
        self.space = patch('kerbal.files.shutil.disk_usage', return_value=type('Usage', (), {'free': 20 * 1024**3})())
        self.space.start()
    def tearDown(self): self.space.stop(); self.temp.cleanup()

    def test_clean_profile_does_not_copy_mods_or_saves(self):
        source = game(self.root / "source")
        target = self.root / "clean"
        copy_profile(source, target)
        self.assertTrue((target / "GameData/Squad/stock.cfg").is_file())
        self.assertFalse((target / "GameData/OriginalMod").exists())
        self.assertEqual(list((target / "saves").iterdir()), [])
        self.assertEqual((source / "GameData/OriginalMod/value.cfg").read_text(), "original")

    def test_clones_have_independent_writable_inodes(self):
        source = game(self.root / "source")
        target = self.root / "clone"
        copy_profile(source, target, mode="clone", include_saves=True)
        a, b = source / "GameData/OriginalMod/value.cfg", target / "GameData/OriginalMod/value.cfg"
        self.assertNotEqual(a.stat().st_ino, b.stat().st_ino)
        b.write_text("changed")
        self.assertEqual(a.read_text(), "original")
        self.assertTrue((target / "saves/career/persistent.sfs").is_file())

    def test_nested_profile_target_is_refused(self):
        source = game(self.root / "source")
        with self.assertRaises(ManagerError): copy_profile(source, source / "nested")

    def test_existing_target_is_never_replaced(self):
        source = game(self.root / "source"); target = self.root / "existing"; target.mkdir()
        (target / "keep").write_text("preserve")
        with self.assertRaises(ManagerError): copy_profile(source, target)
        self.assertEqual((target / "keep").read_text(), "preserve")

    def test_external_install_is_view_only(self):
        source = game(self.root / "source")
        with self.assertRaises(ManagerError): managed_root({"id": "x", "path": str(source), "managed": False}, self.root)

    def test_escaping_mod_symlink_blocks_mutation(self):
        root = game(self.root / "profiles/test")
        outside = self.root / "other"; outside.mkdir()
        (root / "GameData/escape").symlink_to(outside, target_is_directory=True)
        with self.assertRaises(ManagerError): managed_root({"id": "test", "path": str(root), "managed": True}, self.root)

    def test_snapshot_restore_keeps_current_saves(self):
        root = game(self.root / "profile"); snap = self.root / "snap"; snap.mkdir()
        independent_copy(root / "GameData", snap / "GameData")
        (root / "GameData/OriginalMod/value.cfg").write_text("new")
        (root / "saves/career/persistent.sfs").write_text("new progress")
        stage_restore(root, snap)
        self.assertEqual((root / "GameData/OriginalMod/value.cfg").read_text(), "original")
        self.assertEqual((root / "saves/career/persistent.sfs").read_text(), "new progress")
        (root / "GameData/OriginalMod/value.cfg").write_text("after restore")
        self.assertEqual((snap / "GameData/OriginalMod/value.cfg").read_text(), "original")

    def test_profile_fingerprint_detects_external_edit(self):
        root = game(self.root / "profile"); before = profile_fingerprint(root)
        (root / "GameData/OriginalMod/value.cfg").write_text("different")
        self.assertNotEqual(before, profile_fingerprint(root))

    def test_real_operations_keep_five_gib_headroom(self):
        from kerbal.files import check_space
        with patch('kerbal.files.shutil.disk_usage', return_value=type('Usage', (), {'free': 4 * 1024**3})()):
            with self.assertRaises(ManagerError): check_space(self.root)


class AvailabilityTests(unittest.TestCase):
    def test_incomplete_installation_is_unavailable_without_losing_selection(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            engine = Engine(home=root / 'manager', catalog_file=metadata(root), discover=False)
            source = game(root / 'source')
            profile = engine.register(source)
            (source / 'buildID.txt').unlink()
            state = engine.bootstrap()
            self.assertFalse(state['profiles'][0]['available'])
            self.assertEqual(state['active'], profile['id'])
            self.assertEqual(state['inventory'], {'managed': [], 'unmanaged': []})
            self.assertTrue(state['catalog']['available'])


class ResolverTests(unittest.TestCase):
    def setUp(self): self.temp = tempfile.TemporaryDirectory(); self.root = Path(self.temp.name); self.catalog = Catalog(metadata(self.root))
    def tearDown(self): self.temp.cleanup()

    def test_partial_game_bounds_include_patch_versions(self):
        self.assertTrue(compatible({"ksp_version_min": "1.8", "ksp_version_max": "1.12"}, "1.12.5"))
        self.assertFalse(compatible({"ksp_version_max": "1.11"}, "1.12.5"))
        self.assertFalse(compatible({"ksp_version": "1.12.3"}, "1.12.5"))

    def test_real_ckan_format_expands_required_dependency(self):
        output = "About to install:\n\n * Module Manager 4.2.3 (ksp.sarbian.com, 61.6 KiB)\n * Waterfall Core 0.11.0 (github.com, 5.9 MiB)\n\nContinue? [Y/n] \nInstallation aborted: User declined install list\n"
        result = parse_changes(output, "install", self.catalog)
        self.assertEqual([m["id"] for m in result], ["ModuleManager", "Waterfall"])

    def test_unrecognized_or_unconfirmed_plan_is_refused(self):
        for output in ["Unknown mod", "About to install:\n * Waterfall Core 0.11.0", "About to install:\n * Unexpected Mod 9\nContinue? [Y/n]"]:
            with self.assertRaises(ManagerError): parse_changes(output, "install", self.catalog)

    def test_removal_includes_dependents_in_review(self):
        installed = {m["identifier"]: m for versions in self.catalog.load().modules.values() for m in versions}
        result = parse_changes("About to remove:\n * Module Manager 4.2.3\n * Waterfall Core 0.11.0\nContinue? [Y/n]", "remove", self.catalog, installed)
        self.assertEqual(len(result), 2)

    def fake_client(self):
        file = self.root / "fake-ckan"
        file.write_text('#!' + sys.executable + '\nimport sys,pathlib\nroot=pathlib.Path(sys.argv[sys.argv.index("--gamedir")+1])\nprint("About to install:\\n * Waterfall Core 0.11.0\\n\\nContinue? [Y/n] ",end="",flush=True)\nanswer=sys.stdin.readline().strip().lower()\nif answer=="y":\n (root/"unexpected-write").write_text("installed")\n print("done")\nelse:\n print("Installation aborted: User declined install list")\n sys.exit(1)\n')
        file.chmod(0o755)
        return CKAN(str(file))

    def test_preview_declines_without_file_changes(self):
        client = self.fake_client()
        client.preview(self.root, "install", ["Waterfall"])
        self.assertFalse((self.root / "unexpected-write").exists())

    def test_apply_never_approves_changed_plan(self):
        client = self.fake_client()
        def reject(_): raise ManagerError("Plan mismatch")
        with self.assertRaises(ManagerError): client.execute(self.root, "install", ["Waterfall"], approve=reject)
        self.assertFalse((self.root / "unexpected-write").exists())

    def test_apply_handles_non_newline_confirmation(self):
        client = self.fake_client()
        client.execute(self.root, "install", ["Waterfall"], approve=lambda output: parse_changes(output, "install", self.catalog))
        self.assertTrue((self.root / "unexpected-write").exists())

    def test_stale_review_is_rejected_before_calling_ckan(self):
        home = self.root / "state"
        engine = Engine(home=home, catalog_file=self.catalog.file, ckan=self.fake_client(), discover=False)
        profile_root = game(home / "profiles/test")
        p = {"id": "test", "name": "Test", "path": str(profile_root), "managed": True, "version": "1.12.5"}
        engine.store.put("profile", "test", p)
        requests = [{"type": "install", "id": "Waterfall", "version": "0.11.0"}]
        engine.store.put("queue", "test", requests)
        engine.catalog.load()
        engine.store.put("plan", "old", {"id": "old", "profile": "test", "used": False, "catalog": engine.catalog.fingerprint, "fingerprint": profile_fingerprint(profile_root), "requests": requests, "created": now()})
        (profile_root / "GameData/OriginalMod/value.cfg").write_text("external change")
        job = engine.apply("old")
        deadline = time.monotonic() + 5
        while engine.get_job(job["id"])["status"] in ("running", "queued") and time.monotonic() < deadline: time.sleep(.02)
        job = engine.get_job(job["id"])
        self.assertEqual(job["status"], "failed")
        self.assertIn("changed after review", job["message"])
        self.assertFalse((profile_root / "unexpected-write").exists())


if __name__ == "__main__": unittest.main()
