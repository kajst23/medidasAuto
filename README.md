# MedidasAuto

Turns messy Spanish customer messages (WhatsApp, email, phone notes) about
custom window coverings — **toldos** (awnings), **persianas** (roller
shutters), **estores** (interior roller/roman blinds) and **mosquiteras**
(mosquito screens) — into a clean, unambiguous production table (Excel),
with every gap and ambiguity explicitly flagged instead of silently
guessed.

Built for small workshops around Seville (Spain) who currently retype
customer orders into Excel by hand.

**Status:** working prototype. On a live model (Gemini Flash-Lite) it got
**169 of 170 checked fields right (99.4%)** across 26 hard test messages, with
0 missed lines and 0 false warnings ([full results](docs/eval-2026-12-04.md)).
The test messages are synthetic; it has not yet been used on a real
workshop's inbox. The interface is in English; customer messages, the extraction
prompt and the exported production sheets stay in Spanish.

![Review step: extracted order lines with warnings](docs/img/review.png)

<sub>Review step in demo mode (rule-based extractor, no AI) on the built-in sample messages: each line keeps the customer's original quote, and every gap is flagged.</sub>

## Why

A production department gets messages like:

> "hola, quería 2 toldos de 3,5 por 2,5 en gris antracita con motor y una
> mosquitera corredera para la ventana del salón, 120 x 140, blanca. mando
> a la derecha"

and has to manually extract quantities, dimensions, colors and control
sides. MedidasAuto does that extraction with an LLM, then runs the
numbers/units/ranges through **deterministic Python code** (never the
model) so the result is reproducible and auditable, and exports it as a
print-ready Excel workbook.

## How it works

1. **Paste** one or more customer messages (or upload `.txt`/`.eml`/`.csv`).
2. **Extract**: messages are batched and sent to an LLM (Gemini or
   Anthropic) with a Spanish system prompt and a strict JSON schema. The
   model extracts values *as written* (e.g. `"3,5"` + unit `"m"`) — it
   never converts units or invents data.
3. **Postprocess** (pure Python, no LLM): Spanish number parsing, unit
   inference when missing, sensible-range checks, ancho/alto axis-swap
   detection, required-field checks *per company profile*, color
   canonicalization. Every assumption becomes a visible warning — nothing
   is silently "fixed".
4. **Review**: an editable table, with per-row severity, an audit panel
   that shows the verbatim quote a value came from, and filters.
5. **Export**: Excel (4 sheets: Producción / Avisos / Resumen / optional
   Mensajes) or CSV, and optionally save the batch to a local history.

## How I built it

I found the problem first and built second. The first version targeted
Polish roller-blind sellers on Allegro, who get custom-size orders as free
text. I emailed about 10 sellers offering to automate this; one replied with
a sample order, then went quiet. I then rebuilt the idea for the Spanish
market, where I live, as a cleaner, tested product.

I work AI-first. I wrote the spec ([summary](docs/spec.md)): the data model,
the rule that the LLM only extracts while Python does all the numbers,
per-company required-field profiles, privacy masking, the 26-message test
taxonomy and the accuracy targets. An AI coding agent (Claude Code)
implemented it in five phases, with the test suite run after each. I
reviewed the results, ran the app and the evaluation on a live API, and
fixed what broke (for example, Gemini rejecting the generated JSON schema).

## Quickstart

```bash
python -m venv .venv && source .venv/bin/activate   # or your preferred env tool
pip install -e ".[dev]"
cp .env.example .env
streamlit run app.py
```

The app works **with no API key** in "Modo demo" (sidebar → Modo avanzado
→ "Modo demo (sin IA)", on by default): it uses a small deterministic
rule-based parser instead of a real LLM, good enough to click through the
whole flow and see a real Excel come out, but **not** a substitute for the
real thing.

To use a real provider, edit `.env`:

```bash
LLM_PROVIDER=anthropic        # or: gemini
LLM_MODEL=                    # see the provider's current docs — not hardcoded here
ANTHROPIC_API_KEY=sk-...      # or GEMINI_API_KEY=...
```

Then turn off "Modo demo" in the sidebar.

**On the model name**: this project deliberately never hardcodes a
provider's current model name — pick one from the provider's own docs and
set `LLM_MODEL`. That is a config value everywhere in the codebase.

## Running tests / lint / types

```bash
make test         # pytest (or: pytest)
make lint          # ruff check
make typecheck      # mypy
make check          # all three
```

99 tests, all passing without any API key (the LLM providers are exercised
through `MockProvider`, see **Honesty note** below).

## Field accuracy evaluation (needs a real API key)

```bash
python scripts/eval_extraction.py
```

Runs `tests/fixtures/mensajes_es.yaml` (26 messages covering the product's
full test taxonomy — ideal orders, missing colors, multiple variants,
WhatsApp abbreviations, rambling narratives, corrections, ambiguous units,
multi-location messages, contradictions, other languages, spoken
fractions, bulleted lists, irrelevant personal data, etc.) through the
**real** configured provider and reports per-field accuracy. With no key
configured it says so plainly and exits — it never fakes a result.

## Company profiles

