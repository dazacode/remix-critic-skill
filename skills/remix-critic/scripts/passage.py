#!/usr/bin/env python3
"""Prepare local, time-aligned listening excerpts and optional mix diagnostics."""
import argparse
from array import array
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from review import digest, local_input, require, run, seconds


def wave(path, dest, filters):
    run("ffmpeg", "-nostdin", "-v", "error", "-xerror", "-n", *local_input(path),
        "-map", "0:a:0", "-map_metadata", "-1", "-map_chapters", "-1", "-af", filters,
        "-c:a", "pcm_f32le", str(dest.resolve()))


def extract(path, dest, clock, before, after, rate):
    source = local_input(path)
    info = run("ffprobe", "-v", "error", *source, "-select_streams", "a",
               "-show_entries", "stream=channels", "-of", "json")
    tracks = json.loads(info.stdout)["streams"]
    require(len(tracks) == 1 and tracks[0]["channels"] in (1, 2),
            "Choose one mono or stereo program first")
    # Sample indices are relative to the first decoded sample. Duplicate mono
    # at unity so a centered voice retains its level in the half-sum fold.
    anchor = round(clock * rate)
    start, stop = anchor - before, anchor + after
    require(start >= 0, f"{dest.stem} starts too late for this much pre-roll")
    pan = "pan=stereo|c0=c0|c1=c0," if tracks[0]["channels"] == 1 else ""
    wave(path, dest, pan + f"aresample={rate},atrim=start_sample={start}:end_sample={stop},asetpts=PTS-STARTPTS")
    return start


def samples(path, count, band=False):
    filters = ["-af", "pan=mono|c0=0.5*c0+0.5*c1,highpass=f=1500,lowpass=f=4800"] if band else []
    p = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", *local_input(path),
                        "-map", "0:a:0", *filters, "-f", "f32le", "-"], capture_output=True)
    require(p.returncode == 0, p.stderr.decode(errors="replace")[-600:])
    a = array("f")
    a.frombytes(p.stdout)
    if sys.byteorder != "little":
        a.byteswap()
    require(len(a) == count * (1 if band else 2), f"{path.stem} does not cover the full passage")
    require(all(map(math.isfinite, a)), f"{path.stem} has non-finite samples")
    return a


def power(db_input, reference):
    if reference <= 1e-15:
        return None
    return round(10 * math.log10(max(db_input / reference, 1e-14)), 2)


def windows(raw, midrange, rate):
    hop = rate // 5
    for i in range(0, len(midrange), hop):
        j = min(i + hop, len(midrange))
        left, right = raw[2*i:2*j:2], raw[2*i+1:2*j:2]
        stereo = sum(a*a + b*b for a, b in zip(left, right)) / 2
        mono = sum((a + b)**2 for a, b in zip(left, right)) / 4
        yield j-i, stereo, mono, sum(a*a for a in midrange[i:j])


