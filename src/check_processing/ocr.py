from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageEnhance, ImageOps
import pytesseract
from pytesseract import Output


class OCRError(RuntimeError):
    """Raised when OCR cannot run."""


PROJECT_ROOT = Path(__file__).resolve().parents[2]
PROJECT_TESSDATA_DIR = PROJECT_ROOT / "tessdata"


def load_and_preprocess_image(image_path: str | Path) -> Image.Image:
    """Load an image and apply lightweight preprocessing for OCR."""

    path = Path(image_path)
    if not path.exists():
        raise FileNotFoundError(f"Image not found: {path}")

    image = Image.open(path).convert("RGB")

    try:
        return _preprocess_with_opencv(image)
    except ImportError:
        return _preprocess_with_pillow(image)


def read_text(image: Image.Image) -> tuple[str, float | None]:
    """Run OCR and return raw text plus mean confidence."""

    try:
        text = pytesseract.image_to_string(image, config="--psm 6")
        data = pytesseract.image_to_data(image, output_type=Output.DICT, config="--psm 6")
    except pytesseract.TesseractNotFoundError as exc:
        raise OCRError(
            "Tesseract OCR was not found. Install it with `brew install tesseract` "
            "or configure pytesseract.pytesseract.tesseract_cmd."
        ) from exc

    confidences = []
    for value in data.get("conf", []):
        try:
            confidence = float(value)
        except (TypeError, ValueError):
            continue
        if confidence >= 0:
            confidences.append(confidence)

    mean_confidence = sum(confidences) / len(confidences) if confidences else None
    return text.strip(), mean_confidence


def read_bank_of_america_regions(image: Image.Image) -> dict[str, str]:
    """Run targeted OCR on stable Bank of America check regions."""

    width, height = image.size
    regions = {
        "right_check_area": image.crop((int(width * 0.55), int(height * 0.20), width, int(height * 0.62))),
    }

    extracted = {}
    for name, crop in regions.items():
        crop = _preprocess_with_pillow(crop)
        extracted[name] = pytesseract.image_to_string(crop, config="--psm 6").strip()
    return extracted


def read_amount_regions(image: Image.Image) -> dict[str, str]:
    """Run targeted OCR on amount field regions using multiple strategies."""

    width, height = image.size
    regions = {
        # Top-right amount box (common on many checks)
        "amount_box_top_right": image.crop((int(width * 0.65), int(height * 0.05), width, int(height * 0.25))),
        # Middle-right amount area
        "amount_box_middle_right": image.crop((int(width * 0.60), int(height * 0.15), width, int(height * 0.35))),
        # Left-middle area for amount words (below payee line)
        "amount_words_left": image.crop((int(width * 0.05), int(height * 0.35), int(width * 0.60), int(height * 0.50))),
        # Center area for amount words
        "amount_words_center": image.crop((int(width * 0.20), int(height * 0.35), int(width * 0.80), int(height * 0.50))),
    }

    extracted = {}
    for name, crop in regions.items():
        # Try multiple preprocessing strategies
        variants = _preprocess_variants(crop)
        for variant_name, variant in variants.items():
            text = pytesseract.image_to_string(variant, config="--psm 6").strip()
            if text:
                extracted[f"{name}_{variant_name}"] = text
                break  # Use first successful variant
    return extracted


def read_micr_text(image: Image.Image) -> tuple[str | None, float | None]:
    """Run OCR on the bottom MICR band with an E13B-specific model."""

    traineddata = PROJECT_TESSDATA_DIR / "e13b.traineddata"
    if not traineddata.exists():
        return None, None

    width, height = image.size
    crop = image.crop((0, int(height * 0.82), width, height))
    processed = _preprocess_micr_crop(crop)
    config = f'--tessdata-dir "{PROJECT_TESSDATA_DIR}" --psm 6'

    try:
        text = pytesseract.image_to_string(processed, lang="e13b", config=config).strip()
        data = pytesseract.image_to_data(
            processed,
            lang="e13b",
            output_type=Output.DICT,
            config=config,
        )
    except pytesseract.TesseractError:
        return None, None

    confidences = []
    for value in data.get("conf", []):
        try:
            confidence = float(value)
        except (TypeError, ValueError):
            continue
        if confidence >= 0:
            confidences.append(confidence)

    mean_confidence = sum(confidences) / len(confidences) if confidences else None
    return text or None, mean_confidence


def _preprocess_with_pillow(image: Image.Image) -> Image.Image:
    gray = ImageOps.grayscale(image)
    gray = ImageOps.autocontrast(gray)
    return gray


def _preprocess_with_opencv(image: Image.Image) -> Image.Image:
    import cv2
    import numpy as np

    array = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2GRAY)
    array = cv2.bilateralFilter(array, 9, 75, 75)
    array = cv2.adaptiveThreshold(
        array,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        31,
        11,
    )
    return Image.fromarray(array)


def _preprocess_micr_crop(image: Image.Image) -> Image.Image:
    gray = ImageOps.grayscale(image)
    gray = ImageOps.autocontrast(gray)
    enlarged = gray.resize((gray.width * 3, gray.height * 3))
    return enlarged.point(lambda pixel: 255 if pixel > 155 else 0)


def _preprocess_variants(image: Image.Image) -> dict[str, Image.Image]:
    """Generate multiple preprocessing variants for robust OCR."""
    gray = ImageOps.grayscale(image)
    gray = ImageOps.autocontrast(gray)
    enlarged = gray.resize((gray.width * 2, gray.height * 2))
    contrast = ImageEnhance.Contrast(enlarged).enhance(1.5)
    return {
        "grayscale_2x": enlarged,
        "contrast_enhanced": contrast,
        "binary_155": contrast.point(lambda pixel: 255 if pixel > 155 else 0),
    }
