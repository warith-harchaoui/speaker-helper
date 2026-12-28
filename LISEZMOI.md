# Speaker Helper

[🇫🇷](LISEZMOI.md) · [🇬🇧](README.md)

[![CI](https://github.com/warith-harchaoui/speaker-helper/actions/workflows/ci.yml/badge.svg)](https://github.com/warith-harchaoui/speaker-helper/actions/workflows/ci.yml) [![License: BSD-3-Clause](https://img.shields.io/badge/License-BSD%203--Clause-blue.svg)](LICENSE) [![Python](https://img.shields.io/badge/python-3.10%2B-blue.svg)](#)

`Speaker Helper` fait partie d'une collection de bibliothèques appelée `AI Helpers`, développée pour construire de l'Intelligence Artificielle.

[🌍 AI Helpers](https://deraison.ai/ai-helpers)

[![logo](assets/logo.png)](https://deraison.ai/ai-helpers)


**Synthèse vocale professionnelle, hors-ligne et en streaming, avec clonage de
voix et évaluation intégrée, synthétisée *dans votre propre processus* : aucun
serveur à lancer, aucun port à configurer.
[Kokoro](https://huggingface.co/hexgrad/Kokoro-82M) est le moteur par défaut,
avec 54 voix dans neuf langues.**

Laissez une [⭐️](https://github.com/warith-harchaoui/speaker-helper) sur GitHub si mon aide le mérite.

speaker-helper est le pendant de
[`vocal-helper`](https://github.com/warith-harchaoui) : vocal-helper
transforme la *parole en texte*, speaker-helper transforme le **texte en
parole**. Même cœur, exposé sur **quatre surfaces** : une API
Python typée, une CLI, une API REST et une GUI web minimale. En local
(conda + pip) ou comme serveur Docker.

- **Deux modes.** *Hors-ligne* (tout le texte → un audio) et *streaming*
  (découpage en phrases, faible temps jusqu'au premier son).
- **Aiguillage automatique du moteur.** Donnez votre
  *condition* — **temps réel en ligne** (streaming à délai borné ; la vitesse se
  mesure en facteur temps réel, le moteur doit tourner plus vite que le temps réel) ou **hors-ligne**
  (par lots ; seule la qualité compte). Le routeur choisit le
  meilleur moteur et le meilleur mode à partir de preuves qualité↔vitesse mesurées, avec une
  justification chiffrée. Rien n'est deviné.
- **C'est la matrice d'exploitation qui choisit le moteur, pas un défaut en
  dur.** `backend: auto` (le défaut) se résout depuis le mode : **le hors-ligne
  va à `chatterbox`** dans toutes les langues — son modèle Turbo pour l'anglais,
  son modèle Multilingual (23 langues) ailleurs — et **le streaming va à
  `kokoro`**, qui synthétise plus vite que le temps réel sur CPU (RTF nettement
  sous 1.0, sans GPU). Nommez un backend explicitement et il est respecté tel
  quel.
- **Agnostique du moteur, puis rien à lancer.** Le moteur est un détail d'implémentation derrière le protocole `TTSEngine`, puis chaque backend local tourne **dans ce processus**. Neuf sont livrés :
  - `kokoro` — ONNX Runtime, 54 voix ; le défaut du streaming ;
  - `openvoice` puis `chatterbox` — clonage depuis un enregistrement. Le backend chatterbox choisit tout seul son modèle Turbo pour l'anglais, son modèle Multilingual — 23 langues — ailleurs ;
  - `kyutai` — français puis anglais natifs du modèle 1.6B de Kyutai, voix tirées d'une banque d'embeddings publiée ;
  - `audio8` — le cloneur 0.6B d'Edge0 entraîné au réalisme (Apache-2.0, 23 langues), via `mlx-audio` sur Apple Silicon, toujours conditionné par un enregistrement de référence et sa transcription — la référence féminine fournie par défaut ;
  - `qwen3tts` — Qwen3-TTS 0.6B (Apache-2.0) avec le même contrat de clonage MLX ; le clone le plus fidèle mesuré ici, à la limite du temps réel ;
  - `voxcpm2` — VoxCPM2 2B (OpenBMB, Apache-2.0, 30 langues) avec le même contrat MLX ; un clone presque aussi fidèle que Qwen3-TTS, sans transcription de la référence, plus une voix décrite en mots (`voxcpm2: {instruct: "…"}`) ;
  - `elevenlabs` — les cases cloud payantes : `eleven_v4` en offline, `eleven_v4_turbo` en streaming, le lexique envoyé en IPA inline là où v4 le lit. Seul backend qui fait sortir le texte de la machine, donc `auto` ne le choisit jamais ; il demande `ELEVENLABS_API_KEY` ;
  - `mock` — déterministe, pour les tests puis la CI.

  Ajouter un backend, c'est un seul appel à `register_backend`.
- **Clonage de voix, partout.** Pointez vers un enregistrement, speaker-helper
  clone la voix — dans la bibliothèque, la CLI, l'API REST et la GUI. Les
  transcriptions manquantes sont produites automatiquement avec
  [`vocal-helper`](https://github.com/warith-harchaoui).
- **Un lexique de prononciation, appliqué d'office.** Déclarez une fois, dans un `lexicon.yaml`, comment un mot se prononce : en IPA exact (épissé tel quel dans le flux de phonèmes de kokoro, donc déterministe) ou en ré-écriture orthographique (pour les moteurs sans accès phonémique).

  Une entrée sans ni l'un ni l'autre voit sa ré-écriture dérivée **une seule fois** par un LLM local (résolu via `best-engine-ai-helper`, servi par Ollama) puis mise en cache. Ensuite tout est déterministe puis hors-ligne. Voir [`lexicon.yaml.example`](https://github.com/warith-harchaoui/speaker-helper/blob/main/lexicon.yaml.example).
- **La Ralph Eardrum Loop : la prononciation vérifiée à l'oreille.**
  `speaker-helper eardrum` fait dire au moteur chaque mot à risque, le
  réécoute avec un reconnaisseur de phonèmes, mesure l'écart à la bonne
  prononciation (l'IPA du lexique, le Wiktionnaire, Wikipédia) et réécrit la
  graphie jusqu'à ce que le mot sorte juste : pour les mots du lexique et
  pour ceux d'un document qui n'y sont pas encore. Voir
  [la section plus bas](#la-ralph-eardrum-loop-la-prononciation-à-loreille).
- **Les nombres sont dits, pas devinés.** Dates, heures, montants puis nombres
  sont écrits en toutes lettres avant qu'un moteur ne les lise (français,
  anglais, déterministe, `speaker_helper.spoken_numbers`) : `14/11` devient une
  date, `9h30` une heure, `3 200 €` un montant ; les identifiants comme `4G`
  ou `RN7` restent tels quels. Les cues d'une narration gardent les chiffres de
  la page. `numbers_to_words: false` dans `settings.yaml` le coupe.
- **Les longs textes ne se dégradent pas.** Au-delà d'environ 500 caractères,
  `say()` synthétise par groupes de phrases puis concatène ; le LLM local
  place les coupes aux frontières du discours (il ne fait que *grouper* des
  phrases découpées localement, le texte ne peut donc pas changer), avec un
  repli glouton déterministe.
- **Évaluation IA intégrée.** Un jeu de données committé, des seuils versionnés
  et des métriques de vitesse, d'anomalie et de fidélité verrouillent la qualité en CI :
  pas de « vibe checks ». La qualité se mesure comme l'**intelligibilité** en
  aller-retour (texte→parole→texte WER/chrF).
- **Aucun téléchargement de modèle pendant la synthèse.** Les poids du moteur
  par défaut sont récupérés une fois, en amont, par
  [`speaker-helper install-voice`](#moteurs-auto-hébergés-sans-hugging-face) :
  depuis une release épinglée, vers un cache local. Rien n'est récupéré pendant
  que vous parlez, si bien qu'une machine en environnement clos n'a besoin que
  de ce cache.
- **Tout inclus.** Bibliothèque, CLI, API REST, GUI web,
  Docker.

Voir [`EXAMPLES.md`](EXAMPLES.md) pour un recueil d'exemples exécutables,
[`docs/tech-report.fr.md`](docs/tech-report.fr.md) pour le rapport technique
([EN](docs/tech-report.en.md)),
et [`README.md`](README.md) pour la version
anglaise.

## Documentation

[💻 Documentation](https://deraison.ai/ai-helpers/docs/speaker-helper-doc/)

[🗺️ Paysage](https://github.com/warith-harchaoui/speaker-helper/blob/main/PAYSAGE.md)

[📋 Exemples](https://github.com/warith-harchaoui/speaker-helper/blob/main/EXAMPLES.md)

## Fonctionnement

```mermaid
flowchart LR
    text["votre texte"]:::input
    subgraph SH["speaker-helper — un seul processus, 4 surfaces : API · CLI · REST · GUI"]
        speaker["Speaker<br/>hors-ligne · streaming · clonage"]:::core
        router["routeur<br/>condition → moteur + mode"]:::core
        eval["évaluation<br/>RTF · anomalies · WER/chrF"]:::eval
        subgraph BE["backends, choisis par settings.backend"]
            kokoro["kokoro — défaut du streaming<br/>ONNX Runtime · 54 voix"]:::engine
            clone["openvoice · chatterbox · audio8 · qwen3tts · voxcpm2<br/>clonage · chatterbox = défaut offline"]:::engine
            kyutai["kyutai<br/>FR+EN natifs · banque de voix"]:::engine
            cloud["elevenlabs<br/>cloud · payant · seulement si nommé"]:::engine
            mock["mock<br/>déterministe · sans modèle"]:::engine
        end
    end
    weights[("cache des poids<br/>~/.cache/speaker-helper")]:::store
    audio["audio<br/>WAV · MP3 · M4A"]:::output

    text --> speaker
    router -.->|choisit| speaker
    speaker -- "protocole TTSEngine" --> kokoro
    speaker -- "protocole TTSEngine" --> clone
    speaker -- "protocole TTSEngine" --> kyutai
    speaker -- "protocole TTSEngine" --> cloud
    speaker -- "protocole TTSEngine" --> mock
    weights -.->|chargé une fois| kokoro
    kokoro --> audio
    clone --> audio
    kyutai --> audio
    cloud --> audio
    mock --> audio
    speaker -.->|mesuré par| eval
    eval -.->|preuves| router

    classDef input fill:#FFF5CC,stroke:#FFCC00,color:#000000
    classDef core fill:#CCE4FF,stroke:#007AFF,color:#000000
    classDef eval fill:#D4F5D9,stroke:#28CD41,color:#000000
    classDef engine fill:#EFDCF8,stroke:#AF52DE,color:#000000
    classDef store fill:#E8E8ED,stroke:#8E8E93,color:#000000
    classDef output fill:#FFEACC,stroke:#FF9500,color:#000000
```

speaker-helper ne parle qu'au protocole `TTSEngine`, donc le moteur concret est
interchangeable : `create_engine(settings)` cherche `settings.backend` dans un
registre et renvoie l'objet correspondant. Tout cela tourne **dans votre
processus** — il n'y a pas de moteur ailleurs, pas de port et pas de connexion
qui puisse échouer. Le **routeur** transforme une condition de fonctionnement en
moteur et mode concrets à partir de preuves mesurées ; la couche
d'**évaluation** produit ces preuves.

---

## Comment ça marche

![Comment speaker-helper fonctionne : du texte en entrée, de la parole en sortie, le moteur choisi par un routeur qui montre son raisonnement](https://raw.githubusercontent.com/warith-harchaoui/speaker-helper/main/assets/diagrams/comment-ca-marche.png)

## Installation

**Prérequis** — **Python 3.10 ou plus récent** et **git**, **libsndfile**, **ffmpeg**, multiplateforme. `soundfile` nécessite la bibliothèque native `libsndfile` et `audio-helper` (découpe/concaténation pour le clonage) utilise `ffmpeg` :

- 🍎 **macOS** ([Homebrew](https://brew.sh)) : `brew install python git libsndfile ffmpeg`
- 🐧 **Ubuntu/Debian** : `sudo apt update && sudo apt install -y python3 python3-pip git libsndfile1 ffmpeg`
- 🪟 **Windows** (PowerShell) : `winget install Python.Python.3.12 Git.Git ffmpeg` (`libsndfile` est inclus dans le wheel `soundfile` — rien à installer).

Travaillez dans un environnement Python dédié. Si vous ne savez pas en configurer un, voir [🥸 Tech tips](https://harchaoui.org/warith/4ml/#install).

### Depuis PyPI

```bash
# cœur, avec la voix par défaut (Kokoro, ONNX Runtime, sans torch)
pip install "speaker-helper[kokoro]"
# avec extras (serveur et STT pour clonage/aller-retour d'éval) :
pip install "speaker-helper[server,stt]"
```

L'installation depuis git reste possible pour un commit non publié :

```bash
pip install "git+https://github.com/warith-harchaoui/speaker-helper.git@v0.9.3"
```

Extras disponibles : `server` (API REST), `stt` (vocal-helper), `youtube`,
`podcast`, `mic` (sources speech-to-speech), `eval` (DeepEval), `dev`.

Ou, pour le développement local (conda + pip) :

```bash
conda create -n speaker-helper python=3.11 -y
conda activate speaker-helper
pip install -e ".[server]"          # ajoutez ",dev" pour les outils de test/lint
pip install -e ".[server,stt]"      # ajoutez ",stt" pour auto-transcrire les références de clonage
```

speaker-helper fait partie de l'écosystème **AI Helpers** : il installe
automatiquement [`os-helper`](https://github.com/warith-harchaoui/os-helper)
(journalisation) et
[`audio-helper`](https://github.com/warith-harchaoui/audio-helper)
(découpe et concaténation audio). L'extra optionnel `stt` ajoute
[`vocal-helper`](https://github.com/warith-harchaoui/vocal-helper) pour
transcrire les références de clonage et l'aller-retour d'évaluation.

### La voix par défaut (Kokoro)

Il n'y a aucun moteur à lancer. `kokoro` tourne dans le même processus que votre
code : les deux seules choses dont il a besoin sont un paquet et un fichier.

```bash
pip install "speaker-helper[kokoro]"   # ONNX Runtime + le phonémiseur
speaker-helper install-voice           # ~340 Mo de poids, récupérés une fois
speaker-helper health                  # dit s'il pourrait synthétiser maintenant
```

- **`espeak-ng`** fait la phonémisation. Préférez le paquet système —
  `brew install espeak-ng` sur macOS, `sudo apt install espeak-ng` sur
  Debian/Ubuntu. La copie embarquée dans la roue `espeakng-loader` cherche ses
  données dans le répertoire personnel de la machine qui l'a construite et,
  quand elle ne les trouve pas, appelle `exit(1)` depuis le C : pas de trace,
  rien à rattraper.
- **Les poids** (~340 Mo : un graphe ONNX et une banque de voix) sont tirés une
  fois d'une release épinglée de
  [`kokoro-onnx`](https://github.com/thewh1teagle/kokoro-onnx) vers
  `~/.cache/speaker-helper/kokoro`. `install-voice` vérifie les tailles exactes,
  si bien qu'un téléchargement coupé est réparé au lieu d'être pris pour une
  installation.
- **La vitesse**, mesurée sur cette machine (Apple M2 Max, préchauffée, zéro
  anomalie) : facteur temps réel moyen de **0,22** en français, **0,24** en
  anglais, **0,21** en espagnol — quatre à cinq fois plus vite que le temps
  réel, sur CPU, sans GPU. Voir [`BENCHMARKS.md`](BENCHMARKS.md).

Les backends de clonage s'installent à part, parce que tous deux tirent torch et
que lire une page à voix haute ne devrait pas exiger une pile d'apprentissage
profond : `pip install "speaker-helper[chatterbox]"` (ou `[openvoice]`).

### Moteurs auto-hébergés (sans Hugging Face)

Le moteur par défaut ne touche jamais à Hugging Face. Ses deux fichiers viennent
d'une release GitHub épinglée puis vivent dans un cache local et rien n'est
récupéré pendant la synthèse — si bien que mettre `kokoro` en environnement clos
revient à posséder ce cache — rien d'autre :

```bash
speaker-helper install-voice            # sur une machine qui a le réseau
# -> ~/.cache/speaker-helper/kokoro/{kokoro-v1.0.onnx,voices-v1.0.bin}
```

Copiez ce répertoire vers la machine fermée (ou montez-le) et `speaker-helper
health` rapporte `status: ok` sans aucun réseau. Un second emplacement,
`~/.cache/sprezzature-skill/kokoro`, est lu lui aussi : une machine qui a déjà
téléchargé les deux mêmes fichiers pour cette suite ne se voit pas redemander
340 Mo.

Les backends de **clonage** sont ceux qui sortent encore : `chatterbox` va
chercher ses propres checkpoints à la première utilisation et `openvoice` réclame
ceux que publie MyShell. `speaker-helper install-voice --engine openvoice` le dit
plutôt que de prétendre le faire à votre place.

---

## Prise en main rapide

### Python

```python
from speaker_helper import Speaker, Settings

spk = Speaker(Settings.from_mapping({"backend": "kokoro", "language": "fr"}))
result = spk.save("Bonjour le monde.", "hello.wav")
print(f"{result.duration_s:.2f}s d'audio, RTF {result.rtf:.2f}")
# 1.19s d'audio, RTF 4.42    <- premier appel : la session ONNX se construit ici
# 1.19s d'audio, RTF 0.31    <- tous les appels suivants
```

La première synthèse charge le modèle : son facteur temps réel mesure donc le
*chargement*, pas le moteur. `Speaker.warmup()` déplace ce coût là où vous le
voulez — c'est pour cela que la passerelle d'évaluation préchauffe avant de
chronométrer quoi que ce soit.

### CLI

`speaker-helper` est un seul groupe
[click](https://click.palletsprojects.com) et répond aussi bien à `-h` qu'à
`-V`. Les options globales sont portées par le groupe : elles précèdent donc
la sous-commande — `speaker-helper --backend mock synth …`,
`speaker-helper --engine kokoro voices`.

```bash
speaker-helper --engine kokoro voices
speaker-helper synth "Bonjour le monde." -o hello.wav
speaker-helper synth "Une. Deux. Trois." -o out.wav --stream
speaker-helper --language fr route --condition online_realtime    # choisit un moteur
speaker-helper --backend mock eval               # verrouille la qualité (sans moteur)
speaker-helper --clone synth "Bonjour." -o cloned.wav
```

Pour un programme, stdout ne porte que le résultat et le journal part sur
stderr. `health` écrit du JSON. `route`, `eval` et `voices` en écrivent avec
`--json`. Chacune de ces sorties est une enveloppe à trois clés, `ok`, `data`
et `error`. `ok` dit que la commande a fait son travail. Un `health` qui
trouve le moteur en panne garde donc `ok` à vrai et sort en 1. Une panne met
`ok` à faux et range le type de l'exception et son message dans `error`.
`--json-out CHEMIN` écrit le résultat nu de `route` ou d'`eval` dans un
fichier.

### Serveur API REST

```bash
speaker-helper serve --bind-host 0.0.0.0 --bind-port 8080
curl -s -X POST localhost:8080/synth -H 'content-type: application/json' \
     -d '{"text": "Bonjour."}' -o out.wav
# streaming (Server-Sent Events, un chunk JSON par phrase) :
curl -N -X POST localhost:8080/synth/stream -H 'content-type: application/json' \
     -d '{"text": "Une. Deux. Trois."}'
```

Le serveur, en plus :

- sert une **GUI web minimale** à `/` (une page vanilla-JS + Tailwind sans
  dépendance pour la synthèse, le streaming, les voix, le clonage et le
  routeur) : ouvrez `http://localhost:8080/` ;
- expose `POST /route` (le routeur de moteurs) aux côtés de `/synth`,
  `/synth/stream`, `/voices` et `/clone`.

Ou avec Docker — le moteur tourne **dans** le conteneur, il n'y a donc rien à
trouver sur l'hôte :

```bash
docker compose up --build            # API speaker-helper sur :8080
```

---

## Choisir un moteur (le routeur)

La couche d'évaluation *mesure* la qualité et la vitesse ; le **routeur** agit
sur ces preuves. Vous énoncez une **condition** de fonctionnement et il renvoie
un moteur et un mode concrets, justifiés par les chiffres, jamais devinés.

- **`online_realtime`** — streaming à délai borné. La vitesse se mesure en **facteur
  temps réel (RTF)** : le moteur doit synthétiser *plus vite que le temps réel*
  (`RTF < 1`), avec une marge pour le temps jusqu'au premier son et la gigue
  (plafond `0.8`). Parmi les moteurs qui tiennent le rythme, le routeur
  **maximise la qualité** sur le front de Pareto qualité↔RTF et sélectionne le
  streaming avec des réglages à faible TTFA.
- **`offline`** — par lots. Aucune contrainte temps réel, donc **seule la
  qualité compte** : le moteur de plus haute qualité l'emporte, la
  vitesse est ignorée.

Les deux conditions classent la qualité sur des **critères différents** ; chaque décision indique lequel (`quality_source`, `rtf_source`) — la provenance, pas une note dérivée.

- `online_realtime` lit l'Elo d'arène publique (`public_elo`) : des votes humains par paires. Un moteur absent de toute arène publique obtient `0.0` avec `no_public_elo`, au lieu d'hériter d'un prior flatteur.
- `offline` lit les priors par langue ratifiés par le propriétaire (`prior`) — ou bien une mesure là où il en existe une : le score UTMOSv2 de kokoro (`measured_mos`), voire le chrF aller-retour de vos propres rapports d'évaluation (`measured_chrf`) si vous les fournissez.

```python
from speaker_helper import route, RouteRequest, Speaker

decision = route(RouteRequest(condition="online_realtime", language="fr"))
print(decision.engine, decision.mode, decision.quality_source)
print(decision.justification)

# ou construisez un Speaker directement depuis un point de fonctionnement routé :
spk = Speaker.from_route("offline", language="fr")
```

```bash
speaker-helper --language fr route --condition online_realtime
speaker-helper route --condition offline --json-out decision.json
```

Les nouveaux moteurs sont caractérisés dans l'*étude* compagne (RTF, MOS et
similarité de locuteur mesurés) et réinjectés ici comme données : la boîte à
outils aiguille, l'étude mesure.

---

## Clonage de voix

Pointez vers un enregistrement, speaker-helper clone la voix — dans la
bibliothèque, la CLI et l'API REST. Si vous ne fournissez pas de transcription
de la référence, elle est produite automatiquement avec
[`vocal-helper`](https://github.com/warith-harchaoui) (installez l'extra `stt`).
Une référence prête à l'emploi — une voix féminine française issue du jeu de
données CML-TTS (CC BY 4.0, voir `assets/ref-fr-female.NOTICE.md`) — est fournie
sous `assets/ref-fr-female.wav` et sert de défaut.

```python
from speaker_helper import Speaker, Settings, VoiceSample

# C'est `backend` qui choisit le moteur ; `engine` n'est qu'une étiquette.
spk = Speaker(Settings.from_mapping({"backend": "chatterbox"}))
# ne donnez que l'audio — la transcription est produite et alignée pour vous :
await spk.clone_voice("ma-voix", [VoiceSample("ma_voix.wav", "")])
result = await spk.say("Maintenant je parle avec la voix clonée.")
```

```bash
speaker-helper clone                        # clone la référence fournie, affiche l'id
speaker-helper --clone-audio ma_voix.wav synth "Bonjour." -o out.wav
```

Un audio de référence plus long que la limite des moteurs de clonage (30 s est
le plafond courant, speaker-helper tronque donc à 28 s) est coupé
automatiquement (via
[`audio-helper`](https://github.com/warith-harchaoui/audio-helper)) puis
re-transcrit, pour que l'audio et le texte restent alignés. `kokoro` ne clone
pas du tout et le dit en nommant les deux backends qui le font, plutôt que de
lever un `NotImplementedError` nu.

---

## Speech-to-speech (re-voicing)

Importez de l'audio depuis les paquets sources de l'écosystème AI Helpers et
re-voicez-le : transcrit avec
[`vocal-helper`](https://github.com/warith-harchaoui) puis re-synthétisé,
au besoin dans une voix clonée ou une autre langue :

```python
import asyncio
from speaker_helper import Speaker, Settings
from speaker_helper.sources import from_youtube, revoice


async def main() -> None:
    src = from_youtube("https://youtu.be/…")  # extra : youtube
    async with Speaker(Settings.from_mapping({"language": "fr"})) as spk:
        out = await revoice(src, spk)  # transcrit + re-parle
    open("revoiced.wav", "wb").write(out.wav_bytes)


asyncio.run(main())
```

```bash
speaker-helper speak-from --source youtube --url https://youtu.be/… -o out.wav
speaker-helper speak-from --source podcast --url https://feed/rss   -o out.wav
speaker-helper --clone speak-from --source mic --seconds 5          -o out.wav
```

Les sources sont des extras optionnels : `youtube` (`youtube-helper`), `podcast`
(`podcast-helper`), `mic` (`capture-helper`).

---

## La Ralph Eardrum Loop (la prononciation, à l'oreille)

Une graphie phonétique est un pari sur la façon dont un moteur lit.
« Faïnemane » fait dire *Feynman* correctement à une voix française. Ou pas :
cela dépend du moteur ; la seule façon de le savoir est d'écouter. La Ralph
Eardrum Loop écoute à votre place, comme la Ralph Eyeball Loop regarde une
figure : **le dire, l'entendre, corriger la source, le redire**.

```mermaid
flowchart LR
  W["mot à risque<br/>(lexique, ou trouvé dans le texte)"] --> T["IPA cible<br/>lexique · Wiktionnaire · Wikipédia"]
  T --> S["le moteur le dit<br/>dans deux phrases porteuses"]
  S --> E["un reconnaisseur de phonèmes<br/>le réécoute"]
  E --> D{"distance à<br/>la cible ≤ 0,25 ?"}
  D -- non --> L["le LLM local réécrit la graphie<br/>(il voit chaque essai et ce qui a été entendu)"]
  L --> S
  D -- oui --> V["enregistré pour ce moteur<br/>lexicon.yaml.eardrum.yaml"]
```

```bash
pip install "speaker-helper[eardrum,chatterbox]"
speaker-helper install-voice --engine eardrum        # l'oreille, une fois (~1,26 Go)

speaker-helper --language fr eardrum                 # toutes les entrées du lexique
speaker-helper --language fr eardrum chapitre.md     # + les mots d'un document
speaker-helper --language fr eardrum chapitre.md --listen-all   # + tout mot entendu faux
speaker-helper --language fr eardrum --words Feynman,Kasparov   # seulement ceux-là
```

Ce qu'elle fait, mot par mot :

1. **Quels mots.** Sans document, toutes les entrées du lexique pour la
   langue. Avec un document, les mots du lexique qu'il contient **et les mots
   qui ne sont pas encore dans le lexique** mais sont à risque : noms propres
   (majuscule en milieu de phrase), sigles, mots en forme de marque (`GitHub`,
   `ChatGPT`), mots qu'espeak lit lui-même comme étrangers. `--listen-all` va
   plus loin : tout le document est dit avec le lexique du jour puis réécouté,
   et chaque mot sorti loin de sa lecture attendue rejoint la liste.
2. **La cible.** L'`ipa:` de l'entrée quand elle existe (elle fait foi).
   Sinon le Wiktionnaire (éditions française et anglaise, toutes les variantes
   admises), puis l'introduction de l'article Wikipédia. Quand une graphie
   existante désigne une variante parmi plusieurs (« Esskil » pour /ɛs.kil/
   plutôt que /e.ʃil/), c'est celle-là qui est visée. Les requêtes sont
   espacées (pauses aléatoires, repli exponentiel avec gigue sur 429 / 503,
   User-Agent honnête) et mises en cache une fois pour toutes dans
   `~/.cache/speaker-helper/eardrum/targets.yaml`. Faute de mieux, espeak
   lisant la graphie actuelle sert de cible, signalée **faible**.
3. **L'oreille.** Un reconnaisseur de phonèmes, pas un modèle de
   transcription : Whisper écrirait « GitHub » pour un *GitHub* estropié, parce
   que c'est le mot le plus probable. `wav2vec2-xlsr-53-espeak-cv-ft` écrit les
   sons qu'il entend, dans le même alphabet IPA que les cibles.
4. **Le score.** Le mot est retrouvé dans la phrase porteuse par alignement,
   et seule sa région compte. La distance est phonétique, pas littérale : /e/
   pour /ɛ/ ou un r pour un autre coûte peu, une voyelle pour une consonne
   coûte tout. 0 est parfait ; à 0,25 ou moins le mot est juste (mesuré :
   « Faïnemane » entendu `s a i n m a n` contre /fajnman/ donne 0,06, un
   « fènman » fautif 0,39).
5. **La réécriture.** Le LLM local (résolu via `best-engine-ai-helper`, servi
   par Ollama ; `BEST_LLM_TEXT` en désigne un autre déjà installé) voit la
   cible, une table son → graphie pour la langue puis chaque essai avec ce qui
   a été entendu et, phonème par phonème, ce qui n'allait pas (« /ɛ/ dit à la
   place de /ə/ », « /ʁ/ en trop à la fin »). Il propose une autre graphie, au
   plus `--max-iter` fois. On garde le meilleur essai, pas le dernier ; une
   graphie qui passe déjà n'est jamais remplacée par une à peine meilleure
   (deux prises du même texte diffèrent d'autant d'elles-mêmes).
6. **Le résultat.** Le gagnant va dans `lexicon.yaml.eardrum.yaml`, rangé par
   moteur (ce que chatterbox lit juste, kyutai peut le lire faux) et s'applique
   à chaque synthèse suivante de ce moteur. **Une graphie écrite à la main
   n'est jamais remplacée** : quand elle échoue, le rapport propose la
   meilleure et vous décidez. Pour un moteur qui prend des phonèmes (kokoro),
   il n'y a rien à réécrire : la boucle vérifie que l'IPA cible sort juste et
   l'enregistre.

Chaque prise est gardée. `.private/eardrum-loop/<date-heure>/index.html`
montre, pour chaque mot, la cible, chaque essai avec son score et ce qui a été
entendu, enfin l'audio : la phrase entière et le mot découpé dedans. Les chiffres
orientent ; votre oreille tranche. `--dry-run` rapporte sans enregistrer,
`--offline` se passe du web, `--no-llm` ne fait que mesurer. La commande sort
en `1` tant qu'un mot reste faux, elle peut donc garder une narration en CI.

En HTTP (et comme outils MCP `eardrum_start`, `eardrum_status`,
`eardrum_report`), elle tourne en tâche de fond, parce qu'elle prend des
minutes :

```bash
curl -s -X POST localhost:8080/eardrum -H 'content-type: application/json' \
     -d '{"text": "Hier, Feynman citait Nietzsche.", "language": "fr"}'
# {"job_id": "3f9c2a1b7d4e", "status": "running"}
curl -s localhost:8080/eardrum/3f9c2a1b7d4e          # running → done, un résultat par mot
curl -s localhost:8080/eardrum/3f9c2a1b7d4e/report   # le rapport HTML
```

Depuis Python :

```python
from speaker_helper import Settings
from speaker_helper.eardrum import run_eardrum

report = run_eardrum(Settings.from_mapping({"language": "fr"}), text=open("chapitre.md").read())
for word in report.results:
    print(word.verdict, word.word, word.attempts[word.best].candidate)
print(report.html)
```

### Prosodie : intonation et émotion, le texte face à la voix

`speaker-helper eardrum --prosody` pose la deuxième question : la voix
dit-elle chaque phrase **comme le texte l'entend** ? Deux lecteurs, tenus
séparés exprès :

- **côté texte** : la fin de phrase qu'appelle la forme de la phrase (règles
  françaises et anglaises : « Tu viens ? » monte, « Où vas-tu ? » descend,
  « Est-ce que tu viens ? » peut faire l'un ou l'autre ; *Delais-Roussarie et
  al. 2015*) ; puis l'activation qu'elle exprime (calme, neutre, activée) : par
  la balise `emotion` de la narration, sinon par le LLM local qui lit les
  mots ;
- **côté audio** : depuis le signal seul, jamais une transcription — la fin
  de phrase mesurée sur la courbe de hauteur (pYIN, erreurs d'octave et
  craquement final écartés, pente de Theil-Sen ; une montée demande +3
  demi-tons, une descente −2) ; puis l'écart d'activation face à **une prise
  neutre de la même phrase par la même voix** (plus haut, plus étendu, plus
  fort = plus activé).

On ne juge que ce que la voix porte de façon fiable : la fin de phrase et
l'activation. La valence (positif ou négatif) passe surtout par les mots
(*Juslin & Laukka 2003*) : elle est rapportée depuis le texte, jamais jugée
sur l'audio. Et les étiquettes d'émotion des reconnaisseurs entraînés sur de
la parole humaine jouée ne servent pas de verdict : elles s'effondrent sur la
parole de synthèse (*arXiv 2603.16483*).

```bash
speaker-helper --language fr eardrum --prosody chapitre.md --measure-only  # texte et voix s'accordent-ils ?
speaker-helper --language fr eardrum --prosody segments.json               # et corriger là où non
speaker-helper --language fr narrate segments.json --select 4 -o chapitre.wav  # choisir chaque prise à l'oreille
```

Quand une phrase est en désaccord, la boucle essaie des leviers dans un
ordre **mesuré** sur chatterbox (français, 2026-11-18) puis garde la meilleure
prise :

1. **un nouveau tirage avec les mêmes réglages** : chatterbox échantillonne,
   et trois prises de « Tu viens ce soir ? » aux réglages identiques ont fini
   montante, plate, montante ;
2. une question marquée plus fort dans ce qui est *dit* (`?!`), jamais dans
   ce que la page montre ; puis un débit plus lent (plus de guidage par le
   texte chez chatterbox) ;
3. le cadran d'émotion poussé au bout : **mesuré inerte sur chatterbox
   Multilingual** (`exaggeration` de 0,25 à 2,0 bouge l'activation moins que
   le bruit d'une prise à l'autre, comme le signale l'issue #355 de
   resemble-ai/chatterbox), donc gardé en dernier, pour les moteurs où il
   agit.
   Sur `voxcpm2`, il agit vers le haut. Le cadran y devient des mots de
   style (`very enthusiastic, energetic tone`), puis deux prises de « On a
   gagné la finale, je n'en reviens pas ! » ont mesuré +3,0 face à des prises
   neutres qui s'écartent de ±2,4 entre elles (2026-12-19). Vers le bas, rien
   de fiable : `sad`, `calm` puis `angry` ont déplacé l'activation de −2,0 à
   +0,3, dans cet écart.

La référence neutre est la moyenne de deux prises neutres ; une prise doit
déplacer l'activation de 1,0 pour compter comme activée ou calmée : des
prises neutres répétées d'une même phrase diffèrent déjà jusqu'à 1,4 : tout
écart plus petit relève du hasard.

Comme la correction la plus efficace sur un moteur qui échantillonne est un
nouveau *tirage*, elle ne peut pas s'écrire dans un fichier : la narration
suivante tire à nouveau. Le choix se fait donc là où l'audio se fabrique.
`narrate --select N` (et `"select": N` sur `POST /narrate`) tire chaque bloc
jusqu'à N fois et garde la première prise dont la fin de phrase et
l'activation s'accordent avec le texte, sinon la plus proche. Il ne dépense
de tirages que là où quelque chose peut rater : un bloc dont la forme admet
toute fin et qui ne porte pas d'émotion coûte un tirage ; l'activation n'est
jugée que pour les blocs marqués calmes ou activés, face à deux tirages
neutres. Les changements de réglage trouvés par la boucle (`?!`, débit,
émotion) vont toujours dans `segments.tuned.json`. Le rapport montre, phrase par phrase, l'attendu, ce
qu'a fait chaque prise, enfin l'audio ; les réglages gagnants sont écrits en
segments que `narrate` relit.

---

## Évaluation (pas de « vibe checks »)

La qualité est verrouillée, pas devinée. `speaker-helper eval` exécute le moteur
sur un jeu de données committé et vérifie des seuils versionnés : **synthèse plus
rapide que le temps réel**, **zéro anomalie audio** (vide, saturé, durée
aberrante) et, avec un transcripteur branché, un **aller-retour** WER/chrF. Il
sort avec un code non nul quand la barre n'est pas atteinte, ce qui verrouille la
CI.

```bash
speaker-helper --backend mock eval                 # déterministe, sans modèle
# backend=mock engine=auto cases=12
# mean_rtf=0.3 p95_rtf=0.3 anomaly_rate=0.0 quality=1.0 (prior)
# PASS

speaker-helper eval --languages fr,en,es --json-out report.json    # le vrai moteur
# lang   cases  mean_rtf  p95_rtf  anomaly  quality  verdict
# fr        12     0.223    0.261    0.000    0.750  PASS
# en        10     0.237    0.299    0.000    0.750  PASS
# es        10     0.206    0.230    0.000    0.750  PASS
```

`--languages` préchauffe le moteur langue par langue avant de chronométrer,
c'est-à-dire ce qu'on attend d'un banc d'essai. Un `eval` mono-langue ne le fait
pas : sur un processus froid, son premier cas porte le chargement du modèle et
son p95 rapporte cela plutôt que le moteur.

L'évaluation cible le `Speaker` agnostique du moteur, donc la même passerelle
évalue le backend `mock` en CI ou un vrai moteur en local ; seul `--backend`
change.

Pour les équipes qui standardisent sur un framework, l'extra `eval` ajoute un
pont [DeepEval](https://github.com/confident-ai/deepeval)
(`RealTimeFactorMetric`, `AudioIntegrityMetric` et `RoundTripIdempotenceMetric`,
le contrôle chrF texte→parole→texte) qui rapporte les mêmes mesures comme
métriques DeepEval, de façon déterministe et hors-ligne.

---

## Configuration

Copiez [`settings.yaml.example`](https://github.com/warith-harchaoui/speaker-helper/blob/main/settings.yaml.example) vers `settings.yaml`
(ignoré par git) ou utilisez
[`speaker_config.json.example`](https://github.com/warith-harchaoui/speaker-helper/blob/main/speaker_config.json.example) comme référence.
Sept clés se surchargent aussi depuis l'environnement : `SPEAKER_HELPER_BACKEND`,
`_ENGINE`, `_VOICE`, `_VOICE_SAMPLE`, `_VOICE_ID`, `_LANGUAGE` puis `_LEXICON`
(le serveur MCP lit `SPEAKER_HELPER_MCP_HOST` / `_PORT`) ; les références
`${VAR}` dans le YAML sont remplacées depuis l'environnement au chargement.

---

## Développement

```bash
pip install -e ".[dev,server]"
pytest -q -m "not slow"       # suite rapide et déterministe (sans moteur)
pytest -q --cov=speaker_helper --cov-report=term-missing   # avec couverture
pytest -m slow                # le banc d'essai facteur temps réel ; machine au repos
ruff check speaker_helper tests && ruff format --check speaker_helper tests
speaker-helper --backend mock eval    # exécute la passerelle d'évaluation en local
```

La CI exécute ruff (lint + format) et la suite rapide avec couverture verrouillée
(`--cov-fail-under=70`) sur Python 3.10 ou plus récent ; un test qui échoue bloque les
fusions. La suite rapide pilote le backend `mock` déterministe : elle ne nécessite
aucun moteur.

---

## Auteur

- [Warith HARCHAOUI](https://linkedin.com/in/warith-harchaoui)

## Remerciements

Merci aux contributrices, contributeurs, relectrices,
relecteurs et utilisateurs qui ont aidé à améliorer ce projet, ainsi qu'aux
auteurs des pièces dont la voix par défaut est faite :
[Kokoro](https://huggingface.co/hexgrad/Kokoro-82M) (hexgrad) pour le modèle,
[`kokoro-onnx`](https://github.com/thewh1teagle/kokoro-onnx) pour l'export ONNX
et les poids publiés et
[espeak-ng](https://github.com/espeak-ng/espeak-ng) pour la phonémisation.

## Licence

BSD-3-Clause © Warith HARCHAOUI.
