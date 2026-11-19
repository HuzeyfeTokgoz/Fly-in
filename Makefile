PYTHON = python3
VENV   = .venv
VPY    = $(VENV)/bin/python
MAIN   = fly_in.py
MAP   ?= maps/easy/01_linear_path.txt

# The project is installed into a virtual environment rather than the
# system interpreter, which recent distributions refuse to write to
# (PEP 668). Every other rule runs through that same interpreter, so a
# plain `make run` works right after `make install`.
install:
	$(PYTHON) -m venv $(VENV)
	$(VPY) -m pip install --upgrade pip
	$(VPY) -m pip install -r requirements.txt

run:
	$(VPY) $(MAIN) $(MAP)

debug:
	$(VPY) -m pdb $(MAIN) $(MAP)

clean:
	rm -rf __pycache__ .mypy_cache

lint:
	$(VPY) -m flake8 .
	$(VPY) -m mypy . --warn-return-any --warn-unused-ignores \
		--ignore-missing-imports --disallow-untyped-defs \
		--check-untyped-defs

lint-strict:
	$(VPY) -m flake8 .
	$(VPY) -m mypy . --strict

.PHONY: install run debug clean lint lint-strict
