default: check

# Install the project and all optional dependencies.
install:
    uv sync --all-extras

# Run the complete test suite.
test:
    uv run pytest
    uv run python scripts/check_docs.py

# Run all formatting, linting, type-checking, and repository checks.
lint:
    uv run pre-commit run --all-files --show-diff-on-failure

# Scan the library with Energy State Analyzer; keep the version in step with CI.
analyze:
    npx --yes energy-state-analyzer@1.1.0 expression --report human

# Run the same validation expected before opening a pull request.
check: lint test

# Build the source and wheel distributions.
build:
    uv build
