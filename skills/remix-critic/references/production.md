# Production notes

## Find the pocket

Count through a pickup to the first stable bar. Mark downbeats near the start, middle and end. A fixed offset suggests a cue error. Increasing error suggests tempo drift. Different errors on repeated phrases call for local anchors. Compare half-time and double-time readings before stretching. Keep the natural emphasis of fast lines. Test a new backing tempo before forcing the voice onto a grid.

Separate only the parts you need. Compare two-way and multi-stem separation on breaths, cymbals and exposed vowels. Listen for watery residue with the intended effects engaged. A tiny cymbal leak can become the loudest part of a loop. Prefer a cleaner take from the supplied material, a shorter exposure or an intact phrase if isolation fails.

## Diagnose a vocal that feels off

For a listener complaint, a suspected renderer fault or a sound at a specific time, follow [vocal feedback and renderer checks](vocal-feedback.md) first. That guide covers clock mapping, stereo and mono balance, linked vowel edits and how to compare an exported session with its intended signal.

| What the listener hears | First test | Adjustment to audition |
| --- | --- | --- |
| Pickup stutters or arrives late | Mute doubles, throws and the previous chop in turn | Keep one consonant. Start support on the vowel. Clear space ahead of the pickup. |
| Same phrase rushes once and drags later | Compare stressed syllables at both entrances against the snare | Move local anchors independently. Preserve deliberate push and pull. |
| High chop sounds brittle or comic | Compare the unshifted vowel and a longer cut at equal level | Try a nearby source pitch, formant preservation, less shift, a lower register or a gentler onset. |
| Word ends abruptly | Listen through the next bar with delay muted | Restore the release from the supplied take. Crossfade inside a stable vowel and keep the final consonant clear. |
| Hook lacks support | Check the held pitch against the chord beneath each ending | Ride the center lead first. Bring a quieter double or consonant-free harmony under selected vowels. Release it before the next line. |
| Words blur when the drums enter | Alternate hats, synths and vocal effects against the lead | Shorten a competing tail or duck it on the syllable. Keep brightness where words have space. |
| Chops jump forward unpredictably | Loop the sequence at low volume, then solo each slice | Match perceived body and attack with individual clip gain and envelopes before bus compression. |

Check edits slowly for diagnosis, then at performance speed for feel. Keep different voices on separate processing paths when they need different treatment. If two supplied sources share the same original sample, map their common attacks. Try a call from one and a response from the other. Check for flams and phase loss before stacking them.

## Write a beat that stands alone

Strip down to kick, bass and one identifying sound. Tap the pulse through the busiest change. If the hook relies entirely on the singer, replace a stock lead with a rhythm or texture that answers the phrase. Test silence against a fill. Preserve the stronger choice when restoring the lead.

- **Dark club or hyperpop** can get its edge from a distorted midrange answer over a stable low end. Try cutting the bright lead for one pass and letting a rhythmic stab carry the tension.
- **Future bass with trap, garage or house** needs a readable main pulse. Try a swung response or brief straight build, then carry a percussion accent into the return. If the bridge dances harder than the drop, test its pulse under the drop.
- **Orchestral or playful textures** can answer a motif from the new backing. Pass it between registers and leave a hole for the sample. A slowing drum break or a fading ensemble works when it recalls something the listener already knows.

An exact beat, a vocal-free instrumental and a cut retaining pitched vocal hooks can be different requests. Use the chosen arrangement. Check hidden vocal sends, printed delays, sidechains and sample-derived riffs. Document which remain. A fully original instrumental must exclude source-derived sound as well as the benchmark.

For an exact beat, use the saved session or verified matching stems. If the lead triggers ducking, keep its sidechain feed active while removing its audible output and effects. Compare the gain movement at the vocal entries against the selected mix. Check that muting the voice has not changed the compressor or limiter enough to alter the groove. If only a mixed file survives, label separation an approximation and get agreement before substituting it for an exact beat.

## DJ and mashup checks

Put the rhythmic anchor on one deck and cue the incoming pickup on the other. Check both grids several phrases later. Compare local chords beneath sustained syllables through the handoff. If they rub, try a different phrase, a drum-only pivot or a small pitch change on the more flexible part. Audition key lock for smearing. Hand off the low end deliberately and listen across the audience-facing transition without the cue track. When recording decks, verify the aligned recordings reconstruct the intended performance at the same processing point.

## Mix and export

Check kick and sub together in mono. Try removing a hit or shortening a bass release before increasing compression. Move width into supporting parts if the center is crowded. Compare the active section and the quiet section separately against the benchmark. Turn the louder copy down. Check for lost attacks, collapsed width, brittle hats, accidental gaps and fatigue.

Trace each scored part through sample mapping, channel, group, sends and output. Verify the whole ending including shared effects. Print a lossless master and only the other formats requested. Decode each, check duration, overs, silence and the final decay. Compare aligned stem sums against the corresponding premaster, counting groups and effects once. Keep the project, cut map and processing choices reproducible.

### Optional Hemo workflow

If Hemo is present, check available commands in the local build. Use Recording to set the grid, Split for separation, Decks for cueing and Music for editable patterns, clips and automation. With the agent tools available, use `hemo_hear` for candidate slices, `hemo_try` for blind comparisons and `hemo_listen` for measurements. Use `hemo_listen` with `focus` to compare a selected player against its backing. Use `hemo_check_mix` with `against` for earlier prints. Check missing recordings explicitly. Run the arrangement and rendered-audio checks available in that build. Save production decisions as timed Sketch notes when useful. Export the whole project, reopen it in a fresh session and confirm that assets play. Other DAWs can follow the same listening sequence.
