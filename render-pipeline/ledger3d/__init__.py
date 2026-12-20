"""ledger3d - software-3D upgrade layer for The Private Ledger pipeline.

Free libraries only (Pillow + numpy + ffmpeg); runs on Kaggle CPU.
"""
from .camera3d import Cam3D, punch_window  # noqa: F401
from .stage3d import room_frame  # noqa: F401
