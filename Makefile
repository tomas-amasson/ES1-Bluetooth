PYTHON ?= python3
VENV := .venv
VENV_PYTHON := $(VENV)/bin/python
DEPENDENCIES := $(VENV)/.requirements-installed

.PHONY: run
run: $(DEPENDENCIES)
	$(VENV_PYTHON) app.py

$(DEPENDENCIES): requirements.txt $(VENV_PYTHON)
	$(VENV_PYTHON) -m pip install -r requirements.txt
	$(VENV_PYTHON) -c "from pathlib import Path; Path('$@').touch()"

$(VENV_PYTHON):
	$(PYTHON) -m venv $(VENV)
