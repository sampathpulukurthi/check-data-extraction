# Bank Check Data Extraction

End-to-end system for extracting structured data from bank check images, with a FastAPI backend and React frontend for human-in-the-loop review.

## Stack

**Backend** (Python)
- FastAPI for the REST API
- Tesseract OCR via `pytesseract`
- OpenCV image preprocessing
- Heuristic parsing + multi-strategy field extraction (regex, fuzzy match, routing-number lookup)

**Frontend** (React)
- Vite + React 18
- TailwindCSS for styling
- Lucide icons
- react-dropzone for file upload

## Prerequisites

Install the following on your machine before starting:

| Tool | Install (macOS) | Install (Windows/Linux) |
|------|-----------------|-------------------------|
| Python 3.10+ | `brew install python` | python.org or your package manager |
| Node.js 18+ | `brew install node` | nodejs.org or `nvm` |
| Tesseract OCR | `brew install tesseract` | `apt install tesseract-ocr` / Windows installer |
| Git | `brew install git` | git-scm.com |

Verify installation:

```bash
python3 --version    # >= 3.10
node --version       # >= 18
tesseract --version  # any recent version
```

## 1. Clone the Repository

```bash
git clone https://github.com/sampathpulukurthi/check-data-extraction.git
cd check-data-extraction
```

## 2. Backend Setup

From the project root:

```bash
# Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate          # macOS/Linux
# .venv\Scripts\activate           # Windows PowerShell

# Install backend dependencies
pip install -e ".[image,dev]"
```

### Run the backend (FastAPI)

```bash
PYTHONPATH=src uvicorn check_processing.api:app --reload
```

Backend runs at **http://127.0.0.1:8000**

- Interactive docs: http://127.0.0.1:8000/docs
- Health check: http://127.0.0.1:8000/health

## 3. Frontend Setup

In a **second terminal** (keep the backend running):

```bash
cd ui
npm install
```

### Run the frontend (Vite dev server)

```bash
npm run dev
```

Frontend runs at **http://localhost:5173**

The Vite dev server proxies `/api/*` to the backend at `http://127.0.0.1:8000`, and CORS is already configured.

## 4. Use It

1. Open http://localhost:5173 in your browser
2. Drag & drop a check image (JPG, PNG, BMP, TIFF) or click to browse
3. Wait ~2-5 seconds for OCR + extraction
4. Review extracted fields with confidence indicators:
   - **Green (>80%)** — high confidence, verified
   - **Orange (70-80%)** — review recommended
   - **Red (<70%)** — manual verification required
5. Edit any field by **double-clicking** the value, or click the pencil icon on flagged fields
6. Click **Save** to mark results as final
7. Click **Export JSON** to download the results

## CLI (Optional)

You can also run the extractor from the command line:

```bash
extract-check /path/to/check.jpg
# or
python -m check_processing.cli /path/to/check.jpg
```

## Direct API Use

```bash
curl -F "file=@/path/to/check.jpg" http://127.0.0.1:8000/extract-check
```

## Extracted Fields

| Field | Description |
|-------|-------------|
| `bank_name` | Detected via regex, routing-number lookup, or fuzzy match |
| `date` / `date_iso` / `date_validity` | Date string, ISO format, validity (`valid`, `stale`, `post_dated`, `invalid`) |
| `payee` / `payee_address` | Recipient name and address |
| `amount_numeric` / `amount_source` | Numeric amount + source (`ocr` or `derived_from_words`) |
| `amount_words` / `amount_words_numeric` | Written amount + parsed numeric form |
| `amount_consistent` | Boolean — whether numeric and written amounts match |
| `routing_number` / `account_number` | From MICR line |
| `check_number` | Top-right or MICR |
| `field_confidence` | Per-field confidence scores (0-100) |
| `review_recommended_fields` | Fields scoring below 80 |
| `edited_fields` | Fields manually corrected by reviewer (UI only) |

## Project Structure

```
fastapi_check_processing/
├── src/check_processing/   # Python backend package
│   ├── api.py              # FastAPI endpoints
│   ├── extractor.py        # Orchestrates OCR + parsing
│   ├── ocr.py              # Tesseract wrapper
│   ├── parser.py           # Field extraction logic
│   ├── micr.py             # MICR line parsing
│   └── models.py           # Pydantic models
├── ui/                     # React frontend
│   ├── src/
│   │   ├── components/     # UI components
│   │   ├── api/            # FastAPI client
│   │   ├── App.jsx
│   │   └── main.jsx
│   └── package.json
├── tests/                  # pytest tests
├── pyproject.toml
└── README.md
```

## Running Tests

```bash
PYTHONPATH=src .venv/bin/python -m pytest tests/ -v
```

## Troubleshooting

| Issue | Fix |
|-------|-----|
| `tesseract: command not found` | Install Tesseract (see Prerequisites) |
| `ECONNREFUSED 127.0.0.1:8000` | Backend not running — start it in another terminal |
| `npm: command not found` | Install Node.js |
| Port 5173 in use | `lsof -i :5173` then `kill -9 <PID>` |
| Port 8000 in use | `lsof -i :8000` then `kill -9 <PID>` |
| CORS errors | Make sure you're accessing via `localhost:5173`, not the backend port |
| Low extraction quality | Check image resolution; try preprocessing with higher DPI scans |

## Notes

OCR extraction from checks varies heavily by image quality, layout, handwriting, and MICR font quality. For production-grade bank workflows, pair this module with a specialized OCR provider or a trained document model, then keep these parsers as validation and fallback logic.

