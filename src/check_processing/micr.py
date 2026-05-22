from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import re

from PIL import Image, ImageEnhance, ImageOps
import pytesseract
from pytesseract import Output

from check_processing.ocr import PROJECT_TESSDATA_DIR
from check_processing.parser import parse_micr_text


@dataclass
class MicrResult:
    routing_number: str | None = None
    account_number: str | None = None
    check_number: str | None = None
    raw_text: str | None = None
    confidence: float | None = None
    field_confidence: dict[str, float] = field(default_factory=dict)
    crop_strategy: str | None = None
    structure_score: float = 0.0


@dataclass
class _CropCandidate:
    image: Image.Image
    strategy: str
    box: tuple[int, int, int, int]


def extract_micr(image: Image.Image) -> MicrResult:
    """Extract MICR fields using E13B OCR and crop-candidate scoring."""

    traineddata = PROJECT_TESSDATA_DIR / "e13b.traineddata"
    if not traineddata.exists():
        return MicrResult()

    best = MicrResult()
    for candidate in _candidate_crops(image):
        for variant_name, variant in _preprocess_variants(candidate.image).items():
            result = _run_e13b_ocr(variant)
            if result.raw_text is None:
                continue

            result.crop_strategy = f"{candidate.strategy}:{variant_name}"
            result.structure_score = _score_micr_structure(result)
            if _candidate_rank(result) > _candidate_rank(best):
                best = result

    return best


def _candidate_crops(image: Image.Image) -> list[_CropCandidate]:
    width, height = image.size
    candidates = [
        _CropCandidate(
            image=image.crop((0, int(height * 0.82), width, height)),
            strategy="fixed_bottom_18",
            box=(0, int(height * 0.82), width, height),
        )
    ]
    candidates.extend(_projection_band_crops(image))
    return candidates


def _projection_band_crops(image: Image.Image) -> list[_CropCandidate]:
    width, height = image.size
    bottom_start = int(height * 0.65)
    bottom = ImageOps.grayscale(image.crop((0, bottom_start, width, height)))
    bottom = ImageOps.autocontrast(bottom)

    row_scores = _dark_pixel_row_scores(bottom)
    smooth_scores = _smooth(row_scores, radius=4)
    windows = [max(40, int(bottom.height * fraction)) for fraction in (0.08, 0.10, 0.12)]

    selected: list[tuple[float, int, int]] = []
    for window in windows:
        ranked = sorted(
            (
                (sum(smooth_scores[y : y + window]), y, y + window)
                for y in range(0, max(1, bottom.height - window))
            ),
            reverse=True,
        )
        for score, y1, y2 in ranked[:8]:
            if not _overlaps_existing(y1, y2, selected):
                selected.append((score, y1, y2))
                break

    candidates = []
    for _, y1, y2 in selected[:4]:
        absolute_y1 = max(0, bottom_start + y1 - 20)
        absolute_y2 = min(height, bottom_start + y2 + 20)
        crop = image.crop((0, absolute_y1, width, absolute_y2))
        candidates.append(
            _CropCandidate(
                image=crop,
                strategy="projection_bottom_band",
                box=(0, absolute_y1, width, absolute_y2),
            )
        )
    return candidates


def _dark_pixel_row_scores(image: Image.Image) -> list[int]:
    pixels = image.load()
    scores = []
    for y in range(image.height):
        score = 0
        for x in range(0, image.width, 2):
            if pixels[x, y] < 120:
                score += 2
        scores.append(score)
    return scores


def _smooth(values: list[int], radius: int) -> list[float]:
    smoothed = []
    for index in range(len(values)):
        start = max(0, index - radius)
        stop = min(len(values), index + radius + 1)
        smoothed.append(sum(values[start:stop]) / (stop - start))
    return smoothed


def _overlaps_existing(y1: int, y2: int, existing: list[tuple[float, int, int]]) -> bool:
    for _, existing_y1, existing_y2 in existing:
        overlap = max(0, min(y2, existing_y2) - max(y1, existing_y1))
        if overlap / max(1, y2 - y1) > 0.5:
            return True
    return False


def _preprocess_variants(image: Image.Image) -> dict[str, Image.Image]:
    gray = ImageOps.grayscale(image)
    gray = ImageOps.autocontrast(gray)
    enlarged = gray.resize((gray.width * 3, gray.height * 3))
    contrast = ImageEnhance.Contrast(enlarged).enhance(1.5)
    return {
        "contrast_binary_155": contrast.point(lambda pixel: 255 if pixel > 155 else 0),
        "contrast_binary_140": contrast.point(lambda pixel: 255 if pixel > 140 else 0),
        "grayscale_3x": enlarged,
    }


def _run_e13b_ocr(image: Image.Image) -> MicrResult:
    config = f'--tessdata-dir "{Path(PROJECT_TESSDATA_DIR)}" --psm 6'
    try:
        raw_text = pytesseract.image_to_string(image, lang="e13b", config=config).strip()
        data = pytesseract.image_to_data(
            image,
            lang="e13b",
            output_type=Output.DICT,
            config=config,
        )
    except pytesseract.TesseractError:
        return MicrResult()

    if not raw_text:
        return MicrResult()

    routing_number, account_number, check_number = parse_micr_text(raw_text)
    confidence = _mean_confidence(data.get("conf", []))
    field_confidence = _field_confidence(
        routing_number=routing_number,
        account_number=account_number,
        check_number=check_number,
        ocr_confidence=confidence,
        raw_text=raw_text,
    )

    return MicrResult(
        routing_number=routing_number,
        account_number=account_number,
        check_number=check_number,
        raw_text=raw_text,
        confidence=confidence,
        field_confidence=field_confidence,
    )


def _mean_confidence(values: list[int | str]) -> float | None:
    confidences = []
    for value in values:
        try:
            confidence = float(value)
        except (TypeError, ValueError):
            continue
        if confidence >= 0:
            confidences.append(confidence)
    return round(sum(confidences) / len(confidences), 1) if confidences else None


def _field_confidence(
    *,
    routing_number: str | None,
    account_number: str | None,
    check_number: str | None,
    ocr_confidence: float | None,
    raw_text: str,
) -> dict[str, float]:
    base = ocr_confidence if ocr_confidence is not None else 50.0
    clean_text = re.sub(r"\s+", "", raw_text.upper())
    structured = bool(re.search(r"C\d{6,10}C.*?A\d{9}A.*?C\d{6,14}C", clean_text))
    structure_boost = 10.0 if structured else 4.0

    scores = {}
    if routing_number:
        scores["routing_number"] = min(99.0, round(base + structure_boost + 5.0, 1))
    if account_number:
        scores["account_number"] = min(99.0, round(base + structure_boost + 3.0, 1))
    if check_number:
        scores["check_number"] = min(99.0, round(base + structure_boost + 5.0, 1))
    return scores


def _score_micr_structure(result: MicrResult) -> float:
    if result.raw_text is None:
        return 0.0

    score = 0.0
    if result.check_number:
        score += 30.0
    if result.routing_number:
        score += 35.0
    if result.account_number:
        score += 30.0

    clean_text = re.sub(r"\s+", "", result.raw_text.upper())
    if re.search(r"C\d{6,10}C.*?A\d{9}A.*?C\d{6,14}C", clean_text):
        score += 25.0

    extra_chars = len(re.sub(r"[0-9ABCD\s]", "", result.raw_text.upper()))
    score -= min(25.0, extra_chars * 0.4)
    return max(0.0, score)


def _candidate_rank(result: MicrResult) -> tuple[float, float]:
    confidence = result.confidence if result.confidence is not None else 0.0
    return result.structure_score, confidence
