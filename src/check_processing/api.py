from __future__ import annotations

import tempfile
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from check_processing.extractor import CheckExtractor
from check_processing.models import CheckData
from check_processing.ocr import OCRError

app = FastAPI(title="Bank Check Processing API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

extractor = CheckExtractor()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/extract-check", response_model=CheckData)
async def extract_check(file: UploadFile = File(...)) -> CheckData:
    if file.content_type and not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Upload must be an image file.")

    suffix = Path(file.filename or "check.png").suffix or ".png"

    try:
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=True) as temp_file:
            temp_file.write(await file.read())
            temp_file.flush()
            return extractor.extract_from_image(temp_file.name)
    except OCRError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not process image: {exc}") from exc

