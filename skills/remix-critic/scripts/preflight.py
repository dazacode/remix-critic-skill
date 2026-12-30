"""Checks that run before a producer gives a candidate to a listener.

Local measurements and a producer's observations are distinct from a verdict.
Never execute a path read from a report or listening record.
"""
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import tempfile

from review import digest, label, local_input, require, run


def number(x):
    return type(x) in (int, float) and math.isfinite(x)


def fingerprint(value):
    body = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def decoded(audio, expected):
    """Measure the decoded clock, quiet intervals and stereo half-sum."""
    src = local_input(audio)
    stream = json.loads(run("ffprobe", "-v", "error", *src, "-select_streams", "a:0",
                            "-show_entries", "stream=sample_rate,channels,codec_name",
                            "-of", "json").stdout)["streams"][0]
    rate, channels = int(stream["sample_rate"]), stream["channels"]
    require(rate > 0 and channels > 0, "Invalid sample rate or channel count")
    stats = ("aformat=sample_fmts=fltp,astats=reset=0:measure_perchannel=RMS_level:"
             "measure_overall=Number_of_samples+Number_of_NaNs+Number_of_Infs+RMS_level")

    def inspect(filters):
        raw = run("ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-xerror", *src,
                  "-map", "0:a:0", "-af", filters, "-f", "null", "-").stderr
        # Ignore metadata, tags and other log lines from the decoder.
        lines = [s.split("] ", 1)[1] for s in raw.splitlines()
                 if s.startswith("[Parsed_astats_") and "] " in s]
        for key in ("NaNs", "Infs"):
            values = [float(s.split(": ")[1]) for s in lines if s.startswith("Number of " + key + ":")]
            require(values and all(v == 0 for v in values), "Missing statistics or nonfinite audio")
        size = [int(s.split(": ")[1]) for s in lines if s.startswith("Number of samples:")]
        rms = [float(s.split(": ")[1]) for s in lines if s.startswith("RMS level dB:")]
        require(len(size) == 1 and size[0] > 0 and rms, "Incomplete decoded audio check")
        return raw, size[0], rms

    lines, frames, rms = inspect(stats + ",silencedetect=n=-60dB:d=0.35")
    require(len(rms) == channels + 1 and math.isfinite(rms[-1]), "No usable signal")
    duration = frames / rate
    if expected is not None:
        require(number(expected) and expected > 0 and abs(expected - duration) <= 0.05,
                f"Expected {expected}s, decoded {duration:.5f}s. Check the take, pickup and tail")
    info = {"codec": stream["codec_name"], "sample_rate": rate, "channels": channels,
            "frames": frames, "seconds": duration, "expected_seconds": expected}
    warnings = []
    if any(not math.isfinite(v) for v in rms[:-1]):
        warnings.append("A decoded channel is silent. Verify the channel layout.")
    if channels == 2:
        _, mono_frames, mid = inspect("pan=mono|c0=0.5*c0+0.5*c1," + stats)
        require(mono_frames == frames, "Fold and file durations differ")
        loss = rms[-1] - mid[-1]
        info["mono_loss_db"] = round(loss, 3) if math.isfinite(loss) else None
        if not math.isfinite(loss) or loss >= 6:
            warnings.append("Large loss in half-sum mono. Inspect polarity and width.")
    elif channels > 2:
        warnings.append("Check the intended multichannel fold-down in the destination system.")
    intervals = []
    for line in lines.splitlines():
        if not line.startswith(("[silencedetect ", "[Parsed_silencedetect_")):
            continue
        found = re.search(r"silence_(start|end):\s*([-+0-9.eE]+)", line)
        if found and found[1] == "start":
            intervals.append([float(found[2]), duration])
        elif found and intervals:
            intervals[-1][1] = float(found[2])
    info["quiet_intervals"] = intervals
    for start, end in intervals:
        warnings.append(f"Quiet from {start:.3f} to {end:.3f} seconds. Check the cut or rest.")
    return info, warnings


def issue_notes(items, origin):
    require(isinstance(items, list), f"Missing {origin} issues")
    out = []
    for x in items:
        require(isinstance(x, dict) and x.get("level") == "check" and label(x.get("code")),
                f"{origin} needs a fix or has an unknown issue. Inspect {x}")
        out.append(f"{origin} {x['code']} at {x.get('at', '?')} to {x.get('end', '?')}s. "
                   + str(x.get("detail") or x.get("action") or "Audition this finding."))
    return out


