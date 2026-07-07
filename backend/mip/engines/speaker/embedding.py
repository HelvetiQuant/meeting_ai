"""Speaker embedding extraction using SpeechBrain ECAPA-TDNN."""
import io
import numpy as np
import torch
import torchaudio
import structlog
from pathlib import Path

log = structlog.get_logger(__name__)

_MODEL_CACHE: dict[str, object] = {}


def _load_model(model_name: str = "speechbrain/spkrec-ecapa-voxceleb"):
    if model_name in _MODEL_CACHE:
        return _MODEL_CACHE[model_name]
    from speechbrain.inference.speaker import EncoderClassifier
    model = EncoderClassifier.from_hparams(
        source=model_name,
        savedir=f"/tmp/mip/models/{model_name.replace('/', '_')}",
    )
    _MODEL_CACHE[model_name] = model
    log.info("speaker_embedding.model_loaded", model=model_name)
    return model


def extract_embedding(audio_pcm: bytes, sample_rate: int = 16000) -> np.ndarray:
    """Extract 192-dim speaker embedding from raw PCM bytes.

    Returns:
        np.ndarray of shape (192,), L2-normalized.
    """
    model = _load_model()
    waveform = _pcm_to_tensor(audio_pcm, sample_rate)
    if waveform is None or waveform.shape[-1] < sample_rate // 2:
        return np.zeros(192, dtype=np.float32)

    with torch.no_grad():
        embedding = model.encode_batch(waveform)
        vec: np.ndarray = embedding.squeeze().cpu().numpy()

    norm = np.linalg.norm(vec)
    if norm > 0:
        vec = vec / norm
    return vec.astype(np.float32)


def _pcm_to_tensor(audio_pcm: bytes, sample_rate: int) -> torch.Tensor | None:
    try:
        audio_array = np.frombuffer(audio_pcm, dtype=np.int16).astype(np.float32) / 32768.0
        waveform = torch.from_numpy(audio_array).unsqueeze(0)
        if sample_rate != 16000:
            resampler = torchaudio.transforms.Resample(orig_freq=sample_rate, new_freq=16000)
            waveform = resampler(waveform)
        return waveform
    except Exception as exc:
        log.error("speaker_embedding.pcm_conversion_failed", error=str(exc))
        return None


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """Cosine similarity between two L2-normalized vectors."""
    return float(np.dot(a, b))
