PYTHON = python3
VENV   = .venv
VPY    = $(VENV)/bin/python
MAIN   = fly_in.py
MAP   ?= maps/easy/01_linear_path.txt

install:
	$(PYTHON) -m venv $(VENV)
	$(VPY) -m pip install -r requirements.txt

run:
	$(VPY) $(MAIN) $(MAP)

bench:
	$(VPY) benchmark.py

debug:
	$(VPY) -m pdb $(MAIN) $(MAP)

clean:
	rm -rf __pycache__ .mypy_cache src/__pycache__

lint:
	$(VPY) -m flake8 .
	$(VPY) -m mypy . --warn-return-any --warn-unused-ignores \
		--ignore-missing-imports --disallow-untyped-defs \
		--check-untyped-defs

lint-strict:
	$(VPY) -m flake8 .
	$(VPY) -m mypy . --strict

.PHONY: install run bench debug clean lint lint-strict
