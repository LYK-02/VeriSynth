#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

PYTHON_BIN="python3"
RUFF_BIN="ruff"
BLACK_BIN="black"
PYTEST_BIN="pytest"

if [ -x ".venv/bin/python" ]; then
  PYTHON_BIN=".venv/bin/python"
  RUFF_BIN=".venv/bin/ruff"
  BLACK_BIN=".venv/bin/black"
  PYTEST_BIN=".venv/bin/pytest"
fi

echo "==> Secret hygiene check"
if git ls-files --error-unmatch .env >/dev/null 2>&1 || git ls-files '.env.*' | grep -qv '^\.env\.example$'; then
  echo "ERROR: .env file is tracked in git!" >&2
  exit 1
fi
if command -v gitleaks >/dev/null 2>&1; then
  gitleaks git . --no-banner --redact
else
  SECRET_REGEX='(AIza[0-9A-Za-z_-]{35}|gsk_[0-9A-Za-z]{20,}|nvapi-[0-9A-Za-z_-]{20,}|sk-or-v1-[0-9a-fA-F]{20,}|sk-proj-[0-9A-Za-z_-]{20,}|ghp_[0-9A-Za-z]{20,}|github_pat_[0-9A-Za-z_]{20,})'
  # Scan tracked and untracked non-.env files; print filenames only (-l), never secret values
  if grep -rlE --exclude-dir=.git --exclude-dir=.venv --exclude-dir=node_modules \
    --exclude-dir=__pycache__ --exclude-dir=.next --exclude-dir=.pytest_cache --exclude-dir=.ruff_cache \
    --exclude='.env' --exclude='.env.*' \
    "$SECRET_REGEX" . ; then
    echo "ERROR: Potential secret pattern detected in non-.env file!" >&2
    exit 1
  fi
  # Scan git commit history (commit + filenames only, never print secret values)
  if git rev-parse --verify HEAD >/dev/null 2>&1; then
    HISTORY_HITS="$(git log -G"$SECRET_REGEX" --all --name-only --pretty=format:"%h" || true)"
    if [ -n "$HISTORY_HITS" ]; then
      echo "$HISTORY_HITS" >&2
      echo "ERROR: Potential secret pattern detected in git history!" >&2
      exit 1
    fi
  fi
fi

echo "==> Fixture check (if present)"
if [ -f "tests/fixtures/check_fixtures.py" ]; then
  "$PYTHON_BIN" tests/fixtures/check_fixtures.py
fi

echo "==> Lint (ruff)"
if command -v "$RUFF_BIN" >/dev/null 2>&1 || [ -x "$RUFF_BIN" ]; then
  "$RUFF_BIN" check src tests scripts
else
  echo "SKIP: ruff not installed yet"
fi

echo "==> Format (black)"
if command -v "$BLACK_BIN" >/dev/null 2>&1 || [ -x "$BLACK_BIN" ]; then
  "$BLACK_BIN" --check src tests scripts
else
  echo "SKIP: black not installed yet"
fi

echo "==> Tests (pytest)"
if command -v "$PYTEST_BIN" >/dev/null 2>&1 || [ -x "$PYTEST_BIN" ]; then
  if find tests -name 'test_*.py' | grep -q .; then
    "$PYTEST_BIN" -q
  else
    echo "SKIP: no test_*.py files yet"
  fi
else
  echo "SKIP: pytest not installed yet"
fi

echo "==> All configured checks finished."
