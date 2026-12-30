# Local review tool

Use Python 3.9+ with FFmpeg and ffprobe on PATH. Run from the skill folder, keeping working files in a private project directory outside the skill. Use trusted, self-contained audio exports. The helper reads one audio stream and runs a full decode. It makes no network requests.

## Optional blind comparison

Use comparable excerpts or two complete takes. Supply a new output directory.

```sh
python3 scripts/review.py compare /work/first.wav /work/second.wav /work/pair
```

The helper randomizes A and B and applies a constant gain reduction to match estimated integrated loudness with headroom. It writes 24-bit WAV listening copies. Give the authorized listener just A.wav and B.wav. The private key contains local paths. The comparison helps select a take. Review the actual deliverable next.

## Localize a complaint

Use [vocal feedback and renderer checks](vocal-feedback.md) for `scripts/passage.py`, an optional comparison of the same phrase in different files, and `scripts/vowel.py`, an optional edit to a lossless lead. Neither creates a listening approval.

## Record and verify one deliverable

```sh
python3 scripts/review.py prepare /work/mix.wav /work/mix.json --take night-03 --role master --critic listener1
```

Repeat `--critic` for each additional listener. Choose a new record for every export. Use distinct roles such as master, instrumental, preview or encoded-copy. The initial status is HOLD. Keep the hash, measurements, IDs and reviewer list intact.

For feedback about a specific moment, add one or more `--concern TIME "description"` arguments to **prepare**. Use seconds or M:SS.s on this deliverable’s clock. For example, use `--concern 2:01 "The lead gets hard to follow"` on a song long enough to contain that time. Map it again for a project print that includes a pickup.

These records use version 2. In each `concerns` entry record `evidence` for where the issue first appears and `action` for the edit or reason for keeping the performance. After the independent full listen, fill the corresponding `rechecks[].heard` with each reviewer’s specific follow-up. Preserve order and seconds. An unanswered item holds the record. Ordinary version 1 records still work.

1. Follow [the critic round](critic.md). Record actual responses only. Do not prefill approvals. Keep the raw feedback privately.
2. In the JSON, fill `technical_check` with what you verified for this file, including its identity, decoding, edits, silence, peaks, mono and ending. The scan estimates true peak and integrated loudness. The helper conservatively holds peaks at or above 0 dBTP. There is no target loudness. Very short clips may have no integrated reading.
3. For each named critic set `listener_type` to `human` or `audio-model`. Record `independent`, `heard_in_full` and `would_replay` as JSON booleans. In both `keep` and `weakest`, enter numeric `seconds` from the start of the file and a concrete audible `reason`. List unresolved objections in `blockers`. Set `verdict` to PASS, REVISE or HOLD. Keep any new reviewer in both the roster and reviews.
4. Run the check against the intended file, take and role immediately before handing it over.

```sh
python3 scripts/review.py check /work/mix.wav /work/mix.json --take night-03 --role master
```

A failed check exits nonzero. Resolve the reported issue. Any audio change needs a fresh record and listening round. Use the same FFmpeg build for both scans. The tool checks file identity and recorded decisions. It cannot authenticate a listener, judge taste, identify a mislabeled session by ear or prevent someone bypassing the workflow.

Without the helper, record the same information against an immutable file version, verify the export in your DAW or playback tool and apply the same listening rules. If the audio or its identity cannot be verified, keep the result on HOLD.
