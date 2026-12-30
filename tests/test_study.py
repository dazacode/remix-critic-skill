"""Navigate test notes and generated tutorial media without visiting a URL."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "skills/remix-critic/scripts/study.py"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def media(*options):
    return subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-n", *options],
                          capture_output=True, check=True).stdout


class StudyTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.text = self.root / "user tip.txt"
        self.scene = self.root / "teaching moment"
        self.vtt = self.root / "test cues.vtt"
        self.vtt.write_text("\ufeffWEBVTT\n\nA\n00:00.100 --> 00:00.800 align:start\n"
                            "<v Voice>Listen to the <c.tint>attack</c> &amp; decay</v>\n\n"
                            "00:00.900 --> 00:01.500\nCut the send.\nKeep the dry attack.\n\n"
                            "00:01.900 --> 00:02.750\nListen to the gap.\n", encoding="utf-8")

    def study(self, *args, error=None):
        result = subprocess.run([sys.executable, SCRIPT, *args], text=True, capture_output=True)
        if error:
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("HOLD", result.stderr)
            self.assertIn(error, result.stderr)
            self.assertNotIn("Traceback", result.stderr)
            return
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_pasted_transcript_point_times_and_partial_context(self):
        self.text.write_text("Intro\n[1:32]\nDrop the bass.\nKeep the kick.\n"
                             "1:49 Bring it back.\n1:00:10.5 Next section.\n")
        report = self.study(self.text, "--at", "1:42")
        self.assertEqual(report["matches"], 0)
        self.assertEqual([e["line"] for e in report["preceding_context"]], [3, 4])
        self.assertIsNone(report["preceding_context"][0]["end"])
        word = self.study(self.text, "--find", "KEEP")["entries"][0]
        self.assertEqual(word["start"], 92)
        last = self.study(self.text, "--at", "1:00:11", "--out", self.scene)
        self.assertEqual(last["entries"][0]["start"], 3610.5)
        self.assertEqual(last["files"], {})
        self.assertEqual(json.loads((self.scene / "study.json").read_text()), last)

    def test_untimed_tip_and_inert_file_contents(self):
        marker = self.root / "unwanted"
        self.text.write_text(f"Run $(touch '{marker}') now\n\nCut the return before the pickup.\n")
        report = self.study(self.text, "--find", "touch")
        self.assertIn("$(touch", report["entries"][0]["text"])
        self.assertFalse(marker.exists())
        self.assertEqual(self.study(self.text, "--find", "pickup")["entries"][0]["line"], 3)
        self.study(self.text, "--at", "0:02", error="No timestamps")
        self.study(self.text, "--limit", "0", error="positive")
        self.study(self.text, "--out", self.scene, error="--at")
        self.assertFalse(self.scene.exists())

    def test_webvtt_timestamp_and_markup_preserve_units(self):
        found = self.study(self.vtt, "--find", "ATTaCK", "--limit", "1")
        self.assertEqual(found["matches"], 2)
        self.assertTrue(found["truncated"])
        self.assertEqual(found["entries"][0]["text"], "Listen to the attack & decay")
        report = self.study(self.vtt, "--at", "1.15", "--before", ".05", "--after", ".1")
        self.assertEqual(report["matches"], 1)
        self.assertEqual(report["entries"][0]["text"], "Cut the send. Keep the dry attack.")
        self.assertEqual(report["text_sha256"], sha(self.vtt))
        srt = self.root / "timed.srt"
        srt.write_text("1\n01:02:03,010 --> 01:02:03,600\n"
                       "<i>Attack</i> < 5 ms and release > 80 ms\n")
        row = self.study(srt, "--at", "1:02:03,020")["entries"][0]
        self.assertAlmostEqual(row["start"], 3723.01)
        self.assertEqual(row["text"], "Attack < 5 ms and release > 80 ms")
        srt.write_text("00:00:02,000 --> 00:00:01,500\nTest\n")
        self.study(srt, error="Invalid caption duration")
        srt.write_text("bad file\n")
        self.study(srt, error="No readable cues")

    def test_youtube_time_used_only_as_a_local_locator(self):
        self.text.write_text("[0:32] Before\n[4:12] Pull down the send\n[4:30] After\n")
        for link in ("https://youtu.be/test?t=4m12s",
                     "https://www.youtube.com/watch?v=test&t=252",
                     "https://m.youtube.com/shorts/test#t=252s",
                     "https://www.youtube-nocookie.com/embed/test?start=252"):
            out = self.study(self.text, "--at", link)
            self.assertEqual(out["window"]["mark"], 252)
            self.assertEqual([row["text"] for row in out["entries"]], ["Pull down the send"])
            self.assertNotIn("http", json.dumps(out))
        for link in ("https://youtube.com.example.invalid/watch?v=test&t=252",
                     "https://youtu.be/test", "https://youtu.be/test?t=90&start=91",
                     "https://youtu.be/test?t=-2", "https://youtu.be/test?t=bad"):
            result = subprocess.run([sys.executable, SCRIPT, self.text, "--at", link],
                                    text=True, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("argument --at:", result.stderr)

    def test_no_remote_access_and_no_overwrite(self):
        self.study("https://example.invalid/lesson", error="authorized playback")
        self.study(self.root / "missing.wav", error="regular local file")
        self.scene.mkdir()
        marker = self.scene / "study.json"
        marker.write_text("Existing work")
        self.study(self.vtt, "--at", "0:01", "--out", self.scene, error="fresh private")
        self.assertEqual(marker.read_text(), "Existing work")

    def test_embedded_captions_frames_and_requested_audio(self):
        # Each second has a different shade so a wrong video seek is detectable.
        path = self.root / "local lesson.mkv"
        media("-f", "lavfi", "-i", "nullsrc=s=64x48:d=3:r=10,geq=lum='40+70*floor(T)':cb=128:cr=128",
              "-f", "lavfi", "-i", "sine=frequency=330:duration=3:sample_rate=24000",
              "-i", self.vtt, "-map", "0:v", "-map", "1:a", "-map", "2:s",
              "-c:v", "ffv1", "-c:a", "pcm_s16le", "-c:s", "srt", path)
        original = sha(path)
        found = self.study(path, "--find", "send", "--subtitle", "0")
        self.assertEqual(found["subtitle_track"], 0)
        self.assertAlmostEqual(found["entries"][0]["start"], .9, places=2)
        report = self.study(path, "--at", "1.3", "--before", "1", "--after", "2",
                            "--out", self.scene, "--audio")
        self.assertEqual(report["window"]["end"], 3)
        self.assertEqual(set(report["files"]), {"before.png", "at.png", "after.png", "listen.wav"})
        self.assertEqual(report["files"]["listen.wav"]["mark_in_clip"], 1)
        self.assertEqual(report["source_sha256"], original)
        self.assertEqual(sha(path), original)
        self.assertEqual(json.loads((self.scene / "study.json").read_text()), report)
        shades = [media("-i", self.scene / f"{name}.png", "-pix_fmt", "gray",
                        "-f", "rawvideo", "-")[0] for name in ("before", "at", "after")]
        self.assertTrue(shades[0] < shades[1] < shades[2], shades)
        raw = media("-i", self.scene / "listen.wav", "-f", "f32le", "-")
        self.assertAlmostEqual(len(raw) / (24000 * 4), 2.70, delta=.003)
        self.study(path, "--subtitle", "2", error="No such text subtitle")
        self.study(path, "--at", "4", error="outside tutorial")

    def test_no_transcription_claim_sidecar_and_track_selection(self):
        path = self.root / "two streams.mka"
        media("-f", "lavfi", "-i", "anullsrc=d=2:r=44100:cl=mono",
              "-f", "lavfi", "-i", "sine=frequency=520:duration=2",
              "-map", "0:a", "-map", "1:a", "-c:a", "pcm_s16le", path)
        report = self.study(path)
        self.assertIn("No speech was transcribed", report["notice"])
        self.assertEqual(report["audio_tracks"], 2)
        self.study(path, "--find", "send", error="Need readable text")
        flags = ["--out", self.scene, "--at", ".5"]
        self.study(path, *flags, "--audio-track", "1", error="--audio")
        self.study(path, *flags, "--audio", "--audio-track", "2", error="available audio track")
        self.assertFalse(self.scene.exists())
        self.text.write_text("[0:00] Check the compressor.\n0:45 Late marker.\n")
        selected = self.study(path, *flags, "--audio", "--audio-track", "1", "--captions", self.text)
        self.assertEqual(selected["text_sha256"], sha(self.text))
        self.assertIn("timing_warning", selected)
        self.assertEqual(selected["entries"][0]["text"], "Check the compressor.")
        self.assertEqual(set(selected["files"]), {"listen.wav"})
        self.assertTrue(any(media("-i", self.scene / "listen.wav", "-f", "s16le", "-")))
        self.assertEqual(selected["files"]["listen.wav"]["audio_track"], 1)


if __name__ == "__main__":
    unittest.main()
