---
name: remix-critic
description: Produce or revise original beats, remixes, vocal flips, DJ edits, mashups and matching instrumentals. Use for Hemo Music, open-ended beatmaking, creative blocks, applying YouTube lessons, files or user tips, vocal timing, sidechains, mixing, mastering and independent listening. Includes Nick Mira study notes on finding a direction, developing variations and starting over.
license: MIT
metadata:
  version: "1.4.0"
---

# Remix Critic

Make something a listener would play twice. **You can make mistakes on a private take.** Save the good parts, follow an unexpected idea far enough to hear it and fix what gets in its way.

**Keep every bounce private until an independent critic hears and passes the exact audio being offered.** This includes previews, alternates, instrumentals and replacement masters. Apply the same rule before opening a take for the user. Advice and production plans can proceed without a render.

## 1. Set the brief and the listening route

- Identify **source** (material to edit), **reference** (benchmark), **tutorial** (method to learn), **locked take** (what the user wants preserved) and **deliverables**. Maintain a small local ledger with take ID, input roles, borrowed elements, original parts, project revision and export paths. Keep originals intact.
- For a remix, work from supplied or authorized library material. A title or link alone supplies no audio. Ask for the missing recording if needed. An original beat can start from scratch. Keep reference audio out of the signal path, including muted tracks, exports and sample banks. Compose fresh backing when requested. Never reconstruct missing protected passages.
- Use the user's DAW or available tools. Determine who can actually hear the audio. Arrange an independent audio-capable reviewer or human within the host's permissions. Keep material local unless the user authorizes sharing. A text-only agent can prepare edits and run checks. It cannot sign off by reading a waveform.
- If a reviewer is unavailable, do useful local work, report **HOLD** and say what is missing. Do not expose audio, paths, embeds or a public upload as a way around review. Never simulate a critic in the producer's own response.

### When the brief is open or the beat feels familiar

Read the [Nick Mira production notes](references/nick-mira.md) when making a beat, interpreting a vague prompt, exploring variations or getting unstuck. A request like “just cook” gives you room to choose within the brief. Follow a detail in this performance. If there is no starting material, try the sound shuffle from lesson 5 and let the sound suggest a small original gesture. Make routine choices yourself. Ask only when missing information would change the job. Distinguish your creative choices from their instructions.

**Give your first instinct a real competitor.** On an open brief, try a sketch where your first musical trick is unavailable. If both takes can be described by the same sequence of events after hiding the instrument names, rethink one of them. If the backing could move to another song unchanged, tie a decision to this performance. Keep purposeful repetition. Choose the strongest direction and finish it unless the user wants to choose. Respect exact edits and locked parts.

### When the user teaches or points to a technique

Use [learn from a tutorial](references/tutorials.md) whenever the user explains a technique or shares a lesson, link, video, file, screenshot, preset or demonstration for the work. A spoken or typed tip counts. Study the actual material and identify its musical purpose. In an active production task, **apply the lesson to a private copy of the user's work**. A summary alone leaves that job unfinished. For a request limited to explanation, respect that scope.

Compare the existing take with a direct application. When the brief leaves creative room, **try a real risk**. Push the idea in a different direction, test it in context and keep the version that best serves the feeling, even when it is the surprising one. Protect what the user locked. Tell them what you learned, where it changed the music, what you tried and what survived. If access is partial, identify the evidence you actually used.

### If using Hemo

Start with [the Hemo workflow](references/hemo.md). Inspect the available build. Use [orders and note tools](references/hemo-orders.md) for arrangement, performance and automation, and [instruments and effects](references/hemo-mixer.md) for sound design, signal flow and vocal sidechains. Discover the actual names and ranges, rehearse a batch on a copy, read back the result and prove its sound in context. For a capability question, answer from the active engine and state what you tested. A question alone does not authorize a mix change.

## 2. Turn listener feedback into a test

If revising an existing mix, start with [vocal feedback and renderer checks](references/vocal-feedback.md). Keep the approved arrangement. Identify the actual file and disputed moment. Map the phrase across source, separated lead, edits, backing, master, decoded delivery and reopened session. Listen for where the fault first appears. A released recording can establish that a bend was present. It cannot tell you which production decision caused it.

For a buried lead, test competing instruments, vocal effects and mono cancellation separately. Compare the same sung passages at matched loudness and at low volume. For a corrective edit, keep the smallest change that restores the words and the groove. For a creative brief, judge the new idea on its musical impact as well. Before changing engine code, reproduce a difference between corresponding signals. Add a regression check and audition the affected passage again when code changes are in scope. Record what changed and what remains uncertain.

## 3. Build around the performance

1. Listen through any supplied source and reference. Identify the strongest moment and what gives it movement, space or contrast. For an original beat, find a gesture worth hearing twice. Let it guide the groove and the next sound.
2. Map the first real downbeat, pickup, half/double tempo, later downbeats, phrase lengths and local chord changes. When working with stems, listen to the isolated part, its residue in the backing and both together. For vocals, verify the first and last stressed syllables against the new rhythm.
3. Prove a short loop before extending it. Compare different ideas at matched level. For a vocal production, mute the vocal briefly. If the beat now feels generic, fix the groove or the lead before layering more.
4. Make the return earn its place. Change the rhythm, register, instrumentation or vocal response while retaining an audible connection. Audition the transition from several bars earlier. Give the ending an intentional last gesture and enough tail.
5. Use [production notes](references/production.md) for vocal repairs, related samples, DJ handoffs, original beats, genre blends, mix checks and optional Hemo routing. When revising a chosen take, branch from that session and change only what was requested.

## 4. Test the work before any critic hears it

**Producer first.** Use the [local review tool](references/review-tool.md) for each file you intend to give a listener, including listening copies. Use `scan` for producer-only diagnostics without a listener or verdict. For a listening candidate, run `prepare`. Include `--lesson` for each tutorial or user tip you applied. Record the actual evidence, edit, experiment and choice. Investigate every warning, record your checks and run `ready`. Keep reviewer fields untouched. A failed or missing check means **HOLD**. Repair and rerender privately. Without scripts, apply the same checks manually against an immutable version and retain the evidence.

- Confirm the right take, source permissions, downbeats and intended entries. Check missing parts, repeated blocks, doubled attacks, unintended silence and the ending.
- Compare the lead, backing and combined mix. Bypass each change in context, with sidechain sources active. Listen quietly and in mono. Decode the actual delivery file from start through tail. Check levels, dropouts, encoding damage and every reported moment.
- Reopen any saved project separately. Confirm assets, timing, routing, signature transition and ending against the candidate. Explain intentional differences. Correct any mismatch before requesting review.

## 5. Get an independent decision

Only **READY FOR LISTENING** opens [the critic round](references/critic.md). Keep diagnostics and preferences private. Request a full listen, timestamped evidence, replay judgment and PASS, REVISE or HOLD. Then revisit the reported times and an untouched phrase. A selection between sketches cannot approve a master. An unresolved objection blocks delivery. Change the cause, repeat producer checks on the new export and obtain fresh independent review.

## 6. Hand over the approved take

Run `check` immediately before delivery for each exact file. Confirm that the reviewed project, take, role and bytes still match. Keep other versions out of the handoff unless requested. No meter, test suite or form proves someone listened.

Lead with the selected audio in the requested format. Briefly state what changed, one moment to hear, what the critic actually heard and any remaining limitation. Distinguish sampled material from new parts. Include an editable session when requested. Verify links and file identities. Publishing, messaging and changing repository visibility require their own authorization.
