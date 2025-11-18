"""
Background Removal Service with FastAPI
Similar to remove.bg functionality
"""

from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.responses import StreamingResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from rembg import remove, new_session
from PIL import Image
import io
import logging
from typing import Optional
from pathlib import Path

# Import utility functions
from utils import (
    apply_color_background,
    apply_image_background,
    apply_color_background_with_shadow,
    apply_image_background_with_shadow,
    validate_image,
    get_image_format
)
from config import settings

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Background Removal Service",
    description="Remove backgrounds from images and apply new ones",
    version="1.0.0"
)

# Add CORS middleware for integration with other services
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize rembg session (loads model once at startup)
rembg_session = new_session(settings.REMBG_MODEL)


@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "service": "Background Removal Service",
        "status": "running",
        "model": settings.REMBG_MODEL
    }


@app.post("/remove-background")
async def remove_background_only(
    file: UploadFile = File(..., description="Image file to process"),
    output_format: str = Form("png", description="Output format: png, jpg, or webp")
):
    """
    Remove background from image and return transparent PNG
    
    Args:
        file: Image file (JPEG, PNG, WebP)
        output_format: Output format (png, jpg, webp)
    
    Returns:
        Image with transparent background
    """
    try:
        # Validate image
        image_data = await file.read()
        if not validate_image(image_data):
            raise HTTPException(status_code=400, detail="Invalid image file")
        
        # Open image
        input_image = Image.open(io.BytesIO(image_data))
        logger.info(f"Processing image: {file.filename}, size: {input_image.size}")
        
        # Remove background
        output_image = remove(input_image, session=rembg_session)
        
        # Prepare response
        img_byte_arr = io.BytesIO()
        output_format = get_image_format(output_format)
        
        if output_format == "JPEG":
            # JPEG doesn't support transparency, convert to white background
            rgb_image = Image.new("RGB", output_image.size, (255, 255, 255))
            rgb_image.paste(output_image, mask=output_image.split()[3] if output_image.mode == 'RGBA' else None)
            rgb_image.save(img_byte_arr, format='JPEG', quality=95)
        else:
            output_image.save(img_byte_arr, format=output_format)
        
        img_byte_arr.seek(0)
        
        logger.info(f"Successfully processed: {file.filename}")
        return StreamingResponse(
            img_byte_arr,
            media_type=f"image/{output_format.lower()}"
        )
        
    except Exception as e:
        logger.error(f"Error processing image: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error processing image: {str(e)}")


@app.post("/remove-and-replace")
async def remove_and_replace_background(
    file: UploadFile = File(..., description="Image file to process"),
    background_color: Optional[str] = Form(None, description="Hex color code (e.g., #FFFFFF)"),
    background_image: Optional[UploadFile] = File(None, description="Background image file"),
    output_format: str = Form("png", description="Output format: png, jpg, or webp"),
    add_shadow: bool = Form(False, description="Add shadow effect"),
    shadow_blur: int = Form(15, description="Shadow blur radius (1-50)"),
    shadow_opacity: int = Form(128, description="Shadow opacity (0-255)")
):
    """
    Remove background and apply new background (color or image) with optional shadow
    
    Args:
        file: Image file to process
        background_color: Hex color code (e.g., #FF0000 for red)
        background_image: Background image file (optional)
        output_format: Output format
        add_shadow: Add realistic shadow effect (great for vehicles!)
        shadow_blur: Shadow blur radius (default: 15)
        shadow_opacity: Shadow opacity 0-255 (default: 128)
    
    Returns:
        Image with new background and optional shadow
    """
    try:
        # Validate input
        if not background_color and not background_image:
            raise HTTPException(
                status_code=400,
                detail="Either background_color or background_image must be provided"
            )
        
        # Read and validate main image
        image_data = await file.read()
        if not validate_image(image_data):
            raise HTTPException(status_code=400, detail="Invalid image file")
        
        # Open image
        input_image = Image.open(io.BytesIO(image_data))
        logger.info(f"Processing image: {file.filename}, size: {input_image.size}")
        
        # Remove background
        foreground = remove(input_image, session=rembg_session)
        
        # Apply new background
        if background_image:
            bg_data = await background_image.read()
            if not validate_image(bg_data):
                raise HTTPException(status_code=400, detail="Invalid background image file")
            
            if add_shadow:
                result = apply_image_background_with_shadow(
                    foreground, bg_data, 
                    add_shadow_effect=True,
                    shadow_blur=shadow_blur,
                    shadow_opacity=shadow_opacity
                )
            else:
                result = apply_image_background(foreground, bg_data)
        else:
            if add_shadow:
                result = apply_color_background_with_shadow(
                    foreground, background_color,
                    add_shadow_effect=True,
                    shadow_blur=shadow_blur,
                    shadow_opacity=shadow_opacity
                )
            else:
                result = apply_color_background(foreground, background_color)
        
        # Prepare response
        img_byte_arr = io.BytesIO()
        output_format = get_image_format(output_format)
        
        if output_format == "JPEG":
            # Convert RGBA to RGB for JPEG
            if result.mode == 'RGBA':
                rgb_image = Image.new("RGB", result.size, (255, 255, 255))
                rgb_image.paste(result, mask=result.split()[3])
                result = rgb_image
            result.save(img_byte_arr, format='JPEG', quality=95)
        else:
            result.save(img_byte_arr, format=output_format)
        
        img_byte_arr.seek(0)
        
        logger.info(f"Successfully processed with background: {file.filename}")
        return StreamingResponse(
            img_byte_arr,
            media_type=f"image/{output_format.lower()}"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing image: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error processing image: {str(e)}")


@app.post("/batch-info")
async def batch_info():
    """
    Information about batch processing capabilities
    """
    return {
        "message": "For batch processing, use the batch_process.py script",
        "usage": "python batch_process.py --input-dir ./images --output-dir ./output",
        "supported_formats": ["jpg", "jpeg", "png", "webp"],
        "max_file_size": f"{settings.MAX_FILE_SIZE_MB}MB"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG
    )
