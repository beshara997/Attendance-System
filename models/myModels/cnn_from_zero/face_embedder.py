from pathlib import Path

import numpy as np
import onnxruntime as ort


class FaceEmbedder:
    def __init__(self, model_path=Path(__file__).parent / "face_model.onnx",
                 providers=("CPUExecutionProvider",)):
        self.session = ort.InferenceSession(str(model_path), providers=list(providers))

    def _preprocess(self, face):
        """face: aligned 112x112 BGR uint8 image."""
        if face.shape != (112, 112, 3):
            raise ValueError(f"Expected (112, 112, 3), got {face.shape}")
        rgb = face[:, :, ::-1].astype(np.float32)        # BGR -> RGB
        x = (rgb / 255.0 - 0.5) / 0.5                    # same as training: [-1, 1]
        return x.transpose(2, 0, 1)[None]                # (1, 3, 112, 112)

    def embed(self, face):
        """Return a normalized 512-d embedding."""
        out = self.session.run(["embedding"], {"face": self._preprocess(face)})[0][0]
        return out / np.linalg.norm(out)                 # length = 1