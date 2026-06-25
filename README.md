# VoiceLock 🔐

Offline, Raspberry Pi-based voice authentication smart lock.

Combines **spoken digit challenge-response**, **anti-spoof detection**, and **ECAPA-TDNN speaker verification** — all running fully on-device, no cloud required.

---

## Architecture

```
voicelock/
├── config/
│   └── settings.yaml          # All tunable parameters (threshold, paths, etc.)
├── hardware/
│   └── gpio_map.py            # BCM GPIO pin constants — nothing else
├── src/
│   ├── challenge_gen.py       # Random digit challenge generation
│   ├── oled_display.py        # SSD1306 OLED driver (adafruit + Pillow)
│   ├── audio_capture.py       # Blocking microphone recorder (sounddevice)
│   ├── digit_recognizer.py    # Vosk offline ASR → digit list
|   ├── anti_spoof.py          # Rule-based spoof detection (HF energy ratio)
│   ├── speaker_verifier.py    # SpeechBrain ECAPA-TDNN enroll + verify
│   ├── auth_pipeline.py       # Orchestrates the full pipeline → AuthResult
│   └── lock_controller.py     # GPIO relay/LED control
├── data/
│   ├── enrollment_wavs/       # Place owner WAV files here
│   └── owner_embedding.npy    # Generated after enrollment
├── models/
│   └── vosk-model-small-en-us/  # Download separately
├── main.py                    # Entry point
└── requirements.txt
```

---

## MVP Authentication Pipeline

```
Generate 3-digit challenge
        ↓
Display on OLED (SSD1306)
        ↓
Record 5s of audio (16kHz mono)
        ↓
Anti-spoof check (HF energy ratio)
        ↓
Vosk ASR → spoken digit list
        ↓
SpeechBrain ECAPA-TDNN → cosine similarity
        ↓
digits match AND anti-spoof pass AND similarity ≥ threshold
        ↓
     GRANT / DENY
```

---

## Setup

### 1. Install Python dependencies
```bash
pip install -r requirements.txt
```

### 2. Download the Vosk model
```bash
mkdir -p models
cd models
wget https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip
unzip vosk-model-small-en-us-0.15.zip
mv vosk-model-small-en-us-0.15 vosk-model-small-en-us
```

### 3. Pre-cache the SpeechBrain ECAPA-TDNN model
The ECAPA-TDNN model (~85 MB) is downloaded automatically from HuggingFace Hub on first run and cached in `~/.cache/huggingface/hub/`. After one run, it works fully offline.

Run once with internet to populate the cache:
```bash
python main.py --enroll
```
Or pre-download without enrolling:
```bash
python -c "from speechbrain.inference.speaker import EncoderClassifier; EncoderClassifier.from_hparams('speechbrain/spkrec-ecapa-voxceleb')"
```

> After this, you can disconnect from the internet — both Vosk and ECAPA run entirely from local files.

### 4. Record enrollment samples
Record 5+ WAV samples of the owner's voice (16kHz, mono):
```bash
mkdir -p data/enrollment_wavs
arecord -f S16_LE -r 16000 -c 1 -d 5 data/enrollment_wavs/owner_01.wav
# Repeat for owner_02.wav … owner_05.wav
```

### 5. Enroll the owner
```bash
python main.py --enroll
```
This generates `data/owner_embedding.npy`.

### 6. Run authentication
```bash
python main.py
```

---

## Configuration

All parameters are in `config/settings.yaml`:

| Key | Default | Description |
|-----|---------|-------------|
| `audio.record_seconds` | `5` | Recording duration |
| `challenge.num_digits` | `3` | Digits in each challenge |
| `speechbrain.similarity_threshold` | `0.75` | Cosine similarity cutoff |
| `vosk.model_path` | `models/vosk-model-small-en-us` | Vosk model directory |
| `anti_spoof.hf_ratio_threshold` | `0.10` | Max HF energy ratio before flagged as spoof |

Tune `similarity_threshold` after enrollment: start at `0.75` and adjust based on false accept/reject rates.

---

## Hardware

| Component | GPIO (BCM) |
|-----------|-----------|
| Door relay | 17 |
| Green LED | 27 |
| Red LED | 22 |
| Buzzer | 23 |
| Button | 24 |
| OLED SDA | GPIO 2 (I2C) |
| OLED SCL | GPIO 3 (I2C) |

Relay control is implemented in `src/lock_controller.py` but **not wired into the MVP pipeline** yet.

---

## Exit Codes

| Code | Meaning |
|------|---------|
| `0` | Authentication GRANTED |
| `1` | Authentication DENIED or setup error |
