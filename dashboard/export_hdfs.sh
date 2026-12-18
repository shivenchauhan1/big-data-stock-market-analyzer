#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
HDFS_INPUT="${HDFS_INDICATORS_PATH:-/user/shiven/stock_market/indicators_v2}"
OUTPUT_DIR="$PROJECT_ROOT/dashboard/data"
OUTPUT_FILE="$OUTPUT_DIR/stock_indicators.tsv"

if ! command -v hdfs >/dev/null 2>&1; then
  echo "ERROR: hdfs command was not found. Start/configure Hadoop and run this script from your Mac Terminal." >&2
  exit 1
fi

mkdir -p "$OUTPUT_DIR"

if ! hdfs dfs -test -e "$HDFS_INPUT"; then
  echo "ERROR: HDFS path does not exist: $HDFS_INPUT" >&2
  exit 1
fi

echo "Exporting indicator output from HDFS: $HDFS_INPUT"
hdfs dfs -cat "$HDFS_INPUT/part-*" > "$OUTPUT_FILE"

if [[ ! -s "$OUTPUT_FILE" ]]; then
  echo "ERROR: Export file is empty. Check the HDFS indicator output directory." >&2
  rm -f "$OUTPUT_FILE"
  exit 1
fi

ROW_COUNT="$(wc -l < "$OUTPUT_FILE" | tr -d ' ')"
FILE_SIZE="$(du -h "$OUTPUT_FILE" | awk '{print $1}')"
echo "Export complete: $OUTPUT_FILE"
echo "Rows: $ROW_COUNT"
echo "Size: $FILE_SIZE"
if [[ "$ROW_COUNT" != "619017" ]]; then
  echo "WARNING: Expected 619017 rows based on the verified run; exported $ROW_COUNT rows." >&2
fi
