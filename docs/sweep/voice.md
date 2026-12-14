# Sweep: spoken Sorani dialogue (pre-generated voice clips)

Owner: `claude/sweep-voice`. Decision record: ADR-035. Branched from `claude/gallant-franklin-hikaom`.

## Goal

Mission characters speak their lines in Sorani from clips generated **offline** with a VITS text-to-speech model
(Meta MMS-TTS family). The browser never runs a model or calls a generator; it plays committed OGG clips and falls
back to the browser's own speech synthesis (Sorani → Kurdish → Persian → Arabic) when no clip matches.

## Model status (read first)

- The brief asked for Meta MMS-TTS **Sorani** (`ckb`). As of 2026-10-11 the evidence (web search; the official list at
  `dl.fbaipublicfiles.com/mms/tts/all-tts-languages.html` is blocked from this environment) says MMS-TTS ships
  **Northern Kurdish only** (`kmr-script_arabic`, `kmr-script_latin`, `kmr-script_cyrillic`); `ckb` appears in the MMS
  _ASR_ list, not the TTS list. A community checkpoint `razhan/mms-tts-ckb` (VITS, same size as MMS) exists on
  Hugging Face; its license and training data are not confirmed.
- The generator **refuses** any model whose language is not `ckb` (no Kurmanji substitution). The model id lives in
  `src/content/voices.ts` (`VOICE_MODEL`); the owner picks it. Until then no clips are committed and every line uses
  the browser fallback, exactly as before.
- MMS-TTS weights are **CC-BY-NC 4.0 (non-commercial)**. The game has no monetization, so that is compatible today, but
  any future commercial use would need the clips regenerated with a differently licensed model.

## Contract (TS ↔ Python)

### `src/content/voices.ts` (zod)

