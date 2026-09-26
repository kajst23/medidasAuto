PYTHON ?= python3

.PHONY: install run test lint format typecheck check eval clean

install:
	$(PYTHON) -m pip install -e ".[dev]"

run:
	$(PYTHON) -m streamlit run app.py

test:
	$(PYTHON) -m pytest

lint:
	$(PYTHON) -m ruff check .

format:
	$(PYTHON) -m ruff format .

typecheck:
	$(PYTHON) -m mypy src/medidasauto scripts app.py

check: lint typecheck test

eval:
	$(PYTHON) scripts/eval_extraction.py

clean:
	rm -rf .pytest_cache .mypy_cache .ruff_cache **/__pycache__ reports/*.txt
