"""Opt in with HEMO_ROOT pointing at a trusted built checkout. No devices or live editor."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1] / "skills/remix-critic"
ROOT = os.environ.get("HEMO_ROOT")
LISTEN = os.environ.get("HEMO_LISTEN") or str(Path(ROOT or ".") / ".tools/hemo-listen")
BAND = os.environ.get("HEMO_BAND") or str(Path(ROOT or ".") / ".tools/hemo-band")


def guide(name):
    return (SKILL / "references" / (name + ".md")).read_text(encoding="utf-8")


def examples(name):
    return [json.loads(text) for text in re.findall(r"```json\n([\s\S]*?)\n```", guide(name))]


def run(*args):
    return subprocess.run([str(x) for x in args], capture_output=True, text=True, timeout=240)


@unittest.skipUnless(ROOT, "Set HEMO_ROOT for tests with Hemo's real editor and mixer")
class Hemo(unittest.TestCase):
    def setUp(self):
        self.assertTrue(shutil.which("node"), "Node required for engine tests")
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.folder = Path(d.name)
        self.request = self.folder / "request.json"
        self.saved = self.folder / "test song.hemo.json"

    def invoke(self, *argv, fails=False):
        result = run("node", SKILL / "scripts/hemo.mjs", ROOT, *argv)
        if fails:
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("HOLD", result.stderr)
            return result.stderr
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def edit(self, request, *argv, fails=False):
        self.request.write_text(json.dumps(request))
        return self.invoke("rehearse", self.request, *argv, fails=fails)

    def seed(self):
        r = self.edit(examples("hemo-orders")[0], "--test-copy", self.saved)
        self.assertEqual(r["status"], "REHEARSED")
        self.assertEqual(r["did"]["done"], 7)
        return str(r["testCopy"]["piece"])

    def test_catalog_documentation_and_audio(self):
        data = self.invoke("catalog")
        engine = self.invoke("verify")
        self.assertEqual(engine["wasm_sha256"], data["wasm_sha256"])
        self.assertEqual(engine["orders"], len(data["order"]))
        self.assertEqual(engine["noteTools"], len(data["tool"]))
        self.assertEqual(set(engine["instrumentPeak"]), set(data["sound"]))
        self.assertEqual(set(engine["effectDifference"]), set(data["effect"]))
        self.assertLess(engine["sidechainDb"]["during"], -2)
        self.assertLess(abs(engine["sidechainDb"]["after"]), .5)
        for kind, ref in (("order", "hemo-orders"), ("tool", "hemo-orders"),
                          ("sound", "hemo-mixer"), ("effect", "hemo-mixer")):
            material = guide(ref)
            for word in data[kind]:
                self.assertIn("`" + word + "`", material, word)
        fields = self.invoke("lookup", "order")["rows"]
        for row in fields:
            match = re.match(r"order (\S+) \(([^)]*)\)", row)
            if match:
                name, args = match.groups()
                self.assertIn("| `" + name + "` | " + ("`" + args + "`" if args else "—") + " |",
                              guide("hemo-orders"), name)
        self.assertIn("Dips under", self.invoke("lookup", "effect", "compressor")["rows"][0])

    def test_library_names_and_generation(self):
        result = self.invoke("verify-library")
        for name in ("preset", "kit", "scale", "tuning"):
            self.assertGreater(result["selected"][name], 0)
            self.assertEqual(result["counts"][name], result["selected"][name])
        self.assertEqual(result["selected"]["styles"], result["counts"]["stylesInSource"])
        for row in result["overlaps"]:
            self.assertGreater(row["pads"], 1)
            self.assertIn(row["useForKit"], guide("hemo-mixer"))
        for item in result["ambiguous"]:
            self.assertIn(item["label"], guide("hemo-mixer"))
        requests = examples("hemo-orders")
        self.assertEqual(len(self.edit(requests[2])["routing"]), 2)
        drum = self.edit(requests[3])["routing"][0]
        self.assertEqual(drum["engine"], "kit")
        self.assertGreater(drum["pads"], 1)
        self.assertIn("djembe", self.edit({"piece": "new", "orders": [
            {"do": "channel.add", "name": "Hand", "sound": "djembe"}]})["choices"])

    def test_rehearsal_and_audio_detector_on_saved_copy(self):
        piece = self.seed()
        original = self.saved.read_bytes()
        available = self.invoke("inspect", self.saved)["pieces"]
        self.assertEqual(available, [{"id": int(piece), "name": "Pulse test", "channels": 2}])
        first = self.invoke("inspect", self.saved, "Pulse test")
        self.assertEqual(str(first["piece"]), piece)
        req = examples("hemo-mixer")[0]
        req["piece"] = piece
        trial = self.folder / "trial.hemo.json"
        r = self.edit(req, self.saved, "--test-copy", trial)
        self.assertEqual(r["did"]["done"], 2)
        self.assertEqual(r["changedPatterns"], [])
        route = self.invoke("inspect", trial, piece)["routing"][1]["detector"]
        self.assertEqual(route["mode"], "external audio")
        self.assertTrue(route["noteDipReplaced"])
        self.assertEqual(route["noteDipDb"], 0)
        self.assertEqual(route["source"], "Lead")
        self.assertEqual(route["compressors"], [r["did"]["made"][0]["id"]])
        req = examples("hemo-orders")[1]
        req["piece"] = piece
        edits = self.edit(req, trial)["changedPatterns"]
        self.assertEqual([p["name"] for p in edits], ["Pulse"])
        self.assertEqual(edits[0]["changedNotes"], 2)
        self.assertIn("vel", edits[0]["firstChanges"][0]["values"])
        self.assertEqual(self.saved.read_bytes(), original)

    def test_lesson_branches_change_backing_timing_and_preserve_lead(self):
        piece = self.seed()
        source = self.saved.read_bytes()
        direct = examples("tutorials")[0]
        direct["piece"] = piece
        risk = "r:1 [D3!75 A3!60]:.5 r:2.5"
        self.assertIn(risk, guide("tutorials"))
        prints, audio = [], []
        for name, beat in (("base", 0), ("direct", .5), ("risk", 1)):
            session = self.saved
            if beat:
                request = json.loads(json.dumps(direct))
                if name == "risk":
                    request["orders"][0]["text"] = risk
                session = self.folder / (name + ".hemo.json")
                result = self.edit(request, self.saved, "--test-copy", session)
                changes = result["changedPatterns"]
                self.assertEqual([p["name"] for p in changes], ["Bed"])
                notes = [n["added"] for n in changes[0]["firstChanges"] if "added" in n]
                self.assertEqual(sorted((n["key"], n["vel"], n["t"]) for n in notes),
                                 [(50, .75, beat), (57, .60, beat)])
            self.assertIn("104 bpm", self.invoke("inspect", session, piece)["text"])
            buses = self.folder / (name + "-tracks")
            wav = self.folder / (name + ".wav")
            report = run(BAND, session, "--piece", piece, "--buses", buses, "--channels",
                         "--out", wav, "--review", "general", "--strict")
            self.assertEqual(report.returncode, 0, report.stderr)
            guitar = next(channel for channel in json.loads(report.stdout)["channels"]
                          if channel["name"] == "Guitar")
            self.assertAlmostEqual(guitar["measure"]["onsets"][0], beat * 60 / 104, delta=.015)
            lanes = json.loads((buses / "buses.json").read_text())["lanes"]
            track = next(ln["file"] for ln in lanes if ln["name"] == "Lead")
            prints.append(hashlib.sha256((buses / track).read_bytes()).hexdigest())
            audio.append(wav)
        self.assertEqual(len(set(prints)), 1)
        self.assertEqual(self.saved.read_bytes(), source)
        folder = self.folder / "blind"
        comparison = run(sys.executable, SKILL / "scripts/review.py", "compare",
                         audio[0], audio[1], folder, "--also", audio[2])
        self.assertEqual(comparison.returncode, 0, comparison.stderr)
        key = json.loads((folder / "private-key.json").read_text())
        self.assertEqual(len({v["copy_sha256"] for v in key.values()}), 3)

    def test_refusals_clamps_and_existing_output_hold(self):
        piece = self.seed()
        original = self.saved.read_bytes()
        bad = [{"do": "channel.set", "channel": "Unknown", "gain": -1},
               {"do": "fx.add", "channel": "Lead", "kind": "compressor", "dials": {"ratio": 999}},
               {"do": "fx.add", "channel": "Lead", "kind": "compressor", "dials": {"nonsense": 1}}]
        destination = self.folder / "never.json"
        for op in bad:
            request = {"piece": piece, "orders": [{"do": "piece.set", "bpm": 110}, op]}
            self.edit(request, self.saved, "--test-copy", destination, fails=True)
            self.assertFalse(destination.exists())
        request = {"piece": piece, "orders": [{"do": "piece.set", "bpm": 110}]}
        self.edit(request, self.saved, "--test-copy", self.saved, fails=True)
        self.edit(request, fails=True)
        self.edit({**request, "piece": "no such piece"}, self.saved, fails=True)
        self.edit({"piece": "new", "orders": []}, fails=True)
        self.assertEqual(self.saved.read_bytes(), original)
        self.assertFalse(list(self.folder.glob(".hemo-test-*")))

    def test_portable_project_preserves_media_and_unrelated_content(self):
        piece = self.seed()
        doc = json.loads(self.saved.read_bytes())
        doc["project"]["scenes"][0]["name"] = "Keep this"
        meta = json.dumps(doc).encode()
        name, payload = b"asset/999/audio", bytes(range(256)) * 5000
        media = struct.pack("<II", len(name), len(payload)) + name + payload
        bundle = struct.pack("<III", 2, 12, len(meta)) + b"project.json" + meta + media
        path, copy = self.folder / "source.hemo", self.folder / "copy.hemo"
        path.write_bytes(bundle)
        change = {"piece": piece, "orders": [{"do": "piece.set", "bpm": 101}]}
        self.edit(change, path, "--test-copy", copy)
        self.assertEqual(path.read_bytes(), bundle)
        saved = copy.read_bytes()
        self.assertTrue(saved.endswith(media))
        self.assertEqual(json.loads(saved[24:-len(media)])["project"]["scenes"], doc["project"]["scenes"])
        self.assertIn("101 bpm", self.invoke("inspect", copy, piece)["text"])
        path.write_bytes(bundle[:-7])
        other = self.folder / "invalid.hemo"
        self.edit(change, path, "--test-copy", other, fails=True)
        self.assertFalse(other.exists())

    def test_saved_song_and_actual_encoded_delivery(self):
        piece = self.seed()
        wav = self.folder / "render.wav"
        report = run(BAND, self.saved, "--piece", piece, "--review", "general",
                     "--strict", "--channels", "--out", wav)
        self.assertEqual(report.returncode, 0, report.stderr)
        data = json.loads(report.stdout)
        self.assertEqual(data["missing"], [])
        self.assertEqual(len(data["channels"]), 2)
        mp3 = self.folder / "encoded.mp3"
        p = run("ffmpeg", "-v", "error", "-i", wav, "-b:a", "256k", mp3)
        self.assertEqual(p.returncode, 0, p.stderr)
        options = ["--hemo-listen", LISTEN, "--hemo-band", BAND, "--piece", piece,
                   "--project", self.saved]
        for audio in (wav, mp3):
            p = run(sys.executable, SKILL / "scripts/review.py", "scan", audio, *options)
            self.assertEqual(p.returncode, 0, p.stderr)
            record = json.loads(p.stdout)
            self.assertEqual(record["status"], "MEASURED ONLY")
            self.assertNotIn("reviews", record)
            self.assertEqual(record["sha256"], hashlib.sha256(audio.read_bytes()).hexdigest())
            self.assertEqual(record["scan"]["session"]["channels"], 2)
            self.assertEqual(record["scan"]["hemo"]["input"],
                             "original PCM" if audio == wav else "decoded float PCM")
        focus = self.folder / "stale.json"
        focus.write_text(json.dumps({"whole": {"seconds": 2, "lufs": -18}, "findings": [],
                                     "missing": [], "focus": {"id": 987654, "name": "Lead",
                                     "active_seconds": 2, "overlap_seconds": 1,
                                     "stereo_db": 0, "mono_db": 0, "presence_db": 0, "issues": []}}))
        result = run(sys.executable, SKILL / "scripts/review.py", "scan", wav, *options,
                     "--listen", focus, "--focus", "Lead")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("absent or renamed", result.stderr)
