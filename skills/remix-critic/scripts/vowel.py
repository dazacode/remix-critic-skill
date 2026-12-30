#!/usr/bin/env python3
"""Audition a hand-marked vowel repair on a copy of a lossless lead stem."""
import argparse
import json
import math
import os
from pathlib import Path
import sys
import tempfile

from review import digest, require

try:
    import numpy as np
    from scipy import signal, special
    import soundfile as sf
except ImportError as error:
    sys.exit(f"HOLD — This optional tool needs numpy, scipy and soundfile ({error}).")


def smooth(x):
    x = np.clip(x, 0., 1.)
    return x*x * (3. - 2.*x)


def positions(t, edges, amount, envelope, rate):
    # The difference between smooth steps rounds the transition, leaving
    # the pitches on both sides alone. Remove any net time displacement.
    delta = np.zeros_like(t)
    for at, cents, short, long in edges:
        require(t[0] < at < t[-1], "Place each edge inside the vowel")
        require(0 < abs(cents) <= 1200 and 0 < short < long <= 200,
                "Give a signed step and two increasing widths in milliseconds")
        x = (t - at) * 1000
        delta += cents * (special.ndtr(x / long) - special.ndtr(x / short))
    delta = amount * envelope * 110. * np.tanh(delta / 110.)
    speed = np.exp2(-delta / 1200.) - 1.
    speed -= speed.sum() / envelope.sum() * envelope
    shift = np.cumsum(speed)
    travel = np.max(np.abs(shift)) * 1000. / rate
    require(abs(shift[-1]) < 1e-5 and np.max(np.abs(speed)) < .075 and travel <= 3.75,
            "Movement exceeds the local repair range. Use a narrower transition or a smaller amount")
    grid = np.arange(len(t), dtype=float)
    where = np.interp(grid, grid + shift, grid)
    where[0], where[-1] = grid[0], grid[-1]
    require(np.min(np.diff(where)) > 0, "The vowel clock must move forward")
    return where, float(travel), float(np.max(np.abs(1200 * np.log2(1 + speed))))


def linked(y, where):
    # Both channels read the same time positions with a windowed sinc.
    out = np.empty_like(y)
    for k in range(0, len(y), 8192):
        p = where[k:k+8192, None]
        j = np.floor(p).astype("int64") + np.arange(-15, 17)
        diff = p - j
        weights = np.sinc(diff) * (.5 + .5 * np.cos(diff * np.pi / 16.))
        weights /= weights.sum(axis=1, keepdims=True)
        out[k:k+len(p)] = np.einsum("ij,ijc->ic", weights, y[j.clip(0, len(y)-1)])
    out[[0, -1]] = y[[0, -1]]
    return out


def soften(y, dips, envelope, rate):
    # One linked attenuation curve for both channels. Blend inside the
    # selection so breaths and consonants outside it remain untouched.
    width = 16 * round(rate * .048 / 16)
    settings = dict(fs=rate, window="hann", nperseg=width, noverlap=width * 7 // 8,
                    nfft=2**math.ceil(math.log2(width)))
    freq, _, bins = signal.stft(y.T, **settings)
    gains = np.zeros_like(freq)
    for center, sigma, change in dips:
        require(0 < center < rate/2 and 0 < sigma < rate/2 and -12 <= change < 0,
                "Each dip needs a valid center, width and a cut between -12 and 0 dB")
        gains += change * np.exp(-.5 * ((freq - center) / sigma)**2)
    require(gains.min() >= -12, "Overlapping cuts are too deep for a local repair")
    _, back = signal.istft(bins * 10**(gains[None, :, None] / 20.), **settings)
    return y + envelope[:, None] * (back.T[:len(y)] - y)


