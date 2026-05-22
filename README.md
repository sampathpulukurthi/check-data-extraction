# Bank Check Data Extraction

Python starter project for extracting structured data from bank check images.

It uses:

- Tesseract OCR through `pytesseract`
- Optional OpenCV image preprocessing
- Heuristic parsing for common check fields
- A CLI and FastAPI upload endpoint

## Setup

Install the Python package:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[image,dev]"
```

Install the native Tesseract OCR binary:

```bash
brew install tesseract
```

## CLI

```bash
extract-check /path/to/check.jpg
```

or:

```bash
python -m check_processing.cli /path/to/check.jpg
```

## API

```bash
uvicorn check_processing.api:app --reload
```

Then upload a check image:

```bash
curl -F "file=@/path/to/check.jpg" http://127.0.0.1:8000/extract-check
```

## Returned Fields

The extractor returns:

- `date`
- `payee`
- `amount_numeric`
- `amount_words`
- `memo`
- `routing_number`
- `account_number`
- `check_number`
- `raw_text`
- `confidence`

OCR extraction from checks varies heavily by image quality, layout, handwriting, and MICR font quality. For production-grade bank workflows, pair this module with a specialized OCR provider or a trained document model, then keep these parsers as validation and fallback logic.

