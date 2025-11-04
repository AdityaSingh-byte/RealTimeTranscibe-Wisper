# Live Transcribe - Real-time Speech-to-Text

Fast, accurate, and completely local live transcription using Fast Whisper.

---

## Features

- ✅ **100% Local** - No cloud API, complete privacy
- ✅ **Real-time** - < 2s latency with optimized models
- ✅ **No Word Drops** - Word-level timestamp tracking
- ✅ **Clean Output** - Text only or with timing metrics
- ✅ **Fast** - Optimized for CPU performance
- ✅ **Easy to Use** - Single command to start

---

## Quick Start

### Install

```bash
# Navigate to project
cd LiveTranscribe

# Create virtual environment (Python 3.11 recommended)
python3.11 -m venv venv

# Activate
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### Run

```bash
# Text only (clean output)
python fast_transcribe.py

# Text with timing metrics
python fast_transcribe.py --show-timing
```

That's it! Start speaking into your microphone.

---

## Usage

### Basic Usage

```bash
# Clean text output
python fast_transcribe.py
```

**Output:**
```
Your transcribed speech appears here in real-time
Each sentence or phrase on a new line
No logs, no clutter, just clean text
```

### With Timing Metrics

```bash
# Show timing information
python fast_transcribe.py --show-timing
# or
python fast_transcribe.py -t
```

**Output:**
```
[1] Your transcribed speech appears here
    📊 Audio duration: 2.5s | Transcribed in: 1.2s | Displayed in: 1.2s
    🕐 You spoke at: 0.0s-2.5s | You saw output at: 3.7s

[2] With detailed timing metrics showing latency
    📊 Audio duration: 3.0s | Transcribed in: 1.4s | Displayed in: 1.4s
    🕐 You spoke at: 2.5s-5.5s | You saw output at: 6.9s
```

**Metrics:**
- **Audio duration:** How long you spoke
- **Transcribed in:** Processing time
- **Displayed in:** Actual delay from speech end to output
- **Timeline:** When you spoke vs when you saw it

---

## Configuration

Default configuration (optimized for CPU):

- **Model:** small (244MB, 90-95% accuracy)
- **Window:** 8 seconds context
- **Beam size:** 1 (greedy, fastest)
- **Compute:** int8 (optimized)

### Change Model

Edit `fast_transcribe.py` line 90:

```python
model="tiny"    # Fastest (85-90% accuracy)
model="small"   # Balanced (default) - recommended
model="medium"  # More accurate (slower)
```

### Performance Tuning

For **faster** processing:
```python
model="tiny"
window_seconds=5.0
```

For **better accuracy**:
```python
model="medium"
beam_size=3
window_seconds=12.0
```

---

## Requirements

- **Python:** 3.9+
- **OS:** macOS, Linux, or Windows
- **RAM:** 2GB+
- **Microphone:** Required
- **Permissions:** Microphone access

### macOS Microphone Permission

1. System Settings → Privacy & Security → Microphone
2. Enable for Terminal (or your terminal app)
3. Restart terminal after granting permission

---

## Model Comparison

| Model | Size | Speed | Accuracy | Latency | Best For |
|-------|------|-------|----------|---------|----------|
| tiny | 75MB | ⚡⚡⚡⚡⚡ | 85-90% | 0.2-0.5s | Maximum speed |
| **small** | 244MB | ⚡⚡⚡⚡ | 90-95% | 0.5-1.5s | **Recommended** |
| medium | 769MB | ⚡⚡ | 95-98% | 2.0-5.0s | Accuracy priority |

**Note:** Turbo model is GPU-optimized and slow on CPU (not recommended for CPU use).

---

## Commands

```bash
# Text only
python fast_transcribe.py

# With timing
python fast_transcribe.py --show-timing
python fast_transcribe.py -t

# Help
python fast_transcribe.py --help

# Stop
Press Ctrl+C
```

---

## Advanced Usage

### Save to File

```bash
# Save transcription
python fast_transcribe.py > transcript.txt

# Save with timing
python fast_transcribe.py -t > transcript_timed.txt
```

### Use as Library

See [GUIDE.md](GUIDE.md) for library usage examples.

### Server Mode

For WebSocket API:
```bash
python -m live_transcribe.cli serve --host 0.0.0.0 --port 8000
```

---

## Troubleshooting

### No Audio Detected
- Grant microphone permissions (see Requirements)
- Restart terminal after granting permission
- Check device: `python -m live_transcribe.cli --list-devices`

### Slow Performance
- Use smaller model: `model="tiny"` or `model="small"`
- Reduce window: `window_seconds=5.0`

### Word Drops
- Increase window: `window_seconds=12.0`
- Use medium model
- Speak clearly

See [GUIDE.md](GUIDE.md) for detailed troubleshooting.

---

## Documentation

- **[GUIDE.md](GUIDE.md)** - Complete documentation, configuration, and advanced usage
- **README.md** - This file (quick overview)

---

## How It Works

```
Microphone → Audio Capture → Ring Buffer → Whisper → Output
            (1s chunks)     (8s window)   (Small)   (Terminal)
```

1. Captures audio in 1-second chunks
2. Maintains sliding 8-second window for context
3. Processes with Fast Whisper (CTranslate2 optimized)
4. Tracks word-level timestamps to prevent drops
5. Outputs to terminal in real-time

**100% Local Processing** - No cloud API, complete privacy!

---

## Tech Stack

- **[faster-whisper](https://github.com/guillaumekln/faster-whisper)** - CTranslate2 optimized Whisper
- **sounddevice** - Audio capture
- **Python 3.9+** - Runtime
- **FastAPI** - Optional server mode

---

## Performance

With **small model** on modern CPU:
- Latency: 0.5-1.5s
- Accuracy: 90-95%
- Real-time: ✅ Yes
- Word drops: Very low

---

## License

No license header added. Adapt as needed for your project.

---

## Quick Reference

```bash
# Setup (once)
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Run
python fast_transcribe.py              # Text only
python fast_transcribe.py -t           # With timing

# Stop
Ctrl+C
```

---

**Start transcribing in seconds!** 🎙️→📝
