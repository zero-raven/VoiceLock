from pathlib import Path

import numpy as np
import torch
from speechbrain.inference.speaker import EncoderClassifier
import torchaudio

EMBEDDING_PATH = Path("data/owner_embedding.npy")

_classifier = None


def get_classifier():
    global _classifier

    if _classifier is None:
        print("[SV] Loading ECAPA model...")
        _classifier = EncoderClassifier.from_hparams(
            source="speechbrain/spkrec-ecapa-voxceleb"
        )

    return _classifier


def extract_embedding(wav_path):
    classifier = get_classifier()

    signal, sample_rate = torchaudio.load(str(wav_path))
    print(f"[SV] {wav_path} -> {sample_rate} Hz")
    if sample_rate != 16000:
        resampler = torchaudio.transforms.Resample(
            sample_rate,
            16000
        )
        signal = resampler(signal)

    embedding = classifier.encode_batch(signal)

    embedding = (
        embedding
        .squeeze()
        .detach()
        .cpu()
        .numpy()
    )

    return embedding


def cosine_similarity(a, b):
    return np.dot(a, b) / (
        np.linalg.norm(a) * np.linalg.norm(b)
    )


def enroll_user():
    enrollment_dir = Path("data/enrollment_wavs")

    wav_files = sorted(enrollment_dir.glob("*.wav"))

    if not wav_files:
        raise RuntimeError(
            "No enrollment WAVs found in data/enrollment_wavs"
        )

    embeddings = []

    for wav in wav_files:
        print(f"[SV] Processing {wav.name}")
        embeddings.append(extract_embedding(wav))

    owner_embedding = np.mean(embeddings, axis=0)

    np.save(EMBEDDING_PATH, owner_embedding)

    print(f"[SV] Saved owner embedding -> {EMBEDDING_PATH}")


def verify_speaker(wav_path):
    wav_path = Path(wav_path)

    if not EMBEDDING_PATH.exists():
        raise RuntimeError(
            "owner_embedding.npy not found. Run enrollment first."
        )

    owner_embedding = np.load(EMBEDDING_PATH)

    test_embedding = extract_embedding(wav_path)

    similarity = cosine_similarity(
        owner_embedding,
        test_embedding,
    )

    threshold = 0.50

    granted = similarity >= threshold

    print(
        f"[SV] similarity={similarity:.4f} "
        f"threshold={threshold:.2f}"
    )

    return granted, float(similarity)