def report_notes(report, scope):
    require(report.get("version") == 1 and report.get("scope") == scope,
            "Incomplete audio, arrangement only, or unrecognized Hemo report")
    status = report.get("status")
    require(status in ("clear", "check"), f"Hemo reports {status}. Repair or inspect the audio first")
    require(number(report.get("seconds")) and report["seconds"] > 0, "Missing Hemo duration")
    notes = issue_notes(report["issues"], "Hemo")
    require(bool(notes) == (status == "check"), "Hemo status disagrees with issues")
    return notes


def hemo_export(exe, path, info, loop):
    exe = exe.resolve(strict=True)
    require(exe.is_file() and os.access(exe, os.X_OK), "Choose a trusted local hemo-listen executable")
    binary = digest(exe)
    # Native decoding can delegate MP3 to the browser. Scan the actual delivery
    # after decoding it once, without resampling, normalization or codec padding.
    with tempfile.TemporaryDirectory(prefix="remix-check-") as folder:
        native = info["codec"].startswith("pcm_") and path.suffix.lower() in (".wav", ".aiff", ".aif")
        src = path.resolve() if native else Path(folder) / "decoded.wav"
        if not native:
            run("ffmpeg", "-nostdin", "-v", "error", "-xerror", "-n", *local_input(path),
                "-map", "0:a:0", "-map_metadata", "-1", "-map_chapters", "-1",
                "-bitexact", "-c:a", "pcm_f32le", str(src))
        cmd = [str(exe), "review", str(src), "--strict", "--json"]
        if loop:
            cmd.append("--loop")
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    require(result.returncode in (0, 1), "Hemo could not scan this export. " +
            (result.stderr or result.stdout)[-400:])
    report = json.loads(result.stdout)["review"]
    require(binary == digest(exe), "Hemo changed during the scan")
    require(result.returncode == 0 and report.get("status") != "fix",
            "Hemo requires a repair. " + str(report.get("issues", []))[:500])
    notes = report_notes(report, "Rendered stereo audio")
    require(report.get("profile") == "general", "Wrong Hemo profile")
    require(abs(report["seconds"] - info["seconds"]) <= 0.002, "Hemo and the decoder disagree on duration")
    if loop:
        require(isinstance(report.get("seam"), dict), "No loop seam was checked")
    return {"binary_sha256": binary, "report_sha256": fingerprint(report), "loop": loop,
            "input": "original PCM" if native else "decoded float PCM",
            "status": report["status"], "seconds": report["seconds"]}, notes


def project_notes(data, focus):
    """Accept a connected hemo_listen result or a rendered Check audio report."""
    require(isinstance(data, dict), "Supply an unmodified project report")
    require(not data.get("missing"), "Restore missing audio and repeat the project check")
    if "review" in data:
        notes = report_notes(data["review"], "Arrangement and rendered stereo audio")
        arrangement = data["arrangement"]
        require(arrangement.get("truncated") is False and
                type(arrangement.get("active_channels")) is int and arrangement["active_channels"] > 0,
                "Incomplete or silent project report")
        if "whole" in data:
            require(data.get("missing") == [], "No missing-asset check on the offline project")
    else:
        whole = data["whole"]
        require(data.get("missing") == [] and number(whole.get("seconds")) and whole["seconds"] > 0
                and number(whole.get("lufs")) and whole["lufs"] > -144,
                "Supply the connected hemo_listen result with audible, complete audio")
        findings = data["findings"]
        require(isinstance(findings, list), "Incomplete Hemo findings")
        notes = []
        for item in findings:
            require(item.get("kind") == "look" and label(item.get("what")),
                    f"Repair or investigate the project finding first. {item}")
            where = item.get("at") or "passage"
            notes.append(f"Project {where} {item['what']}")
    if focus is not None:
        f = data.get("focus") or {}
        require(label(focus) and (focus == f.get("name") or focus == str(f.get("id", ""))),
                "Focus result does not match requested channel")
        require(number(f.get("overlap_seconds")) and f["overlap_seconds"] > 0
                and number(f.get("active_seconds")) and f["active_seconds"] >= f["overlap_seconds"]
                and all(number(f.get(k)) for k in ("stereo_db", "mono_db", "presence_db")),
                "No measurable lead/backing overlap. Check the focus and passage")
        notes += issue_notes(f["issues"], "Focus")
    return list(dict.fromkeys(notes))


