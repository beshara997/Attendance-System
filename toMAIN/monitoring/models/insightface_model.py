from insightface.app import FaceAnalysis

from ..config import (
    FACE_MODEL_NAME,
    MODEL_ROOT,
    ALLOWED_MODULED,
    PROVIDERS,
    DET_SIZE,
)


def load_model():
    app = FaceAnalysis(
        name=FACE_MODEL_NAME,
        root=str(MODEL_ROOT),
        providers=PROVIDERS,
        allowed_modules=ALLOWED_MODULED,
    )

    app.prepare(
        ctx_id=0,
        det_size=DET_SIZE,
    )

    return app