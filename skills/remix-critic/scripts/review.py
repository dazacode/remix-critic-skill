#!/usr/bin/env python3
"""Measure an export, prepare and verify a private review, or level-match blind alternatives."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import secrets
import subprocess
import sys
import tempfile


def require(condition, message):
    if not condition:
        raise ValueError(message)


def label(value):
    return isinstance(value, str) and bool(value.strip())


def seconds(text):
    parts = text.split(":")
    try:
        value = float(parts[-1])
        if len(parts) == 2 and re.fullmatch(r"[0-9]+", parts[0]) and 0 <= value < 60:
            value += int(parts[0]) * 60
        elif len(parts) != 1:
            raise ValueError()
        if not math.isfinite(value) or value < 0:
            raise ValueError()
        return value
    except (ValueError, OverflowError) as error:
        raise argparse.ArgumentTypeError("Use seconds or M:SS.s") from error


def digest(path):
    require(path.is_file(), f"Expected a regular local file at {path}")
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def run(*args):
    process = subprocess.run(args, capture_output=True, text=True)
    require(process.returncode == 0, process.stderr[-800:] or "Audio command failed")
    return process


def local_input(path):
    require(path.is_file(), f"Expected a local audio file at {path}")
    return ["-protocol_whitelist", "file", "-i", str(path.resolve())]


def measure(path):
    source = local_input(path)
    probe = run("ffprobe", "-v", "error", *source, "-show_entries",
                "format=duration:stream=codec_type", "-of", "json")
    info = json.loads(probe.stdout)
    streams = [s.get("codec_type") for s in info["streams"]]
    require(streams.count("audio") == 1, "Provide a single audio program")
    duration = float(info["format"]["duration"])
    require(math.isfinite(duration) and duration > 0, "Invalid duration")
    scan = run("ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-xerror",
               *source, "-map", "0:a:0", "-af", "loudnorm=print_format=json",
               "-f", "null", "-")
    summary, _ = json.JSONDecoder().raw_decode(scan.stderr[scan.stderr.rindex("{"):])
    loudness = float(summary["input_i"])
    peak = float(summary["input_tp"])
    require(math.isfinite(peak), "No measurable audio")
    return {"seconds": duration, "true_peak_dbtp": peak,
            "integrated_lufs": loudness if math.isfinite(loudness) else None}


def pending(concerns):
    return {"listener_type": "", "independent": False, "heard_in_full": False,
            "keep": {"seconds": None, "reason": ""},
            "weakest": {"seconds": None, "reason": ""},
            "would_replay": None, "blockers": [], "verdict": "HOLD",
            "rechecks": [{"seconds": x["seconds"], "heard": ""} for x in concerns]}


def examine(args):
    import preflight
    fingerprint = digest(args.audio)
    measurements = measure(args.audio)
    scan = preflight.scan(args, measurements)
    require(digest(args.audio) == fingerprint, "Audio changed during scan")
    return fingerprint, measurements, scan


def scan_only(args):
    fingerprint, measurements, scan = examine(args)
    print(json.dumps({"status": "MEASURED ONLY", "sha256": fingerprint,
                      "measurements": measurements, "scan": scan}, indent=2, allow_nan=False))


def prepare(args):
    import preflight
    names = [name.strip() for name in args.critic]
    require(all(names) and len(set(names)) == len(names), "Use distinct reviewer IDs")
    require(label(args.take) and label(args.role), "Specify the take and deliverable")
    lessons = [name.strip() for name in args.lesson or []]
    require(all(lessons) and len({s.casefold() for s in lessons}) == len(lessons),
            "Use distinct, specific lesson labels")
    fingerprint, measurements, scan = examine(args)
    if lessons:
        scan["lessons"] = lessons
    concerns = []
    for at, problem in args.concern or []:
        stamp = seconds(at)
        require(stamp < scan["decoded"]["seconds"] and label(problem),
                "Each concern needs a valid decoded time and a description")
        concerns.append({"seconds": stamp, "reported": problem, "evidence": "", "action": ""})
    record = {"version": 3, "sha256": fingerprint, "take": args.take, "role": args.role,
              "measurements": measurements, "technical_check": "", "reviewers": names,
              "reviews": {name: pending(concerns) for name in names}, "concerns": concerns,
              "scan": scan, "checks": {name: "" for name in preflight.tasks(scan)},
              "dispositions": ["" for _ in scan["warnings"]], "ready": None}
    record["candidate"] = preflight.seal(record)
    with args.record.open("x", encoding="utf-8") as out:
        json.dump(record, out, indent=2, allow_nan=False)
        out.write("\n")
    print("HOLD. Complete the producer checks, then run ready before the critic round.", measurements)
    for n, note in enumerate(scan["warnings"], 1):
        print(f"{n}. {note}")


def check(args):
    import preflight
    require(args.record.is_file(), "Expected an existing local record")
    original = args.record.read_bytes()
    data = json.loads(original.decode("utf-8"))
    version = data["version"]
    require(type(version) is int and version in (1, 2, 3), "Unknown record version")
    require((version >= 2) == ("concerns" in data), "Missing or unexpected concern list")
    if version < 3:
        require(not args.before and not args.listen and not args.project and not args.passage and
                not any(k in data for k in ("scan", "candidate", "ready", "checks", "dispositions")),
                "Prepare a new record before a new listening round")
    require(label(args.take) and label(args.role) and
            (data["take"], data["role"]) == (args.take, args.role), "Wrong take or role")
    require(digest(args.audio) == data["sha256"], "Audio changed. Start a new round")
    measured = measure(args.audio)
    require(measured == data["measurements"], "Measurements changed. Inspect the export")
    require(measured["true_peak_dbtp"] < 0, "Peak at or above 0 dBTP. Inspect and re-export")
    require(label(data["technical_check"]), "Missing technical check notes")
    concerns = data.get("concerns", [])
    duration = data["scan"]["decoded"]["seconds"] if version == 3 else measured["seconds"]
    require(isinstance(concerns, list) and (version != 2 or concerns),
            "The timed concern list is incomplete")
    for issue in concerns:
        stamp = issue["seconds"]
        require(type(stamp) in (int, float) and 0 <= stamp < duration and
                all(label(issue[k]) for k in ("reported", "evidence", "action")),
                "Document the reported moment, evidence and decision")
    names, reviews = data["reviewers"], data["reviews"]
    require(isinstance(names, list) and names and all(map(label, names))
            and isinstance(reviews, dict) and len(names) == len(reviews)
            and set(names) == set(reviews), "Missing or duplicate reviewer")
    if version == 3:
        receipt = preflight.verify(data, args)
        if args.before:
            require(all(reviews[k] == pending(concerns) for k in names),
                    "Start over. Producer checks must precede reviewer input")
            require(data["ready"] in (None, receipt), "Evidence changed. Start a new round")
            data["ready"] = receipt
            preflight.save_ready(args.record, original, data)
            print("READY FOR LISTENING only. Delivery remains HOLD.", args.take, args.role, data["sha256"])
            return
        require(data["ready"] == receipt, "Missing or stale producer checks. Run ready before listening")
    for name in names:
        review = reviews[name]
        require(review["listener_type"] in ("human", "audio-model")
                and review["independent"] is True and review["heard_in_full"] is True,
                f"{name} needs an independent full listen")
        require(review["verdict"] == "PASS" and review["would_replay"] is True
                and review["blockers"] == [], f"{name} has not cleared the export")
        if concerns:
            returns = review["rechecks"]
            require(isinstance(returns, list) and len(returns) == len(concerns),
                    f"{name} must revisit every reported moment")
            for issue, note in zip(concerns, returns):
                require(type(note["seconds"]) in (int, float) and
                        note["seconds"] == issue["seconds"] and label(note["heard"]),
                        f"{name} needs a listening note for each reported moment")
        for field in ("keep", "weakest"):
            note = review[field]
            time = note["seconds"]
            require(type(time) in (int, float) and 0 <= time < duration
                    and label(note["reason"]), f"{name} needs a timed {field} observation")
    require(digest(args.audio) == data["sha256"], "Audio changed during check")
    require(args.record.read_bytes() == original, "Review record changed during check")
    print("PASS record verified", args.take, args.role, data["sha256"])


def compare(args):
    paths = [args.first, args.second, *(args.also or [])]
    require(len(paths) <= 26, "Compare at most 26 takes")
    require(not args.directory.exists(), "Use a new listening directory")
    secrets.SystemRandom().shuffle(paths)
    originals = [digest(path) for path in paths]
    levels = [measure(path) for path in paths]
    require(all(item["integrated_lufs"] is not None for item in levels),
            "Need measurable loudness. Use longer excerpts")
    target = min(item["integrated_lufs"] - max(0, item["true_peak_dbtp"] + 1)
                 for item in levels)
    key = {}
    with tempfile.TemporaryDirectory(prefix=".compare-", dir=args.directory.parent) as scratch:
        stage = Path(scratch)
        for n, (path, item, source_sha) in enumerate(zip(paths, levels, originals)):
            name = chr(ord("A") + n)
            gain = target - item["integrated_lufs"]
            dest = stage / (name + ".wav")
            run("ffmpeg", "-nostdin", "-v", "error", "-xerror", "-n",
                *local_input(path), "-map", "0:a:0", "-map_metadata", "-1",
                "-map_chapters", "-1", "-bitexact", "-af", f"volume={gain:.5f}dB",
                "-c:a", "pcm_s24le", str(dest.resolve()))
            matched = measure(dest)
            require(matched["integrated_lufs"] is not None and matched["true_peak_dbtp"] < 0,
                    "Check the listening copy's peak and loudness before comparing")
            key[name] = {"source": str(path.resolve()), "source_sha256": source_sha,
                         "copy_sha256": digest(dest), "gain_db": round(gain, 5),
                         "copy_lufs": matched["integrated_lufs"],
                         "copy_dbtp": matched["true_peak_dbtp"]}
        # Absolute loudness gating can change after constant attenuation.
        rendered = [entry["copy_lufs"] for entry in key.values()]
        require(max(rendered)-min(rendered) <= .5,
                "Listening copies differ by over 0.5 LU after matching. Check corresponding excerpts")
        require(originals == [digest(p) for p in paths], "A source changed during comparison")
        (stage / "private-key.json").write_text(json.dumps(key, indent=2) + "\n", encoding="utf-8")
        args.directory.mkdir(mode=0o700)
        for file in stage.iterdir():
            file.rename(args.directory / file.name)
    if len({item["copy_sha256"] for item in key.values()}) != len(key):
        print("Check the edits. Some listening copies are identical after matching.")
    print(f"{len(paths)} listening copies only. Keep private-key.json private. Review the selected export separately.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True)
    for name, function in (("scan", scan_only), ("prepare", prepare), ("ready", check), ("check", check)):
        command = commands.add_parser(name)
        command.add_argument("audio", type=Path)
        if name != "scan":
            command.add_argument("record", type=Path)
            command.add_argument("--take", required=True)
            command.add_argument("--role", required=True)
        command.add_argument("--project", type=Path, help="bind the saved session, repeat at ready and check")
        command.add_argument("--listen", type=Path, help="bind a Hemo project report, repeat at ready and check")
        command.add_argument("--passage", type=Path, help="bind passage.json for this export, repeat at ready and check")
        command.set_defaults(before=name == "ready")
        if name in ("scan", "prepare"):
            command.add_argument("--hemo-listen", type=Path, help="trusted local hemo-listen executable")
            command.add_argument("--hemo-band", type=Path, help="render a portable project with a trusted hemo-band executable")
            command.add_argument("--piece", type=int, help="numeric piece ID for --hemo-band")
            command.add_argument("--loop", action="store_true", help="test a deliberate loop seam in Hemo")
            command.add_argument("--focus", help="expected channel name or ID in --listen")
            command.add_argument("--expect", type=seconds, help="intended decoded length within 50 ms")
        if name == "prepare":
            command.add_argument("--critic", action="append", required=True)
            command.add_argument("--lesson", action="append", metavar="SOURCE",
                                 help="tutorial or user tip applied to this take, repeat for each source")
            command.add_argument("--concern", action="append", nargs=2, metavar=("TIME", "ISSUE"),
                                 help="record a listener concern on this export's clock, repeat as needed")
        command.set_defaults(function=function)
    command = commands.add_parser("compare")
    command.add_argument("first", type=Path)
    command.add_argument("second", type=Path)
    command.add_argument("directory", type=Path)
    command.add_argument("--also", action="append", type=Path, metavar="TAKE",
                         help="add a bolder experiment or another alternate to the blind pair")
    command.set_defaults(function=compare)
    args = parser.parse_args()
    try:
        args.function(args)
    except (OSError, ValueError, TypeError, KeyError, IndexError, AttributeError, OverflowError,
            subprocess.TimeoutExpired, argparse.ArgumentTypeError) as error:
        sys.exit(f"HOLD — {error}")


if __name__ == "__main__":
    main()
