# Hemo instruments, effects and sidechains

Use [the Hemo workflow](hemo.md) for access and proof of sound. Start from the intended musical role. In Music open **Sounds → Listen**, then **Add**, **Put on** to keep a channel's notes, or **Layer** to combine paths. In the mixer select a channel, group or the whole piece, then add an insert to its rack. Verify the target before editing.

## Make room for a vocal

First confirm the word is present in the lead. Find the competing part by muting one candidate at a time across the whole line. Check the dry voice, its returns, the backing and a mono fold. A bright guitar or shaker can compete while a suspect string part is resting. Check for gain automation or ducking already printed into the backing. Use a local fader ride for a single word.

For repeated clashes put the **compressor on the competing instrument**. The vocal supplies the key. In Music select the instrument, add **Compressor**, choose **Sidechain → Dips under** and set **Sidechain source** to the vocal. The same routing works for bass under a kick. Leave the lead's own gain alone during the test.

On a copy with channels named Lead and Guitar, try this [rehearsal request](hemo-orders.md). Replace the piece and channel IDs with the ones you read. Keep a record of the previous source and dip values. If a compressor already does this job, edit its ID with `fx.set` instead of stacking another.

```json
{"piece":"500","orders":[
  {"do":"channel.set","channel":"Guitar","under":"Lead","dip":0},
  {"do":"fx.add","channel":"Guitar","kind":"compressor","dials":{
    "detector":1,"over":-18,"ratio":1.5,"attack":12,"release":160,
    "knee":6,"gain":0,"mix":100}}
]}
```

The connected `hemo_music_do` expects the array encoded as a string. Check `made` for the effect ID and read back `under`, `detector` and the strip. These settings are a starting experiment. Threshold `over` is in dB. Attack and release are in milliseconds. Lower the threshold if the key never engages. If the groove breathes unnaturally, reduce the ratio or raise the threshold. Revisit the release against the next beat. Compare at matched playback level.

- `detector:0` listens to this sound. `detector:1` follows the channel's `under` source before its effects and fader. Lowering the key fader keeps the trigger. Muting or removing the source stops it. External detection works on a Music channel with one source choice, including recorded audio.
- With no enabled external compressor, `under`, `dip` in dB and `back` in seconds describe a note-triggered dip. An enabled external compressor takes its place. Set `dip:0` for a clean bypass test on a copy. Restore the previous musical behavior if abandoning the test.
- Focus and solo passes can remove the trigger or alter a nonlinear bus. Use the complete band for proof. Dynamic EQ in this build responds to its own band. There is no external detector dial on `dynamic`.
- Ducking can expose a pitch artifact. It cannot repair one. Follow [the source comparison](vocal-feedback.md) before using pitch correction.

## Prove the route with two track exports

Use **Music → Export → Audio → Tracks** at the same native rate, 32-bit float, identical tail and no dither. Leave both players active. Print one full-band pass with only the test insert bypassed (`fx.set` with its ID and `off:true`), then another with `off:false`. Compare the same channels. Preserve full leading silence. Do not normalize. Verify the source is unchanged, the competing channel dips when the source plays and recovers afterward. Check a separate unchanged phrase and the whole mix by ear.

For an offline test, use [`hemo-band`](hemo.md) with a fresh `--buses` folder for each pass. Identify each track by name in `buses.json`. A `--stems` solo can lose the key. Compare the premaster lead prints and the rendered master level separately. An unchanged lead track can still move at the output when the master's automatic `lift` changes.

If a [tutorial](tutorials.md) suggests a global dip, audition it on the strongest overlap and a quieter phrase. When the dip empties the gaps, try automating the threshold on shared attacks only. To test a more dramatic swell, print a bypass **with the same new fader moves** to isolate the compressor. Then compare the complete experiment against the original. Reopen the saved take and confirm the recovery before the next entrance.

Optional, from the skill folder, using extracted PCM files with a common clock and an unused directory.

```sh
python3 scripts/passage.py /work/master.wav /work/route-01 \
  --at 2:01 --before 3 --after 4 --rate 48000 \
  --stage keyoff 123.4363 /work/off/lead.wav --stage keyon 123.4363 /work/on/lead.wav \
  --stage dry 123.4363 /work/off/guitar.wav --stage wet 123.4363 /work/on/guitar.wav \
  --sidechain keyoff keyon dry wet
```

