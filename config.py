"""
Configuration settings for the background removal service
"""

import os
from pathlib import Path
from typing import List


class Settings:
    """Application settings"""
    
    # Server settings
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", "8000"))
    DEBUG: bool = os.getenv("DEBUG", "False").lower() == "true"
    
    # CORS settings
    ALLOWED_ORIGINS: List[str] = os.getenv(
        "ALLOWED_ORIGINS",
        "*"
    ).split(",")
    
    # Rembg model settings
    # Available models: u2net, u2netp, u2net_human_seg, u2net_cloth_seg, silueta
    # u2net: Best quality (default)
    # u2netp: Faster but lower quality
    # u2net_human_seg: Optimized for people
    REMBG_MODEL: str = os.getenv("REMBG_MODEL", "u2net")
    
    # File upload settings
    MAX_FILE_SIZE_MB: int = int(os.getenv("MAX_FILE_SIZE_MB", "10"))
    MAX_FILE_SIZE_BYTES: int = MAX_FILE_SIZE_MB * 1024 * 1024
    
    # Supported image formats
    SUPPORTED_FORMATS: List[str] = ["jpg", "jpeg", "png", "webp", "bmp"]
    
    # Output settings
    DEFAULT_OUTPUT_FORMAT: str = "png"
    JPEG_QUALITY: int = 95
    
    # Batch processing settings
    BATCH_DEFAULT_WORKERS: int = int(os.getenv("BATCH_WORKERS", "4"))
    
    # Paths
    BASE_DIR: Path = Path(__file__).parent
    TEMP_DIR: Path = BASE_DIR / "temp"
    OUTPUT_DIR: Path = BASE_DIR / "output"
    
    def __init__(self):
        """Create necessary directories"""
        self.TEMP_DIR.mkdir(exist_ok=True)
        self.OUTPUT_DIR.mkdir(exist_ok=True)


# Create global settings instance
settings = Settings()
