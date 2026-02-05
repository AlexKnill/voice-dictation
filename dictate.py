#!/usr/bin/env python3
"""
Voice dictation tool for terminal use.
Records audio, transcribes with Whisper locally, types the result directly.

Push-to-talk: hold the trigger key to record, release to transcribe.
The transcribed text is typed wherever your cursor is focused.

Usage:
    python dictate.py                  # Uses large-v3 model, Right Option as trigger
    python dictate.py --model medium   # Faster, slightly less accurate
    python dictate.py --key ctrl       # Use Right Ctrl as trigger instead
    python dictate.py --enter          # Fall back to Enter-based recording (clipboard mode)
"""

import argparse
import subprocess
import sys
import threading
import time
import numpy as np
import sounddevice as sd

_whisper_model = None


def _play_system_sound(sound_name: str):
    """Play a macOS system sound without blocking."""
    subprocess.Popen(
        ["afplay", f"/System/Library/Sounds/{sound_name}.aiff"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )


def beep_start():
    """Audio cue: recording started."""
    _play_system_sound("Tink")


def beep_stop():
    """Audio cue: recording stopped."""
    _play_system_sound("Pop")


def beep_done():
    """Audio cue: transcription complete, text typed."""
    _play_system_sound("Glass")


def get_model(model_size: str):
    """Load the Whisper model (cached after first call)."""
    global _whisper_model
    if _whisper_model is None:
        from faster_whisper import WhisperModel
        print(f"Loading Whisper {model_size} model (first run downloads ~1-3 GB)...")
        _whisper_model = WhisperModel(
            model_size,
            device="cpu",
            compute_type="int8",
        )
        print("Model loaded.\n")
    return _whisper_model


def record_until_release(key_name: str, sample_rate: int = 16000) -> np.ndarray:
    """Record audio while the trigger key is held down."""
    from pynput import keyboard

    chunks = []
    recording = threading.Event()

    key_map = {
        "option": keyboard.Key.alt_r,
        "ctrl": keyboard.Key.ctrl_r,
        "shift": keyboard.Key.shift_r,
        "cmd": keyboard.Key.cmd_r,
        "f5": keyboard.Key.f5,
        "f6": keyboard.Key.f6,
        "f7": keyboard.Key.f7,
        "f8": keyboard.Key.f8,
    }
    trigger_key = key_map.get(key_name, keyboard.Key.alt_r)

    def audio_callback(indata, frames, time_info, status):
        if status:
            print(f"  Audio warning: {status}", file=sys.stderr)
        if recording.is_set():
            chunks.append(indata.copy())

    def on_press(key):
        if key == trigger_key and not recording.is_set():
            recording.set()
            beep_start()
            print("\r[Recording...] Speak now. Release key when done.", end="", flush=True)

    def on_release(key):
        if key == trigger_key and recording.is_set():
            recording.clear()
            beep_stop()
            return False

    stream = sd.InputStream(
        samplerate=sample_rate,
        channels=1,
        dtype="float32",
        callback=audio_callback,
    )

    with stream:
        with keyboard.Listener(on_press=on_press, on_release=on_release) as listener:
            listener.join()

    if not chunks:
        return np.array([], dtype="float32")

    return np.concatenate(chunks, axis=0).flatten()


def record_until_enter(sample_rate: int = 16000) -> np.ndarray:
    """Record audio from the microphone until Enter is pressed."""
    chunks = []

    def audio_callback(indata, frames, time_info, status):
        if status:
            print(f"  Audio warning: {status}", file=sys.stderr)
        chunks.append(indata.copy())

    stream = sd.InputStream(
        samplerate=sample_rate,
        channels=1,
        dtype="float32",
        callback=audio_callback,
    )

    with stream:
        input()

    if not chunks:
        return np.array([], dtype="float32")

    return np.concatenate(chunks, axis=0).flatten()


def transcribe(audio: np.ndarray, model, language: str = "en") -> str:
    """Transcribe audio array using the Whisper model."""
    if len(audio) == 0:
        return ""

    segments, _info = model.transcribe(
        audio,
        language=language,
        beam_size=5,
        vad_filter=True,
    )

    text_parts = []
    for segment in segments:
        text_parts.append(segment.text.strip())

    return " ".join(text_parts)


def type_text(text: str):
    """Type text at the current cursor position using clipboard paste."""
    import pyperclip
    from pynput.keyboard import Controller, Key

    kb = Controller()

    # Save current clipboard contents
    try:
        original_clipboard = pyperclip.paste()
    except Exception:
        original_clipboard = None

    # Copy our text to clipboard and paste it
    pyperclip.copy(text)
    time.sleep(0.05)
    kb.press(Key.cmd)
    kb.press('v')
    kb.release('v')
    kb.release(Key.cmd)
    time.sleep(0.05)

    # Restore original clipboard after a short delay
    if original_clipboard is not None:
        time.sleep(0.3)
        try:
            pyperclip.copy(original_clipboard)
        except Exception:
            pass


def copy_to_clipboard(text: str) -> bool:
    """Copy text to system clipboard. Returns True on success."""
    try:
        import pyperclip
        pyperclip.copy(text)
        return True
    except Exception:
        return False


def main():
    parser = argparse.ArgumentParser(description="Voice dictation with local Whisper")
    parser.add_argument(
        "--model",
        default="large-v3",
        choices=["tiny", "base", "small", "medium", "large-v3"],
        help="Whisper model size (default: large-v3 for best accuracy)",
    )
    parser.add_argument(
        "--language",
        default="en",
        help="Language code (default: en)",
    )
    parser.add_argument(
        "--key",
        default="ctrl",
        choices=["option", "ctrl", "shift", "cmd", "f5", "f6", "f7", "f8"],
        help="Trigger key for push-to-talk (default: Right Option)",
    )
    parser.add_argument(
        "--enter",
        action="store_true",
        help="Use Enter key mode instead of push-to-talk (clipboard only, no auto-type)",
    )
    parser.add_argument(
        "--no-type",
        action="store_true",
        help="Disable auto-typing. Only copy to clipboard.",
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Disable audio cues.",
    )
    args = parser.parse_args()

    model = get_model(args.model)
    auto_type = not args.enter and not args.no_type

    print("=" * 50)
    print("  VOICE DICTATION (Whisper Local)")
    print("=" * 50)
    print()

    if args.enter:
        print("  Mode: ENTER KEY (clipboard only)")
        print("  Press ENTER to start, ENTER again to stop.")
    else:
        print(f"  Mode: PUSH-TO-TALK (Right {args.key.title()} key)")
        print(f"  Hold Right {args.key.title()} to record, release to transcribe.")
        if auto_type:
            print("  Text will be TYPED at your cursor position.")
        print()
        print("  Audio cues:")
        print("    High beep  = recording started")
        print("    Low beep   = recording stopped, transcribing")
        print("    Double beep = done, text typed")
        print()
        print("  NOTE: Your terminal needs Accessibility + Input Monitoring permissions.")
        print("  System Settings > Privacy & Security > Accessibility")
        print("  System Settings > Privacy & Security > Input Monitoring")

    print("  Press Ctrl+C to quit.")
    print()

    try:
        while True:
            if args.enter:
                input("[Ready] Press ENTER to start recording...")
                print("[Recording...] Speak now. Press ENTER when done.")
                audio = record_until_enter()
            else:
                print(f"[Ready] Hold Right {args.key.title()} to record...")
                audio = record_until_release(args.key)

            if len(audio) < 1600:
                print("\n[Skipped] Recording too short.\n")
                continue

            print("\n[Transcribing...]")
            text = transcribe(audio, model, language=args.language)

            if not text:
                print("[Empty] No speech detected.\n")
                continue

            print()
            print("-" * 50)
            print(text)
            print("-" * 50)

            if auto_type:
                print("[Typing at cursor...]")
                time.sleep(0.2)
                type_text(text)
                if not args.quiet:
                    beep_done()
                print("[Done]")
            elif copy_to_clipboard(text):
                if not args.quiet:
                    beep_done()
                print("[Copied to clipboard] Paste with Cmd+V")
            else:
                print("[Clipboard unavailable] Copy the text above manually")

            print()

    except KeyboardInterrupt:
        print("\n\nDone. Goodbye!")
        sys.exit(0)


if __name__ == "__main__":
    main()
