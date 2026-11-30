"""Server-side validation rules matching docs/design/VALIDATION_RULES.md."""

from __future__ import annotations

from collections.abc import Sequence

MAX_HYPOTHESES = 3
MIN_HYPOTHESIS_CHARS = 10
MAX_HYPOTHESIS_CHARS = 240
MAX_NAMES_TO_SCRUB = 30
MIN_NAME_CHARS = 2
MAX_NAME_CHARS = 60
MIN_THEME_TITLE_CHARS = 3
MAX_THEME_TITLE_CHARS = 80
MAX_DECISION_NOTE_CHARS = 280


class ApiDomainError(Exception):
    """Domain error serialized to ERROR_HANDLING.md JSON error format."""

    def __init__(
        self,
        code: str,
        message: str,
        *,
        status_code: int = 400,
        retryable: bool = False,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.retryable = retryable
        self.headers = headers or {}


def validate_consent(consent: bool) -> None:
    """Enforce explicit user privacy consent before creating a run."""
    if consent is not True:
        raise ApiDomainError(
            "CONSENT_REQUIRED",
            "Please accept the privacy notice before starting.",
            status_code=400,
        )


def validate_hypotheses(raw_items: Sequence[str]) -> list[str]:
    """Validate 1-3 trimmed unique hypotheses (10-240 chars each)."""
    if not (1 <= len(raw_items) <= MAX_HYPOTHESES):
        raise ApiDomainError(
            "VALIDATION_ERROR",
            "Provide between 1 and 3 hypotheses.",
            status_code=422,
        )
    cleaned: list[str] = []
    seen_lower: set[str] = set()
    for item in raw_items:
        text = " ".join(item.split()).strip()
        if not (MIN_HYPOTHESIS_CHARS <= len(text) <= MAX_HYPOTHESIS_CHARS):
            raise ApiDomainError(
                "VALIDATION_ERROR",
                (
                    f"Each hypothesis must be {MIN_HYPOTHESIS_CHARS}-"
                    f"{MAX_HYPOTHESIS_CHARS} characters."
                ),
                status_code=422,
            )
        low = text.lower()
        if low in seen_lower:
            raise ApiDomainError(
                "VALIDATION_ERROR",
                "Duplicate hypotheses are not allowed.",
                status_code=422,
            )
        seen_lower.add(low)
        cleaned.append(text)
    return cleaned


def validate_names_to_scrub(raw_names: Sequence[str]) -> list[str]:
    """Validate optional names_to_scrub (<=30 entries, 2-60 chars each)."""
    if len(raw_names) > MAX_NAMES_TO_SCRUB:
        raise ApiDomainError(
            "VALIDATION_ERROR",
            f"At most {MAX_NAMES_TO_SCRUB} names may be provided to scrub.",
            status_code=422,
        )
    cleaned: list[str] = []
    for name in raw_names:
        trimmed = " ".join(name.split()).strip()
        if not (MIN_NAME_CHARS <= len(trimmed) <= MAX_NAME_CHARS):
            raise ApiDomainError(
                "VALIDATION_ERROR",
                f"Each scrub name must be {MIN_NAME_CHARS}-{MAX_NAME_CHARS} characters.",
                status_code=422,
            )
        cleaned.append(trimmed)
    return cleaned


def validate_theme_title(raw_title: str) -> str:
    """Validate trimmed theme title length (3-80 chars)."""
    title = " ".join(raw_title.split()).strip()
    if not (MIN_THEME_TITLE_CHARS <= len(title) <= MAX_THEME_TITLE_CHARS):
        raise ApiDomainError(
            "VALIDATION_ERROR",
            f"Theme title must be {MIN_THEME_TITLE_CHARS}-{MAX_THEME_TITLE_CHARS} characters.",
            status_code=422,
        )
    return title


def validate_decision_note(raw_note: str | None) -> str | None:
    """Validate optional decision note length (<=280 chars)."""
    if raw_note is None:
        return None
    note = raw_note.strip()
    if len(note) > MAX_DECISION_NOTE_CHARS:
        raise ApiDomainError(
            "VALIDATION_ERROR",
            f"Decision note must be at most {MAX_DECISION_NOTE_CHARS} characters.",
            status_code=422,
        )
    return note or None
