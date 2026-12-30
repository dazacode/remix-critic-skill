# Remix Critic

An agent skill for making original beats and turning supplied audio into a remix, mashup, DJ edit or matching instrumental. **An independent listener must hear and approve the exact export before the agent shares it.** The producer checks the session and decoded file before requesting that listen.

## Use it

With a compatible skills client, install from GitHub.

```sh
npx skills add dazacode/remix-critic-skill
```

For manual installation, copy [skills/remix-critic](skills/remix-critic) into your agent's skills directory. For a chat model, attach [the single Markdown guide](https://github.com/dazacode/remix-critic-skill/releases/latest/download/remix-critic.md) as instructions along with the material you want to edit. The [skill ZIP](https://github.com/dazacode/remix-critic-skill/releases/latest/download/remix-critic.zip) includes the optional Python and Node tools.

Try this prompt with two files you can use.

> Use Remix Critic. The first file is the vocal source. Use the second only as a benchmark for space and movement. Write a new beat that still works when the singer drops out. Keep the first line intact and surprise me on the return. Have an independent critic hear the final WAV, fix anything that makes them want to skip, then send only the approved take.

The guide is plain Markdown. Rendering requires a DAW or audio tools. Review requires a separate human listener or audio-capable model with permission to hear the material. A text-only model can plan, edit with tools and interpret feedback. If nobody can listen independently, the delivery stays on **HOLD**.

## When all you have is “just cook”

The [Nick Mira production notes](skills/remix-critic/references/nick-mira.md) study six videos with timestamps. They cover finding a starting point, moving chord voices, combining independent parts, making space for samples and restarting without losing the best take.

A short prompt is enough to try an idea. The agent looks for a detail that belongs to your performance or explores a small original gesture. It can make mistakes in private, compare different approaches and keep the one that works. A creative surprise still has to survive the producer's checks and an independent listen.

## Teach it a production trick

Explain an idea in your own words or point the agent to a YouTube lesson, local recording, transcript, screenshot, project or guide. Say what should stay and where it can take risks.

> Study the guitar trick at 4:12 in this tutorial and use it on my second hook. Keep the vocal and the downbeat. Try an unexpected answer in the last gap. Tell me which take you kept and why.

The [tutorial workflow](skills/remix-critic/references/tutorials.md) asks the agent to inspect the demonstration, adapt the idea to your session and actually try it on a copy. With creative room it compares the original, a direct application and a distinct experiment at matched levels. It carries the strongest result into the editable session and records what it learned for the next pass. An explanation-only request leaves the project untouched.

Access depends on the host. The agent identifies what it could see, hear or read. If a link is unavailable, it can work from your description or a transcript. Tutorial media stays out of the mix.

## Before a critic hears anything

1. **Make and test a private copy.** Verify the sources, timing, edits, effects, bypass, mono playback and ending. Reopen the session and check the actual exported file.
2. **Resolve the findings.** `review.py scan` measures without a reviewer. For a review candidate `prepare` creates a private record on HOLD. Record the producer observations and address each warning, then run `ready`. Leave every critic field untouched.
3. **Ask for an independent listen.** Only READY FOR LISTENING opens that round. Withhold your preferred answer and the measurements. Request a full listen, timestamped feedback and a replay decision. Revisit each reported word after the unprompted listen.
4. **Check before delivery.** Require every named critic to clear the exact export and run `check` again. Any change to the audio needs new producer checks and fresh listening. A clean meter or a filled form cannot establish that anyone heard the music.

See [SKILL.md](skills/remix-critic/SKILL.md), [producer checks](skills/remix-critic/references/review-tool.md) and the [critic prompt](skills/remix-critic/references/critic.md).

## Working with Hemo