def repair(args):
    require(args.out.suffix.lower() == ".wav" and not args.out.exists(), "Choose a new WAV path")
    require(args.edge or args.dip, "Mark a step or a resonance to audition")
    require(math.isfinite(args.start) and args.start >= 0 and .08 <= args.end - args.start <= 10,
            "Select one vowel, between 80 ms and 10 seconds, using seconds from the file start")
    require(0 <= args.amount <= 1, "Use a movement amount from zero to one")
    require(all(math.isfinite(x) for row in args.edge + args.dip for x in row), "Use finite values")
    fingerprint = digest(args.lead)
    with sf.SoundFile(args.lead) as src, tempfile.TemporaryDirectory(dir=args.out.parent) as temp:
        require(src.format in ("WAV", "WAVEX", "FLAC", "AIFF") and src.channels in (1, 2),
                "Use a mono or stereo lossless vocal stem")
        require(src.subtype in ("PCM_16", "PCM_24", "PCM_32", "FLOAT", "DOUBLE"),
                "Use PCM or floating point samples")
        rate = src.samplerate
        require(16000 <= rate <= 192000, "Use an audio rate between 16 and 192 kHz")
        a, b = (round(x * rate) for x in (args.start, args.end))
        require(b <= len(src), "The selected vowel runs past the end")
        src.seek(a)
        original = src.read(b - a, dtype="float64", always_2d=True)
        require(np.isfinite(original).all() and np.max(np.abs(original)) > 0, "No usable audio in this selection")
        t = np.arange(a, b, dtype=float) / rate
        fade = min(.028, (t[-1] - t[0]) / 3)
        envelope = smooth((t - t[0]) / fade) * smooth((t[-1] - t) / fade)
        pos, travel, peak = positions(t, args.edge, args.amount, envelope, rate)
        edited = linked(original, pos) if travel else original
        if args.dip:
            edited = soften(edited, args.dip, envelope, rate)
        require(np.isfinite(edited).all() and np.max(np.abs(edited)) < 1,
                "No headroom in this selection. Lower the stem first")
        require(np.array_equal(edited[[0, -1]], original[[0, -1]]), "The boundaries changed")
        draft = Path(temp) / "vowel.wav"
        with sf.SoundFile(draft, "w", rate, src.channels, subtype=src.subtype) as dst:
            src.seek(0)
            for start in range(0, len(src), 65536):
                chunk = src.read(65536, dtype="float64", always_2d=True)
                lo, hi = max(start, a), min(start + len(chunk), b)
                if hi > lo:
                    chunk[lo-start:hi-start] = edited[lo-a:hi-a]
                dst.write(chunk)
        require(sf.info(draft).frames == len(src), "Audio length changed")
        require(digest(args.lead) == fingerprint, "Source changed during the repair")
        # A hard link on the same volume creates the finished file atomically
        # and refuses an existing destination, including a symlink.
        os.link(draft, args.out)
    print(json.dumps({"purpose": "Private audition only. Compare by ear before choosing.",
                      "source_sha256": fingerprint, "output_sha256": digest(args.out),
                      "frames": [a, b], "rate": rate, "edges": args.edge, "amount": args.amount,
                      "dips": args.dip, "max_displacement_ms": travel,
                      "max_speed_change_cents": peak}, allow_nan=False))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("lead", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--start", type=float, required=True, help="seconds from start of input")
    p.add_argument("--end", type=float, required=True)
    p.add_argument("--edge", type=float, nargs=4, action="append", default=[],
                   metavar=("SECOND", "STEP_CENTS", "FAST_MS", "SLOW_MS"))
    p.add_argument("--amount", type=float, default=.5, help="movement only, 0 to 1")
    p.add_argument("--dip", type=float, nargs=3, action="append", default=[],
                   metavar=("HZ", "SIGMA_HZ", "NEGATIVE_DB"))
    try:
        repair(p.parse_args())
    except (OSError, ValueError, RuntimeError, OverflowError) as error:
        sys.exit(f"HOLD — {error}")


if __name__ == "__main__":
    main()
