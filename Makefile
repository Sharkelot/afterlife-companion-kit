PYTHON ?= python3
E2E_PYTHON ?= python3
E2E_SURFACE ?= local

.PHONY: check test lint demo clean e2e e2e-surface

check: lint test
	$(PYTHON) -m compileall -q guide-service tools
	@if command -v node >/dev/null 2>&1; then node --check guide-service/widget/guide.js && node --check guide-service/widget/live2d.js && node --check guide-service/widget/live2d-driver.js; else echo 'node not installed; skipped JS syntax check'; fi
	@if command -v node >/dev/null 2>&1; then node --test guide-service/widget/tests/gaze.test.js guide-service/widget/tests/lipsync.test.js guide-service/widget/tests/live2d-driver.test.js; else echo "node not installed; skipped widget tests"; fi
	git diff --check

lint:
	$(PYTHON) -m ruff check guide-service tools

test:
	$(PYTHON) -m pytest -q

demo:
	$(PYTHON) -m http.server 8912 --directory guide-service

e2e:
	$(E2E_PYTHON) tools/e2e/run.py

e2e-surface:
	$(E2E_PYTHON) tools/e2e/run.py --surface $(E2E_SURFACE)

clean:
	rm -rf .pytest_cache .ruff_cache __pycache__ guide-service/__pycache__ guide-service/tests/__pycache__ guide-service/widget/tests/__pycache__ tools/concept/__pycache__ generated
