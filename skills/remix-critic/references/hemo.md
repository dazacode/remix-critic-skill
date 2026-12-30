# Hemo workflow for agents

**Choose a task, read the actual build, rehearse on a copy, verify the result and listen before requesting review.** For a feature question, inspect without changing the session. Preserve the user's DAW and workflow. Where the host exposes only an editor, use its controls. Where Hemo is absent, use the equivalent operations in the available DAW and identify what remains untested.

| Need | Where to start |
|---|---|
| Beats, sequencing, notes, automation, harmony | [Orders and note tools](hemo-orders.md) |
| Sounds, effects, sampling, a vocal or kick sidechain | [Instruments and effects](hemo-mixer.md) |
| Timing, buried lyrics, pitch artifacts or an engine discrepancy | [Source comparison and passage tests](vocal-feedback.md) |
| Recording, separation, performance, interchange, file checks | The task sections below |
| Sending a candidate to a listener | [Producer checks and listening records](review-tool.md) |

## Identify the engine

For a connected editor, inspect the actual tools and schemas. Use `hemo_state` for assets and `hemo_music` for an overview. Select one piece explicitly by ID or unique name. Confirm it against the requested take. Work on a saved duplicate. Use `hemo_sounds` with `{"words":"effect compressor","most":500}`. Also try `order`, `tool`, `sound`, `kit`, `preset koto`, `scale`, `tuning`, `chord` and `learn sidechain`. Look at the type at the beginning of each row. A keyword can match another category's description. Narrow searches if results are truncated.

For local checks use Node 20+ and a **trusted Hemo source checkout** with its built `site/hemo.wasm` and matching `bench` adapters. The helper imports JavaScript from that checkout. Set `H` to its absolute path. From the installed skill folder run these when adopting or updating an engine.

```sh
H=/absolute/path/to/hemo
node scripts/hemo.mjs "$H" catalog
node scripts/hemo.mjs "$H" lookup effect compressor
node scripts/hemo.mjs "$H" verify
node scripts/hemo.mjs "$H" verify-library
```

- `catalog` returns a WASM fingerprint and the available orders, tools, sounds, effects, presets, kit conflicts, scales, tunings, lessons and chord suffixes. `styleSource` comes from the checkout's genre list. Confirm it with `verify-library`. Save a private copy for the session.
- `verify` runs the actual in-memory editor and mixer. It checks order results, note transforms, instrument output, insert changes and bypasses, a keyed compressor and its muted-source control. It uses synthetic material. Inspect any failure, including catalog drift, before relying on the affected capability.
- `verify-library` checks selection and readback, resolves full kit names, and generates editable test patterns from the style list. Neither test proves musical quality, hardware behavior or the presence of optional packs, plug-ins and models. Rerun after changes. Check the actual material separately.
- The build tested for Remix Critic 1.2 exposed 51 orders, 22 note tools, 17 sound engines, 38 effects, 740 distinct preset keys, 40 kits, 92 scales, 41 tunings, 195 lesson entries and 437 styles. Prefer the installed build's results, including its errors.

If building is needed, follow that checkout's prerequisites. From the Hemo root, use the following with Blood and a WASM linker. Keep known-good binaries available. Use fresh paths when testing a different version.

```sh
blood run tools/build -- release
blood run tools/build -- server
blood build tools/listen --release -o .tools/hemo-listen
blood build tools/band --release -o .tools/hemo-band
```

The editor bridge and registered agent tools must be connected to the intended editor for live work. Use `.tools/hemo mcp --folder /work` with an authorized local work directory in a compatible MCP client. Avoid exposing other folders. Check the connection and active project before sending edits. File analysis tools can work without an open page. Never publish tokens or session reports.

## Rehearse and apply edits

To inspect a saved project without a live connection, run `node scripts/hemo.mjs "$H" inspect /work/copy.hemo 500`. Supply its real piece ID or unique name. Read the returned IDs, channel routing and effective detector selection. Omit the final argument to list all song IDs, names and channel counts.

Prepare `request.json` using [the order guide](hemo-orders.md). Rehearsal with no project requires `"piece":"new"`. For an existing project, provide its numeric ID or unique name and a saved copy. Run **one** of these commands.

```sh
node scripts/hemo.mjs "$H" rehearse /work/request.json
node scripts/hemo.mjs "$H" rehearse /work/request.json /work/copy.hemo
```

The helper takes `piece` and `orders` as an array or JSON-encoded array. It loads project metadata from a portable `.hemo` or full project JSON, edits in memory and checks serialization. Review `did`, `choices`, `text` and `routing`. `changedPatterns` lists the affected blocks and channels plus the first 16 note changes per pattern. A changed parameter shows its old and new values. Read `changedNotes` and `truncated` before inferring coverage. `detector.mode` distinguishes an external audio key from the note dip. Hemo can omit default dials. Check them in `lookup`.

