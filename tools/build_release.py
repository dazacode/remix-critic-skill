"""Build a self-contained guide and an installable ZIP in a fresh directory."""
import argparse
from pathlib import Path
import re
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "remix-critic"
GUIDES = ["SKILL.md", "references/nick-mira.md", "references/tutorials.md",
          "references/production.md",
          "references/vocal-feedback.md",
          "references/critic.md", "references/review-tool.md", "references/hemo.md",
          "references/hemo-orders.md", "references/hemo-mixer.md"]
FILES = GUIDES + ["agents/openai.yaml", "scripts/review.py", "scripts/passage.py",
                  "scripts/vowel.py", "scripts/preflight.py", "scripts/hemo.mjs",
                  "scripts/engine-check.mjs", "scripts/study.py"]


def standalone():
    sections = {k: (SKILL / k).read_text(encoding="utf-8").strip() for k in GUIDES}
    headings = {}
    for k, text in sections.items():
        name = re.search(r"^# (.+)$", text, re.M).group(1)
        headings[(SKILL / k).resolve()] = "#" + re.sub(r"[^a-z0-9 ]", "", name.lower()).replace(" ", "-")
    result = []
    for path, text in sections.items():
        def link(m):
            target = ((SKILL / path).parent / m.group(2)).resolve()
            return "[" + m.group(1) + "](" + headings[target] + ")"
        text = re.sub(r"\[([^\]]+)\]\(([-a-z0-9./]+\.md)\)", link, text)
        if path == "SKILL.md":
            text = text.replace("# Remix Critic\n", """# Remix Critic

This standalone guide works without local scripts. Where a step mentions a tool, use the equivalent checks in the available editor or DAW. The optional Python and Node helpers are in the [skill ZIP](https://github.com/dazacode/remix-critic-skill/releases/latest/download/remix-critic.zip).
""", 1)
        result.append(text)
    result.append("# License\n\n" + (ROOT / "LICENSE").read_text(encoding="utf-8").strip())
    return "\n\n".join(result) + "\n"


def build(folder):
    text = standalone()
    folder.mkdir()
    (folder / "remix-critic.md").write_text(text, encoding="utf-8")
    with ZipFile(folder / "remix-critic.zip", "x") as archive:
        for name in FILES + ["LICENSE"]:
            source = (ROOT if name == "LICENSE" else SKILL) / name
            if source.is_symlink() or not source.is_file():
                raise ValueError(f"Missing release file {name}")
            info = ZipInfo("remix-critic/" + name)
            info.create_system = 3
            executable = name in ("scripts/hemo.mjs", "scripts/review.py", "scripts/passage.py",
                                  "scripts/vowel.py", "scripts/study.py")
            info.external_attr = (0o100755 if executable else 0o100644) << 16
            archive.writestr(info, source.read_bytes(), compress_type=ZIP_DEFLATED)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    build(parser.parse_args().folder)
