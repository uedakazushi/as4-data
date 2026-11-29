import argparse
import contextlib
import copy
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import tarfile
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("as4_data_catalog", ROOT / "scripts/catalog.py")
catalog = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(catalog)


def empty():
    return {"schema_version": 1, "repository": catalog.REPOSITORY, "assets": {}}


class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.path = self.root / "catalog.json"
        self.path.write_text(json.dumps(empty()))
        self.source = self.root / "fixed.bin"
        self.source.write_bytes(b"fixed evidence\x00\xff\n")
        self.payload = self.source.read_bytes()
        self.digest = hashlib.sha256(self.payload).hexdigest()
        self.args = argparse.Namespace(catalog=self.path, id="tiny-v1", release_id=7,
                                      asset_id=11, source_file=self.source, format="file",
                                      path="research_inputs/tiny.bin", timeout=10)
        self.release = {"id": 7, "draft": False, "immutable": True, "assets": [{"id": 11}]}
        self.asset = {"id": 11, "name": "fixed.bin", "state": "uploaded",
                      "size": len(self.payload), "digest": "sha256:" + self.digest}

    def api(self, endpoint, timeout, output=None):
        if output is not None:
            output.write(self.payload)
            return None
        if endpoint.endswith("/releases/7"):
            return copy.deepcopy(self.release)
        if "per_page=" in endpoint:
            return []
        return copy.deepcopy(self.asset)

    def run_register(self, api=None):
        with mock.patch.object(catalog, "gh_api", side_effect=api or self.api), contextlib.redirect_stdout(io.StringIO()):
            catalog.register(self.args)

    def test_immutable_registration_and_idempotence(self):
        self.run_register()
        first = self.path.read_bytes()
        registered = catalog.load_catalog(first)["assets"]["tiny-v1"]
        self.assertEqual(registered["sha256"], self.digest)
        self.assertEqual(registered["members"][0]["path"], self.args.path)
        self.run_register()
        self.assertEqual(first, self.path.read_bytes())

    def test_draft_readback_is_separate_from_registration(self):
        self.release.update(draft=True, immutable=False)
        before = self.path.read_bytes()
        with mock.patch.object(catalog, "gh_api", side_effect=self.api):
            item = catalog.verified_upload(self.args)
            self.assertEqual(item["sha256"], self.digest)
            with self.assertRaisesRegex(catalog.CatalogError, "immutable=true"):
                catalog.register(self.args)
        self.assertEqual(before, self.path.read_bytes())

    def test_missing_immutability_and_wrong_release_are_rejected(self):
        before = self.path.read_bytes()
        self.release.pop("immutable")
        with self.assertRaises(catalog.CatalogError):
            self.run_register()
        self.release.update(immutable=True, assets=[])
        with self.assertRaisesRegex(catalog.CatalogError, "does not belong"):
            self.run_register()
        self.assertEqual(before, self.path.read_bytes())

    def test_corrupt_readback_preserves_catalog(self):
        before = self.path.read_bytes()
        def corrupt(endpoint, timeout, output=None):
            if output is not None:
                output.write(b"wrong")
                return None
            return self.api(endpoint, timeout)
        with self.assertRaisesRegex(catalog.CatalogError, "readback bytes differ"):
            self.run_register(corrupt)
        self.assertEqual(before, self.path.read_bytes())

    def test_parallel_catalog_change_is_preserved(self):
        changed = json.dumps(empty(), indent=4) + "\n"
        def parallel(endpoint, timeout, output=None):
            result = self.api(endpoint, timeout, output)
            if output is not None:
                self.path.write_text(changed)
            return result
        with self.assertRaisesRegex(catalog.CatalogError, "catalog changed"):
            self.run_register(parallel)
        self.assertEqual(self.path.read_text(), changed)

    def test_existing_id_cannot_change_but_new_generation_can_coexist(self):
        self.run_register()
        before = self.path.read_bytes()
        self.args.path = "research_inputs/renamed.bin"
        with self.assertRaisesRegex(catalog.CatalogError, "immutable"):
            self.run_register()
        self.assertEqual(before, self.path.read_bytes())
        self.args.id = "tiny-v2"
        self.args.path = "research_inputs/tiny.bin"
        self.run_register()
        self.assertEqual(len(catalog.load_catalog(self.path.read_bytes())["assets"]), 2)

    def test_unsafe_paths_duplicate_keys_and_mismatched_file_members(self):
        self.run_register()
        valid = json.loads(self.path.read_bytes())
        for path in ("../outside", "/work/file", "work/../file", "work/.git/config",
                     "work/.hg/cache", "work/a\\b", "work/a\n", "work//a", "work/./a"):
            with self.subTest(path=path):
                value = copy.deepcopy(valid)
                value["assets"]["tiny-v1"]["members"][0]["path"] = path
                with self.assertRaises(catalog.CatalogError):
                    catalog.validate(value)
        value = copy.deepcopy(valid)
        value["assets"]["tiny-v1"]["members"][0]["size"] = True
        with self.assertRaises(catalog.CatalogError):
            catalog.validate(value)
        with self.assertRaisesRegex(catalog.CatalogError, "duplicate JSON"):
            catalog.load_catalog('{"schema_version":1,"schema_version":1,"repository":"uedakazushi/as4-data","assets":{}}')

    def make_tar(self, records):
        path = self.root / "members.tar.gz"
        with tarfile.open(path, "w:gz") as archive:
            for name, kind in records:
                member = tarfile.TarInfo(name)
                if kind == "file":
                    member.size = len(self.payload)
                    archive.addfile(member, io.BytesIO(self.payload))
                else:
                    member.type = kind
                    member.linkname = "research_inputs/a.bin"
                    archive.addfile(member)
        return path

    def test_tar_payload_is_hashed_and_unsafe_members_are_rejected(self):
        good = self.make_tar([("research_inputs/a.bin", "file"), ("work/b.bin", "file")])
        self.assertEqual([m["sha256"] for m in catalog.tar_members(good)], [self.digest, self.digest])
        cases = [
            [("work/a", tarfile.SYMTYPE)], [("work/a", tarfile.LNKTYPE)],
            [("work/a", tarfile.DIRTYPE)], [("work/a", tarfile.GNUTYPE_SPARSE)],
            [("work/a", "file"), ("work/a", "file")], [("work/../../bad", "file")],
        ]
        for records in cases:
            with self.subTest(records=records):
                path = self.make_tar(records)
                with self.assertRaises((catalog.CatalogError, tarfile.TarError)):
                    catalog.tar_members(path)

    def test_gh_error_does_not_expose_credentials(self):
        failed = subprocess.CompletedProcess([], 1, stdout=b"", stderr=b"SECRET_TOKEN and signed URL")
        with mock.patch.object(catalog.shutil, "which", return_value="/usr/bin/gh"), \
             mock.patch.object(catalog.subprocess, "run", return_value=failed):
            with self.assertRaises(catalog.CatalogError) as caught:
                catalog.gh_api("repos/uedakazushi/as4-data/releases/7", 10)
        self.assertNotIn("SECRET_TOKEN", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
