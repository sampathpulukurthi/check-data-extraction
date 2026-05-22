from __future__ import annotations

import argparse
import json
from pathlib import Path

from check_processing.extractor import CheckExtractor


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract structured data from a bank check image.")
    parser.add_argument("image_path", type=Path, help="Path to a check image.")
    parser.add_argument("--indent", type=int, default=2, help="JSON indentation level.")
    args = parser.parse_args()

    result = CheckExtractor().extract_from_image(args.image_path)
    print(json.dumps(result.model_dump(), indent=args.indent))


if __name__ == "__main__":
    main()