- `VOICE_MODEL`: `{ id, lang: 'ckb', license }`.
- `VOICES`: voice id → `{ semitones, tempo, formant, gainDb }`. Ids: every giver and cast id in `missions.ts`, plus
  `player_m` / `player_f` (the player's outfit prefix `m_` / `f_` picks one).
- `voiceIdFor(speaker, playerOutfit)`: the voice id for a dialogue speaker.
- `VOICE_PLAYBACK`: runtime tunables (ambience duck level, clip cache size, prefetch count).

### Spoken text and hash (`src/engine/audio/voiceLines.ts`, shared by the plan script and the runtime)

- `spokenText(template)`: the ckb translation with `{{name}}` removed (the player's name is never voiced; the
  subtitle still shows it), stray punctuation/whitespace left by the removal cleaned up (including a comma + dash,
  "، —", left behind).
- **Voice-only overrides**: an optional ckb translation key `voice.<lineKey>` (e.g. `voice.mission.ch1_homecoming.l4`)
  is the template used for the spoken text, in both the plan and the runtime (`MissionHud` reads
  `getResource(lang, 'common', 'voice.' + key)` first, else the line's own template). The subtitle never changes.
- **`needsOverride`**: a template whose `{{name}}` is glued to letters (`{{name}}ی`) cannot be voiced by removal (the
  meaning changes). Without an override such a line is not planned: `planEntries` lists it under `needsOverride`,
  `npm run voice:plan` prints a warning (not a failure), and the runtime finds no clip and uses the browser voice.
  The Sorani overrides are written by G; none exist yet.
- `voiceHash(model, text, voice)`: SHA-256 (Web Crypto) of
  `v<PIPELINE_VERSION>\n<model>\n<text>\n<semitones .2f>|<tempo .3f>|<formant .3f>|<gainDb .1f>`, hex, first 16 chars.
  Any change to the line, the voice settings, the model or the processing version yields a new hash → regenerated.

### Plan (`npm run voice:plan` → `tools/voice/.plan.json`, gitignored)

```json
{
  "model": "…",
  "lang": "ckb",
  "pipelineVersion": 1,
  "outDir": "public/voice/ckb",
  "entries": [
    {
      "key": "mission.ch1_homecoming.l1",
      "voice": "mam_rahim",
      "text": "…",
      "settings": { "semitones": -3, "tempo": 0.9, "formant": 0.95, "gainDb": 0 },
      "hash": "0123456789abcdef",
      "file": "0123456789abcdef.ogg"
    }
  ]
}
```

Lines: every `lines` key of every `talk` step in `MISSIONS`; the speaker decides the voice; `player` lines get one
entry per player voice.

### Manifest (`public/voice/ckb/manifest.json`, written by the generator)

```json
{
  "version": 1,
  "model": "…",
  "lang": "ckb",
  "clips": { "<lineKey>": { "<voiceId>": { "file": "<hash>.ogg", "hash": "<hash>", "duration": 3.42 } } }
}
```

`version` is the plan's `pipelineVersion` (`PIPELINE_VERSION` in `voiceLines.ts`); the runtime schema accepts only
the version it was built with. `generate.py` declares `PROCESSING_VERSION` and refuses (exit 2) a plan with another
`pipelineVersion`; bump both together when the DSP chain changes.

### Generator (`tools/voice/generate.py`, Python venv at `tools/voice/.venv`)

`--plan`, `--dry-run` (lists lines, hashes, what would be generated/kept/deleted; needs only the stdlib), `--force`,
`--only <key prefix>`. Model guard: the plan's model id must end in `ckb` / `mms-tts-ckb` (optionally `-script_arabic`) and no part of it
may be another Kurdish code (`kmr`, ...); the official list is checked (exact `ckb` ISO-code row) only when something
needs generating. `outDir` must resolve inside `public/voice` (exit 2 otherwise) and only `^[0-9a-f]{16}\.ogg$`
files are ever deleted. Model-load failures exit 4 with a clear message. Incremental: an entry whose manifest hash matches and whose file exists is kept; clips no
longer in the plan are deleted. Chain: VITS synthesis → WORLD (pyworld) pitch shift + spectral-envelope warp
(formant) + time scale (tempo) → silence trim → loudness normalise to −16 LUFS with a −1 dBFS peak ceiling →
`gainDb` → ffmpeg libopus, mono, 40 kbps → duration. Sanity checks per clip: duration within bounds for the text
length, no clipping, no long internal silence.

## Runtime

`Speech.speak()` (ckb only): lazily loads the manifest once, recomputes the hash for the line's current text and the
speaker's voice; on a match it fetches/decodes the clip (cached, the rest of that mission's clips prefetched) and
plays it on the AudioManager `voice` bus while ambience ducks. Missing manifest, missing clip, hash mismatch, decode
error, a fetch slower than `fetchTimeoutMs` (4 s) or a suspended audio context → browser TTS fallback (at the
effective voice volume). A failed manifest load is retried after `manifestRetrySeconds` (30); concurrent lines share
one load. Prefetch skips `player_*` voices other than the one the player's latest line used. Subtitles always show. Settings: `voices` toggle plus a
`voiceVolume` slider.

## Hosts needed for generation

`huggingface.co`, `cdn-lfs.huggingface.co`, `*.hf.co` (`cas-bridge.xethub.hf.co`), `dl.fbaipublicfiles.com`
(the official language list). PyPI (`pypi.org`, `files.pythonhosted.org`) works.

## Fallback change (features sweep, 2026-10-11, owner's report: "trash language")

Sorani lines no longer fall back to Kurmanji, Persian or Arabic browser voices: a foreign voice reading Sorani text is
unintelligible. `voiceFallbacks('ckb')` is now `['ckb']`, so without a real Sorani voice or a committed clip the line
stays a subtitle. Generating clips needs `huggingface.co` / `cdn-lfs.huggingface.co` allowed in the environment's
network policy (blocked here) and the owner's model choice (`VOICE_MODEL.id`).
