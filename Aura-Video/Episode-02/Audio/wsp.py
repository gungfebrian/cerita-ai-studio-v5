"""Local Whisper large-v3-turbo-q4 loader (npz weights) on top of mlx_audio, with word timestamps."""
import glob, json, os, warnings
warnings.filterwarnings("ignore"); os.environ.setdefault("HF_HUB_OFFLINE", "1")
from pathlib import Path
import mlx.core as mx, mlx.nn as nn, numpy as np
from mlx.utils import tree_unflatten
from mlx_audio.stt.models.whisper.whisper import Model, ModelDimensions
def load():
    d = Path(glob.glob(str(Path.home()/".cache/huggingface/hub/models--mlx-community--whisper-large-v3-turbo-q4/snapshots/*"))[0])
    c = json.loads((d/"config.json").read_text()); c.pop("model_type"); q = c.pop("quantization")
    w = dict(mx.load(str(d/"weights.npz"))); m = Model(ModelDimensions.from_dict(c), mx.float16); m = Model.post_load_hook(m, d)
    w.pop("alignment_heads", None)
    if getattr(m, "_processor", None) is None:
        from transformers import WhisperProcessor
        m._processor = WhisperProcessor.from_pretrained("openai/whisper-large-v3-turbo")
    nn.quantize(m, **q, class_predicate=lambda p, x: isinstance(x, (nn.Linear, nn.Embedding)) and f"{p}.scales" in w)
    m.update(tree_unflatten(list(w.items()))); mx.eval(m.parameters())
    m.set_alignment_heads(np.array([[2,4],[2,11],[3,3],[3,6],[3,11],[3,14]]).tolist()); return m
def transcribe(m, w48):
    x = np.concatenate([np.zeros(4800, np.float32), w48.astype(np.float32), np.zeros(14400, np.float32)])
    n16 = np.convolve(x, np.ones(3)/3, "same")[::3].astype(np.float32)
    r = m.generate(n16, language="id", word_timestamps=True, condition_on_previous_text=False, temperature=0.0, verbose=None)
    ws = [{"word": q["word"].strip(), "s": round(float(q["start"])-.1, 3), "e": round(float(q["end"])-.1, 3)} for s in r.segments for q in s.get("words", [])]
    return r.text.strip(), ws
