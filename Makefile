.PHONY: check mock test

check:
	python3 scripts/check_environment.py

mock:
	python3 scripts/run_mock_pipeline.py --text "我想确认一下今天的会议安排" --target-language en

test:
	PYTHONPATH=src python3 -m unittest discover -s tests
