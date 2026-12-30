# When a listener flags the vocal

Use this procedure when the lead disappears, a line sounds over-tuned, a word stutters or someone suspects the renderer. Keep a copy of the chosen take and the original input. A repair should preserve the phrasing and the part the listener liked.

## Find the same sound

1. Write the listener’s observation in their own terms. Record the exact file, playback time and device if known. A playhead in a screenshot may just show where someone paused. Use an explicit complaint to locate a fault.
2. Find the stressed syllable and the surrounding attacks in the supplied song, the isolated voice, the processed lead, the mix before limiting, the decoded delivery and the reopened project. Start a few seconds early and let the next word finish. If a stage is missing, say which comparisons remain possible.
3. Mark the clock of each version separately. Count-ins, pickups, cuts, silence and encoder delay can move the same phrase. Confirm the match on both sides by ear. For a tempo change or a stretch, map two or more nearby anchors and compare corresponding words. A fixed offset from the intro can fail later.
4. First listen to each at its intended level. Then compare alternatives blind at matched loudness. Check stereo, half-sum mono, low volume and a band-limited mono copy. A simulation cannot establish what a particular phone, headset or app did.

## Locate the first audible change

| First place the problem appears | Test | Smallest useful response |
| --- | --- | --- |
| Supplied song | Hear the same held vowel, rise or repeated consonant at the matched source position. Check against the surrounding words. | Report that the sound is already present. A finished file alone cannot identify the singer’s intent, a tuner, a plug-in setting or the mastering stage. Preserve a deliberate gesture. Offer local softening when a revision was requested. |
| Separated lead | Compare the song, isolated part, residual and their sum. Check breaths, cymbal spill and watery edges. | Try a cleaner extraction or blend an intact portion from the supplied take. Keep the alternate private until reviewed. |
| Edited vocal | Bypass pitch, formants, stretch, doubles, chops, delays and automation one at a time. | Undo the offending move. Keep consonants single, start doubles on vowels, leave breath and releases in time. |
| Only with the band | Compare lead, bed and sum at mix gain. Mute a competing reply, then its tail. Listen for pitch clashes with the chord too. | Ride the quiet phrase. Ease the competing guitar, strings, keys, hat or return only under the masked syllable. Let the answer return between lines. Preserve kick and bass impact. |
| Mono or quiet playback | Listen to lead and effects folded separately. Try the dry center alone. | Check polarity, stereo widening, delayed doubles and phase before boosting. Move width to support. Audition word endings at low volume. |
| Renderer or reopened session | Check asset identity, routing, sample rate, clip offsets, fades, gain and automation. Compare the same point in the chain using the test below. | Reproduce with a tiny test signal and the original settings. Fix the first stage that diverges, add a regression check, render again and replay the original passage. |
| Delivery copy only | Decode the exact saved file. Listen around the same word and the tail. Compare the premaster, master and decoded copy at matched volume. | Check dynamics, codec overs, resampling and encoder delay. Allow headroom for the encoded file and listen again. |

A fault can have more than one cause. A sharp bend in the source can become unpleasant when a new instrument doubles its strongest overtone. Report both observations separately. If a suspect processor is bypassed and the render matches its inputs, leave that processor alone.

## Measure the right thing

**Balance.** Print the lead and the rest of the band at their actual gains before the master bus. Preserve sidechain triggers. Count returns and groups once. If sending each side through a shared nonlinear compressor changes it, tap the signals before that compressor and state the limitation. Keep the same passage and activity windows across versions. Inspect soft words, the busiest hook and a sparse section separately. A whole-song average includes rests and can hide one lost line.

**Hemo sidechain.** If a competing instrument covers words, follow [the backing-channel test](hemo-mixer.md). Check for a dip already printed into the audio. Compare in-context prints with the key active and the compressor bypassed or engaged. Solo or a separate measurement can remove the trigger. Keep the change only if the line improves and the groove survives.

**Hemo.** Use **Check mix → Focus track** or call `hemo_listen` in the connected editor with a track name or ID. Check for missing recordings before using the result. For example, the following selects an eight-bar region without calculating all other solos.

```json
{"piece":"Song","from":"bar 9","to":"bar 17","focus":"Lead","channels":false,"picture":false}
```

Read the actual region and `overlap_seconds` first. `stereo_db`, `mono_db` and `presence_db` compare lead power to backing power during overlap. Negative means the backing has more energy. Presence uses the mono midrange around 1.5–4.8 kHz. `mono_loss` measures how much of the lead disappears in the fold. A missing ratio can mean a silent part or no overlap. A healthy bass can outweigh a perfectly clear vocal. There is no required ratio. Use the flagged times to listen for the words.

Check the exported recording separately with `hemo_check_mix`. Use `against` for the earlier version and `reference` for an authorized comparison track. Enable `loop` only for something intended to repeat. Investigate clicks, gaps, ringing and joins by ear. Initial attacks can trigger a warning. Short faults can pass undetected. Use the local tools below when the editor or a particular field is unavailable.

