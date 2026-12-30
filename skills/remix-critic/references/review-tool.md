# Producer checks and listening records

**HOLD → READY FOR LISTENING → independent decision → delivery check.** Each file goes through this sequence separately. Keep the record, scans and raw replies private. Running these tools never shares anything or gives permission to share.

Use Python 3.9+, FFmpeg and ffprobe on PATH. Run from the skill folder and put private files in a separate work folder. Use trusted local, self-contained exports with one audio stream. Without these tools use a DAW, a decoder and immutable file versions to document the same checks manually. Missing evidence means HOLD.

## Measure without starting a review

For a producer-only diagnosis, use `scan`. It needs no reviewer, writes no record and creates no verdict. Add any applicable measurement options from the table below. An exit code of zero means the measurements ran. Inspect the warnings. The status is always **MEASURED ONLY** on success.

```sh
python3 scripts/review.py scan /work/test.wav --hemo-listen "$H/.tools/hemo-listen"
```

## 1. Prepare a private record

```sh
python3 scripts/review.py prepare /work/mix.wav /work/mix.json \
  --take night-03 --role master --critic listener1 \
  --expect 3:33.42 --concern 2:01 "Words disappear on the rise"
```

Use a new record path. Set the actual take and role, e.g. master, instrumental, preview or encoded-copy. Repeat `--critic` for additional listeners. Omit `--expect` if the intended length is unknown. Otherwise measure from the first decoded sample through the intended tail, within 50 ms. Repeat `--concern TIME "description"` for each reported moment, in seconds or M:SS.s on this file's clock. Omit if there are none. Use [the passage tools](vocal-feedback.md) to match a word across different pickups, edits and exports.

For a take informed by [a lesson](tutorials.md), add one `--lesson` per source when running `prepare`. Keep labels brief and private. For example, use `--lesson "Screen demo 4:12" --lesson "User tip about the return"`. These are teaching locators. Use `--concern` only for feedback about the actual export. Include a lesson you tried and reverted when that decision shaped the take.

**Hemo example** with the exported song, a saved project and a connected focus report. Replace the paths and numeric piece ID. Use the [Hemo workflow](hemo.md) to make the report and build the tools.

```sh
python3 scripts/review.py prepare /work/mix.mp3 /work/mp3.json \
  --take night-03 --role encoded-copy --critic listener1 \
  --hemo-listen "$H/.tools/hemo-listen" \
  --project /work/song.hemo --hemo-band "$H/.tools/hemo-band" --piece 500 \
  --listen /work/focus.json --focus Lead \
  --concern 2:01 "Check the lead and backing together"
```

| Option for `prepare` | What it verifies |
|---|---|
| `--hemo-listen EXE` | Runs Hemo's strict general review on the delivery. Reads supported PCM WAV/AIFF directly. For encoded copies it temporarily decodes the actual file to float PCM at its own sample rate and channel count. Add `--loop` only for a deliberate loop. |
| `--project FILE` | Pins the exact saved session and adds a producer reopen check. A fingerprint alone says nothing about the arrangement. |
| `--hemo-band EXE --piece ID` | Requires `--hemo-listen` and `--project`. Use a self-contained synth `.hemo.json` or a portable `.hemo` with its recordings. Renders the saved piece and inspects channels, missing assets and the general review. Diagnose external media separately, then save a complete project. |
| `--listen REPORT.json` | Binds the raw connected `hemo_listen` result or rendered Check audio report. Save the JSON object without a tool wrapper. Confirm the right session and range yourself. A focus window can be shorter than the master. |
| `--focus NAME_OR_ID` | Requires a matching `--listen` result with real overlap and stereo, mono and presence measurements. Use a sung section. With a native session check the ID and name must match its channel list. |
| `--passage FILE` | Binds a `passage.json` from [passage tests](vocal-feedback.md) to the exact export used as its mix. Inspect the marked window, mismatched null, masking, mono or [sidechain](hemo-mixer.md) evidence. Recompute after re-encoding. |

Include applicable checks for work done in Hemo. Use only trusted executables. If a feature is unavailable, verify the equivalent in the editor and document the limitation. Never drop a failing check to clear a file.

## 2. Finish producer work while the file stays on HOLD

A successful `prepare` creates a version 3 record with an empty critic form. It checks a complete decode, frame count, channel levels, estimated true peak and integrated loudness. For stereo it checks a half-sum mono fold. Short clips can lack an integrated reading. There is no loudness target.

A failed command exits nonzero. Investigate the cause. Examples include a decode failure, no signal, nonfinite samples, a peak at or above 0 dBTP, wrong duration, missing assets or a Hemo fix. Repair the cause and prepare fresh files. **Do not edit measured values.**

Fill only these producer fields before listening review. Write specific observations, including locations and the outcome of each test. Blanks, guesses and placeholders are insufficient.

