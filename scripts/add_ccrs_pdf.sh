#!/usr/bin/env bash
set -euo pipefail

if [[ "${1:-}" == "" ]]; then
  echo "Usage: scripts/add_ccrs_pdf.sh /path/to/Riverwalk_CCRs.pdf"
  exit 1
fi

SOURCE_PATH="$1"
TARGET_DIR="data"
TARGET_PATH="${TARGET_DIR}/Riverwalk_CCRs.pdf"

if [[ ! -f "$SOURCE_PATH" ]]; then
  echo "Error: source file not found: $SOURCE_PATH"
  exit 1
fi

mkdir -p "$TARGET_DIR"
cp "$SOURCE_PATH" "$TARGET_PATH"

echo "Copied: $SOURCE_PATH"
echo "To:     $TARGET_PATH"
ls -lh "$TARGET_PATH"
