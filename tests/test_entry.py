import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("as4_data_entry", ROOT / "scripts/as4_entry.py")
entry = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(entry)


class EntryTests(unittest.TestCase):
    def test_setup_and_research_use_the_same_as4_checkout(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "as4"
            for name in ("research", "papers", "scripts"):
                (root / name).mkdir(parents=True)
            (root / "research/STATE.json").write_text(json.dumps({"project_id": "as4-classification"}))
            for path in ("research/plan_ja.tex", "papers/as4.tex", "scripts/cloud_codex_setup.sh", "scripts/cloud_research_start.py"):
                (root / path).write_text("fixture")
            with mock.patch.object(entry.subprocess, "call", return_value=0) as call:
                self.assertEqual(entry.main(["--as4-root", str(root), "--setup", "--plan"]), 0)
                command = call.call_args.args[0]
                self.assertEqual(command[:2], ["bash", str(root / "scripts/cloud_codex_setup.sh")])
                self.assertIn("--plan", command)
                self.assertEqual(call.call_args.kwargs["cwd"], root)
                self.assertEqual(call.call_args.kwargs["env"]["AS4_DATA_ROOT"], str(entry.DATA_ROOT))
                self.assertEqual(entry.main(["--as4-root", str(root), "--json"]), 0)
                self.assertEqual(call.call_args.args[0][1], str(root / "scripts/cloud_research_start.py"))
                self.assertIn("--json", call.call_args.args[0])

    def test_invalid_explicit_checkout_does_not_fall_back(self):
        with tempfile.TemporaryDirectory() as temporary:
            with self.assertRaisesRegex(ValueError, "does not identify"):
                entry.find_as4(temporary)


if __name__ == "__main__":
    unittest.main()
