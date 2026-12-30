"""Time alignment, listening copies and numerical diagnostics on generated signals."""
from array import array
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import wave


SCRIPTS = Path(__file__).resolve().parents[1] / "skills/remix-critic/scripts"
RATE = 24000


def tone(path, left=2000, right=2000, pad=0, hz=2150):
    data = array("h", [0] * (2 * pad))
    for i in range(RATE * 2):
        a = math.sin(2 * math.pi * hz * i / RATE)
        data.extend((round(left * a), round(right * a)))
    if sys.byteorder != "little":
        data.byteswap()
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(data.tobytes())


class Phrase(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root = Path(d.name)
        self.mix = self.root / "voice and band.wav"
        self.bed = self.root / "bed.wav"
        self.directory = self.root / "local checks"
        tone(self.mix)
        tone(self.bed, 8000, 8000)
        self.args = [self.mix, self.directory, "--at", "0:01", "--before", ".5", "--after", ".5"]

    def cli(self, *argv, ok=True):
        p = subprocess.run([sys.executable, str(SCRIPTS / self.script), *argv],
                           capture_output=True, text=True)
        if ok:
            self.assertEqual(p.returncode, 0, p.stderr)
            return json.loads(p.stdout)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("HOLD", p.stderr)
        return p.stderr


class PassageTest(Phrase):
    script = "passage.py"

    def test_time_map_and_same_gain_null(self):
        tone(self.bed, pad=RATE // 2)
        result = self.cli(*self.args, "--stage", "reopen", "1.5", self.bed, "--null", "mix", "reopen")
        self.assertTrue(result["null"]["identical_after_gain"])
        self.assertEqual(result["frames"], 48000)
        self.assertEqual(result["stages"]["reopen"]["start_sample"], 48000)
        for name in ("mix", "mono", "quiet", "small", "reopen"):
            self.assertTrue((self.directory / (name + ".wav")).stat().st_size > 10000)
        data = (self.directory / "passage.json").read_bytes()
        self.cli(*self.args, ok=False)
        self.assertEqual((self.directory / "passage.json").read_bytes(), data)

    def test_one_sample_error_survives(self):
        tone(self.bed, pad=1)
        result = self.cli(*self.args, "--stage", "print", "1", self.bed, "--null", "mix", "print")
        self.assertGreater(result["null"]["residual_relative_db"], -10)

    def test_dominant_backing(self):
        row = self.cli(*self.args, "--stage", "bed", "1", self.bed, "--focus", "mix", "bed")["focus"]
        self.assertEqual(row["overlap_seconds"], 1)
        self.assertAlmostEqual(row["presence_db"], -12.04, delta=.1)
        self.assertEqual(row["listen_at_mix_seconds"]["possible_masking"], [[.5, 1.5]])
        self.assertEqual(row["mono_loss_db"], 0.)

    def test_marked_word_can_be_shorter_than_a_warning(self):
        row = self.cli(*self.args, "--before", ".2", "--after", ".2",
                       "--stage", "bed", "1", self.bed, "--focus", "mix", "bed")["focus"]
        self.assertEqual(row["listen_at_mix_seconds"]["possible_masking"], [])
        self.assertEqual(row["marked_window"]["mix_seconds"], [1, 1.2])
        self.assertAlmostEqual(row["marked_window"]["presence_db"], -12.04, delta=.1)

    def test_fold_and_silent_partner(self):
        tone(self.mix, 3000, -3000)
        tone(self.bed, 0, 0)
        row = self.cli(*self.args, "--stage", "bed", "1", self.bed, "--focus", "mix", "bed")["focus"]
        self.assertEqual(row["overlap_seconds"], 0)
        self.assertIsNone(row["stereo_db"])
        self.assertIsNone(row["presence_db"])
        self.assertEqual(row["listen_at_mix_seconds"]["mono_loss"], [[.5, 1.5]])

    def side_arguments(self, mode="dip"):
        # Key sounds for the first second. The destination sustains through
        # the second one, allowing a release to be distinguished from a trim.
        args = [*self.args, "--rate", "48000"]
        for stage in ("keyoff", "keyon", "dry", "wet"):
            path = self.root / (stage + ".wav")
            with wave.open(str(path), "wb") as f:
                f.setnchannels(1)
                f.setsampwidth(2)
                f.setframerate(48000)
                data = array("h")
                for n in range(96000):
                    active = n < 48000
                    amount = 5000 if active or not stage.startswith("key") else 0
                    if stage == "keyon" and mode == "changed":
                        amount //= 2
                    if stage == "wet" and (mode == "trim" or (active and mode == "dip")):
                        amount //= 2
                    data.append(round(amount * math.sin(2 * math.pi * n / 48)))
                if sys.byteorder != "little":
                    data.byteswap()
                f.writeframes(data.tobytes())
            args.extend(("--stage", stage, ".95", path))
        return [*args, "--sidechain", "keyoff", "keyon", "dry", "wet"]

    def test_in_context_sidechain(self):
        report = self.cli(*self.side_arguments())["sidechain"]
        self.assertTrue(report["key_identical"])
        self.assertTrue(report["marked_window"]["key_active"])
        self.assertAlmostEqual(report["largest_active_dip"]["destination_delta_db"], -6.02, places=2)
        self.assertEqual(report["recovery_example"]["destination_delta_db"], 0)

    def test_sidechain_holds_on_changed_key_no_effect_and_constant_trim(self):
        for mode, reason in (("changed", "Key changed"), ("dry", "No clear dip"),
                             ("trim", "No clear recovery")):
            with self.subTest(mode=mode):
                self.assertIn(reason, self.cli(*self.side_arguments(mode), ok=False))
                self.assertFalse(self.directory.exists())

    def test_sidechain_refuses_different_clocks_and_duplicate_tracks(self):
        args = self.side_arguments()
        at = args.index("keyon") + 1
        args[at] = "1.0"
        self.assertIn("one clock", self.cli(*args, ok=False))
        args[at] = ".95"
        args[at+1] = args[args.index("keyoff")+2]
        self.assertIn("four separate", self.cli(*args, ok=False))

    def test_refuses_incomplete_or_ambiguous_stages(self):
        for extra in (["--stage", "x", "2", self.mix], ["--stage", "x", ".2", self.mix],
                      ["--stage", "x", "0:99", self.mix], ["--stage", "small", "1", self.bed],
                      ["--stage", "../etc", "1", self.mix], ["--stage", "x", "1", self.mix, "--null", "mix", "x"],
                      ["--gain-db", "6"], ["--stage", "x", "1", self.bed, "--focus", "x", "missing"]):
            with self.subTest(extra=extra):
                self.cli(*self.args, *extra, ok=False)
                self.assertFalse(self.directory.exists())


try:
    import numpy as np
    import scipy
    import soundfile as sf
except ImportError:
    sf = None


@unittest.skipUnless(sf, "Optional vowel tool needs NumPy, SciPy and SoundFile")
class VowelTest(Phrase):
    script = "vowel.py"

    def setUp(self):
        super().setUp()
        self.out = self.root / "edit.wav"
        self.opts = [self.mix, self.out, "--start", ".4", "--end", "1.5"]

    def test_local_gain_and_identical_clocks(self):
        tone(self.mix, 2000, -2000)
        before, sr = sf.read(self.mix)
        result = self.cli(*self.opts, "--edge", "1", "165", "7", "30", "--dip", "2150", "70", "-3")
        after, rate = sf.read(self.out)
        self.assertEqual(sr, rate)
        self.assertEqual(after.shape, before.shape)
        self.assertEqual(result["frames"], [9600, 36000])
        self.assertTrue(np.array_equal(after[:9601], before[:9601]))
        self.assertTrue(np.array_equal(after[35999:], before[35999:]))
        self.assertGreater(result["max_displacement_ms"], 0)
        self.assertLess(result["max_displacement_ms"], 3.75)
        self.assertLess(np.max(abs(after[:, 0] + after[:, 1])), .00008)
        self.assertLess(np.std(after[16000:18500]), .8 * np.std(before[16000:18500]))
        self.cli(*self.opts, "--dip", "500", "40", "-1", ok=False)

    def test_signed_edge_and_movement_bypass(self):
        tone(self.mix, hz=220)
        x, rate = sf.read(self.mix)
        for i, step in enumerate((200, -200, 0)):
            out = self.root / f"{i}.wav"
            args = [self.mix, out, "--start", ".4", "--end", "1.6",
                    "--edge", "1", str(step or 200), "6", "40"]
            self.cli(*args, "--amount", "0" if not step else ".45")
            y, _ = sf.read(out)
            if step == 0:
                self.assertTrue(np.array_equal(x, y))
                continue
            # Rising and falling steps should move frequency in opposite
            # directions on either side of the marked transition.
            for t, direction in ((.984, 1), (1.016, -1)):
                mid = round(rate * t)
                slope = np.polyfit(np.arange(300), np.unwrap(np.angle(
                    scipy.signal.hilbert(y[:, 0])))[mid-150:mid+150], 1)[0]
                hz = slope * rate / (2 * math.pi)
                self.assertGreater((hz - 220) * direction * np.sign(step), 1)

    def test_no_damage_on_invalid_markers(self):
        initial = self.mix.read_bytes()
        for extra in ([], ["--edge", "1", "100", "40", "10"], ["--edge", ".1", "20", "7", "34"],
                      ["--edge", "1", "900", "1", "190", "--amount", "1"],
                      ["--edge", "1", "nan", "1", "30"], ["--dip", "1000", "50", "2"]):
            with self.subTest(extra=extra):
                self.cli(*self.opts, *extra, ok=False)
                self.assertFalse(self.out.exists())
                self.assertEqual(self.mix.read_bytes(), initial)