**REHEARSED** covers metadata only. The default writes no project. To verify the proposed change with the native renderer before applying anything live, request a **new** test file. Never replace the source.

```sh
node scripts/hemo.mjs "$H" rehearse /work/request.json /work/copy.hemo --test-copy /work/experiment.hemo
"$H/.tools/hemo-band" /work/experiment.hemo --piece 500 --channels --review general --strict --out /work/experiment.wav
python3 scripts/review.py scan /work/experiment.wav --hemo-listen "$H/.tools/hemo-listen"
```

Keep the source format. For a new song or JSON input use `--test-copy /work/experiment.hemo.json`. Use the actual returned `testCopy.piece` in the render. Choose a fresh output WAV too. A portable copy carries the original media entries. JSON cannot embed missing media. Check native assets, changed channels and released notes and compare against the original at the same stage. An experimental copy is private. Treat it as a separate take until the edit and audio have been verified.

1. Read the target with `hemo_music`. Use `piece` plus `channel` or `pattern` for text, or `from` and `to` for a passage. IDs and times in these tool arguments are strings. Numeric beats count from 0. `"bar 1"` is the beginning.
2. For an intended live change send `hemo_music_do` with explicit `piece` and **stringified** `orders`. Use small related batches, at most 2,000 orders. Each batch is one undo step. An error can leave accepted edits in place.
3. Check `done` equals the submitted count, `refused` is empty and `notes` contains no unexplained adjustment. Use `made` for real IDs. Never reuse rehearsal IDs. On partial success, inspect the copy and undo that batch if appropriate. Avoid blind retries.
4. Read the result back, including actual sound, mute, solo, automation, sends and master path. Save, reopen and render. Match the requested take, phrase and tail before moving on.

