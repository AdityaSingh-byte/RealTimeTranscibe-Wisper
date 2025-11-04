# Live Transcription Guide - Fast Whisper

Complete guide for real-time speech-to-text transcription using Fast Whisper.

---

## Quick Start

### 1. Setup (One-time)

```bash
# Navigate to project
cd /Users/adityasingh/Documents/LiveTranscribe

# Create virtual environment with Python 3.11
python3.11 -m venv venv

# Activate virtual environment
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Run Transcription

```bash
# Text only (clean output)
python fast_transcribe.py

# Text with timing metrics
python fast_transcribe.py --show-timing
# or
python fast_transcribe.py -t
```

---

## Usage Examples

### Clean Text Output

```bash
python fast_transcribe.py
```

**Output:**
```
Context management is the mechanism that allows the AI system
to remember what has been said done earlier
to produce coherent relevant and personalized response
```

### With Timing Metrics

```bash
python fast_transcribe.py --show-timing
```

**Output:**
```
[1] Context management is the mechanism that allows the AI system
    📊 Audio duration: 3.2s | Transcribed in: 1.8s | Displayed in: 1.8s
    🕐 You spoke at: 2.0s-5.2s | You saw output at: 7.0s

[2] to remember what has been said done earlier
    📊 Audio duration: 2.8s | Transcribed in: 1.5s | Displayed in: 1.5s
    🕐 You spoke at: 5.2s-8.0s | You saw output at: 9.5s
```

---

## Timing Metrics Explained

When using `--show-timing`, you see:

| Metric | Meaning | Example |
|--------|---------|---------|
| **Audio duration** | How long you spoke | 3.2s |
| **Transcribed in** | How long to process | 1.8s |
| **Displayed in** | Delay from speech end to output | 1.8s |
| **You spoke at** | When in session you said this | 2.0s-5.2s |
| **You saw output at** | When text appeared | 7.0s |

**Real latency** = "You saw output at" - "end of spoke at" = 7.0s - 5.2s = 1.8s

---

## Configuration

The script is optimized for real-time CPU performance:

```python
model="small"           # 244MB, fast on CPU
language="en"          # Force English
window_seconds=8.0     # 8-second context
beam_size=1           # Greedy decoding (fastest)
compute_type="int8"   # Optimized for speed
```

### Change Model

Edit `fast_transcribe.py` line 90:

```python
model="tiny"    # 75MB - Fastest, 85-90% accuracy
model="small"   # 244MB - Balanced (default)
model="medium"  # 769MB - More accurate, slower
model="turbo"   # 809MB - GPU optimized (slow on CPU)
```

### Adjust Speed vs Accuracy

For faster processing:
```python
window_seconds=5.0     # Less context (faster)
beam_size=1           # Keep at 1 (fastest)
```

For better accuracy:
```python
window_seconds=12.0    # More context
beam_size=3           # Better search
```

---

## Performance Guide

### Model Comparison

| Model | Size | Speed | Accuracy | CPU Performance | Best For |
|-------|------|-------|----------|-----------------|----------|
| **tiny** | 75MB | ⚡⚡⚡⚡⚡ | 85-90% | 0.2-0.5s/segment | Maximum speed |
| **small** | 244MB | ⚡⚡⚡⚡ | 90-95% | 0.5-1.5s/segment | **Recommended** |
| **medium** | 769MB | ⚡⚡ | 95-98% | 2.0-5.0s/segment | Accuracy priority |
| **turbo** | 809MB | ⚡ | 95-98% | 6.0-13.0s/segment | GPU only (slow on CPU) |

### Expected Performance (Small Model)

- **Processing Time:** 0.5-1.5s per segment
- **Real-time:** YES ✅
- **Latency:** Low (< 2s delay)
- **Accuracy:** 90-95%
- **Word Drops:** Very low

---

## Troubleshooting

### No Audio Detected

**Problem:** Microphone not capturing audio

**Solution:**
1. Check macOS permissions:
   - System Settings → Privacy & Security → Microphone
   - Enable for Terminal/your app
2. Restart terminal after granting permission
3. List devices: `python -m live_transcribe.cli --list-devices`

### Slow Performance

**Problem:** Processing time > 3s per segment

**Solutions:**
1. Use smaller model: Change to `model="tiny"` or `model="small"`
2. Reduce window: `window_seconds=5.0`
3. Ensure using int8: `compute_type="int8"`

### Word Drops

**Problem:** Missing words in transcription

**Solutions:**
1. Increase window: `window_seconds=12.0`
2. Use medium model: `model="medium"`
3. Increase beam size: `beam_size=3`
4. Speak clearly and at normal pace

### Wrong Language Detected

**Problem:** Getting non-English transcription

**Solution:**
- Language is forced to English (`language="en"`)
- If still having issues, check microphone quality

---

## Advanced Usage

### Use Different Microphone

```bash
# List available devices
python -m live_transcribe.cli --list-devices

