# Hemo arrangement and note tools

Use the [Hemo workflow](hemo.md) to choose the piece and rehearse first. Query `hemo_sounds` with `{"words":"order pattern","most":500}` or `{"words":"tool","most":500}` for the installed build. Use [the mixer guide](hemo-mixer.md) for exact instruments, effects, kit disambiguation and sidechains.

## Build in small reversible passes

Save the following as `request.json` for the local rehearsal tool. This is a short control exercise. It creates a **new** piece if deliberately sent to an editor. For an existing song use its ID and the saved copy. Do not reuse example IDs in a real edit.

```json
{"piece":"new","orders":[
  {"do":"piece.set","name":"Pulse test","bpm":104,"root":"D","scale":"dorian"},
  {"do":"channel.add","name":"Lead","sound":"keys","gain":-8},
  {"do":"channel.add","name":"Guitar","sound":"pluck","gain":-10},
  {"do":"pattern.add","name":"Pulse","channel":"Lead","at":0,"len":4,"times":2,"text":"D4:1 r D4 r"},
  {"do":"pattern.add","name":"Bed","channel":"Guitar","at":0,"len":4,"times":2,"text":"[D3 A3]:4"},
  {"do":"note.set","pattern":"Pulse","pick":{"key":"D4"},"vel":0.6},
  {"do":"curve.set","channel":"Guitar","knob":"gain","points":[[0,-10],[4,-12],[8,-10]]}
]}
```

Read the edit response, channel IDs, current pattern text, routing and actual block placements. The connected `hemo_music_do` expects `orders` as **a JSON string**. Convert the local array once with `JSON.stringify(request.orders)`. For example, if the real piece has a pattern named Pulse, the connected request can look like this.

```json
{"piece":"500","orders":"[{\"do\":\"note.do\",\"pattern\":\"Pulse\",\"tool\":\"humanise\",\"ms\":3,\"vel\":0.04,\"seed\":7}]"}
```

### Generate and reshape

Use the exact style key from `catalog.styleSource`. Similar genre names can resolve differently. This exercise adds drums and bass, with no reference recording.

```json
{"piece":"new","orders":[
  {"do":"generate","style":"africa.afrobeats","parts":"drums bass","bars":4,"seed":2,"follow":false}
]}
```

`parts` is a space-separated string. Choose among `drums bass chords melody arp`. In an existing piece choose `at` explicitly. Use `follow:true` to follow the host key and chord lane. Check the resulting tempo, swing, kit and notes against the song. Keep a good take by saving the actual patterns and seed. Alter accents, rests and phrase responses. Avoid generating a replacement for a locked arrangement.

### Enter notes and drums

- Song positions count beats from 0. `"bar 1"` starts the first bar. Consult tempo and metre maps before translating seconds. Within a pattern, time is relative to its beginning. For recording offsets check the corresponding source seconds.
- `C4:1 r:.5 [C4 E4 G4]:.5` means a one-beat note, a half-beat rest and a half-beat chord. Durations continue until changed. Fractions such as `1/3` work. A bar line `|` checks the count. `&` restarts time for another voice.
- Note text accepts `!90` velocity percent, `^2` semitone bend, `@-8` millisecond offset, `?50` chance, `*3` strokes, `>-20` pan, `+14` cents and `%` mute. A leading `~` glides from the previous note. Numeric `note.set.vel` uses 0 to 1. For a chord, put each velocity inside the brackets and the shared duration after them. For example, `[D3!75 A3!60]:.5` plays a half-beat pair with the upper note softer.
- For a kit use one row per drum name or mapped key. A sixteenth is the default step. `X` is full, `x` is 80%, `o` a ghost, digits are tenths and `.` rests. Verify which pitch actually plays the pad.

```json
{"piece":"new","orders":[
  {"do":"channel.add","name":"Hand drums","sound":"Djembe and low drums"},
  {"do":"pattern.add","name":"Check pads","channel":"Hand drums","at":0,"text":"36: X... ..x. .... o..."},
  {"do":"note.do","pattern":"Check pads","tool":"accent","amount":0.5}
]}
```

Use `pick` to limit destructive changes, for example `{"key":"D4"}`. Inspect the affected notes before and after. For a repeated block, run `block.own` first, read the new pattern ID, then write only to that pattern. A looping block may need to be split into separate occurrences first.

## Order index

The left column supplies `do`. An exclamation mark flags a required argument, and is omitted from the JSON key. Some combinations also require one of several fields. Check the response even when the batch itself succeeded.

