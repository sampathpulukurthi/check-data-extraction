from __future__ import annotations

from pathlib import Path

from PIL import Image

from check_processing.models import CheckData
from check_processing.micr import extract_micr
from check_processing.ocr import (
    load_and_preprocess_image,
    read_amount_regions,
    read_bank_of_america_regions,
    read_text,
)
from check_processing.parser import (
    extract_amount_from_regions,
    extract_bank_of_america_check_number,
    parse_check_text,
    review_fields,
)


class CheckExtractor:
    """High-level check extraction service."""

    def extract_from_image(self, image_path: str | Path) -> CheckData:
        image = load_and_preprocess_image(image_path)
        raw_text, confidence = read_text(image)
        result = self.extract_from_text(raw_text, confidence)

        original_image = Image.open(image_path).convert("RGB")

        # Try targeted amount region extraction if full OCR failed to find amounts
        if result.amount_numeric is None or result.amount_words is None:
            amount_regions = read_amount_regions(original_image)
            amount_numeric, amount_words = extract_amount_from_regions(amount_regions)
            if amount_numeric and result.amount_numeric is None:
                result.amount_numeric = amount_numeric
                result.amount_source = "ocr"
                result.field_confidence["amount_numeric"] = 85.0
            if amount_words and result.amount_words is None:
                result.amount_words = amount_words
                result.field_confidence["amount_words"] = 82.0
                # Convert amount words to numeric for consistency check
                from check_processing.parser import _amount_words_to_numeric, _amounts_match
                amount_words_numeric = _amount_words_to_numeric(amount_words)
                result.amount_words_numeric = amount_words_numeric
                if result.amount_numeric:
                    result.amount_consistent = _amounts_match(result.amount_numeric, amount_words_numeric)
                    if result.amount_consistent:
                        result.field_confidence["amount_numeric"] = 95.0
                        result.field_confidence["amount_words"] = 92.0

            # Phase 1 fallback: still no numeric? derive from words
            if result.amount_numeric is None and result.amount_words_numeric:
                result.amount_numeric = result.amount_words_numeric
                result.amount_source = "derived_from_words"
                result.field_confidence["amount_numeric"] = 75.0

            result.review_recommended_fields = review_fields(result.field_confidence)

        region_text = read_bank_of_america_regions(original_image)
        check_number = extract_bank_of_america_check_number(region_text.get("right_check_area", ""))
        if check_number and result.check_number is None:
            result.check_number = check_number
            result.field_confidence["check_number"] = 90.0
            result.review_recommended_fields = review_fields(result.field_confidence)

        micr_result = extract_micr(original_image)
        result.micr_raw_text = micr_result.raw_text
        result.micr_confidence = micr_result.confidence
        result.micr_crop_strategy = micr_result.crop_strategy
        result.micr_structure_score = micr_result.structure_score

        if micr_result.routing_number:
            result.routing_number = micr_result.routing_number
            result.field_confidence["routing_number"] = micr_result.field_confidence.get("routing_number", 88.0)
        if micr_result.account_number:
            result.account_number = micr_result.account_number
            result.field_confidence["account_number"] = micr_result.field_confidence.get("account_number", 86.0)
        if micr_result.check_number and result.check_number in {None, micr_result.check_number}:
            result.check_number = micr_result.check_number
            result.field_confidence["check_number"] = max(
                result.field_confidence.get("check_number") or 0,
                micr_result.field_confidence.get("check_number", 90.0),
            )
        result.review_recommended_fields = review_fields(result.field_confidence)

        return result

    def extract_from_text(self, raw_text: str, confidence: float | None = None) -> CheckData:
        return parse_check_text(raw_text, confidence)
