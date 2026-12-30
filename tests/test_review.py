"""Exercise the CLI using temporary test signals and synthetic decisions."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TOOL = Path(__file__).resolve().parents[1] / "skills/remix-critic/scripts/review.py"


class ReviewTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.audio = self.root / "mix with spaces.wav"
        self.record = self.root / "review.json"
        self.signal(self.audio)
        self.options = [self.audio, self.record, "--take", "B", "--role", "beat"]

    def signal(self, path, gain=1):
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "lavfi",
                        "-i", "sine=frequency=440:duration=2", "-af", f"volume={gain}",
                        str(path)], check=True)

    def cli(self, *args, ok=True):
        result = subprocess.run([sys.executable, str(TOOL), *args], capture_output=True,
                                text=True)
        if ok:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("HOLD", result.stderr)
        return result.stdout

    def prepare(self, *extra):
        self.cli("prepare", *self.options, "--critic", "one", "--critic", "two", *extra)
        return json.loads(self.record.read_text())

    def fixture(self, *extra):
        data = self.prepare(*extra)
        data["technical_check"] = "Synthetic test only"
        for review in data["reviews"].values():
            review.update(listener_type="human", independent=True, heard_in_full=True,
                          would_replay=True, verdict="PASS",
                          keep={"seconds": 0.0, "reason": "test observation A"},
                          weakest={"seconds": 1.1, "reason": "test observation B"})
        self.record.write_text(json.dumps(data))
        return data

    def test_pending_and_overwrite(self):
        self.prepare()
        self.cli("check", *self.options, ok=False)
        self.cli("prepare", *self.options, "--critic", "one", ok=False)

    def test_approval_is_file_take_and_role_specific(self):
        self.fixture()
        self.assertIn("PASS", self.cli("check", *self.options))
        self.cli("check", self.audio, self.record, "--take", "A", "--role", "beat", ok=False)
        self.cli("check", *self.options[:-1], "master", ok=False)
        self.signal(self.audio, 0.5)
        self.cli("check", *self.options, ok=False)

    def test_one_veto_or_invalid_evidence_holds(self):
        data = self.fixture()
        for key, value in [("verdict", "REVISE"), ("verdict", "HOLD"),
                           ("listener_type", "text"), ("independent", False),
                           ("heard_in_full", False), ("would_replay", False),
                           ("blockers", ["click"]), ("keep", {"seconds": 2, "reason": "x"}),
                           ("weakest", {"seconds": False, "reason": "x"}),
                           ("keep", {"seconds": 1, "reason": " "})]:
            with self.subTest(key=key, value=value):
                entry = data["reviews"]["two"]
                original = entry[key]
                entry[key] = value
                self.record.write_text(json.dumps(data))
                self.cli("check", *self.options, ok=False)
                entry[key] = original
        del data["reviews"]["two"]
        self.record.write_text(json.dumps(data))
        self.cli("check", *self.options, ok=False)

    def test_timed_concerns_need_an_independent_recheck(self):
        data = self.fixture("--concern", "0:01.25", "test edge")
        self.assertEqual(data["concerns"][0]["seconds"], 1.25)
        self.cli("check", *self.options, ok=False)
        data["concerns"][0].update(evidence="Test oscillator", action="Replaced test ramp")
        data["reviews"]["one"]["rechecks"][0]["heard"] = "Test ramp"
        self.record.write_text(json.dumps(data))
        self.cli("check", *self.options, ok=False)
        entry = data["reviews"]["two"]["rechecks"][0]
        entry.update(seconds=1, heard="Test ramp")
        self.record.write_text(json.dumps(data))
        self.cli("check", *self.options, ok=False)
        entry.update(seconds=1.25)
        self.record.write_text(json.dumps(data))
        self.assertIn("PASS", self.cli("check", *self.options))
        del data["concerns"]
        self.record.write_text(json.dumps(data))
        self.cli("check", *self.options, ok=False)

    def test_outside_or_ambiguous_times(self):
        for stamp in ("-1", "0:60", "nan", "2.0", "1:0:00"):
            self.cli("prepare", *self.options, "--critic", "one", "--concern", stamp, "test", ok=False)
            self.assertFalse(self.record.exists())

    def test_bad_audio_and_corrupt_record(self):
        self.record.write_text("broken")
        self.cli("check", *self.options, ok=False)
        self.audio.write_bytes(b"bad")
        self.cli("prepare", self.audio, self.root / "new.json", "--take", "A",
                 "--role", "master", "--critic", "one", ok=False)
        self.signal(self.audio, 0)
        self.cli("prepare", self.audio, self.root / "new.json", "--take", "A",
                 "--role", "master", "--critic", "one", ok=False)

    def test_overloaded_export(self):
        self.signal(self.audio, 15)
        self.fixture()
        self.cli("check", *self.options, ok=False)

    def test_blind_pair_has_matching_loudness(self):
        other = self.root / "quiet.wav"
        self.signal(other, 0.25)
        folder = self.root / "pair"
        self.cli("compare", self.audio, other, folder)
        self.cli("compare", self.audio, other, folder, ok=False)
        key = json.loads((folder / "private-key.json").read_text())
        self.assertEqual({item["source"] for item in key.values()},
                         {str(file.resolve()) for file in (self.audio, other)})
        levels = []
        for tag in ("A", "B"):
            record = self.root / (tag + ".json")
            self.cli("prepare", folder / (tag + ".wav"), record, "--take", tag,
                     "--role", "test", "--critic", "one")
            levels.append(json.loads(record.read_text())["measurements"]["integrated_lufs"])
        self.assertLess(abs(levels[0] - levels[1]), 0.2)


if __name__ == "__main__":
    unittest.main()