def hemo_session(exe, project, piece, evidence):
    require(project and type(piece) is int and piece > 0, "Supply --project and its numeric --piece ID")
    exe = exe.resolve(strict=True)
    binary = digest(exe)
    result = subprocess.run([str(exe), str(project.resolve()), "--piece", str(piece),
                             "--review", "general", "--strict", "--channels"],
                            capture_output=True, text=True, timeout=1200)
    require(result.returncode in (0, 1) and result.stdout.strip(),
            "Cannot render the saved project. " + result.stderr[-400:])
    data = json.loads(result.stdout)
    require(data.get("piece") == piece and data.get("missing") == [] and
            data.get("channels") and data.get("whole") and data.get("review"),
            f"Wrong or incomplete render. Check piece and missing assets {data.get('missing')}")
    notes = project_notes(data, None)
    require(data["review"].get("profile") == "general" and
            number(data["whole"].get("lufs")) and data["whole"]["lufs"] > -144,
            "Wrong session profile or silent render")
    channels = data["channels"]
    require(isinstance(channels, list) and len(channels) >= data["arrangement"]["active_channels"]
            and all(type(c.get("id")) is int and number(c["measure"].get("lufs")) for c in channels)
            and len({c["id"] for c in channels}) == len(channels), "Incomplete channel measurements")
    if evidence is not None:
        require(evidence.get("piece", piece) == piece, "Project report is for a different piece")
        if evidence.get("focus"):
            f = evidence["focus"]
            require(any(c["id"] == f.get("id") and c.get("name") == f.get("name") for c in channels),
                    "Focus track is absent or renamed in the saved session")
        if "from" in evidence and "to" in evidence:
            require(number(evidence["from"]) and number(evidence["to"])
                    and 0 <= evidence["from"] < evidence["to"] <= data["beats"] + 0.01,
                    "Report window does not fit the saved session")
    require(result.returncode == 0 and binary == digest(exe), "Hemo session check failed or changed")
    return {"piece": piece, "binary_sha256": binary, "report_sha256": fingerprint(data),
            "seconds": data["review"]["seconds"], "status": data["review"]["status"],
            "channels": len(data["channels"]), "active": data["arrangement"]["active_channels"]}, notes


def sources(args):
    result = {}
    for key in ("project", "listen", "passage"):
        path = getattr(args, key)
        if path is not None:
            require(path.is_file() and path.stat().st_size > 0, f"Missing or empty {key}")
            result[key] = digest(path)
    return result


def passage_notes(path, audio, seconds):
    data = json.loads(path.read_text(encoding="utf-8"))
    mix = data["stages"]["mix"]
    at = data["mix_at_seconds"]
    require(mix["source_sha256"] == digest(audio) and number(at) and 0 <= at < seconds
            and mix["at_seconds"] == at, "Passage is for a different export or time")
    summary = {"seconds": at}
    warnings = []
    if "focus" in data:
        f = data["focus"]
        require(number(f["overlap_seconds"]) and f["overlap_seconds"] > 0,
                "No overlap in the passage focus")
        if not f["marked_window"]["overlap"]:
            warnings.append("No focus overlap at the marked word. Verify the location and roles.")
        for key, spans in f["listen_at_mix_seconds"].items():
            for start, end in spans:
                warnings.append(f"Passage {key} from {start} to {end}s. Compare the lead and backing.")
        summary["focus"] = f["marked_window"]
    if "null" in data:
        match = data["null"]["identical_after_gain"]
        if match is not True:
            warnings.append("Passage did not null after gain. Inspect alignment and the residual.")
        summary["null"] = match
    if "sidechain" in data:
        route = data["sidechain"]
        require(route["key_identical"] is True and
                route["largest_active_dip"]["destination_delta_db"] <= -0.05 and
                abs(route["recovery_example"]["destination_delta_db"]) <= 0.1,
                "Invalid sidechain comparison")
        marked = route["marked_window"]
        change = marked.get("destination_delta_db")
        if not marked["key_active"] or not number(change) or change > -0.05:
            warnings.append("No clear sidechain dip at the mark. Verify the intended word in context.")
        summary["sidechain"] = marked
    return summary, warnings


