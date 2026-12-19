---
name: speaker-helper
description: >-
  Turn text into speech, locally and in-process: one sentence, a streamed
  reply, or a whole document read aloud with a WebVTT track a page can follow.
  Offline → Chatterbox, streaming → Kokoro; Kyutai, Audio8, Qwen3-TTS and
  OpenVoice are one `--backend` away, ElevenLabs when named. A female voice by
  default, a pronunciation lexicon on every call, checked by ear with the Ralph
  Eardrum Loop. Use when the user says "read this aloud", "text to speech",
  "TTS", "narrate this document", "make a voiceover", "which voice", "clone
  this voice", "audiobook", "low-latency speech", "offline or streaming",
  "pronunciation lexicon", "is this name said right", "Ralph Eardrum Loop", or
  names `speaker-helper`, `speaker-helper-mcp`, `import speaker_helper`. Do NOT
  use for speech → text, captions of a recording, or "who spoke when": that is
  `vocal-helper`. The exhaustive trigger catalogue is in
  `references/triggers.md`.
license: BSD-3-Clause
metadata:
  author: Warith HARCHAOUI
  package: speaker-helper
  suite: ai-helpers
  homepage: https://deraison.ai/ai-helpers
---

# speaker-helper — the voice, running in your process

`speaker-helper` is the inverse of `vocal-helper`: text in, speech out. It
answers three different questions, and knowing which one is being asked is
most of using it well.

| The question | The call | What comes back |
|---|---|---|
| "What does this sentence sound like?" | `synth` / `Speaker.say` | one audio file |
| "Start talking before I finish writing" | `synth --stream` / `Speaker.stream` | chunks, first one small |
| "Read me this document, and let the page follow" | `narrate` / `Speaker.narrate` | one audio file **and** its cues |

The third is the one a plain text-to-speech call cannot give you, and the one
most people actually want for an article.

## Before anything: is it installed?

```bash
speaker-helper health          # exits non-zero and says what is missing
speaker-helper install-voice --engine kokoro    # ~340 MB, once
```

Two separate failures, and the message says which: the package being
importable tells you nothing about whether the weights were ever fetched.
`health` asks both without loading the model.

On Linux and macOS you also need `espeak-ng` (`apt install espeak-ng`,
`brew install espeak-ng`). The wheel carries a copy, but it was built on a CI
runner and looks for its data in that machine's home directory; when it fails
it does so from C, with `exit(1)` and no traceback.

## Reading a sentence

```bash
speaker-helper synth "Bonjour tout le monde." -o hello.wav
speaker-helper synth --stream "A longer reply, read as it arrives."
speaker-helper voices            # what this engine can read with
```

Leave the voice unset and the language of the text picks it. That is not a
convenience: the detected language is what the phonemiser works from, so
French read as English is not French in an American accent — it is an
American spelling the words out.

## Reading a document

```bash
speaker-helper narrate post.json -o post.wav --read-math fr
# writes post.wav and post.vtt
```

`post.json` is a list of blocks:

```json
[
  {"text": "Premier paragraphe.", "pause_after_ms": 300},
  {"text": "Une formule \\(E = mc^2\\) ici.", "pace": "slow"},
  {"text": "Conclusion.", "pause_before_ms": 500}
]
```

Three things to understand about this shape, because each exists for a reason
that bit somebody:

- **`say` is not `text`.** `text` is what the page shows and what the cue
  carries; `say` is what the engine is handed. `--read-math` fills `say` for
  you from the notation. The cue keeps the page's words, which is what lets a
  read-along highlight the right ones.
- **A block that is only punctuation still takes its turn.** A French page
  closing a quotation on its own line gives a block that is a single `»`. It
  becomes a short silence rather than being dropped, because the page still
  shows it and dropping it would shift every later highlight by one.
- **The cues are free.** The offsets were already computed to lay the audio
  out. A narration without them can be played; only one with them can be
  followed.

## Which engine speaks

