# Speaker Helper

[🇫🇷](https://github.com/warith-harchaoui/speaker-helper/blob/main/LISEZMOI.md) · [🇬🇧](https://github.com/warith-harchaoui/speaker-helper/blob/main/README.md)

[![CI](https://github.com/warith-harchaoui/speaker-helper/actions/workflows/ci.yml/badge.svg)](https://github.com/warith-harchaoui/speaker-helper/actions/workflows/ci.yml) [![License: BSD-3-Clause](https://img.shields.io/badge/License-BSD%203--Clause-blue.svg)](https://github.com/warith-harchaoui/speaker-helper/blob/main/LICENSE) [![Python](https://img.shields.io/badge/python-3.10%2B-blue.svg)](#)

`Speaker Helper` belongs to a collection of libraries called `AI Helpers` developed for building Artificial Intelligence.

[🌍 AI Helpers](https://deraison.ai/ai-helpers)

[![logo](https://raw.githubusercontent.com/warith-harchaoui/speaker-helper/main/assets/logo.png)](https://deraison.ai/ai-helpers)


**Professional text-to-speech — offline and streaming, with voice cloning and a
built-in evaluation gate — synthesised *in your own process*: no server to
start, no port to configure. [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M)
is the default engine, with 54 voices across nine languages.**

Drop a [⭐️](https://github.com/warith-harchaoui/speaker-helper) on GitHub if my help deserves it.

speaker-helper is the counterpart of
[`vocal-helper`](https://github.com/warith-harchaoui): where vocal-helper turns
*speech into text*, speaker-helper turns **text into speech**. It gives you the
same core over **four surfaces** — a typed Python API, a CLI, a REST API, and a
minimal web GUI — runnable locally (conda + pip) or as a Docker server.

- **Two modes.** *Offline* (whole text → one audio) and *streaming*
  (sentence-split, low time-to-first-audio).
- **Automatic engine routing.** Tell speaker-helper your *condition* —
  **online real-time** (delay-bounded streaming; speed = real-time factor, must
  run faster than real time) or **offline** (batch; quality is the only
  objective) — and the router picks the best engine + mode from measured
  quality↔speed evidence, with a number-citing justification. No guessing.
- **The operating matrix decides the engine, not a hard-coded default.**
  `backend: auto` (the default) resolves from the mode: **offline goes to
  `chatterbox`** in every language — its Turbo model for English, its
  23-language Multilingual model elsewhere — and **streaming goes to
  `kokoro`**, which synthesises faster than real time on CPU (RTF well below
  1.0, no GPU). Name a backend explicitly and it is honoured as-is.
- **Backend-agnostic, and nothing to launch.** The engine is an implementation detail behind a `TTSEngine` protocol, and every local backend runs **in this process**. Nine ship:
  - `kokoro` — ONNX Runtime, 54 voices; the streaming default;
  - `openvoice` and `chatterbox` — cloning from a recording. The chatterbox backend auto-picks its Turbo model for English and its 23-language Multilingual model elsewhere;
  - `kyutai` — native French and English from Kyutai's 1.6B model, voices from a published embedding bank;
  - `audio8` — Edge0's realism-tuned 0.6B cloner (Apache-2.0, 23 languages) through `mlx-audio` on Apple Silicon, always conditioned on a reference recording and its transcript — the bundled female one by default;
  - `qwen3tts` — Qwen3-TTS 0.6B (Apache-2.0) through the same MLX cloning contract; the closest clone measured here, at the edge of real time;
  - `voxcpm2` — VoxCPM2 2B (OpenBMB, Apache-2.0, 30 languages) through the same MLX contract; a clone nearly as close as Qwen3-TTS, with no transcript needed for the reference, plus a voice described in words (`voxcpm2: {instruct: "…"}`);
  - `elevenlabs` — the paid cloud cells: `eleven_v4` offline, `eleven_v4_turbo` streaming, the lexicon sent as inline IPA where v4 reads it. The only backend that sends text off the machine, so `auto` never picks it; it needs `ELEVENLABS_API_KEY`;
  - `mock` — deterministic, for tests and CI.

  A new backend is one `register_backend` call.
- **Voice cloning, everywhere.** Point at a recording and speaker-helper clones
  the voice — in the library, CLI, REST API, and GUI. Missing transcripts are
  derived automatically with [`vocal-helper`](https://github.com/warith-harchaoui).
- **A pronunciation lexicon, applied by default.** State once, in a
  `lexicon.yaml`, how a word is pronounced — exact IPA (spliced verbatim into
  kokoro's phoneme stream, deterministic) or an orthographic respelling (for
  engines without phoneme access). An entry with neither gets its respelling
  derived **once** by a local LLM (resolved through `best-engine-ai-helper`,
  served by Ollama) and cached; after that, everything is deterministic and
  offline. See [`lexicon.yaml.example`](https://github.com/warith-harchaoui/speaker-helper/blob/main/lexicon.yaml.example).
- **The Ralph Eardrum Loop: pronunciation checked by ear.** `speaker-helper
  eardrum` has the engine say every word at risk, hears it back with a
  phoneme recogniser, measures how far it is from the right pronunciation
  (the lexicon's IPA, Wiktionary, Wikipedia) and rewrites the respelling
  until the word comes out right — for the lexicon's words and for the words
  of a document that are not in the lexicon yet. See
  [the section below](#the-ralph-eardrum-loop-pronunciation-by-ear).
- **Numbers are said, not guessed.** Dates, times, amounts and numbers are
  spelled out as words before an engine reads them (French and English,
  deterministic, `speaker_helper.spoken_numbers`): `14/11` becomes a date,
  `9h30` a time, `3 200 €` an amount, while identifiers such as `4G` or `RN7`
  stay as written. A narration's cues keep the page's digits.
  `numbers_to_words: false` in `settings.yaml` turns it off.
- **Long texts don't degrade.** Past ~500 characters, `say()` synthesises
  sentence-group chunks and concatenates them; the local LLM places the cuts
  at discourse boundaries (it only ever *groups* locally-split sentences, so
  the text cannot change), with a deterministic greedy fallback.
- **Built-in AI evaluation.** A committed dataset, versioned thresholds, and
  speed/anomaly/fidelity metrics gate quality in CI — no vibe checks. Quality is
  measured as round-trip **intelligibility** (text→speech→text WER/chrF).
- **No model download at synthesis time.** The default engine's weights are
  fetched once, ahead of use, by
  [`speaker-helper install-voice`](#self-hosted-engines-no-hugging-face) — from
  a pinned release, into a local cache. Nothing is fetched while you are
  speaking, so an air-gapped box only needs that cache.
- **Batteries included.** Library, CLI, REST API, web GUI,
  Docker.

See [`EXAMPLES.md`](https://github.com/warith-harchaoui/speaker-helper/blob/main/EXAMPLES.md) for a runnable cookbook,
[`docs/tech-report.en.md`](https://github.com/warith-harchaoui/speaker-helper/blob/main/docs/tech-report.en.md) for the technical report
([FR](https://github.com/warith-harchaoui/speaker-helper/blob/main/docs/tech-report.fr.md)),
and [`LISEZMOI.md`](https://github.com/warith-harchaoui/speaker-helper/blob/main/LISEZMOI.md) for the French
readme.

## Documentation

[💻 Documentation](https://deraison.ai/ai-helpers/docs/speaker-helper-doc/)

[🗺️ Landscape](https://github.com/warith-harchaoui/speaker-helper/blob/main/LANDSCAPE.md)

[📋 Examples](https://github.com/warith-harchaoui/speaker-helper/blob/main/EXAMPLES.md)

## How it fits together

```mermaid
flowchart LR
    text["your text"]:::input
    subgraph SH["speaker-helper — one process, 4 surfaces: API · CLI · REST · GUI"]
        speaker["Speaker<br/>offline · streaming · clone"]:::core
        router["router<br/>condition → engine + mode"]:::core
        eval["evaluation<br/>RTF · anomalies · WER/chrF"]:::eval
        subgraph BE["backends, selected by settings.backend"]
            kokoro["kokoro — streaming default<br/>ONNX Runtime · 54 voices"]:::engine
            clone["openvoice · chatterbox · audio8 · qwen3tts · voxcpm2<br/>cloning · chatterbox = offline default"]:::engine
            kyutai["kyutai<br/>native FR+EN · voice bank"]:::engine
            cloud["elevenlabs<br/>cloud · paid · only when named"]:::engine
            mock["mock<br/>deterministic · no model"]:::engine
        end
    end
    weights[("weights cache<br/>~/.cache/speaker-helper")]:::store
    audio["audio<br/>WAV · MP3 · M4A"]:::output

    text --> speaker
    router -.->|picks| speaker
    speaker -- "TTSEngine protocol" --> kokoro
    speaker -- "TTSEngine protocol" --> clone
    speaker -- "TTSEngine protocol" --> kyutai
    speaker -- "TTSEngine protocol" --> cloud
    speaker -- "TTSEngine protocol" --> mock
    weights -.->|loaded once| kokoro
    kokoro --> audio
    clone --> audio
    kyutai --> audio
    cloud --> audio
    mock --> audio
    speaker -.->|measured by| eval
    eval -.->|evidence| router

    classDef input fill:#FFF5CC,stroke:#FFCC00,color:#000000
    classDef core fill:#CCE4FF,stroke:#007AFF,color:#000000
    classDef eval fill:#D4F5D9,stroke:#28CD41,color:#000000
    classDef engine fill:#EFDCF8,stroke:#AF52DE,color:#000000
    classDef store fill:#E8E8ED,stroke:#8E8E93,color:#000000
    classDef output fill:#FFEACC,stroke:#FF9500,color:#000000
```

speaker-helper talks only to the `TTSEngine` protocol, so the concrete engine is
swappable: `create_engine(settings)` looks `settings.backend` up in a registry
and returns the matching object. All of it runs **inside your process** — there
is no engine elsewhere, no port, and no connection to fail. The **router** turns
an operating condition into a concrete engine + mode from measured evidence; the
**evaluation** layer produces that evidence.

---

## How it works

![How speaker-helper works: text in, speech out, with the engine chosen by a router that shows its reasoning](https://raw.githubusercontent.com/warith-harchaoui/speaker-helper/main/assets/diagrams/how-it-works.png)

## Installation

**Prerequisites** — **Python 3.10 or later** and **git**, **libsndfile**, **ffmpeg**, cross-platform. `soundfile` needs the native `libsndfile` library, and `audio-helper` (voice-clone trimming / concatenation) uses `ffmpeg`:

- 🍎 **macOS** ([Homebrew](https://brew.sh)): `brew install python git libsndfile ffmpeg`
- 🐧 **Ubuntu/Debian**: `sudo apt update && sudo apt install -y python3 python3-pip git libsndfile1 ffmpeg`
- 🪟 **Windows** (PowerShell): `winget install Python.Python.3.12 Git.Git ffmpeg` (`libsndfile` is bundled with the `soundfile` wheel — no separate install).

We recommend using Python environments. Check this link if you're unfamiliar with setting one up: [🥸 Tech tips](https://harchaoui.org/warith/4ml/#install).

### From PyPI

```bash
# core, plus the default voice (Kokoro, ONNX Runtime, no torch)
pip install "speaker-helper[kokoro]"
# with extras (server, and STT for cloning/eval round-trip):
pip install "speaker-helper[server,stt]"
```

Installing from git still works if you need an unreleased commit:

```bash
pip install "git+https://github.com/warith-harchaoui/speaker-helper.git@v0.9.3"
```

Available extras: `server` (REST API), `stt` (vocal-helper), `youtube`,
`podcast`, `mic` (speech-to-speech sources), `eval` (DeepEval), `dev`.

Or, for local development (conda + pip):

```bash
conda create -n speaker-helper python=3.11 -y
conda activate speaker-helper
pip install -e ".[server]"          # add ",dev" for the test/lint toolchain
pip install -e ".[server,stt]"      # add ",stt" to auto-transcribe clone references
```

speaker-helper is part of the **AI Helpers** ecosystem: it installs
[`os-helper`](https://github.com/warith-harchaoui/os-helper) (logging) and
[`audio-helper`](https://github.com/warith-harchaoui/audio-helper) (audio
slicing/concatenation) automatically. The optional `stt` extra adds
[`vocal-helper`](https://github.com/warith-harchaoui/vocal-helper) for
transcribing voice-clone references and the evaluation round-trip.

### The default voice (Kokoro)

There is no engine to start. `kokoro` runs in the same process as your code, so
the two things it needs are a package and a file:

```bash
pip install "speaker-helper[kokoro]"   # ONNX Runtime + the phonemiser
speaker-helper install-voice           # ~340 MB of weights, fetched once
speaker-helper health                  # says whether it could synthesise now
```

- **`espeak-ng`** does the phonemisation. Prefer the system package —
  `brew install espeak-ng` on macOS, `sudo apt install espeak-ng` on
  Debian/Ubuntu. The copy bundled in the `espeakng-loader` wheel looks for its
  data in the home directory of the machine that built it and, when it does not
  find it, calls `exit(1)` from C: no traceback, no catching it.
- **The weights** (~340 MB: an ONNX graph and a voice bank) are pulled once from
  a pinned [`kokoro-onnx`](https://github.com/thewh1teagle/kokoro-onnx) release
  into `~/.cache/speaker-helper/kokoro`. `install-voice` checks the exact sizes,
  so a truncated download is repaired instead of being mistaken for an install.
- **Speed**, measured on this machine (Apple M2 Max, warmed, zero anomalies):
  mean real-time factor **0.22** in French, **0.24** in English, **0.21** in
  Spanish — four to five times faster than real time on the CPU, no GPU
  involved. See
  [`BENCHMARKS.md`](https://github.com/warith-harchaoui/speaker-helper/blob/main/BENCHMARKS.md).

The cloning backends are separate installs, because both pull torch and reading
a page aloud should not require a deep-learning stack:
`pip install "speaker-helper[chatterbox]"` (or `[openvoice]`).

### Self-hosted engines (no Hugging Face)

The default engine never touches Hugging Face. Its two files come from a pinned
GitHub release and then live in a local cache, and nothing is fetched while
synthesis is running — so air-gapping `kokoro` means having that cache, and
nothing else:

```bash
speaker-helper install-voice            # on a machine with a network
# -> ~/.cache/speaker-helper/kokoro/{kokoro-v1.0.onnx,voices-v1.0.bin}
```

Copy that directory to the closed machine (or mount it) and `speaker-helper
health` reports `status: ok` with no network at all. A second location,
`~/.cache/sprezzature-skill/kokoro`, is read as well, so a machine that already
downloaded the same two files for that suite is not asked for 340 MB twice.

The **cloning** backends are the ones that still reach out: `chatterbox` fetches
its own checkpoints on first use, and `openvoice` wants the checkpoints MyShell
publishes. `speaker-helper install-voice --engine openvoice` says so rather than
pretending it can do it for you.

---

## Quick start

### Python

```python
from speaker_helper import Speaker, Settings

spk = Speaker(Settings.from_mapping({"backend": "kokoro", "language": "fr"}))
result = spk.save("Bonjour le monde.", "hello.wav")
print(f"{result.duration_s:.2f}s audio, RTF {result.rtf:.2f}")
# 1.19s audio, RTF 4.42      <- first call: the ONNX session is built here
# 1.19s audio, RTF 0.31      <- every call after it
```

The first synthesis loads the model, so its real-time factor measures the
*load*, not the engine. `Speaker.warmup()` moves that cost to where you want it
— which is why the evaluation gate warms up before it times anything.

### CLI

`speaker-helper` is one [click](https://click.palletsprojects.com) group, and
`-h` / `-V` both answer. Global options are declared on the group, so they
precede the sub-command: `speaker-helper --backend mock synth …`,
`speaker-helper --engine kokoro voices`.

```bash
speaker-helper --engine kokoro voices
speaker-helper synth "Bonjour le monde." -o hello.wav
speaker-helper synth "Une. Deux. Trois." -o out.wav --stream
speaker-helper --language fr route --condition online_realtime    # pick an engine
speaker-helper --backend mock eval               # gate quality (no engine needed)
speaker-helper --clone synth "Bonjour." -o cloned.wav
```

For a program, stdout carries the result alone and the journal goes to stderr.
`health` prints JSON. `route`, `eval` and `voices` print it with `--json`. Each
of these outputs is one envelope with three keys, `ok`, `data` and `error`.
`ok` says the command did its job, so a `health` that finds the engine down
keeps `ok` true and exits 1. A failure sets `ok` to false and puts the
exception type and its message in `error`. `--json-out PATH` writes the bare
result of `route` or `eval` to a file.

### REST API server

```bash
speaker-helper serve --bind-host 0.0.0.0 --bind-port 8080
curl -s -X POST localhost:8080/synth -H 'content-type: application/json' \
     -d '{"text": "Bonjour."}' -o out.wav
# streaming (Server-Sent Events, one JSON chunk per sentence):
curl -N -X POST localhost:8080/synth/stream -H 'content-type: application/json' \
     -d '{"text": "Une. Deux. Trois."}'
```

The server also:

- serves a **minimal web GUI** at `/` (a dependency-free vanilla-JS + Tailwind
  page for synth, streaming, voices, cloning, and the router) — just open
  `http://localhost:8080/`;
- exposes `POST /route` (the engine router) alongside `/synth`, `/synth/stream`,
  `/voices`, and `/clone`.

Or with Docker — the engine runs **inside** the container, so there is nothing
on the host for it to find:

```bash
docker compose up --build            # speaker-helper API on :8080
```

---

## Choosing an engine (the router)

The evaluation layer *measures* quality and speed; the **router** acts on that
evidence. You state an operating **condition** and it returns a concrete engine
+ mode, justified by the numbers — never a guess.

- **`online_realtime`** — delay-bounded streaming. Speed is the **real-time
  factor (RTF)**: the engine must synthesise *faster than real time* (`RTF < 1`),
  with a margin for time-to-first-audio and jitter (ceiling `0.8`). Among the
  engines that keep up, the router **maximises quality** on the quality↔RTF
  Pareto front, and selects streaming with low-TTFA knobs.
- **`offline`** — batch. There is no real-time constraint, so **quality is the
  only objective**: the highest-quality engine wins, speed disregarded.

The two conditions rank quality on **different criteria**, and every decision reports which one it used (`quality_source`, `rtf_source`) — provenance, not a derived grade.

- `online_realtime` reads the public arena Elo (`public_elo`): human pairwise votes. An engine listed on no public arena scores `0.0` with `no_public_elo`, rather than inheriting a flattering prior.
- `offline` reads the owner-ratified per-language priors (`prior`) — or a measurement where one exists: kokoro's UTMOSv2 score (`measured_mos`), or the round-trip chrF of your own evaluation reports (`measured_chrf`) when you pass them in.

```python
from speaker_helper import route, RouteRequest, Speaker

decision = route(RouteRequest(condition="online_realtime", language="fr"))
print(decision.engine, decision.mode, decision.quality_source)
print(decision.justification)

# or build a Speaker straight from a routed operating point:
spk = Speaker.from_route("offline", language="fr")
```

```bash
speaker-helper --language fr route --condition online_realtime
speaker-helper route --condition offline --json-out decision.json
```

New engines are characterised in the companion *study* (measured RTF / MOS /
speaker-similarity) and folded back here as data — the toolbox routes, the study
measures.

---

## Voice cloning

Point at a recording and speaker-helper clones the voice — in the library, CLI,
and REST API. If you do not supply a transcript of the reference, it is derived
automatically with [`vocal-helper`](https://github.com/warith-harchaoui) (install
the `stt` extra). A ready-to-use reference — a French female voice from the
CML-TTS dataset (CC BY 4.0, see `assets/ref-fr-female.NOTICE.md`) — ships as
`assets/ref-fr-female.wav` and is the default.

```python
from speaker_helper import Speaker, Settings, VoiceSample

# `backend` is what selects the engine; `engine` is only a label on results.
spk = Speaker(Settings.from_mapping({"backend": "chatterbox"}))
# give only the audio — the transcript is transcribed and aligned for you:
await spk.clone_voice("my-voice", [VoiceSample("my_voice.wav", "")])
result = await spk.say("Maintenant je parle avec la voix clonée.")
```

```bash
speaker-helper clone                       # clone the bundled reference, print id
speaker-helper --clone-audio my_voice.wav synth "Bonjour." -o out.wav
```

Reference audio longer than the cloning engines' limit (30 s is the common
ceiling, so speaker-helper trims to 28 s) is cut automatically (via
[`audio-helper`](https://github.com/warith-harchaoui)) and re-transcribed, so
audio and text stay aligned. `kokoro` does not clone at all and says so, naming
the two backends that do, rather than raising a bare `NotImplementedError`.

---

## Speech-to-speech (re-voicing)

Bring audio in from the AI Helpers source packages and re-voice it — transcribed
with [`vocal-helper`](https://github.com/warith-harchaoui) and spoken back
(optionally in a cloned voice or another language):

```python
import asyncio
from speaker_helper import Speaker, Settings
from speaker_helper.sources import from_youtube, revoice


async def main() -> None:
    src = from_youtube("https://youtu.be/…")  # extra: youtube
    async with Speaker(Settings.from_mapping({"language": "fr"})) as spk:
        out = await revoice(src, spk)  # transcribe + re-speak
    open("revoiced.wav", "wb").write(out.wav_bytes)


asyncio.run(main())
```

```bash
speaker-helper speak-from --source youtube --url https://youtu.be/… -o out.wav
speaker-helper speak-from --source podcast --url https://feed/rss   -o out.wav
speaker-helper --clone speak-from --source mic --seconds 5          -o out.wav
```

Sources are optional extras: `youtube` (`youtube-helper`), `podcast`
(`podcast-helper`), `mic` (`capture-helper`).

---

## The Ralph Eardrum Loop (pronunciation, by ear)

A respelling is a guess about how an engine reads. "Faïnemane" makes a
French voice say *Feynman* right — or not: it depends on the engine, and the
only way to know is to listen. The Ralph Eardrum Loop listens for you, the way
the Ralph Eyeball Loop looks at a figure: **say it, hear it, fix the source,
say it again**.

```mermaid
flowchart LR
  W["word at risk<br/>(lexicon, or found in the text)"] --> T["target IPA<br/>lexicon · Wiktionary · Wikipedia"]
  T --> S["the engine says it<br/>in two carrier sentences"]
  S --> E["a phoneme recogniser<br/>hears it back"]
  E --> D{"distance to<br/>the target ≤ 0.25 ?"}
  D -- no --> L["the local LLM rewrites the respelling<br/>(sees every attempt and what was heard)"]
  L --> S
  D -- yes --> V["saved for this engine<br/>lexicon.yaml.eardrum.yaml"]
```

```bash
pip install "speaker-helper[eardrum,chatterbox]"
speaker-helper install-voice --engine eardrum        # the ear, once (~1.26 GB)

speaker-helper --language fr eardrum                 # every lexicon entry
speaker-helper --language fr eardrum chapitre.md     # + the words of a document
speaker-helper --language fr eardrum chapitre.md --listen-all   # + every word heard wrong
speaker-helper --language fr eardrum --words Feynman,Kasparov   # just these
```

What it does, word by word:

1. **Which words.** Without a document, every lexicon entry of the language.
   With one, the lexicon words it contains **and the words that are not in the
   lexicon yet** but are at risk: proper nouns (capitalised mid-sentence),
   acronyms, brand-shaped words (`GitHub`, `ChatGPT`), words espeak itself
   reads as foreign. `--listen-all` goes further: the whole document is said
   with today's lexicon and heard back, and every word that came out far from
   its expected reading joins the list.
2. **The target.** The entry's own `ipa:` when there is one (final). Otherwise
   Wiktionary (French and English editions, every accepted variant), then the
   lead of the Wikipedia article. When an existing respelling encodes one of
   several variants ("Esskil" for /ɛs.kil/ rather than /e.ʃil/), that one is
   the target. Lookups are paced (random pauses, backoff with jitter on 429 /
   503, an honest User-Agent) and cached for good in
   `~/.cache/speaker-helper/eardrum/targets.yaml`. With nothing found, espeak
   reading the current respelling is used and flagged as a **weak** target.
3. **The ear.** A phoneme recogniser, not a speech-to-text model: Whisper
   would write "GitHub" for a mangled *GitHub*, because that is the likeliest
   word. `wav2vec2-xlsr-53-espeak-cv-ft` writes the sounds it hears, in the
   same IPA alphabet as the targets.
4. **The score.** The word is located inside the carrier sentence by
   alignment, and only its region counts. The distance is phonetic, not
   literal: /e/ for /ɛ/ or any r for another costs little, a vowel for a
   consonant costs everything. 0 is perfect; at or below 0.25 the word counts
   as right (measured: "Faïnemane" heard as `s a i n m a n` against /fajnman/
   scores 0.06, a wrong "fènman" 0.39).
5. **The rewrite.** The local LLM (resolved through `best-engine-ai-helper`,
   served by Ollama; `BEST_LLM_TEXT` names another installed model) is shown
   the target, a sound-to-spelling guide for the language, and every attempt
   with what was heard and, phone by phone, what went wrong ("/ɛ/ said where
   /ə/ was wanted", "extra /ʁ/ at the end"). It proposes another respelling,
   at most `--max-iter` times. The best attempt is kept, not the last; a
   spelling that already passes is never swapped for a marginally better one
   (two takes of the same text differ by that much on their own).
6. **The result.** The winner goes to `lexicon.yaml.eardrum.yaml`, keyed by
   engine — what chatterbox reads right, kyutai may not — and is applied on
   every later synthesis by that engine. A **hand-written respelling is never
   replaced**: when it fails, the report proposes the better one and you
   decide. For an engine that takes phonemes (kokoro) there is nothing to
   respell: the loop checks the target IPA itself comes out right and records
   it.

Every take is kept. `.private/eardrum-loop/<date-time>/index.html` shows, for
each word, the target, every attempt with its score and what was heard, and
the audio — the whole sentence and the word cut out of it. The numbers point;
your ear decides. `--dry-run` reports without saving, `--offline` skips the
web, `--no-llm` only measures. The command exits `1` while a word is still
wrong, so it can gate a narration in CI.

Over HTTP (and as MCP tools `eardrum_start`, `eardrum_status`,
`eardrum_report`), it runs as a job, because it takes minutes:

```bash
curl -s -X POST localhost:8080/eardrum -H 'content-type: application/json' \
     -d '{"text": "Hier, Feynman citait Nietzsche.", "language": "fr"}'
# {"job_id": "3f9c2a1b7d4e", "status": "running"}
curl -s localhost:8080/eardrum/3f9c2a1b7d4e          # running → done, one entry per word
curl -s localhost:8080/eardrum/3f9c2a1b7d4e/report   # the HTML report
```

From Python:

```python
from speaker_helper import Settings
from speaker_helper.eardrum import run_eardrum

report = run_eardrum(Settings.from_mapping({"language": "fr"}), text=open("chapitre.md").read())
for word in report.results:
    print(word.verdict, word.word, word.attempts[word.best].candidate)
print(report.html)
```

### Prosody: intonation and emotion, text against voice

`speaker-helper eardrum --prosody` asks the second question: does the voice
say each sentence **the way the text means it**? Two readers, kept apart on
purpose:

- **the text side**: the final contour the sentence's form calls for (French
  and English rules: "Tu viens ?" rises, "Où vas-tu ?" falls, "Est-ce que tu
  viens ?" may do either; *Delais-Roussarie et al. 2015*), and the arousal it
  expresses (calm, neutral, activated) — from the narration's `emotion` tag,
  otherwise from the local LLM reading the words;
- **the audio side**: from the signal alone, never a transcript — the final
  contour measured on the pitch track (pYIN, octave errors and the final creak
  removed, Theil-Sen slope; a rise needs +3 semitones, a fall −2), and the
  arousal shift against a **neutral take of the same sentence by the same
  voice** (higher, wider, louder = more activated).

Only what the voice carries reliably is judged: contour and arousal. Valence
(positive or negative) travels mostly through the words (*Juslin & Laukka
2003*), so it is reported from the text and never judged from the audio; and
emotion labels from recognisers trained on acted human speech are not used as
a verdict, because they collapse on synthetic speech (*arXiv 2603.16483*).

```bash
speaker-helper --language fr eardrum --prosody chapitre.md --measure-only  # how often do text and voice agree?
speaker-helper --language fr eardrum --prosody segments.json               # and tune where they do not
speaker-helper --language fr narrate segments.json --select 4 -o chapitre.wav  # choose each take by ear
```

When a sentence disagrees, the loop tries levers in an order **measured**
on chatterbox (French, 2026-11-18), and keeps the best take:

1. **a new draw with the same dials** — chatterbox samples: three takes of
   "Tu viens ce soir ?" with identical settings ended rise, level, rise;
2. a question marked harder in what is *said* (`?!`), never in what the page
   shows; then a slower pace (more text guidance on chatterbox);
3. the emotion dial pushed to the end of its range — **measured inert on
   chatterbox Multilingual**: `exaggeration` from 0.25 to 2.0 moved arousal by
   less than the take-to-take noise (as resemble-ai/chatterbox issue #355
   reports), so it is kept last, for the engines where it acts.
   On `voxcpm2` it acts upwards: the dial becomes style words
   (`very enthusiastic, energetic tone`), and two takes of « On a gagné la
   finale, je n'en reviens pas ! » measured +3.0 against neutral takes that
   spread ±2.4 among themselves (2026-12-19). Downwards it does not: `sad`,
   `calm` and `angry` moved arousal by −2.0 to +0.3, inside that spread.

The neutral reference is the mean of two neutral takes, and a take must move
arousal by 1.0 to count as activated or calmed: repeated neutral takes of one
sentence already differ by up to 1.4, so anything smaller is the dice.

Because the most effective fix on a sampling engine is a new *draw*, it
cannot be written into a file: the next narration draws again. So the choice
is made where the audio is made. `narrate --select N` (and `"select": N` on
`POST /narrate`) draws each block up to N times and keeps the first take
whose final contour and arousal agree with the text, else the closest. It
only spends draws where something can go wrong: a block whose form accepts
any contour and carries no emotion costs one draw; arousal is judged only for
blocks tagged calm or activated, against two neutral draws. The dial changes
the loop finds (`?!`, pace, emotion) still go to `segments.tuned.json`. The report shows,
per sentence, what was expected, what each take did, and the audio; the
winning settings are written as segments `narrate` reads.

---

## Evaluation (no vibe checks)

Quality is gated, not guessed. `speaker-helper eval` runs the engine over a
committed dataset and checks versioned thresholds — **synthesis faster than real
time**, **zero audio anomalies** (empty / clipped / aberrant duration), and,
with an STT transcriber wired in, a WER/chrF **round-trip**. It exits non-zero
when the bar is missed, so it gates CI.

```bash
speaker-helper --backend mock eval                 # deterministic, no model
# backend=mock engine=auto cases=12
# mean_rtf=0.3 p95_rtf=0.3 anomaly_rate=0.0 quality=1.0 (prior)
# PASS

speaker-helper eval --languages fr,en,es --json-out report.json    # the real engine
# lang   cases  mean_rtf  p95_rtf  anomaly  quality  verdict
# fr        12     0.223    0.261    0.000    0.750  PASS
# en        10     0.237    0.299    0.000    0.750  PASS
# es        10     0.206    0.230    0.000    0.750  PASS
```

`--languages` warms the engine up per language before timing, which is what you
want from a benchmark. A single-language `eval` does not, so on a cold process
its first case carries the model load and its p95 reports that instead of the
engine.

The evaluation targets the engine-agnostic `Speaker`, so the same gate grades
the `mock` backend in CI or a real engine locally — only `--backend` differs.

For teams standardising on a framework, the `eval` extra adds a
[DeepEval](https://github.com/confident-ai/deepeval) binding
(`RealTimeFactorMetric`, `AudioIntegrityMetric`, and `RoundTripIdempotenceMetric`
— the text→speech→text chrF check) that reports the same measurements as DeepEval
custom metrics — deterministic and offline.

---

## Configuration

Copy [`settings.yaml.example`](https://github.com/warith-harchaoui/speaker-helper/blob/main/settings.yaml.example) to `settings.yaml` (it is
gitignored) or use [`speaker_config.json.example`](https://github.com/warith-harchaoui/speaker-helper/blob/main/speaker_config.json.example)
as a reference. Seven keys can also be overridden from the environment:
`SPEAKER_HELPER_BACKEND`, `_ENGINE`, `_VOICE`, `_VOICE_SAMPLE`, `_VOICE_ID`,
`_LANGUAGE` and `_LEXICON` (the MCP server reads `SPEAKER_HELPER_MCP_HOST` /
`_PORT`); `${VAR}` references inside the YAML are expanded from the environment.

---

## Development

```bash
pip install -e ".[dev,server]"
pytest -q -m "not slow"       # fast, deterministic suite (no engine needed)
pytest -q --cov=speaker_helper --cov-report=term-missing   # with coverage
pytest -m slow                # the real-time-factor benchmark; quiet machine only
ruff check speaker_helper tests && ruff format --check speaker_helper tests
speaker-helper --backend mock eval    # run the evaluation gate locally
```

CI runs ruff (lint + format) and the coverage-gated fast suite (`--cov-fail-under=70`)
on Python 3.10 or later; a failing check blocks merges. The fast suite drives the
deterministic `mock` backend, so it needs no engine.

---

## Author

- [Warith HARCHAOUI](https://linkedin.com/in/warith-harchaoui)

## Acknowledgements

Special thanks to the contributors, reviewers, and users who helped improve
this project — and to the authors of the pieces the default voice is made of:
[Kokoro](https://huggingface.co/hexgrad/Kokoro-82M) (hexgrad) for the model,
[`kokoro-onnx`](https://github.com/thewh1teagle/kokoro-onnx) for the ONNX
export and the published weights, and
[espeak-ng](https://github.com/espeak-ng/espeak-ng) for the phonemisation.

## License

BSD-3-Clause © Warith HARCHAOUI.
