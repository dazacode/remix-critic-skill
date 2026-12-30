"""The installable skill and the single-file guide cover the same tools."""
from pathlib import Path
import re
import shutil
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]


class PackageTest(unittest.TestCase):
    def test_portable_outputs(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "bundle"
            subprocess.run([sys.executable, ROOT / "tools/build_release.py", output], check=True)
            other = Path(folder) / "repeat"
            subprocess.run([sys.executable, ROOT / "tools/build_release.py", other], check=True)
            for name in ("remix-critic.zip", "remix-critic.md"):
                self.assertEqual((output / name).read_bytes(), (other / name).read_bytes())
            guide = (output / "remix-critic.md").read_text()
            for code in re.findall(r"```json\n([\s\S]*?)\n```", guide):
                json.loads(code)
            for requirement in ("READY FOR LISTENING", "hemo_music_do", "verify-library",
                                "--sidechain", "--focus", "Hemo instruments, effects and sidechains",
                                "Learn a technique", "scripts/study.py", "--also", "--lesson"):
                self.assertIn(requirement, guide)
            headings = {re.sub(r"[^a-z0-9 ]", "", name.lower()).replace(" ", "-")
                        for name in re.findall(r"^# (.+)$", guide, re.M)}
            self.assertFalse(set(re.findall(r"\]\(#([^)]+)\)", guide)) - headings)
            self.assertNotRegex(guide, r"\]\([^)]*\.md\)")
            with zipfile.ZipFile(output / "remix-critic.zip") as z:
                self.assertIsNone(z.testzip())
                expected = {"remix-critic/" + str(path.relative_to(ROOT / "skills/remix-critic"))
                            for path in (ROOT / "skills/remix-critic").rglob("*")
                            if path.suffix in (".md", ".py", ".yaml", ".mjs")}
                self.assertEqual(set(z.namelist()), expected | {"remix-critic/LICENSE"})
                for name in expected:
                    self.assertEqual(z.read(name), (ROOT / "skills" / name).read_bytes())
                z.extractall(folder)
            if shutil.which("node"):
                subprocess.run(["node", Path(folder) / "remix-critic/scripts/hemo.mjs", "--help"],
                               check=True, capture_output=True)
            for script in ("passage", "review", "study"):
                subprocess.run([sys.executable, Path(folder) / f"remix-critic/scripts/{script}.py", "--help"],
                               check=True, capture_output=True)
            lesson = Path(folder) / "lesson.txt"
            lesson.write_text("0:08 Listen through the return.\n", encoding="utf-8")
            found = subprocess.run([sys.executable, Path(folder) / "remix-critic/scripts/study.py",
                                    lesson, "--find", "return"], check=True, capture_output=True)
            self.assertEqual(json.loads(found.stdout)["entries"][0]["start"], 8)
