#!/usr/bin/env bash
# Check text with the GigaCheck detector (Sber).
#
# Usage:
#   scripts/gigacheck.sh path/to/text.md
#   printf 'some text' | scripts/gigacheck.sh
#   scripts/gigacheck.sh 'inline text'
#
# Prints category, P(ai), P(human) and the number of processed tokens.
# Limits of the service: 20-1000 words, up to 10 000 characters.
set -euo pipefail

ENDPOINT="https://developers.sber.ru/api/ai-detector/v1/detect"

if [ $# -gt 0 ] && [ -f "$1" ]; then
  payload=$(jq -Rs '{text: .}' < "$1")
elif [ $# -gt 0 ]; then
  payload=$(printf '%s' "$1" | jq -Rs '{text: .}')
else
  payload=$(jq -Rs '{text: .}')
fi

response=$(curl -sS -X POST "$ENDPOINT" \
  -H 'Content-Type: application/json' \
  --data-binary "$payload")

printf '%s' "$response" | jq '{
  category,
  ai: .probs.ai,
  human: .probs.human,
  tokens: .n_processed_tokens
}'