Map the four track times to the same word on the mix clock. The example includes a pickup on the tracks. Use a passage with a sustained destination and a key release. Read `sidechain.marked_window`, `largest_active_dip` and `recovery_example` in `passage.json`. Negative dB means quieter with processing. The largest dip can be elsewhere in the passage. Check the marked word itself.

If the editor's text shows “dips 0 dB”, read `routing[].detector` and its compressor IDs. Zero describes the note-triggered dip. An active external detector can still lower this track. To bind the test to this exact master, add `--passage /work/route-01/passage.json` to the [producer checks](review-tool.md).

The diagnostic uses 50 ms windows and requires identical key samples, similar destination waveforms, a measurable drop of at least 0.05 dB during activity and recovery to within 0.1 dB of bypass during a later gap. It compares track outputs. The internal pre-fader detector can differ. A continuous singer, release tail, random instrument, makeup gain, changing effect downstream or sample shift can make this test inconclusive. Isolate the change, select a better window or inspect a controlled signal before claiming success. These limits are diagnostic, never a target amount of compression.

## Choose and verify an instrument

Search `hemo_sounds` with `{"words":"sound pluck","most":500}` for controls or `{"words":"preset koto"}` for a starting sound. Pass the key or unambiguous full label as `sound` in `channel.add` or `channel.set`. Put numeric dial values inside `dials`. Query the chosen engine for ranges, option order and defaults. Confirm the returned instrument, register, articulation and pad count. Render a phrase at two strengths and one held note with release. Check it again after reopening.

| Engine | Use and first controls to try |
|---|---|
| `analog` | Bass, pad or pulse. Balance `wave wave2 mix`, then `cut peak` and envelope. |
| `wave` | Wavetable movement. Vary `kind place warp` during a held note. |
| `fm` | Keys and metallic attacks. Compare `way back bright touch` softly and loudly. |
| `additive` | Build overtones with `h1` through `h12`. Try `stretch damp` and check peak level. |
| `pluck` | Guitar, koto or harp. Choose `body`, then `spot ring nail` and leave space after attacks. |
| `bow` | Solo or section strings. Shape `players apart a swell` and listen across changes of bow. |
| `arco` | One bowed string with slurs on overlapping notes. Try `fiddle press stroke slide` and separate attacks. |
| `blow` | Flute, reed or pipe. Tune `bore breath chiff open` against the vocal consonants. |
| `brass` | Brass swells and stabs. Try `bell mute bite swell`. Check the entrance in the full band. |
| `keys` | Struck or picked keys. Choose `model` and shape `tone ring knock`. |
| `bars` | Bells, mallets or gongs. Try `model hard spot ring` and check resonant tails. |
| `skin` | One drum. Shape `made rings place hard`. |
| `kit` | Many keys. Verify the pad map, choke, velocity and `feel finish`. |
| `organ` | Reeds and drawbars. Try `kind`, `d0` through `d8` and `speed`. |
| `choir` | Vowel textures. Shape `who vowel singers spread` and keep sung words distinct. |
| `sampler` | Play supplied recordings. Set zones, root, `mode back tune fine` and inspect loop seams. |
| `grain` | Texture from recording, tones or breath. Set `source place drift size many`. Check asset and mono. |

Some short keys select a single drum first. For a complete kit use **Two-headed south Indian drum** for `mridangam`, **Djembe and low drums** for `djembe`, **Goblet drum and frame drums** for `darbuka`, **Congas and bongos** for `conga`, **Box drum** for `cajon` and **Dhol and hand drums** for `dhol`. `cuica` and `log-drum` have multiple preset labels. Choose **Cuica** or **Rubbed drum**, **Log drum (slit)** or **Log drum** deliberately. Inspect `catalog.kitConflicts`, `presetSearch.ambiguous` and the actual engine.

For a sampler select a recording block → **Play on keys**, or **Recording → New sampler → Key map**. Set root pitch, low/high keys, velocity ranges, attack or release trigger, alternates and loop boundaries. Audition both sides of every split and the release. Use `pad.set` with actual imported asset IDs. A valid map can point at a missing recording. For recorded packs check local availability, silent pads and fallback replacements after reopen.

For modulation use `mover.set` on an instrument, for example `{"do":"mover.set","channel":"Bass","to":"cut","kind":"lfo","much":0.15}`. Use `curve.set` for a song-time line. For layered instruments choose Together, By key, By strength or By knob. Test both sides of the switch. Link a Big knob to several targets with individual ranges. Match the summed level and check overlap. See [the order index](hemo-orders.md) for fields.

