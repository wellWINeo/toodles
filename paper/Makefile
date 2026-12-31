PYTHON ?= python3
export SOURCE_DATE_EPOCH = 1798675200
export FORCE_SOURCE_DATE = 1

.PHONY: all
all:
	$(PYTHON) -B check.py
	$(PYTHON) figures.py
	pdflatex -halt-on-error -interaction=nonstopmode toodles.tex
	pdflatex -halt-on-error -interaction=nonstopmode toodles.tex
