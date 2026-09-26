# MedidasAuto — instrukcja dla Yusefa (PL)

Krótka wersja `README.md` (angielskiego) — pełne szczegóły tam.

## Co to jest

Wklejasz brudne wiadomości od klientów (WhatsApp/e-mail/notatki) o toldos,
persianas, estores, mosquiteras → dostajesz czystą tabelę produkcyjną
(Excel), z jasno oznaczonymi brakami i niejednoznacznościami. Cała
konwersja jednostek, sprawdzanie zakresów i wymaganych pól robi
deterministyczny kod Python — nie model AI. Model tylko wyciąga dane z
tekstu.

**Uwaga o języku interfejsu:** sam interfejs Streamlit (przyciski, pasek
boczny, nawigacja, komunikaty) jest **po angielsku** — to celowe
rozdzielenie warstwy wizualnej od silnika, żebyś Ty jako operator nie
musiał obsługiwać całej aplikacji po hiszpańsku. Wszystko, co trafia do
klienta lub jest logiką biznesową, zostaje po hiszpańsku bez zmian:
prompt wysyłany do modelu, słownik pojęć, nagłówki kolumn w Excelu/CSV
oraz treść ostrzeżeń (`avisos`) i przykładowych wiadomości klientów.
Cały tekst UI mieszka w jednym pliku: `src/medidasauto/ui/i18n_en.py`.

## Uruchomienie lokalnie

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
streamlit run app.py
```

Aplikacja od razu działa **bez żadnego klucza API** — w sidebarze jest
przełącznik „Modo demo (sin IA)" (domyślnie włączony), który używa
prostego, deterministycznego parsera zamiast prawdziwego modelu AI. To
wystarczy, żeby przejść całą ścieżkę i zobaczyć prawdziwy plik Excel, ale
to **nie jest** to samo co prawdziwy model — nie poradzi sobie z bardzo
chaotycznymi, rozwlekłymi wiadomościami tak dobrze jak Gemini/Claude.

## Żeby użyć prawdziwego modelu AI

W pliku `.env`:

```bash
LLM_PROVIDER=anthropic        # albo: gemini
LLM_MODEL=                    # sprawdź aktualną nazwę modelu w dokumentacji dostawcy
ANTHROPIC_API_KEY=sk-...      # albo GEMINI_API_KEY=...
```

Potem wyłącz „Modo demo" w sidebarze.

**Uwaga:** celowo nigdzie w kodzie nie ma na sztywno wpisanej nazwy
konkretnego modelu — to zawsze `LLM_MODEL` z `.env`. Sprawdź aktualną
nazwę modelu w dokumentacji Google/Anthropic przed użyciem.

## Testy

```bash
make test        # albo: pytest
make check         # testy + lint + typy
```

93 testy, wszystkie zielone, bez żadnego klucza API (do testów służy
`MockProvider`).

## Ocena dokładności na prawdziwym API

```bash
python scripts/eval_extraction.py
```

Puszcza 26 testowych wiadomości (z `tests/fixtures/mensajes_es.yaml`,
odtworzone z Twojej taksonomii testowej) przez **prawdziwego** dostawcę i
liczy dokładność pole po polu. Bez klucza API skrypt uczciwie mówi, że nie
może nic ocenić — nie zmyśla wyników.

## Profile firm

`profiles/*.yaml` — zamiast „sprzedawców" z poprzedniego projektu, każdy
profil mówi, które pola są wymagane per typ produktu (toldo/persiana/
estor/mosquitera). Firma bez toldos nigdy nie dostanie ostrzeżenia o
brakującej „salida". Trzy gotowe profile: `generic`, `toldos`,
`persianas_mosquiteras`. Można edytować wymagane pola bezpośrednio w
sidebarze i zapisać jako nowy profil.

## Prywatność

Telefony, e-maile i DNI/NIE są domyślnie maskowane przed wysłaniem tekstu
do AI (przełącznik w sidebarze). Historia (SQLite, `data/history.db`, poza
gitem) domyślnie zapisuje tylko wyniki — surowe wiadomości tylko jeśli
zaznaczysz osobną opcję.

## Wdrożenie na Streamlit Community Cloud

Wypchnij repo na GitHub, wskaż `app.py` jako plik startowy, w Settings →
Secrets wpisz te same zmienne co w `.env.example` (np. `LLM_PROVIDER`,
`ANTHROPIC_API_KEY`). Aplikacja sama odczyta `st.secrets` i przekaże je do
tej samej konfiguracji co lokalnie.

## Co jest uczciwie zaznaczone jako niedotestowane

Zobacz sekcję „Honesty note" w `README.md` — w skrócie: cała logika
deterministyczna (jednostki, zakresy, Excel, historia) jest w pełni
przetestowana. Adaptery Gemini i Anthropic są zaimplementowane zgodnie z
dokumentacją SDK, ale **nie zostały odpalone na prawdziwym API** w tym
środowisku (nie miałem dostępu do kluczy) — przed użyciem produkcyjnym
uruchom `scripts/eval_extraction.py` z prawdziwym kluczem.
