#!/bin/bash
# Voice dictation launcher
# Usage: ./dictate.sh [--model small|medium|large-v3]
DIR="$(cd "$(dirname "$0")" && pwd)"
exec "$DIR/.venv/bin/python" "$DIR/dictate.py" "$@"