- `technical_check` summarizes the actual render, decoder, levels and remaining limitations.
- In `checks.timing_and_sources` confirm the take, downbeat, entries, stem integrity and at least one later downbeat. In `routing_and_bypass` name the changed signal path and what the bypass comparison revealed. Test the whole band with sends and sidechain keys alive.
- In `checks.quiet_and_mono` describe how the soft line, busy section and bass translate. In `decoded_ending` record the last event and tail heard in the decoded file. In `reopened_project`, when present, identify the reopened take and compare entries, routing and ending. Explain extra count-in or tail.
- In `checks.marked_passage` when present, explain the result at the actual mark. A stronger result elsewhere cannot clear the problem. Keep the original tested track prints and comparison evidence.
- Each `--lesson` adds four numbered fields in `checks`. Fill `lesson_1_evidence` with what you could actually study and its intended effect. Use `lesson_1_application` for the target, edit and settings, `lesson_1_experiment` for the matched comparison, risk or scope boundary, and `lesson_1_decision` for the chosen take, trade-off and reason. Continue with `lesson_2_evidence` and its companions if applicable. Keep this information private. The tool verifies completeness and consistency. It cannot tell how well the lesson was applied.
- In each `concerns` entry supply `evidence` for where the problem first appears and `action` for the change or reason to keep the performance. Preserve times and order.
- For each `scan.warnings` entry write one `dispositions` string in the same order. Replay every flagged section. The same Hemo finding can come from the export, an attached report and the saved project. Compare their clocks and address each occurrence. Inspect a silent channel, a stereo fold loss of 6 dB or more, intervals below −60 dB for at least 350 ms and Hemo findings. A difference over 50 ms between a full project render and the delivery prompts a clock check. Intentional rests need an explanation. Any unresolved defect stays on HOLD even if the meters pass.

Leave `reviews`, roster, scan, candidate and ready fields untouched. Check every listed reviewer will be able to listen independently.

## 3. Verify before sending to a critic

```sh
python3 scripts/review.py ready /work/mix.wav /work/mix.json --take night-03 --role master
python3 scripts/review.py ready /work/mix.mp3 /work/mp3.json \
  --take night-03 --role encoded-copy --project /work/song.hemo --listen /work/focus.json
```

Repeat `--project`, `--listen` and `--passage` exactly when used at preparation, on both `ready` and `check`. Use the same FFmpeg build. These commands verify file fingerprints, remeasure the export and check the record. They never rerun an executable named in a report. Use a new round after changing audio, project, evidence, roster or engine processing.

Only **READY FOR LISTENING** permits requesting [the critic round](critic.md). Delivery stays on HOLD. Give the authorized listener the verified audio and neutral brief. Keep the record private. Get an unprompted full listen first, then ask for each timed recheck. Do not supply a suggested verdict.

## 4. Verify before delivery

Record real responses only. In each `reviews` entry set `listener_type` to `human` or `audio-model`. Record `independent`, `heard_in_full` and `would_replay` as JSON booleans. For both `keep` and `weakest` record numeric `seconds` and a concrete audible `reason`. Fill every `rechecks[].heard` in order. List remaining objections in `blockers`. Set `verdict` to PASS, REVISE or HOLD. Retain dissent and the original feedback privately.

```sh
python3 scripts/review.py check /work/mix.wav /work/mix.json --take night-03 --role master
python3 scripts/review.py check /work/mix.mp3 /work/mp3.json \
  --take night-03 --role encoded-copy --project /work/song.hemo --listen /work/focus.json
```

Require a successful check immediately before delivery. Every listed listener must have heard the full file independently, answered all timed questions, chosen replay and passed it with no blockers. Preserve earlier records separately. Version 1 and 2 records can be checked for historical decisions. Prepare a new version 3 record for any new round. These checks detect changes and incomplete records. They cannot authenticate a listener, prove someone heard the audio or judge taste.

## Optional blind comparison

```sh
python3 scripts/review.py compare /work/first.wav /work/second.wav /work/pair
```

For the original, a direct application and a bolder experiment, add the third take with `--also`.

```sh
python3 scripts/review.py compare /work/base.wav /work/direct.wav /work/trio \
  --also /work/risk.wav
```

Use comparable excerpts or complete takes and a new directory. Repeat `--also` for more alternatives, up to 26 takes total. The tool shuffles the inputs and makes 24-bit `A.wav`, `B.wav` and subsequent copies matched by constant attenuation with headroom. Keep `private-key.json` private. It maps the copies to the sources, fingerprints, gain adjustments, measured LUFS and true peaks. The tool holds the comparison if a copy clips, loudness is unavailable or measured copies differ by over 0.5 LU after matching. Check for identical copies, mismatched timing or a bypassed edit. Verify perceived balance on playback.

Run producer checks and `ready` on **every listening copy** before sharing it with an authorized reviewer. Rotate playback order. A preference chooses a direction. The selected deliverable still needs its own full review.