## Choose and verify an effect

Search `hemo_sounds` for `effect NAME`. Use `fx.add` with `kind`, a channel **or** group and optional `dials`. Leaving both targets out inserts on the whole mix. Use the returned ID for `fx.set` and `fx.remove`. An insert's `at` position starts at 1. A dial choice uses the engine's option order, starting at zero. Read back changes, compare bypass at matched loudness and check the complete decay. Prefer one audible correction at a time.

| Insert | How to use it |
|---|---|
| `compressor` | Try `over ratio attack release knee`, then `gain mix`. See external detection above. |
| `multiband` | Set `low high` crossovers. Listen to each band, adjust `lo_`, `mid_` or `hi_` controls and return `listen` to All. |
| `transient` | Shape `attack sustain time mix`. Check crest and kick weight. |
| `deesser` | Locate sibilance with `hz`, set `over range` and listen for a lisp. |
| `limiter` | Set `top gain release`. Check encoded true peaks and drum punch after rendering. |
| `gate` | Adjust `over down attack release`. Protect breaths, room tails and final consonants. |
| `eq` | Graphic bands `b0` through `b9` from low to high. Compare with one band changed. |
| `parametric` | Choose `way` for bell or shelf. Set `hz q gain` to address one overlap. |
| `dynamic` | Choose `hz q over ratio range attack release`. A negative range tames excess only when active. |
| `tone` | Broad `low high` adjustment. Recheck at quiet volume. |
| `filter` | Select `way hz q`. Check resonance through a sweep. |
| `reverb` | Select `room decay wait damp mix`. Leave the next line clear. |
| `convolution` | Use built-in room or **Load impulse** with an authorized IR. Check `raw gain mix` and portability. |
| `spring` | Set `decay spread damp mix` and check the metallic tail. |
| `delay` | Choose `sync` or free `time`, then `back damp cross mix`. Listen over tempo changes and rests. |
| `width` | Adjust `wide` around 100%. Fold to mono. |
| `midside` | Isolate center or sides with `listen`. Shape `mid side cut` and restore stereo. |
| `chorus` | Add gentle motion with `rate deep mix`. Check phase on held words. |
| `flanger` | Set `rate deep back mix`. Check comb cancellation in mono. |
| `phaser` | Shape the moving notches with `rate deep back mix`. |
| `wah` | Adjust `rate deep q mix` and tame resonant peaks. |
| `tremolo` | Shape level pulses with `rate deep`. Check against the groove. |
| `sweep` | Pan motion with `rate deep`. Keep rhythmic anchors stable. |
| `distort` | Select `way drive gain mix`. Match bypass loudness before deciding. |
| `overdrive` | Warm pedal with `drive tone level` before the amplifier. |
| `dirt` | Brighter distortion with `drive tone level`. Check harshness. |
| `fuzz` | Sustained clipping. Set `drive tone level` and check rests. |
| `amp` | Try `model gain low mid high presence power sag level` into a cabinet. |
| `cabinet` | Select `box mic far mix`. Avoid a second cabinet if already printed. |
| `capture` | Load a compatible authorized `.nam` model in the rack. Set `gain level` and confirm the loaded state. |
| `crush` | Reduce `bits rate`, blend with `mix` and check the high end. |
| `tune` | Single pitched line only. Check `root scale a`, ease `speed amount` and audition bends, slides and releases. |
| `robot` | Vocoder color with `hz mix`. Verify the words survive. |
| `formula` | Enter a tested expression in the formula editor. `fx.add` exposes `mix`. Check silence and loud attacks for unsafe output. |
| `clicks` | Raise `deep` only until the repeatable tick disappears. Protect drum attacks. |
| `hum` | Choose 50 or 60 Hz via `mains`. Raise `deep` and compare bass weight. |
| `centre` | Attenuate shared center content with `deep`. Bass and kick can disappear too. Treat this as an approximation. |
| `invert` | Flip polarity for a controlled comparison or cancellation test. Confirm both channels afterward. |

EQ before a compressor changes its detector input when it listens to itself. Shared bus processing can change when the band is split. Compare each processing stage against its own bypass and finish with [producer checks](review-tool.md) on the actual export.