**Renderer comparison.** Pick two lossless exports that should contain identical audio. Align their sample clocks, compensate only for known gain and subtract corresponding channels. Listen to the residual and inspect the start, complaint, transitions and end. A negligible residual rules out an extra change between those taps only. A mismatch can come from dither, interpolation, randomness or nonlinear routing. A mastered MP3 and an unmastered stem sum are unsuitable for a null test. Compare those by ear and check timing at several landmarks.

## Private passage tool

Run from the skill folder with Python 3.9+, FFmpeg and ffprobe. Supply existing files with one mono or stereo audio program. The tool uses the times you provide. It never searches the library or moves a phrase to force agreement. Each `--stage` takes a short name, the corresponding time in that file, then its path. Omit stages you do not have. Use an unused output folder.

```sh
python3 scripts/passage.py /work/master.mp3 /work/phrase-01 --at 2:01 --before 5 --after 7 \
  --stage source 2:11.04 /work/supplied.mp4 \
  --stage lead 121 /work/lead.wav --stage bed 121 /work/backing.wav \
  --stage expected 123.4363 /work/assembled.wav --stage editor 123.4363 /work/reopened.wav \
  --focus lead bed --null expected editor
```

Use the native rate of the prints for subtraction. The default is 48 kHz. `--rate 44100` selects 44.1 kHz. If the second print is deliberately 6 dB quieter, `--gain-db 6` restores those 6 dB for subtraction only. A shared decode rate cannot undo two different resamplers. Confirm the original duration and sample positions when a sample-level comparison matters.

- Listen to the named excerpts, `mix.wav`, half-sum `mono.wav`, `quiet.wav` at −18 dB, and the 250 Hz–4.5 kHz mono `small.wav`. The clock of the reported sound inside every clip is the pre-roll length.
- `passage.json` records input and excerpt hashes, sample positions and optional diagnostics. Exact digital cancellation gives `identical_after_gain: true` and no finite residual level. A nonzero residual has a display floor of −140 dB. Identical excerpts do not prove the whole files match.
- The focus estimate uses 200 ms windows and the Hemo activity convention. Its times use the **mix clock**. Read `marked_window` for the window containing the reported instant, then compare it with the whole passage. The listening cues require 600 ms of continuous mono loss or strong competing midrange. A short word can be buried with no warning. Replay it with the preceding and following syllables. A positive presence balance cannot certify intelligibility.
- If a file begins after the requested pre-roll or ends too early, shorten the common window. Avoid padding a missing passage. These files stay private. They do not substitute for full listening or authorize delivery.

## Soften an existing inflection only when needed

Try ambience and backing changes first. Compare the untreated voice, local tone adjustment alone and a gentler transition. Work on a copied, isolated lossless lead. Mark stable boundaries inside a voiced vowel, away from breaths, consonants and other singers. A softer edge is useful only if the word remains recognizable and the transition keeps its destination.

The optional `scripts/vowel.py` helper needs Python with NumPy, SciPy and SoundFile. It writes a new WAV, preserves sample count and uses the same timing for both channels. It does not copy DAW regions or file metadata. Keep the original for recall. This example describes an imaginary rising transition. Choose parameters from the actual performance.

```sh
python3 scripts/vowel.py /work/lead.wav /work/edge-test.wav \
  --start 12.10 --end 12.74 --edge 12.38 160 7 30 --amount 0.45
```

- `--edge` takes the absolute time in seconds, signed size of the observed step in cents, and two increasing widths in milliseconds. A rise is positive. The size describes the existing transition. The tool spreads the edge locally and pins both ends, with no key detection or note snapping. Start small. `--amount 0` bypasses movement.
- Try a separate tone-only copy with `--dip 1100 90 -1.5` instead of the edge. These are the center frequency in Hz, Gaussian width in Hz and negative dB adjustment. Listen for a specific lingering overtone first. Multiple dips or edges can be repeated inside a selection. Do not copy these settings across a singer.
- Use the printed maximum movement and sample bounds to audit the edit. Inspect adjacent consonants, stereo image and the timing of the next word. A long slide, a lisp or a loss of emotional emphasis is a reason to keep the smaller change or the original. Rematch the lead and backing after the edit, then master again.

## Worked decision and handoff

In one revision the listener could hear the drums but lost the words. Another listener flagged a bend at 2:01. The same rise occurred at roughly 2:11 in the supplied song. The project had a pickup of about 2.44 seconds. Its reopened audio agreed with the aligned arrangement through the phrase. The evidence supported a source inflection plus a balance problem. The producer softened four short vowel regions, eased an overtone, pulled back competing replies and reduced echo. The preferred comparison kept the shorter transition. The lead gained roughly 3 dB relative to the band in sung sections while the master’s integrated level stayed essentially unchanged. These are observations from that song. Measure each new song on its own terms.

After a full independent listen, ask the reviewer to revisit the exact complaint, a nearby untouched phrase and the last return. Record the old and new clocks if timing changed. A gain or meter improvement without clearer words calls for another pass. Use the [review tool](review-tool.md) to keep the feedback, evidence, change and listener’s answer tied to the delivered bytes.
