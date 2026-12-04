# Spec summary

I wrote a detailed spec ("master prompt") and gave it to an AI coding agent
(Claude Code), which implemented the project in five phases, running the test
suite after each one. This is an English summary of that spec.

## Problem

Small workshops around Seville that make custom awnings, shutters, blinds and
mosquito screens receive orders as messy WhatsApp messages, emails and phone
notes. Someone retypes quantities, sizes, colours and control sides into Excel
by hand. It is slow, and a wrong size wastes material.

## Lessons carried over from the first (Polish) version

The first prototype targeted Polish roller-blind sellers on Allegro: a single
Streamlit file calling Gemini. What worked and was kept:

- Schema-first structured output with temperature 0 gives stable JSON.
- Batching many messages into one call is faster and cheaper; add a fallback
  to single-message calls when a batch fails.
- One message often holds several variants ("2 white, 1 grey"), so one
  message maps to many order lines.
- Workshops need different fields, so warnings depend on a per-company
  profile of required fields; no noise about fields they don't use.

What was explicitly forbidden this time: disabled SSL verification, API keys
in code, random IDs, UI and prompt logic in one file.

## Key design rules

1. **The LLM extracts, code computes.** The model returns numbers and units
   as written; unit conversion, Spanish number parsing, range checks and
   axis-swap detection are deterministic Python.
2. **Nothing is silently fixed.** Every assumption becomes a visible warning
   or an "inferred" flag, and every line keeps the verbatim quote it came from.
3. **Privacy by default.** Phones, emails and ID numbers are masked before
   text reaches the model; raw messages are stored only with consent.
4. **Measurable target.** An evaluation script on a fixed test set, with
   targets of ≥95% for quantities and dimensions, ≥90% for colours and
   control side, and 0 false warnings.

## Test taxonomy

Ideal order, missing colour, several variants, WhatsApp abbreviations,
rambling story, in-message correction, ambiguous units, several rooms,
price question with no order, opening vs. fabric size, contradiction,
English message, spoken fractions, bulleted list, irrelevant personal data.
