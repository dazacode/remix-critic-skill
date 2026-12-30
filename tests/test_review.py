"""Exercise the CLI using temporary test signals and synthetic decisions."""

import hashlib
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

    def notes(self, data):
        data["technical_check"] = "Synthetic test only"
        data["checks"] = {k: "Inspected test oscillator" for k in data["checks"]}
        data["dispositions"] = ["Intentional fixture" for _ in data["scan"]["warnings"]]
        self.record.write_text(json.dumps(data))

    def sign_fixture(self, data):
        for review in data["reviews"].values():
            review.update(listener_type="human", independent=True, heard_in_full=True,
                          would_replay=True, verdict="PASS",
                          keep={"seconds": 0.0, "reason": "test observation A"},
                          weakest={"seconds": 1.1, "reason": "test observation B"})
        self.record.write_text(json.dumps(data))
        return data

    def fixture(self, *extra):
        data = self.prepare(*extra)
        self.notes(data)
        for it in data["concerns"]:
            it.update(evidence="Test oscillator", action="Replaced test ramp")
        self.record.write_text(json.dumps(data))
        self.assertIn("READY FOR LISTENING", self.cli("ready", *self.options))
        return self.sign_fixture(json.loads(self.record.read_text()))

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
        self.cli("prepare", *self.options, "--critic", "one", ok=False)
        self.assertFalse(self.record.exists())

    def test_ready_is_private_and_does_not_approve(self):
        data = self.prepare()
        self.assertEqual(data["version"], 3)
        self.cli("ready", *self.options, ok=False)
        self.notes(data)
        before = self.record.read_bytes()
        out = self.cli("ready", *self.options)
        self.assertIn("READY FOR LISTENING", out)
        self.assertNotIn("PASS", out)
        approved = json.loads(self.record.read_text())
        self.assertTrue(approved["ready"])
        self.assertEqual(approved["reviews"], data["reviews"])
        self.cli("check", *self.options, ok=False)
        self.record.write_bytes(before)
        self.sign_fixture(data)
        self.cli("ready", *self.options, ok=False)
        self.cli("check", *self.options, ok=False)

    def test_receipt_pins_metadata_producer_and_concerns(self):
        data = self.fixture("--concern", "1.1", "Ambiguous attack")
        for key, value in (("ready", None), ("checks", {}), ("technical_check", "another mix"),
                           ("reviewers", ["two"]), ("concerns", []), ("version", 2),
                           ("dispositions", ["obsolete"]), ("candidate", "stale")):
            with self.subTest(key=key):
                self.record.write_text(json.dumps({**data, key: value}))
                self.cli("check", *self.options, ok=False)
        data["concerns"][0]["evidence"] = "different conclusion"
        self.record.write_text(json.dumps(data))
        self.cli("check", *self.options, ok=False)

    def test_missing_assets_wrong_focus_and_report_changes(self):
        project = self.root / "copy.hemo"
        report = self.root / "report.json"
        project.write_bytes(b"metadata binding fixture")
        args = ["--project", project, "--listen", report]
        focus = {"name": "Lead", "id": 8, "active_seconds": 1.5, "overlap_seconds": 1.2,
                 "mono_db": -2, "stereo_db": -3, "presence_db": 1, "issues": []}
        info = {"whole": {"seconds": 2, "lufs": -18}, "missing": [],
                "focus": focus, "findings": []}
        for override in ({"missing": [7]}, {"findings": [{"kind": "wrong", "what": "late"}]},
                         {"focus": {**focus, "name": "Click"}},
                         {"focus": {**focus, "overlap_seconds": 0}},
                         {"focus": {**focus, "presence_db": None}},
                         {"review": {"status": "clear", "scope": "Incomplete audio and arrangement"}}):
            report.write_text(json.dumps({**info, **override}))
            self.cli("prepare", *self.options, "--critic", "one", *args, "--focus", "Lead", ok=False)
            self.assertFalse(self.record.exists())
        report.write_text(json.dumps(info))
        data = self.prepare(*args, "--focus", "Lead")
        self.notes(data)
        self.cli("ready", *self.options, ok=False)
        self.cli("ready", *self.options, *args)
        self.sign_fixture(json.loads(self.record.read_text()))
        self.cli("check", *self.options, *args)
        report.write_text(json.dumps({**info, "missing": [99]}))
        self.cli("check", *self.options, *args, ok=False)
        report.write_text(json.dumps(info))
        project.write_bytes(b"changed")
        self.cli("check", *self.options, *args, ok=False)

    def test_decoder_holds_on_duration_truncation_and_warns_on_cancellation(self):
        self.cli("prepare", *self.options, "--critic", "one", "--expect", "2.3", ok=False)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
                        "sine=frequency=440:duration=2",
                        "-af", "pan=stereo|c0=c0|c1=-1*c0", str(self.audio)], check=True)
        data = self.prepare("--expect", "2")
        self.assertIsNone(data["scan"]["decoded"]["mono_loss_db"])
        self.assertTrue(data["scan"]["warnings"])
        self.notes(data)
        data["dispositions"][0] = " "
        self.record.write_text(json.dumps(data))
        self.cli("ready", *self.options, ok=False)

    def test_allow_short_audible_clip_without_lufs(self):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
                        "sine=frequency=400:duration=0.2", str(self.audio)], check=True)
        data = self.prepare("--expect", "0.2")
        self.assertIsNone(data["measurements"]["integrated_lufs"])
        self.notes(data)
        self.cli("ready", *self.options)

    def test_missing_reply_and_gap_require_a_decision(self):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
                        "sine=frequency=440:duration=2",
                        "-af", "volume=enable='between(t,0.5,1.3)':volume=0", str(self.audio)], check=True)
        data = self.prepare("--concern", "0.7", "Missing note")
        self.assertEqual(len(data["scan"]["decoded"]["quiet_intervals"]), 1)
        self.notes(data)
        self.cli("ready", *self.options, ok=False)
        data["concerns"][0].update(evidence="planned silence", action="kept")
        self.record.write_text(json.dumps(data))
        self.cli("ready", *self.options)
        data["scan"]["warnings"].clear()
        self.record.write_text(json.dumps(data))
        self.cli("ready", *self.options, ok=False)

    def test_old_records_can_be_checked_but_do_not_authorize_a_new_handoff(self):
        for version in (1, 2):
            data = self.fixture(*(("--concern", "1", "edge") if version == 2 else ()))
            for k in ("candidate", "ready", "scan", "dispositions", "checks"):
                data.pop(k)
            data["version"] = version
            if version == 1:
                del data["concerns"]
            for entry in data["reviews"].values():
                if version == 1:
                    del entry["rechecks"]
                else:
                    entry["rechecks"][0]["heard"] = "edge in fixture"
            self.record.write_text(json.dumps(data))
            self.cli("check", *self.options)
            self.cli("ready", *self.options, ok=False)
            self.record.unlink()

    def test_no_reviewer_or_verdict_for_scan(self):
        data = json.loads(self.cli("scan", self.audio, "--expect", "2"))
        self.assertEqual(data["status"], "MEASURED ONLY")
        self.assertEqual(data["scan"]["decoded"]["seconds"], 2)
        self.assertTrue({"reviews", "reviewers", "ready", "verdict"}.isdisjoint(data))
        self.assertFalse(self.record.exists())
        self.cli("scan", self.audio, "--expect", "32", ok=False)

    def test_passage_binding_checks_file_issues_and_mark(self):
        path = self.root / "passage.json"
        args = ["--passage", path]
        sample = {"stages": {"mix": {"at_seconds": 1, "source_sha256": "wrong"}},
                  "mix_at_seconds": 1, "null": {"identical_after_gain": False},
                  "sidechain": {"key_identical": True, "largest_active_dip": {"destination_delta_db": -2},
                                "recovery_example": {"destination_delta_db": 0},
                                "marked_window": {"key_active": False, "destination_delta_db": 0}}}
        path.write_text(json.dumps(sample))
        self.cli("scan", self.audio, *args, ok=False)
        sample["stages"]["mix"]["source_sha256"] = hashlib.sha256(self.audio.read_bytes()).hexdigest()
        path.write_text(json.dumps(sample))
        data = self.prepare(*args)
        self.assertIn("marked_passage", data["checks"])
        self.assertEqual(len(data["dispositions"]), 2)
        self.notes(data)
        self.cli("ready", *self.options, ok=False)
        self.cli("ready", *self.options, *args)
        self.sign_fixture(json.loads(self.record.read_text()))
        self.cli("check", *self.options, *args)
        sample["sidechain"]["key_identical"] = False
        path.write_text(json.dumps(sample))
        self.cli("check", *self.options, *args, ok=False)
        self.cli("scan", self.audio, *args, ok=False)

    def test_project_duration_prompts_clock_check_but_not_a_focus_window(self):
        path = self.root / "editor.json"
        scan = ["scan", self.audio, "--listen", path]
        path.write_text(json.dumps({"review": {"version": 1, "status": "clear",
            "seconds": 4.2, "issues": [], "scope": "Arrangement and rendered stereo audio"},
            "arrangement": {"active_channels": 2, "truncated": False}}))
        self.assertIn("pickup", json.loads(self.cli(*scan))["scan"]["warnings"][0])
        path.write_text(json.dumps({"whole": {"seconds": 1.2, "lufs": -18},
                                    "missing": [], "findings": []}))
        self.assertEqual(json.loads(self.cli(*scan))["scan"]["warnings"], [])

    def test_hemo_advisory_is_not_automatically_ready(self):
        exe = self.root / "hemo-listen-fixture"
        def setup(status, issues, code=0, scope="Rendered stereo audio"):
            value = {"review": {"version": 1, "profile": "general", "seconds": 2,
                                "status": status, "scope": scope, "issues": issues}}
            exe.write_text("#!/usr/bin/env python3\nimport sys\n"
                           "assert sys.argv[1] == 'review' and '--strict' in sys.argv\n"
                           f"print({json.dumps(value)!r})\nsys.exit({code})\n")
            exe.chmod(0o755)
        flags = ["--hemo-listen", exe]
        for args in [("fix", [{"code": "clipping", "level": "fix"}], 1),
                     ("clear", [{"code": "missing", "level": "fix"}]),
                     ("clear", [], 0, "Score"), ("unknown", []), ("clear", [], 2), ("check", [])]:
            setup(*args)
            self.cli("prepare", *self.options, "--critic", "one", *flags, ok=False)
            self.assertFalse(self.record.exists())
        setup("check", [{"code": "gap", "level": "check", "at": 0.5, "end": 1.2}])
        data = self.prepare(*flags)
        self.assertEqual(data["scan"]["hemo"]["status"], "check")
        self.assertIn("gap", data["scan"]["warnings"][0])
        self.notes(data)
        data["dispositions"] = []
        self.record.write_text(json.dumps(data))
        self.cli("ready", *self.options, ok=False)

    def test_export_and_project_advisories_identify_their_origin(self):
        export = self.root / "test-export"
        band = self.root / "test-band"
        project = self.root / "test-project"
        report = self.root / "test-report"
        project.write_text("fixture")
        review = {"version": 1, "profile": "general", "seconds": 2, "scope": "Rendered stereo audio",
                  "status": "check", "issues": [{"code": "splice", "level": "check", "at": 1.1}]}
        session = {"piece": 5, "missing": [], "whole": {"lufs": -18},
                   "channels": [{"id": 1, "measure": {"lufs": -18}}],
                   "arrangement": {"active_channels": 1, "truncated": False},
                   "review": {**review, "scope": "Arrangement and rendered stereo audio"}}
        report.write_text(json.dumps(session))
        for exe, output in ((export, {"review": review}), (band, session)):
            exe.write_text("#!/usr/bin/env python3\n" + f"print({json.dumps(output)!r})\n")
            exe.chmod(0o755)
        data = self.prepare("--hemo-listen", export, "--hemo-band", band, "--piece", "5",
                            "--project", project, "--listen", report)
        warnings = data["scan"]["warnings"]
        self.assertEqual([note.split(" — ")[0] for note in warnings],
                         ["Export", "Attached report", "Saved project"])
        self.assertTrue(all("splice" in note for note in warnings))
        self.notes(data)
        data["dispositions"].pop()
        self.record.write_text(json.dumps(data))
        self.cli("ready", *self.options, "--project", project, "--listen", report, ok=False)

    def test_cloned_levels_but_changed_bytes_hold(self):
        data = self.prepare()
        self.notes(data)
        self.audio.write_bytes(self.audio.read_bytes() + b"trailing")
        self.cli("ready", *self.options, ok=False)

    def test_lesson_labels_and_missing_experiment_block_review(self):
        for labels in ([" "], ["one", " one "], ["Tip", "tip"]):
            extra = [arg for name in labels for arg in ("--lesson", name)]
            self.cli("prepare", *self.options, "--critic", "one", *extra, ok=False)
            self.assertFalse(self.record.exists())
        labels = ["Screen demo 04:12", "User tip about timing"]
        data = self.prepare("--lesson", labels[0], "--lesson", labels[1])
        self.assertEqual(data["scan"]["lessons"], labels)
        fields = {f"lesson_{i}_{key}" for i in (1, 2)
                  for key in ("evidence", "application", "experiment", "decision")}
        self.assertEqual({k for k in data["checks"] if k.startswith("lesson_")}, fields)
        self.assertTrue(all(data["checks"][k] == "" for k in fields))
        self.notes(data)
        for field in sorted(fields):
            edited = {**data, "checks": {**data["checks"], field: "\t"}}
            self.record.write_text(json.dumps(edited))
            self.cli("ready", *self.options, ok=False)
            self.assertIsNone(json.loads(self.record.read_text())["ready"])
        edited = {**data, "checks": {**data["checks"], "lesson_2_experiment": "TBD..."}}
        self.record.write_text(json.dumps(edited))
        self.cli("ready", *self.options, ok=False)
        self.record.write_text(json.dumps(data))
        self.assertIn("READY FOR LISTENING", self.cli("ready", *self.options))
        self.cli("check", *self.options, ok=False)
        self.assertEqual(data["reviews"], json.loads(self.record.read_text())["reviews"])

    def test_lesson_source_and_decision_are_pinned(self):
        data = self.fixture("--lesson", "User tip on the return")
        self.assertIn("PASS", self.cli("check", *self.options))
        for changed in ({"scan": {**data["scan"], "lessons": ["Another source"]}},
                        {"checks": {**data["checks"], "lesson_1_decision": "Reverted"}},
                        {"scan": {k: v for k, v in data["scan"].items() if k != "lessons"},
                         "checks": {k: v for k, v in data["checks"].items()
                                    if not k.startswith("lesson_")}}):
            self.record.write_text(json.dumps({**data, **changed}))
            self.cli("check", *self.options, ok=False)

    def test_blind_trio_preserves_sources_and_matches_level(self):
        direct = self.root / "direct.wav"
        risk = self.root / "risk.wav"
        self.signal(direct, .55)
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                        "sine=frequency=660:duration=2", "-metadata", "title=Treatment name",
                        "-af", "volume=.2", str(risk)], check=True)
        folder = self.root / "trio"
        sources = {str(p.resolve()): hashlib.sha256(p.read_bytes()).hexdigest()
                   for p in (self.audio, direct, risk)}
        self.cli("compare", self.audio, direct, folder, "--also", risk)
        self.cli("compare", self.audio, direct, folder, "--also", risk, ok=False)
        key = json.loads((folder / "private-key.json").read_text())
        self.assertEqual(set(key), set("ABC"))
        self.assertEqual({item["source"]: item["source_sha256"] for item in key.values()}, sources)
        levels = []
        for tag, details in key.items():
            listening = folder / (tag + ".wav")
            self.assertNotIn(b"Treatment name", listening.read_bytes())
            self.assertEqual(hashlib.sha256(listening.read_bytes()).hexdigest(), details["copy_sha256"])
            self.assertLessEqual(details["gain_db"], 0)
            self.assertEqual(hashlib.sha256(Path(details["source"]).read_bytes()).hexdigest(),
                             details["source_sha256"])
            measurements = json.loads(self.cli("scan", listening))["measurements"]
            self.assertLess(measurements["true_peak_dbtp"], 0)
            self.assertEqual(measurements["integrated_lufs"], details["copy_lufs"])
            self.assertEqual(measurements["true_peak_dbtp"], details["copy_dbtp"])
            levels.append(measurements["integrated_lufs"])
        self.assertLess(max(levels)-min(levels), .2)

    def test_duplicate_take_warning_and_failed_comparison_cleanup(self):
        folder = self.root / "copies"
        self.cli("compare", self.audio, self.audio, folder, "--also", self.root / "absent.wav", ok=False)
        self.assertFalse(folder.exists())
        self.cli("compare", self.audio, self.audio, folder, *(["--also", self.audio]*25), ok=False)
        self.assertFalse(folder.exists())
        out = self.cli("compare", self.audio, self.audio, folder)
        self.assertIn("identical", out)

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
