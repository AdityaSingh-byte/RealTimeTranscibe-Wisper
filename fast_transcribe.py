#!/usr/bin/env python3
"""
Fast live transcription - Optimized for real-time performance.
Usage:
    python fast_transcribe.py                    # Text only
    python fast_transcribe.py --show-timing      # Text + timing metrics
"""

import sys
import signal
import time
import argparse
from live_transcribe.config import TranscribeConfig
from live_transcribe.recognizer.service import TranscribeService, EventSink

# Suppress all logging
import logging
logging.getLogger().setLevel(logging.CRITICAL)
for name in ['live_transcribe', 'faster_whisper', 'httpx', 'urllib3']:
    logging.getLogger(name).setLevel(logging.CRITICAL)


class TextOnlySink(EventSink):
    """Prints only the transcribed text."""

    def emit(self, event: dict) -> None:
        if event.get("type") == "segment":
            data = event.get("data", {})
            text = data.get("text", "").strip()
            if text:
                print(text, flush=True)


class TimedTextSink(EventSink):
    """Prints transcribed text with clear timing metrics."""

    def __init__(self):
        self.segment_count = 0
        self.session_start = time.time()

    def emit(self, event: dict) -> None:
        if event.get("type") == "segment":
            data = event.get("data", {})
            text = data.get("text", "").strip()

            if text:
                self.segment_count += 1

                # Current wall-clock time (when we're displaying this)
                display_time = time.time() - self.session_start

                # Audio timing
                audio_start = data.get("start", 0.0)
                audio_end = data.get("end", 0.0)
                audio_duration = audio_end - audio_start

                # Calculate display delay
                display_delay = display_time - audio_end

                # Print text and metrics
                print(f"\n[{self.segment_count}] {text}")
                print(f"    📊 Audio duration: {audio_duration:.2f}s | Transcribed in: {display_delay:.2f}s | Displayed in: {display_delay:.2f}s")
                print(f"    🕐 You spoke at: {audio_start:.1f}s-{audio_end:.1f}s | You saw output at: {display_time:.1f}s", flush=True)


def parse_args():
    parser = argparse.ArgumentParser(
        description="Fast live transcription with Fast Whisper",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python fast_transcribe.py                    # Text only (clean output)
  python fast_transcribe.py --show-timing      # Text with timing metrics
  python fast_transcribe.py -t                 # Short form for timing
        """
    )
    parser.add_argument(
        '--show-timing', '-t',
        action='store_true',
        help='Show timing metrics (audio duration, processing time, delay)'
    )
    return parser.parse_args()


def main():
    args = parse_args()

    # OPTIMIZED Configuration for best CPU performance
    cfg = TranscribeConfig(
        model="turbo",              # Best for CPU (fast + accurate)
        language="en",              # Force English
        source="mic",               # Microphone input
        device=None,                # Default mic
        sample_rate=16000,          # Standard rate
        channels=1,                 # Mono
        chunk_seconds=1.0,          # 1-second chunks
        step_seconds=1.0,           # Process every second
        window_seconds=8.0,         # 8-second context window
        word_timestamps=True,       # Enable word tracking (prevents drops)
        vad_filter=True,            # Filter silence
        beam_size=1,                # Greedy decoding (fastest)
        compute_type="int8",        # Fast computation
    )

    # Choose sink based on timing flag
    if args.show_timing:
        sink = TimedTextSink()
        mode_text = "with timing metrics"
    else:
        sink = TextOnlySink()
        mode_text = "text only"

    svc = TranscribeService(cfg, sink=sink)

    # Handle Ctrl+C gracefully
    stop = False
    def handle_sigint(_sig, _frame):
        nonlocal stop
        stop = True
        print("\n[Stopped]", file=sys.stderr)

    signal.signal(signal.SIGINT, handle_sigint)
    signal.signal(signal.SIGTERM, handle_sigint)

    # Print header
    print("=" * 80, file=sys.stderr)
    print("Fast Live Transcription", file=sys.stderr)
    print("=" * 80, file=sys.stderr)
    print(f"Model: small (Optimized for CPU)", file=sys.stderr)
    print(f"Mode: {mode_text}", file=sys.stderr)
    print(f"Config: 8s window, beam_size=1, int8 compute", file=sys.stderr)
    print("=" * 80, file=sys.stderr)

    if args.show_timing:
        print("\nTiming Metrics:", file=sys.stderr)
        print("  📊 Audio duration:   How long you spoke", file=sys.stderr)
        print("  📊 Transcribed in:   How long to process", file=sys.stderr)
        print("  📊 Displayed in:     Total delay (speech end → output)", file=sys.stderr)
        print("  🕐 Timeline:         When you spoke vs when you saw output", file=sys.stderr)
        print("=" * 80, file=sys.stderr)

    print("\nSpeak into your microphone. Press Ctrl+C to stop.\n", file=sys.stderr)

    session_start = time.time()
    svc.start()

    try:
        while not stop:
            time.sleep(0.2)
    finally:
        svc.stop()
        total_time = time.time() - session_start
        print(f"\n{'=' * 80}", file=sys.stderr)
        print(f"Total session time: {total_time:.2f} seconds", file=sys.stderr)
        print(f"{'=' * 80}", file=sys.stderr)

    return 0


if __name__ == "__main__":
    sys.exit(main())