# Edit fast_transcribe.py line 93:
device="MacBook Pro Microphone"  # or device ID number
```

### Run as Library

```python
from live_transcribe.config import TranscribeConfig
from live_transcribe.recognizer.service import TranscribeService, EventSink

class MyCustomSink(EventSink):
    def emit(self, event: dict) -> None:
        if event.get("type") == "segment":
            text = event["data"]["text"]
            # Do something with text
            print(f"Got: {text}")

cfg = TranscribeConfig(
    model="small",
    language="en",
    source="mic",
    chunk_seconds=1.0,
    word_timestamps=True,
)

svc = TranscribeService(cfg, sink=MyCustomSink())
svc.start()

# Keep running...
import time
try:
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    svc.stop()
```

### Save to File

```bash
# Save only text
python fast_transcribe.py > output.txt

# Save with timing
python fast_transcribe.py --show-timing > output_with_timing.txt
```

---

## Architecture

### How It Works

```
Microphone → Audio Capture → Ring Buffer → Whisper Model → Text Output
              (1s chunks)     (8s window)   (Small model)   (Terminal)
```

1. **Audio Capture:** Records 1-second chunks from microphone
2. **Ring Buffer:** Maintains sliding 8-second window for context
3. **VAD Filter:** Removes silence periods
4. **Whisper Model:** Processes audio with word-level timestamps
5. **Deduplication:** Prevents word drops across overlapping windows
6. **Output:** Prints to terminal in real-time

### Key Features

- ✅ **100% Local:** No cloud API, complete privacy
- ✅ **Real-time:** < 2s latency with small model
- ✅ **No Word Drops:** Word-level timestamp tracking
- ✅ **Optimized:** int8 quantization for speed
- ✅ **Configurable:** Easy parameter adjustments

---

## System Requirements

- **OS:** macOS (tested), Linux, Windows
- **Python:** 3.9+
- **RAM:** 2GB+ for small model
- **CPU:** Any modern CPU (Apple Silicon recommended)
- **Disk:** ~500MB for small model

---

## File Structure

```
LiveTranscribe/
├── fast_transcribe.py        # Main script
├── GUIDE.md                   # This file
├── README.md                  # Project overview
├── requirements.txt           # Python dependencies
├── venv/                      # Virtual environment
└── live_transcribe/           # Core library
    ├── config.py              # Configuration
    ├── audio/                 # Audio capture
    ├── recognizer/            # Whisper integration
    └── server/                # Optional API server
```

---

## FAQ

**Q: Can I use this offline?**
A: Yes! After first download, everything runs 100% locally.

**Q: Which model should I use?**
A: Use `small` for balanced performance. Use `tiny` if speed is critical.

**Q: Why is turbo slow?**
A: Turbo is GPU-optimized. Use small/medium for CPU.

**Q: How do I improve accuracy?**
A: Use `medium` model with `beam_size=3` and `window_seconds=12.0`.

**Q: Can I transcribe audio files?**
A: Yes, use the underlying `live_transcribe` library directly.

**Q: Does it work in other languages?**
A: Yes! Change `language="en"` to your language code.

---

## Quick Reference

```bash
# Setup
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Run
python fast_transcribe.py              # Text only
python fast_transcribe.py -t           # With timing

# Stop
Ctrl+C

# Help
python fast_transcribe.py --help
```

---

## Performance Tips

1. **For maximum speed:** Use `tiny` model
2. **For balanced performance:** Use `small` model (default)
3. **For maximum accuracy:** Use `medium` model
4. **Reduce latency:** Lower `window_seconds` to 5.0
5. **Better accuracy:** Increase `window_seconds` to 12.0
6. **Faster inference:** Keep `beam_size=1`
7. **Better quality:** Increase `beam_size` to 3-5

---

## Support

For issues:
1. Check this guide
2. Verify microphone permissions
3. Ensure dependencies installed correctly
4. Check Python version (3.9+)
5. Try different model (tiny/small/medium)

---

**That's it! You're ready to use real-time live transcription.** 🎉