A profile (`profiles/*.yaml`) replaces the old "seller" concept: it says
which fields are *required* per product type, so a workshop that doesn't
sell toldos never gets warned about a missing `salida`. Three are
included: `generic`, `toldos` (awning specialist), and
`persianas_mosquiteras` (shutters/screens specialist). Edit required
fields live from the sidebar → "Campos requeridos", and save as a new
profile.

## Privacy

Phone numbers, emails and DNI/NIE are masked (`[TELÉFONO]`, `[EMAIL]`,
`[DNI]`) before text is sent to the LLM provider, by default (toggle in
the sidebar). History (`data/history.db`, SQLite, git-ignored) stores
results by default; raw message text is only saved if you opt in.

## Deployment

**Locally**: as in Quickstart above.

**Streamlit Community Cloud**: push this repo, point a new app at
`app.py`, and set your secrets in the app's Settings → Secrets as plain
`KEY = "value"` TOML (same variable names as `.env.example`, e.g.
`LLM_PROVIDER`, `LLM_MODEL`, `ANTHROPIC_API_KEY`). `app.py` bridges
`st.secrets` into environment variables at startup so the same
`Settings` class picks them up — no separate code path for Cloud vs.
local.

## Project structure

```
app.py                      # Streamlit entry point (routing only)
src/medidasauto/
  config.py                 # Settings (pydantic-settings, env-driven)
  domain/                   # models, profiles, glossary, number parsing
  extraction/                # prompts, providers (gemini/anthropic/mock),
                              # splitter, pii, extractor (batching+fallback),
                              # postprocess (deterministic normalization)
  export/                    # excel.py, csv.py
  storage/                   # SQLite history
  ui/                        # i18n_en, state, components, pages
profiles/                    # company profile YAML files
tests/                       # pytest suite + fixtures/mensajes_es.yaml
scripts/eval_extraction.py   # real-provider accuracy evaluation
```

`src/` has no dependency on Streamlit anywhere outside `ui/`; every
module is independently testable. UI code never contains business logic.

**On-screen UI language vs. data language**: the visual layer (buttons,
sidebar, navigation, step labels, warnings shown *as widget chrome*) is in
English — see `ui/i18n_en.py`, the single source of every piece of UI
copy. Everything that is data or gets handed to a Spanish-speaking client
stays in Spanish on purpose, unchanged by the UI language: the Pydantic
domain models and their field names, the system prompt sent to the LLM
(`extraction/prompts.py`), the glossary (`domain/glossary_es.py`), the
Excel/CSV column headers (driven by `profiles/*.yaml`), and generated
content such as the model's warning text (`avisos`/`motivo`) and the
built-in example customer messages — those are real (or realistic)
Spanish customer messages and stay Spanish so the demo and the exported
files stay meaningful. `ui/state.py`, `ui/components.py`, `ui/pages.py`
never hardcode literal UI copy; the `Aviso`/export code never imports
`ui/i18n_en.py`.

## Honesty note — what's real, what's mocked, what's untested

Per this project's own ground rules, here's the unvarnished state:

- **Deterministic postprocessing** (unit parsing, range checks, axis-swap
  detection, required-field logic, color canonicalization, dedup,
  Excel/CSV export, SQLite history): fully implemented and unit-tested
  (88+ tests), no LLM involved, works exactly as described.
- **`MockProvider`**: a small regex-based rule-based parser used for tests
  and the API-key-free demo mode. It is **not** equivalent to a real LLM —
  it handles explicit, common patterns well (quantities, "AxB" or "de
  ancho/alto/salida" dimensions, known colors, accionamiento, lado) but
  will not follow a rambling, storytelling message the way Gemini/Claude
  would. It exists to make the app usable and demoable with zero setup.
- **`GeminiProvider` / `AnthropicProvider`**: implemented against the
  documented SDK surfaces (structured output via Pydantic schema for
  Gemini; forced tool-use for Anthropic), with retry/backoff and TLS
  always verified. **They have not been exercised against a live API in
  the environment this was built in** — there was no API key available.
  **Update 2026-12-04:** the Gemini path has since been run end to end
  on a live API through `scripts/eval_extraction.py` (26 messages, 2
  batched calls, 0 failures; see [results](docs/eval-2026-12-04.md)). The
  Anthropic path is still unverified on a live API.
  One real-key issue was found and fixed in a later pass: Gemini's
  `response_schema` rejects the `additionalProperties` key that Pydantic
  v2 adds automatically for `extra="forbid"` models (`400
  INVALID_ARGUMENT: Unknown name additional_properties`).
  `GeminiProvider` now builds the schema itself and strips that key
  recursively before it reaches the API — see
  `_strip_additional_properties` in `providers/gemini.py` and its tests
  in `tests/test_gemini_schema.py`.
- **Streamlit UI**: verified with `streamlit.testing.v1.AppTest` (full
  demo-mode walkthrough: load examples → extract → review → save to
  history → view history, all green) and with an actual
  `streamlit run app.py` serving HTTP 200. Not manually tested in a real
  browser by a human.
- **`scripts/eval_extraction.py`**: run against live Gemini on
  2026-12-04: 99.4% of checked fields correct on synthetic test messages
  ([results](docs/eval-2026-12-04.md)). Not yet measured on real customer
  messages.

## License

All rights reserved. Shared publicly as a portfolio project.
