from .camera import LatestFrame
from .models import load_model, FaceRecognizer
from .load_embs import load_student_images, build_embeddings
from .matching import cosine_similarity, find_best_match
from .unknown import UnknownManager
import onnxruntime

onnxruntime.preload_dlls(directory="")  # load CUDA libraries for the GPU
__all__ = [
    "LatestFrame",
    "load_model", 
    "FaceRecognizer", 
    "load_student_images", 
    "build_embeddings", 
    "cosine_similarity", 
    "find_best_match", 
    "UnknownManager",     
]