For controls outside the order list, verify messages in the local source and [editor protocol](https://dazacode.github.io/hemo/reference/protocol.html). Example `hemo_send` after confirming the piece ID, on a disposable session only.

```json
{"messages":["music|on","mu.piece|500","stop","mu.seek|0"]}
```

Read `not understood` and `hemo says`, then confirm the visible result. Limit a call to 200 messages. Play toggles transport. Use `mu.add|audio` for an empty audio track. Direct editor messages include `music.read|JSON`, `music.do|JSON` and `music.sounds|500|WORDS`. In the direct `music.do` body orders are an actual array. Prefer the structured tools where available.

## Source, grid and separation

- Use authorized local files. In the editor use Recording or `hemo_import` with `{"path":"/work/source.wav"}`. Wait for decoding. Inspect `hemo_state` for the real numeric asset ID. Preserve pickup and trailing room. Set the first strong downbeat, tap or enter tempo, check half/double speed and verify later phrases. Keep a beat-to-seconds map across tempo changes.
- Compare stretch for drums, one voice or a whole song. **Keep vocal formants** can protect a shifted voice. **As a tape** couples pitch and speed. Audition attacks, sustained vowels and word endings. Recheck mono. A marked warp or a clean cut can be preferable to stretching a whole file.
- In Split or `hemo_split` use the real asset ID, e.g. `{"asset":123,"way":"rough"}`. Poll `{}` while running. Require completion and inspect returned stem IDs and scores. The original should remain silent. Check for doubles, leakage, missing consonants and the aligned residue when stems are recombined.
- `rough` is approximate. `kit` separates kick, snare and hats. `guitar` separates guitar and rest. `two` gives vocal and music, `four` voice, drums, bass and rest, `five` adds piano. Check required models. `careful:true` applies to two/four/five. Extra `guitar:true` works with rough/two/four/five and `kit:true` with rough/four/five. Do not promise exact backing from separation. Use matching session stems and preserve detector feeds.

## Find slices and compare plans

Use `hemo_hear` with `{"path":"/work/source.wav","bar":2,"slices":1}` first. For candidates, set `find` to loop, kick, snare, hat, chord, bass, vocal or texture. Set the recording's `tempo`, `one` in seconds and `beats` per bar from 2 to 12. Pass the same aligned WAV `stems` folder and corrected grid into `hemo_try`. Inspect warnings about missing note models. Confirm inferred notes, chords and boundaries yourself.

Example `hemo_try` for a source with at least two complete bars at 104 BPM. Replace the bar numbers, path and grid after listening. Choose a new output folder.

```json
{
  "path":"/work/source.wav","folder":"/work/round-01",
  "tempo":104,"beats":4,"one":0,
  "plan":"[{\"name\":\"Cut1\",\"bars\":2,\"chops\":[{\"bar\":1,\"bars\":1}]},{\"name\":\"Cut2\",\"bars\":2,\"chops\":[{\"bar\":2,\"bars\":1}]}]",
  "ask":true,"question":"Which version would you play again?"
}
```

`plan` is a JSON string. For cuts use real slice IDs in `slices` and bar rows in `play`. Digits refer to positions in that list, a dash holds and a dot rests. Count four cells per beat. Preserve each WAV, its piece JSON, the source recording and measurements together. Check suggested edits by ear. `ask:true` needs at least two plans. Preflight each listening copy. Keep the private key and measurements away from the listener. Supply `folder`, `picked` and `said` only after an actual numbered answer, in the listener's words.

Offline equivalents from the Hemo checkout use `.tools/hemo-listen` followed by `hear FILE --json`, `find FILE vocal`, `match FILE OTHER`, `try FILE PLAN.json --out FOLDER`, `ask FOLDER A.wav B.wav` or `pick FOLDER NUMBER --say TEXT`. `evidence --piece SONG.json --out FOLDER` prepares a render and diagnostics. Measurements can support a technical audit. A musical verdict requires independent listening.

## Compose and perform

| Task | Practical route and test |
|---|---|
| Ideas and variations | Choose **Music → Ideas**, style, bars, parts and seed. Loop **Save A** and **New variation**, solo, lock the parts worth preserving, then compare A/B. Check timing, harmony, theory suggestions, accents and the fill. **Add at bar** keeps the host tempo and swing. **New song** isolates an alternate. Verify the saved notes and MIDI against preview. |
| Theory, chords and tuning | Write the chart first. Try **Chord Pads → Song chords**, choose voicing and register, then place or record notes. Inspect slash bass, changes inside bars, approach notes and the last-to-first transition. Choose a scale and a separate channel tuning when needed. Check Scala offsets, keyboard map and octave landmarks with a sustained note. |
| Piano roll | Inspect starts, lengths, velocity, chance, ties, glides, microtiming, bends and rolls. Verify one repetition before extending. Use the [order index](hemo-orders.md) for editable transforms and automation. |
| Learn | Search **Music → Learn** or `learn TERM`. Compare A/B at matched level. **Edit example** opens a practice song. Return via Songs and check the selected strip before applying any example. A note-dip lesson alone does not test an audio sidechain. |
| Recording and MIDI | For bench work use test signals only. On a compatible Mac choose **Use Mac audio → Test signal · 4 channels**, verify that exact input, select separate tracks, no count and no metronome. Otherwise use generated files. Never switch to a real input without authorization. For MIDI use available virtual/test notes, confirm velocity, link/unlink a control, hold CC64 then release and verify note endings after disconnect and undo. State untested hardware. |
| Live launch | **Live → Fill from the arrangement**. Set launch timing, loop, offset, fades, row behavior and follow actions. A pattern offset is beats, a recording offset seconds. Use the camera to store a row. **Keep it** writes the performance into Arrange. Check playback from the start and across any jumps before export. |
| Decks | Set the rhythmic anchor to **Lead**, the incoming deck to **Sync**. Check the grid several phrases later. Compare **Key lock → Voice** with free speed. Cue the pickup, hand off lows, loop and crossfade. **Record → Finish → Edit in Music** prints aligned clips for each audible deck. Check the sum, focus and tail against the performance. |
| Plug-ins and packs | Verify licensed local samples and plug-ins before use. The native Mac host supports compatible AUv2, CLAP and VST3 plug-ins. Require authorization before loading third-party code. Render the plug-in stem after state, timing or note changes. Confirm an offline reopen plays the current stem. A cached stem can outlast its plug-in. |
| Film and reel sound | Confirm the target scene, reel or Music piece first. In the sound timeline use cue trims, repeats, joins and crossfades, span edits, row buses, gain, pan and rack automation. Check frame sync and the complete picture mix. For sound painting, formula clips and reusable racks inspect `paint.`, `formula.`, `mine.` and `sfx.` messages in the protocol. Test on a duplicate at low level. Avoid applying song orders to a picture timeline. |

## Check the project and the export separately

1. Use `hemo_music` with `{"piece":"500","review":true}` to inspect arrangement and sample edits. Read missing content, repeats, voicing and cuts. This does not render sound.
2. Use **Music → Songs → Check mix → Check audio** or connected `hemo_listen`. Check the whole piece and the disputed window. For a focused passage try the following.

```json
{"piece":"500","from":"bar 9","to":"bar 17","channels":false,"picture":false,"focus":"Lead"}
```

3. Require `missing:[]` and real signal. Inspect `wrong` first, then each `look`. Compare actual overlap, stereo, mono and presence against the [word-level evidence](vocal-feedback.md). Use `channels:true` for individual measures and `picture:true` for a plot. Split long work into overlapping windows within the build's render limit. `against` here names another piece for melodic similarity. Direct `music.hear` may lack recordings. Keep the connected report for `--listen`.
4. Export and decode the actual candidate. Use `hemo_check_mix` with `{"path":"/work/mix.wav","against":"/work/earlier.wav","reference":"/work/reference.wav"}`. Omit unavailable inputs. Here `against` compares an earlier export. Require `comparison.comparable` before matching gain. Use `reference` only for authorized comparison. Keep the general profile for ordinary music. Set `loop:true` only for a deliberate loop. Inspect joins, gaps, resonances, DC, clipping, full-scale runs, low end and width. `fix` blocks, `check` needs investigation and `clear` still requires listening.
5. Use [the producer record](review-tool.md) with the exported file and the exact reopened project. Account for every warning with an actual check. Reject missing material or a changed take. Only then request a listening round.

## Export, reopen and interchange

In Music use **Export → Audio**. Verify the active song, start, last event, solo/mute, plug-in renders and shared effects. The full arrangement exports even if a passage is looping. For a connected editor this example starts a download. Confirm the output folder and actual file.

```json
{"messages":["dialog|export","export.set|as|audio","export.set|mix|master","export.set|rate|48000","export.set|bits|24","export.set|tail|0","export.set|dither|1","export.start"]}
```

- **Master** includes final processing, target and limiter. **Premaster** is after groups and shared returns, before final processing. **Tracks** gives individual post-strip signals before groups and shared returns, with the band running. Use these for sidechain verification.
- **Stems** gives processed groups, ungrouped tracks and used Room and Echo returns. Sum those once at unity against a matching 32-bit float premaster. Use identical rate, tail and start time. Avoid adding the individual members of an already included group. Reusing printed ducking can double the effect.
- Match destination rate, bit depth and format. Options include 44.1, 48 and 96 kHz, 16/24-bit PCM or 32-bit float. Use dither once for the final integer reduction. Tail 0 selects automatic. Inspect the decay. **WAV + tempo** includes the clock and markers. **DAWproject** under rendered audio carries printed tracks.
- **Export → hemo project** or `project.export` saves the project. Inspect the result. It can be `.hemo.json` for a self-contained synth project or `.hemo` with media. Reopen in a fresh session, check the real recordings, pad boundaries, automation, tempo changes, first entry and final decay. Print again and compare corresponding stages.
- **Songs → Import a song** accepts supported DAWproject, REAPER, collected Live sets, FL Studio, tracker modules, MuseScore 4, MusicXML, Standard MIDI and Pro Tools session text with appropriate companion files. Bring the original folder structure and use **Last transfer report**. Check missing clips, program substitutions, drum mappings, tempo, sustain, wheel changes, overlapping notes and the ending. Native projects from other applications may require exchange exports and rendered tracks.
- **Export → Notes** offers MIDI or MusicXML, including compressed scores. **DAW project** offers editable exchange formats including DAWproject and REAPER. Preserve companion recordings and check the transfer report in both directions. Render sound-defining layers and effects alongside notes when needed. For command-line conversion see `tools/dawfile` in the checkout.

Offline, with trusted local builds and real IDs, run from the Hemo root.

```sh
.tools/hemo-band /work/copy.hemo --piece 500 --channels --review general --strict
.tools/hemo-band /work/copy.hemo --piece 500 --buses /work/new-buses
.tools/hemo-listen review /work/mix.wav --json --strict
```

Read the JSON even after exit 0. Inspect `missing`, active channels, arrangement truncation and review issues. Use repeated `--asset ID=FILE` and `--pack FOLDER` when diagnosing nonportable inputs. `--buses` writes the additive premaster components. `--stems` renders isolated diagnostic channels, which can change shared processing. Use `--out FILE.wav --float` for a float print. Choose `--from BEAT --to BEAT` only for a separate excerpt without full review or buses.

### A solo meter can read higher than the mix

Native `--channels` and `--stems` solo each unmuted channel, remove the master inserts and target, then apply the level adjustment learned from the whole song. A solo can lose an external sidechain key. Its peak can exceed 0 dBFS while the full master remains below it. Inspect the actual decoded master for overload. Check full-band Tracks or `--buses` for the signal heard in context. If delivering any solo print separately, measure and review that file too.

For version-specific controls consult [Hemo's guides](https://dazacode.github.io/hemo/), especially [agent tools](https://dazacode.github.io/hemo/guides/music-for-agents.html), [mixing](https://dazacode.github.io/hemo/guides/mixing-effects.html), [recording](https://dazacode.github.io/hemo/guides/recording.html), [the sampler](https://dazacode.github.io/hemo/guides/sampler.html), [song transfers](https://dazacode.github.io/hemo/guides/music-files.html) and [export](https://dazacode.github.io/hemo/guides/exporting-music.html).
