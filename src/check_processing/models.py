from __future__ import annotations

from pydantic import BaseModel, Field


class CheckData(BaseModel):
    """Structured fields extracted from a bank check."""

    date: str | None = None
    date_iso: str | None = None
    date_validity: str | None = Field(
        default=None,
        description="One of: valid, stale (>6 months old), post_dated, invalid",
    )
    payee: str | None = None
    payee_address: str | None = None
    amount_numeric: str | None = None
    amount_source: str | None = Field(
        default=None,
        description="Source of amount_numeric: 'ocr' (extracted directly), 'derived_from_words' (fallback from amount_words)",
    )
    amount_words: str | None = None
    amount_words_numeric: str | None = None
    amount_consistent: bool | None = None
    memo: str | None = None
    bank_name: str | None = None
    account_holder_address: str | None = None
    routing_number: str | None = None
    account_number: str | None = None
    check_number: str | None = None
    micr_raw_text: str | None = None
    micr_confidence: float | None = Field(default=None, ge=0.0, le=100.0)
    micr_crop_strategy: str | None = None
    micr_structure_score: float | None = None
    field_confidence: dict[str, float | None] = Field(default_factory=dict)
    review_recommended_fields: list[str] = Field(default_factory=list)
    raw_text: str = ""
    confidence: float | None = Field(
        default=None,
        ge=0.0,
        le=100.0,
        description="Mean OCR confidence reported by Tesseract, when available.",
    )
