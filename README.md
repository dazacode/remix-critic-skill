# Remix Critic

An agent skill for turning supplied audio into a remix, mashup, DJ edit or matching instrumental. **An independent listener must hear and approve the exact export before the agent shares it.** A clean meter reading cannot clear a track.

## Use it

With a compatible skills client, install from GitHub.

```sh
npx skills add dazacode/remix-critic-skill
```

For manual installation, copy [skills/remix-critic](skills/remix-critic) into your agent's skills directory. For a chat model, attach [the single Markdown guide](https://github.com/dazacode/remix-critic-skill/releases/latest/download/remix-critic.md) as instructions along with the material you want to edit. The [skill ZIP](https://github.com/dazacode/remix-critic-skill/releases/latest/download/remix-critic.zip) includes the optional Python tools.

Try this prompt with two files you can use.

> Use Remix Critic. The first file is the vocal source. Use the second only as a benchmark for space and movement. Write a new beat that still works when the singer drops out. Keep the first line intact and surprise me on the return. Have an independent critic hear the final WAV, fix anything that makes them want to skip, then send only the approved take.

The guide is plain Markdown. Rendering requires a DAW or audio tools. Review requires a separate human listener or audio-capable model with permission to hear the material. A text-only model can plan, edit with tools and interpret feedback. If nobody can listen independently, the delivery stays on **HOLD**.

## What happens before delivery

1. **Produce.** Separate source and benchmark, audition the stems, map the groove and build an original backing. Check the vocal, instrumental and full mix individually.
2. **Challenge.** Compare alternatives at matched volume. Ask a fresh listener where attention drops, which moment must survive the next edit and whether they would replay it.
3. **Repair.** Fix specific moments. A doubled consonant can sound like a late snare. A thin hook may need a longer vowel instead of another synth. Recheck the full export after changes.
4. **Verify.** Match the master, instrumental and session to the chosen version. Each audio file needs its own approval. A reviewer can request changes or withhold judgment.

Start with [SKILL.md](skills/remix-critic/SKILL.md), then see the [production notes](skills/remix-critic/references/production.md) and [critic prompt](skills/remix-critic/references/critic.md).

## When feedback points to one line

Start with [vocal feedback and renderer checks](skills/remix-critic/references/vocal-feedback.md). Map the disputed word between the song, isolated voice, mix, export and reopened session. Compare the same phrase in stereo, mono and quiet playback. Check the backing and the source before touching the tuner. Recheck each reported moment with the listener after a full listen.

A typical request might be “My friend loses the words on the hook. The vowel at 2:01 sounds harsh. Find where that first happens, preserve the groove and give me a balanced WAV and MP3.”

## Optional local checks

The [review tool](skills/remix-critic/references/review-tool.md) uses Python 3.9+, FFmpeg and ffprobe. It creates blind listening pairs, measures decoded exports and checks a SHA-256 fingerprint against a review record. It rejects changed audio, incomplete listening reports and unresolved objections. It cannot prove that a listener was honest or enforce the instructions outside the workflow.

- `scripts/passage.py` takes independently marked times, makes private listening excerpts and compares overlapping lead and backing levels. It can subtract two aligned lossless prints at the same stage. It uses Python, FFmpeg and ffprobe.
- `scripts/vowel.py` can round a hand-marked transition on a copy of a lead stem without changing its length. It uses NumPy, SciPy and SoundFile in a compatible Python environment.
- `scripts/review.py prepare --concern` ties a report to a time in that file. Each reviewer must revisit the moment before `check` will clear that record. Earlier records stay readable.

Run the automated tests with `python3 -m unittest discover -s tests -v`. The tests use temporary signals and synthetic records to check the tool's behavior. Tests for vowel processing skip when its optional libraries are absent. They make no musical quality claims.

## License

[MIT](LICENSE). The repository contains instructions and tooling. Bring your own authorized recordings and keep private sessions and listening reports out of public repositories.
