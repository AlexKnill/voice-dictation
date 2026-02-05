# Voice Dictation

Local push-to-talk voice dictation for macOS using OpenAI's Whisper model. Hold a key, speak, release — transcribed text appears at your cursor. No cloud services, no subscriptions, everything runs on your machine.

## Requirements

- macOS (Apple Silicon recommended)
- Python 3.10+
- [uv](https://github.com/astral-sh/uv) (for dependency management)

## Setup

```bash
git clone https://github.com/AlexKnill/voice-dictation.git
cd voice-dictation
uv venv && uv pip install -r requirements.txt
```

### macOS Permissions

Your terminal app (Terminal.app or iTerm2) needs two permissions in **System Settings > Privacy & Security**:

- **Input Monitoring** — to detect key press/release
- **Accessibility** — to type text at your cursor

Restart your terminal after granting permissions.

## Usage

```bash
./dictate.sh                    # Push-to-talk with Right Ctrl (default)
./dictate.sh --key option       # Use Right Option instead
./dictate.sh --key f5           # Use F5 instead
./dictate.sh --model medium     # Faster transcription, slightly less accurate
./dictate.sh --enter            # Enter-key mode (press to start, press to stop)
./dictate.sh --no-type          # Copy to clipboard only, don't auto-type
./dictate.sh --quiet            # Disable audio cues
```

### Push-to-Talk (default)

1. Run the script — Whisper model loads (first run downloads ~3 GB)
2. Hold **Right Ctrl** to start recording (you'll hear a "Tink" sound)
3. Speak
4. Release the key (you'll hear a "Pop" sound)
5. Wait briefly for transcription
6. Text appears wherever your cursor is focused (you'll hear a "Glass" sound)

### Enter Key Mode

For environments where push-to-talk doesn't work:

1. Press **Enter** to start recording
2. Speak
3. Press **Enter** to stop
4. Text is copied to clipboard — paste with Cmd+V

## Whisper Models

| Model | Accuracy | Speed | Download Size |
|---|---|---|---|
| `tiny` | Good | Fastest | ~75 MB |
| `base` | Better | Fast | ~150 MB |
| `small` | Great | Moderate | ~500 MB |
| `medium` | Excellent | Slower | ~1.5 GB |
| `large-v3` | Best (default) | Slowest | ~3 GB |

The default `large-v3` model provides the best accuracy. Use `medium` or `small` if transcription speed is more important than perfect accuracy.

## How It Works

- **Recording:** `sounddevice` captures audio from your default input device
- **Key detection:** `pynput` monitors for the trigger key press/release globally
- **Transcription:** `faster-whisper` runs the Whisper model locally (CPU, int8 quantized)
- **Output:** Text is copied to clipboard and pasted via simulated Cmd+V
- **Audio cues:** macOS system sounds played via `afplay` (non-blocking)