def focus(lead, backing, rate, start, marker):
    # Match Hemo's focus convention. Ratios only exist while both play.
    gate = max(1e-9, max(.01 * a[1] / a[0] for a in lead))
    mids = max(1e-9, max(.01 * a[3] / a[0] for a in lead))
    active, both = [], []
    runs = {"mono_loss": [], "possible_masking": []}
    opening = {key: None for key in runs}
    pos = 0
    marked = None

    def close(key):
        if opening[key] is not None and pos - opening[key] >= 3 * (rate // 5):
            runs[key].append([round(start + i / rate, 5) for i in (opening[key], pos)])
        opening[key] = None

    for a, b in zip(lead, backing):
        on = a[1] >= gate * a[0]
        overlap = on and b[1] >= 1e-9 * b[0]
        if pos <= marker < pos + a[0]:
            marked = {"mix_seconds": [round(start + t/rate, 5) for t in (pos, pos + a[0])],
                      "active": on, "overlap": overlap,
                      "mono_loss_db": -power(a[2], a[1]) if on else None}
            for j, field in enumerate(("stereo_db", "mono_db", "presence_db"), 1):
                marked[field] = power(a[j], b[j]) if overlap else None
        if on:
            active.append(a)
        if overlap:
            both.append((a, b))
        flags = {"mono_loss": on and a[1] >= 4 * a[2],
                 "possible_masking": overlap and a[3] >= mids * a[0] and b[3] >= 6.31 * a[3]}
        for key, issue in flags.items():
            if not issue:
                close(key)
            elif opening[key] is None:
                opening[key] = pos
        pos += a[0]
    for key in runs:
        close(key)
    loss = power(sum(a[2] for a in active), sum(a[1] for a in active))
    out = {"marked_window": marked, "active_seconds": sum(a[0] for a in active) / rate,
           "overlap_seconds": sum(a[0] for a, _ in both) / rate,
           "mono_loss_db": -loss if loss is not None else None, "listen_at_mix_seconds": runs}
    for k, name in enumerate(("stereo_db", "mono_db", "presence_db"), 1):
        out[name] = power(sum(a[k] for a, _ in both), sum(b[k] for _, b in both))
    return out


def null_test(reference, rendered, gain):
    scale = 10 ** (gain / 20)
    energy = sum(a*a for a in reference)
    require(energy > 0, "A silent reference cannot establish a match")
    error = sum((a - scale*b)**2 for a, b in zip(reference, rendered))
    return {"gain_applied_to_second_db": gain, "identical_after_gain": error == 0,
            "residual_rms_dbfs": power(error, len(reference)) if error else None,
            "residual_relative_db": power(error, energy) if error else None}


def track_format(path, rate):
    source = run("ffprobe", "-v", "error", *local_input(path), "-select_streams", "a",
                 "-show_entries", "stream=channels,sample_rate,codec_name", "-of", "json")
    streams = json.loads(source.stdout)["streams"]
    require(len(streams) == 1 and streams[0]["codec_name"].startswith("pcm_")
            and int(streams[0]["sample_rate"]) == rate and streams[0]["channels"] in (1, 2),
            "Sidechain test needs mono or stereo PCM prints at the native --rate")
    return streams[0]


def sidechain(key_off, key_on, dry, wet, rate, start, marker):
    """Look for attenuation under a stable key and recovery after it.

    These are post-fader track taps. They do not expose the compressor's
    internal detector or establish whether a particular word is intelligible.
    """
    check = null_test(key_off, key_on, 0)
    require(check["identical_after_gain"], "Key changed between prints. Check alignment and routing")
    hop = rate // 20
    rows = []
    for i in range(0, len(dry)//2, hop):
        j = min(i+hop, len(dry)//2)
        a, b = dry[2*i:2*j], wet[2*i:2*j]
        key = key_off[2*i:2*j]
        level = lambda frame: sum(x*x for x in frame) / len(frame)
        da, db, trigger = level(a), level(b), level(key)
        delta = power(db, da) if da >= 1e-9 else None
        if delta is not None:
            require(db >= 1e-13, "Destination fell silent. Check mute or over-compression")
            corr = sum(x*y for x, y in zip(a, b)) / (len(a) * math.sqrt(da*db))
            require(corr > 0.98, "Destination changed shape or timing. Isolate the gain change")
        rows.append((i, j, trigger, delta))
    top = max(x[2] for x in rows)
    require(top >= 1e-9, "No measurable key in this passage")
    active = max(1e-9, top/100)
    quiet = max(1e-11, top/10000)

    def at(row):
        i, j, key, delta = row
        return {"mix_seconds": [round(start+t/rate, 5) for t in (i, j)],
                "key_active": key >= active, "destination_delta_db": delta}

    on = [x for x in rows if x[2] >= active and x[3] is not None]
    require(on, "No overlap. Choose a passage with both the key and the destination")
    peak = min(on, key=lambda row: row[3])
    require(peak[3] <= -0.05, "No clear dip on the destination while the key plays")
    after = [x for x in rows if x[0] >= peak[1] and x[2] <= quiet and x[3] is not None]
    require(after, "Include a release gap with the destination still sounding")
    recovered = min(after, key=lambda row: abs(row[3]))
    require(abs(recovered[3]) <= 0.1 and recovered[3] - peak[3] >= 0.05,
            "No clear recovery. Check static trim, release, makeup and key spill")
    return {"key_identical": True, "marked_window": at(next(x for x in rows if x[0] <= marker < x[1])),
            "largest_active_dip": at(peak), "recovery_example": at(recovered),
            "scope": "Track gain comparison only. Confirm routing and listen in context."}


def inspect(args):
    rate = args.rate
    a, b = round(args.before * rate), round(args.after * rate)
    require(0 < a+b <= 30*rate and b > 0, "Use up to 30 seconds, including some time after the point")
    require(not args.out.exists(), "Choose a new output folder")
    require(abs(args.gain_db) <= 60 and (args.null or not args.gain_db), "Use --gain-db only with --null, within ±60 dB")
    stages = {"mix": (args.at, args.mix)}
    for label, clock, path in args.stage:
        require(re.fullmatch(r"[a-z][a-z0-9_-]{0,30}", label) and label not in stages
                and label not in ("mono", "small", "quiet"), "Choose unique short lowercase stage names")
        stages[label] = seconds(clock), Path(path)
    for pair in (args.focus, args.null):
        if pair:
            require(len(set(pair)) == 2 and set(pair) <= stages.keys(), "Choose two different declared stages")
            require(not stages[pair[0]][1].samefile(stages[pair[1]][1]), "Use separate files for this comparison")
    if args.sidechain:
        require(len(set(args.sidechain)) == 4 and set(args.sidechain) <= (stages.keys() - {"mix"}),
                "Declare four distinct stages for the sidechain test")
        tracks = [stages[k][1] for k in args.sidechain]
        require(all(not x.samefile(y) for i, x in enumerate(tracks) for y in tracks[:i]),
                "Use four separate in-context track prints")
        require(len({round(stages[k][0]*rate) for k in args.sidechain}) == 1,
                "Use one clock for all four sidechain prints")
        f = [track_format(p, rate) for p in tracks]
        require(f[0] == f[1] and f[2] == f[3], "Use the same track format in both exports")
    report = {"mix_at_seconds": args.at, "offset_in_clips_seconds": a / rate, "sample_rate": rate,
              "frames": a + b, "stages": {}, "purpose": "Private diagnostic excerpts. Listening required."}
    with tempfile.TemporaryDirectory(dir=args.out.parent) as folder:
        temp = Path(folder)
        clips = {name: temp / (name + ".wav") for name in stages}
        for name, (clock, path) in stages.items():
            initial = digest(path)
            start = extract(path, clips[name], clock, a, b, rate)
            samples(clips[name], a+b)
            require(initial == digest(path), f"{name} changed during analysis")
            report["stages"][name] = {"source_sha256": initial, "clip_sha256": digest(clips[name]),
                                      "at_seconds": clock, "start_sample": start}
        mono = "pan=mono|c0=0.5*c0+0.5*c1"
        for name, filters in (("mono", mono), ("quiet", "volume=-18dB"),
                              ("small", mono + ",highpass=f=250,lowpass=f=4500")):
            wave(clips["mix"], temp / (name + ".wav"), filters)
        if args.focus:
            rows = [list(windows(samples(clips[k], a+b), samples(clips[k], a+b, True), rate))
                    for k in args.focus]
            report["focus"] = {"roles": args.focus, **focus(*rows, rate, report["stages"]["mix"]["start_sample"] / rate, a)}
        if args.sidechain:
            tracks = [samples(clips[k], a+b) for k in args.sidechain]
            origin = report["stages"]["mix"]["start_sample"] / rate
            report["sidechain"] = {"roles": args.sidechain,
                                   **sidechain(*tracks, rate, origin, a)}
        if args.null:
            one, two = (samples(clips[k], a+b) for k in args.null)
            report["null"] = {"roles": args.null, **null_test(one, two, args.gain_db)}
        (temp / "passage.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        args.out.mkdir(mode=0o700)
        for file in temp.iterdir():
            file.rename(args.out / file.name)
    print(json.dumps(report, allow_nan=False))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mix", type=Path)
    p.add_argument("out", type=Path, help="new private folder")
    p.add_argument("--at", type=seconds, required=True, help="mix time, in seconds or M:SS.s")
    p.add_argument("--before", type=seconds, default=4)
    p.add_argument("--after", type=seconds, default=6)
    p.add_argument("--rate", type=int, choices=(44100, 48000, 88200, 96000), default=48000)
    p.add_argument("--stage", nargs=3, metavar=("NAME", "AT", "FILE"), action="append", default=[])
    p.add_argument("--focus", nargs=2, metavar=("LEAD", "BED"), help="compare aligned parts at mix gain")
    p.add_argument("--sidechain", nargs=4, metavar=("KEY_OFF", "KEY_ON", "BED_OFF", "BED_ON"),
                   help="verify unaltered key, destination dip and recovery on matching PCM tracks")
    p.add_argument("--null", nargs=2, metavar=("EXPECTED", "ACTUAL"), help="same-stage print comparison")
    p.add_argument("--gain-db", type=float, default=0, help="known gain correction to ACTUAL for subtraction only")
    try:
        inspect(p.parse_args())
    except (OSError, ValueError, KeyError, OverflowError, argparse.ArgumentTypeError) as error:
        sys.exit(f"HOLD — {error}")


if __name__ == "__main__":
    main()