def scan(args, measurements):
    require(measurements["true_peak_dbtp"] < 0, "Peak at or above 0 dBTP. Inspect and re-export")
    require(not args.loop or args.hemo_listen, "Loop testing requires --hemo-listen")
    require(args.focus is None or args.listen, "Provide --listen with --focus")
    require(args.piece is None or args.hemo_band, "--piece is for --hemo-band")
    require(not args.hemo_band or args.hemo_listen, "Use --hemo-listen for the delivery as well")
    bindings = sources(args)
    info, warnings = decoded(args.audio, args.expect)
    scan = {"decoded": info, "bindings": bindings, "focus": args.focus}
    if args.hemo_listen:
        scan["hemo"], notes = hemo_export(args.hemo_listen, args.audio, info, args.loop)
        warnings.extend(f"Export — {note}" for note in notes)
    evidence = None
    if args.listen:
        evidence = json.loads(args.listen.read_text(encoding="utf-8"))
        warnings.extend(f"Attached report — {note}" for note in project_notes(evidence, args.focus))
    if args.passage:
        scan["passage"], notes = passage_notes(args.passage, args.audio, info["seconds"])
        warnings.extend(notes)
    if args.hemo_band:
        scan["session"], notes = hemo_session(args.hemo_band, args.project, args.piece, evidence)
        warnings.extend(f"Saved project — {note}" for note in notes)
    full = scan.get("session", {}).get("seconds")
    if full is None and evidence is not None:
        full = evidence.get("review", {}).get("seconds")
    if full is not None and abs(full-info["seconds"]) > 0.05:
        warnings.append(f"Project render {full:.3f}s, delivery {info['seconds']:.3f}s. "
                        "Match the entry and ending. Account for a pickup, excerpt or effect tail.")
    require(sources(args) == bindings, "Supporting files changed during scan")
    scan["warnings"] = warnings
    return scan


def tasks(scan):
    fields = ["timing_and_sources", "routing_and_bypass", "quiet_and_mono", "decoded_ending"]
    if "project" in scan["bindings"]:
        fields.append("reopened_project")
    if "passage" in scan["bindings"]:
        fields.append("marked_passage")
    for i, _ in enumerate(scan.get("lessons", []), 1):
        fields.extend(f"lesson_{i}_{part}" for part in ("evidence", "application", "experiment", "decision"))
    return fields


def seal(data):
    return fingerprint({k: data[k] for k in ("version", "sha256", "measurements", "take", "role",
                                             "reviewers", "scan")} |
                       {"reports": [[i["seconds"], i["reported"]] for i in data["concerns"]]})


def receipt(data):
    return fingerprint({k: data[k] for k in ("candidate", "technical_check", "checks",
                                             "dispositions", "concerns")})


def verify(data, args):
    require(data["candidate"] == seal(data), "The candidate changed. Prepare a fresh record")
    scan = data["scan"]
    require(sources(args) == scan["bindings"], "Re-supply the same project and report, or start over")
    require(isinstance(data["checks"], dict) and set(data["checks"]) == set(tasks(scan)),
            "Producer fields changed. Use the prepared checklist")
    for field in tasks(scan):
        value = data["checks"][field]
        require(label(value), f"Finish producer check {field} before sending audio")
        if field.startswith("lesson_"):
            require(value.strip().casefold().rstrip(".") not in
                    {"", "-", "?", "tbd", "todo", "n/a", "pending", "unchecked"},
                    f"Replace the placeholder in {field} with evidence before listening review")
    require(isinstance(data["dispositions"], list)
            and len(data["dispositions"]) == len(scan["warnings"])
            and all(map(label, data["dispositions"])), "Resolve each warning before listening review")
    require(digest(args.audio) == data["sha256"], "Audio changed during checks")
    return receipt(data)


def save_ready(path, original, data):
    require(not path.is_symlink() and path.is_file(), "Use a regular local review record")
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent,
                                     prefix=".review-", delete=False) as f:
        tmp = Path(f.name)
        try:
            json.dump(data, f, indent=2, allow_nan=False)
            f.write("\n")
            f.close()
            require(path.read_bytes() == original, "Record changed during the check. Retry")
            os.replace(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)
