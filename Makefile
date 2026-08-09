.PHONY: check test run

check:
	uv run python scripts/check_environment.py

test:
	uv run python -m unittest discover -s tests

run:
	uv run python -m ai_audio_runtime.app