| Order | Fields | Purpose and check |
|---|---|---|
| `generate` | `style at parts bars seed follow bpm root scale chords kit color pocket harmony arp rate rhythm voicing density variation swing feel strum fill repeats` | Add editable channels and patterns. Give a style key and seed. |
| `piece.set` | `name bpm root scale swing grid seed room decay echo_time echo_back target loop metre` | Set global key, grid, tempo, sends, loop and target. |
| `tempo.set` | `at! bpm! ease` | Place a tempo point. Ease 2 jumps, 0 ramps to the next. |
| `tempo.clear` | — | Clear all tempo changes. |
| `metre.set` | `at! metre!` | Start a metre on a bar line. |
| `channel.add` | `name! sound label gain pan cut top low mid mid_hz high squeeze room echo into swing late tuning under dip back dials` | Choose instrument or preset by name. Use unique names. |
| `channel.set` | `channel! name sound label gain pan cut top low mid mid_hz high squeeze room echo into mute solo locked swing late tuning map under dip back dials` | Set the strip or instrument. Read existing dials first. |
| `channel.copy` | `channel! name` | Duplicate the instrument without its blocks. |
| `channel.move` | `channel! to!` | Reorder by one-based position. |
| `channel.remove` | `channel!` | Deletes related blocks and automation. |
| `pad.set` | `channel! key! name make asset lo hi soft hard root from to loop_from loop_to gain pan choke swing late dials` | Map one key or zone. Check actual asset and playable range. |
| `pad.remove` | `channel! key!` | Remove the mapping for this key. |
| `mover.set` | `channel! to! kind much dials steps` | Modulate a dial via lfo, env, steps, random, vel or key. |
| `fx.add` | `channel group kind! dials at` | Insert on one named channel or group. Omitting both targets the whole mix. |
| `fx.set` | `id! dials off` | Use the returned insert ID. Bypass with off true. |
| `fx.remove` | `id!` | Remove that insert on the copy. |
| `group.add` | `name! channels gain pan cut top low mid mid_hz high squeeze room echo label` | Route a list of channels into a shared strip. |
| `group.set` | `group! name label gain pan cut top low mid mid_hz high squeeze room echo mute solo` | Change the group strip. |
| `group.remove` | `group!` | Release its channels to the whole mix. |
| `pattern.add` | `name! text len channel at times` | Use channel and at together to lay a pattern down. |
| `pattern.write` | `pattern! text! from to channel` | Replace notes. For a range, text starts at from inside the pattern. |
| `pattern.set` | `pattern! name len label` | Change the name, label or length. Check repeats. |
| `pattern.copy` | `pattern! name` | Make an independent named pattern. |
| `pattern.merge` | `pattern! with!` | Add the other pattern’s notes. Check for doubled attacks. |
| `pattern.remove` | `pattern!` | Also removes its blocks. |
| `note.add` | `pattern! text! at` | Append note text at a beat within the pattern. |
| `note.set` | `pattern! pick key t len vel off pan bend tie chance rolls mute` | Edit matching notes. Without a selection this can change every note. |
| `note.remove` | `pattern! pick!` | Erase a specific selection. |
| `note.do` | `pattern! tool! pick grid amount leave ends ms vel seed by steps scale root centre bent fade up over order octaves gate rate parts to from hits turn key low high copy with` | Transform selected notes with one of the tools below. |
| `block.add` | `channel! pattern asset at! len times from shift gain tempo` | Choose a pattern or recording asset. Extending a pattern repeats it. |
| `block.set` | `block! channel at len from shift gain tempo mute` | Move or trim by block ID. A list applies the change to each. |
| `block.copy` | `block! at!` | Copy to a new start. Check whether the pattern is shared. |
| `block.repeat` | `block! times!` | Add this many repeats as separate blocks. |
| `block.split` | `block! at!` | Split at the chosen song position. |
| `block.join` | `blocks!` | Combine same-channel blocks into one with its own pattern. |
| `block.own` | `block!` | Detach the pattern before changing only this repeat. |
| `block.remove` | `block!` | Remove the occurrence. |
| `part.add` | `name! at len label` | Mark a section. Give explicit start and length. |
| `part.set` | `part! name at len label` | Revise that section. |
| `part.copy` | `part! name at` | Duplicate section plus contents. Check the transition. |
| `part.remove` | `part! music` | Default removes the label. With music true the gap closes. |
| `span.copy` | `from! to! at! times` | Duplicate an interval of the arrangement. |
| `span.insert` | `at! len!` | Insert time at a position. |
| `span.remove` | `from! to!` | Close a gap across the arrangement. Verify all lanes. |
| `chord.write` | `at text!` | Write symbols or degrees and durations. This makes a chart. |
| `chord.remove` | `from to` | Remove chord symbols in the chosen range. |
| `chord.play` | `channel! from to rhythm step low high bass name` | Voice the chart onto an existing channel. Check its register. |
| `chord.find` | `from to every` | Infer symbols from notes and review by ear. |
| `curve.set` | `channel group knob! points! off` | Replace a complete automation lane. Preserve untouched points. |
| `curve.remove` | `channel group knob` | Target one lane explicitly to limit removal. |
| `midi.read` | `data! name` | Import base64 Standard MIDI bytes as new channels. |

## All note tools

Set `do` to `note.do`, specify `pattern` and `tool`, and put the parameters beside `tool`. Rehearse with a seed where available. Inspect attack, end, velocity, overlap, range and repeated-note collisions.

| Task | Tool and main arguments |
|---|---|
| Timing | `quantise` with `grid amount leave ends`. `humanise` with `vel ms seed`. `groove` with `with` naming another pattern, plus `amount vel grid`. |
| Key and register | `transpose` by semitones with `by` or scale `steps`. `snap` with `root scale`. `mirror` about `centre` with optional scale `steps`. |
| Voicing | `invert` with `by` turns. `lead` within `low high`. `harmonise` with `steps` adds a voice. |
| Time and length | `reverse`. `stretch` with `by` scales timing. `shorten` with `by` preserves starts. `legato` with `over` extends to neighbors. |
| Articulation | `strum` with `ms bent fade up`. `arpeggiate` with `order rate octaves gate seed`. `chop` with `parts bent to`. `flam` with `ms vel`. |
| Dynamics | `ramp` from `from` to `to` velocity. `accent` with `amount` weights bar positions. |
| Rhythm | `euclid` with `key hits parts grid turn vel`. `ghosts` with `key amount grid seed` adds light strokes. `thin` with `amount` retains a fraction. |

For automation, points are `[beat,value,ease]`. Ease 0 is straight, −1 to 1 bends the segment, 2 holds. Use `gain pan cut top low mid mid_hz high room echo`, `patch.KNOB` or `fxID.KNOB` with the actual insert ID. Save existing points before replacing a lane. Inspect the first value, transitions, last value and reopened playback. Scope a curve to a channel, group or the whole mix intentionally.
