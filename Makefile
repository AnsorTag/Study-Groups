.PHONY: coverage
coverage:
	python -m pytest --cov=app/services --cov-branch --cov-report=term-missing --cov-fail-under=100
	python -m pytest --cov=app --cov-report=term-missing --cov-fail-under=80