The [Hemo workflow](skills/remix-critic/references/hemo.md) maps recording, splitting, sampler and DJ work, sequencing, sound design, mixing, transfers and export to the editor, agent tools and offline checks. The [order index](skills/remix-critic/references/hemo-orders.md) includes all 51 editing orders and 22 note tools from the tested build. The [mixer guide](skills/remix-critic/references/hemo-mixer.md) covers 17 instrument engines, 38 effects and a vocal-keyed compressor test.

With Node 20+ and a trusted, built Hemo source checkout, run these from `skills/remix-critic`. The helper imports code from that checkout. Hemo, third-party plug-ins, models, samples and recordings are separate from this skill.

```sh
H=/absolute/path/to/hemo
node scripts/hemo.mjs "$H" catalog
node scripts/hemo.mjs "$H" verify
node scripts/hemo.mjs "$H" verify-library
node scripts/hemo.mjs "$H" inspect /work/copied-session.hemo 500
node scripts/hemo.mjs "$H" rehearse /work/request.json /work/copied-session.hemo
```

Replace paths and IDs with real local values. Rehearsal runs in memory. An explicit `--test-copy NEW_FILE` writes a separate project for offline rendering. Check adjustments and refusals, the new note values and the actual detector. When investigating a sidechain, compare full-band Tracks exports via `passage.py --sidechain`. A solo can remove the key. Verify the specific word and the release in the final mix.

The engine tests use test signals and temporary state. Library checks confirm selection and editable pattern generation. They cannot establish how every preset sounds, which optional models are present or how a physical device behaves. With just a connected editor, use the same guide to discover available features and verify the session in the editor.

## When feedback points to one line

Start with [vocal feedback and renderer checks](skills/remix-critic/references/vocal-feedback.md). Map the disputed word between the song, isolated voice, mix, export and reopened session. Compare the same phrase in stereo, mono and quiet playback. Check the backing and the source before touching the tuner. Recheck each reported moment with the listener after a full listen.

A typical request might be “My friend loses the words on the hook. The vowel at 2:01 sounds harsh. Find where that first happens, preserve the groove and give me a balanced WAV and MP3.”

## Optional local checks

The [review tool](skills/remix-critic/references/review-tool.md) uses Python 3.9+, FFmpeg and ffprobe. It creates blind comparisons, measures decoded exports and checks a SHA-256 fingerprint against a review record. It rejects changed audio, incomplete listening reports and unresolved objections. It cannot prove that a listener was honest or enforce the instructions outside the workflow.

- `scripts/study.py` finds teaching moments in local captions and notes and can extract nearby frames and sound for private inspection. With a local transcript or recording, `--at` can read the timestamp from a YouTube link. The helper has no URL downloader or speech transcription. Use `review.py compare ... --also` for a third take and `review.py prepare ... --lesson` to track the evidence, edit, experiment and decision before review.
- `scripts/passage.py` takes independently marked times, makes private listening excerpts and compares overlapping lead and backing levels. It can subtract two aligned lossless prints at the same stage. It uses Python, FFmpeg and ffprobe.
- `scripts/vowel.py` can round a hand-marked transition on a copy of a lead stem without changing its length. It uses NumPy, SciPy and SoundFile in a compatible Python environment.
- `scripts/review.py prepare --concern` ties feedback to a time on the decoded clock. Optional `--hemo-listen` and `--hemo-band` run distinct file and project checks. Bind the actual session, a connected report and a passage test with `--project`, `--listen` and `--passage`. Version 1 and 2 records stay readable.

Run the automated tests with `python3 -m unittest discover -s tests -v`. The tests use temporary signals and synthetic records to check the tool's behavior. Tests for vowel processing skip when its optional libraries are absent. Set `HEMO_ROOT` to the trusted built checkout for the live engine test suite. It uses `.tools/hemo-listen` and `.tools/hemo-band` there, or the paths in `HEMO_LISTEN` and `HEMO_BAND`. The tests never connect to your running editor or audio devices. They make no musical quality claims.

## License

[MIT](LICENSE). The repository contains instructions and tooling. Bring your own authorized recordings and keep private sessions and listening reports out of public repositories.