Nothing to pick by default: `backend: auto` follows `mode`. Offline (a file,
quality first, speed irrelevant) → Chatterbox, Turbo for English and
Multilingual for everything else; streaming (real time) → Kokoro.
`speaker-helper route` prints that decision with its evidence. Name a backend
to override it — `kyutai` (native French), `audio8` (Apple Silicon,
`pip install 'speaker-helper[audio8]'`), `qwen3tts` (Apple Silicon, the
closest clone, near real time), `voxcpm2` (Apple Silicon, a clone without
transcript, a voice described in words), `openvoice`, `kokoro`, `chatterbox`,
or `elevenlabs` for the paid cloud (`ELEVENLABS_API_KEY`; `eleven_v4` offline,
`eleven_v4_turbo` streaming). `auto` never picks the paid one.

A `lexicon.yaml` beside you (names, acronyms, jargon) is applied on every
call; engines without phoneme input receive its respellings.

Whether a respelling actually works is checked **by ear** with the Ralph
Eardrum Loop: `speaker-helper eardrum [doc.md]` says each word at risk (the
lexicon's, plus the names, acronyms and foreign words of the document that
are not in it yet), hears it back with a phoneme recogniser, compares it with
the right IPA (lexicon, Wiktionary, Wikipedia) and lets the local LLM rewrite
the respelling until it passes. Winners go to `lexicon.yaml.eardrum.yaml`,
per engine; hand-written respellings are never replaced. Needs
`pip install 'speaker-helper[eardrum]'` and, once,
`speaker-helper install-voice --engine eardrum`. The report with every take is
`.private/eardrum-loop/<date-time>/index.html`. Over HTTP / MCP it is a job:
`POST /eardrum` (tool `eardrum_start`) returns a `job_id`, then
`GET /eardrum/{job_id}` (`eardrum_status`) until `done`, and
`GET /eardrum/{job_id}/report` (`eardrum_report`) for the HTML.

`speaker-helper eardrum --prosody doc.md|segments.json` checks the other half:
does each sentence's final contour match its form (a French "Tu viens ?"
rises, "Où vas-tu ?" falls) and its arousal match the emotion of the text?
Measured from the pitch and energy, against a neutral take of the same
sentence; valence is never judged from audio. `--measure-only` reports the
text/voice agreement; otherwise the engine's dials are tuned and written as
`segments.tuned.json` for `narrate`. Over HTTP/MCP: `"prosody": true`.
On a sampling engine (chatterbox) the best fix is often a new draw, which no
file can replay: `narrate --select N` draws each block up to N times and keeps
the take that agrees with the text (`"select": N` on `POST /narrate`). Dates, times,
amounts and numbers are spelled out first (French, English), so `14/11` is
read as a date and not guessed at; the cues keep the digits.

## Cloning a voice

```bash
speaker-helper --backend chatterbox --voice-sample ref.wav \
  synth "This should sound like the reference."
```

Chatterbox, Audio8, Qwen3-TTS and OpenVoice clone; with no sample, Chatterbox,
Audio8 and Qwen3-TTS clone the bundled female reference (CC BY 4.0). Audio8 and
Qwen3-TTS also need the exact
transcript (`ref.txt` beside the file, or derived with vocal-helper). Kokoro
and Kyutai refuse a voice sample rather than ignoring it.
Six to sixty seconds of clean speech is plenty — the reference supplies
timbre, it does not teach the model to talk.

## The other surfaces

```bash
speaker-helper serve --bind-host 0.0.0.0 --bind-port 8080   # REST + the GUI at /
speaker-helper-mcp                                 # the same routes as agent tools
docker compose up -d                               # the whole thing, engine included
```

`POST /narrate` returns the audio base64-encoded *with* its cues, because the
cues are the reason that route exists; a caller who only wants sound has
`/synth`.

## Reading further

- `references/surfaces.md` — library, both CLIs, REST, MCP, the container
- `references/triggers.md` — when this skill is the answer, and when it is not
