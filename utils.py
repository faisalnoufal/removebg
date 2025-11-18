"""
Utility functions for image processing
"""

from PIL import Image, ImageFilter, ImageDraw
import io
from typing import Union, Tuple


def validate_image(image_data: bytes) -> bool:
    """
    Validate if the data is a valid image
    
    Args:
        image_data: Image data in bytes
    
    Returns:
        True if valid image, False otherwise
    """
    try:
        img = Image.open(io.BytesIO(image_data))
        img.verify()
        return True
    except Exception:
        return False


def get_image_format(format_str: str) -> str:
    """
    Normalize image format string
    
    Args:
        format_str: Format string (png, jpg, jpeg, webp)
    
    Returns:
        Normalized format string
    """
    format_map = {
        'jpg': 'JPEG',
        'jpeg': 'JPEG',
        'png': 'PNG',
        'webp': 'WEBP'
    }
    return format_map.get(format_str.lower(), 'PNG')


def apply_color_background(foreground: Image.Image, color: str) -> Image.Image:
    """
    Apply a solid color background to an image with transparency
    
    Args:
        foreground: Image with transparency (RGBA)
        color: Hex color code (e.g., '#FFFFFF' or 'FFFFFF')
    
    Returns:
        Image with colored background
    """
    # Remove '#' if present
    color = color.lstrip('#')
    
    # Convert hex to RGB
    try:
        if len(color) == 6:
            color_rgb = tuple(int(color[i:i+2], 16) for i in (0, 2, 4))
        elif len(color) == 3:
            color_rgb = tuple(int(c*2, 16) for c in color)
        else:
            raise ValueError("Invalid color format")
    except ValueError:
        # Default to white if invalid color
        color_rgb = (255, 255, 255)
    
    # Create background with the specified color
    background = Image.new('RGB', foreground.size, color_rgb)
    
    # Ensure foreground is in RGBA mode
    if foreground.mode != 'RGBA':
        foreground = foreground.convert('RGBA')
    
    # Paste foreground onto background using alpha channel as mask
    background.paste(foreground, (0, 0), foreground)
    
    return background


def apply_image_background(foreground: Image.Image, background_data: bytes) -> Image.Image:
    """
    Apply an image as background
    
    Args:
        foreground: Image with transparency (RGBA)
        background_data: Background image data in bytes
    
    Returns:
        Composite image
    """
    # Open background image
    background = Image.open(io.BytesIO(background_data))
    
    # Convert background to RGB if necessary
    if background.mode != 'RGB':
        background = background.convert('RGB')
    
    # Resize background to match foreground size
    if background.size != foreground.size:
        background = background.resize(foreground.size, Image.Resampling.LANCZOS)
    
    # Ensure foreground is in RGBA mode
    if foreground.mode != 'RGBA':
        foreground = foreground.convert('RGBA')
    
    # Paste foreground onto background using alpha channel as mask
    background.paste(foreground, (0, 0), foreground)
    
    return background


def resize_image(image: Image.Image, max_size: int = 2048) -> Image.Image:
    """
    Resize image if it exceeds max_size while maintaining aspect ratio
    
    Args:
        image: Input image
        max_size: Maximum dimension size
    
    Returns:
        Resized image
    """
    if max(image.size) > max_size:
        image.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
    return image


def convert_to_rgb(image: Image.Image) -> Image.Image:
    """
    Convert image to RGB mode
    
    Args:
        image: Input image
    
    Returns:
        RGB image
    """
    if image.mode == 'RGBA':
        # Create white background
        rgb_image = Image.new('RGB', image.size, (255, 255, 255))
        rgb_image.paste(image, mask=image.split()[3])
        return rgb_image
    elif image.mode != 'RGB':
        return image.convert('RGB')
    return image


def add_shadow(
    foreground: Image.Image,
    shadow_blur: int = 15,
    shadow_opacity: int = 128,
    shadow_offset: Tuple[int, int] = (0, 10),
    shadow_scale: float = 0.9
) -> Image.Image:
    """
    Add a realistic shadow effect to an image with transparency
    
    Args:
        foreground: Image with transparency (RGBA)
        shadow_blur: Blur radius for the shadow (default: 15)
        shadow_opacity: Shadow opacity 0-255 (default: 128, semi-transparent)
        shadow_offset: (x, y) offset for shadow position (default: (0, 10))
        shadow_scale: Scale factor for shadow size (default: 0.9)
    
    Returns:
        Image with shadow effect
    """
    # Ensure image is in RGBA mode
    if foreground.mode != 'RGBA':
        foreground = foreground.convert('RGBA')
    
    # Create a new image with extra space for shadow
    width, height = foreground.size
    shadow_image = Image.new('RGBA', (width, height), (0, 0, 0, 0))
    
    # Extract the alpha channel to create shadow
    alpha = foreground.split()[3]
    
    # Create shadow layer
    shadow = Image.new('RGBA', (width, height), (0, 0, 0, 0))
    
    # Scale the shadow (make it slightly smaller for perspective)
    if shadow_scale != 1.0:
        shadow_width = int(width * shadow_scale)
        shadow_height = int(height * shadow_scale)
        scaled_alpha = alpha.resize((shadow_width, shadow_height), Image.Resampling.LANCZOS)
        
        # Center the scaled shadow
        x_offset = (width - shadow_width) // 2
        y_offset = height - shadow_height
        
        # Create a temporary image for the scaled shadow
        temp_shadow = Image.new('L', (width, height), 0)
        temp_shadow.paste(scaled_alpha, (x_offset, y_offset))
        alpha = temp_shadow
    
    # Create black shadow with the alpha mask
    shadow_color = Image.new('RGBA', (width, height), (0, 0, 0, shadow_opacity))
    shadow.paste(shadow_color, (0, 0), alpha)
    
    # Apply blur to the shadow
    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=shadow_blur))
    
    # Apply offset
    offset_x, offset_y = shadow_offset
    if offset_x != 0 or offset_y != 0:
        offset_shadow = Image.new('RGBA', (width, height), (0, 0, 0, 0))
        offset_shadow.paste(shadow, (offset_x, offset_y))
        shadow = offset_shadow
    
    # Composite: shadow first, then foreground
    result = Image.new('RGBA', (width, height), (0, 0, 0, 0))
    result.paste(shadow, (0, 0), shadow)
    result.paste(foreground, (0, 0), foreground)
    
    return result


def apply_color_background_with_shadow(
    foreground: Image.Image,
    color: str,
    add_shadow_effect: bool = True,
    shadow_blur: int = 15,
    shadow_opacity: int = 128
) -> Image.Image:
    """
    Apply a solid color background with optional shadow effect
    
    Args:
        foreground: Image with transparency (RGBA)
        color: Hex color code (e.g., '#FFFFFF' or 'FFFFFF')
        add_shadow_effect: Whether to add shadow (default: True)
        shadow_blur: Shadow blur radius (default: 15)
        shadow_opacity: Shadow opacity 0-255 (default: 128)
    
    Returns:
        Image with colored background and optional shadow
    """
    # Add shadow if requested
    if add_shadow_effect:
        foreground = add_shadow(foreground, shadow_blur=shadow_blur, shadow_opacity=shadow_opacity)
    
    # Remove '#' if present
    color = color.lstrip('#')
    
    # Convert hex to RGB
    try:
        if len(color) == 6:
            color_rgb = tuple(int(color[i:i+2], 16) for i in (0, 2, 4))
        elif len(color) == 3:
            color_rgb = tuple(int(c*2, 16) for c in color)
        else:
            raise ValueError("Invalid color format")
    except ValueError:
        # Default to white if invalid color
        color_rgb = (255, 255, 255)
    
    # Create background with the specified color
    background = Image.new('RGB', foreground.size, color_rgb)
    
    # Ensure foreground is in RGBA mode
    if foreground.mode != 'RGBA':
        foreground = foreground.convert('RGBA')
    
    # Paste foreground onto background using alpha channel as mask
    background.paste(foreground, (0, 0), foreground)
    
    return background


def apply_image_background_with_shadow(
    foreground: Image.Image,
    background_data: bytes,
    add_shadow_effect: bool = True,
    shadow_blur: int = 15,
    shadow_opacity: int = 128
) -> Image.Image:
    """
    Apply an image as background with optional shadow effect
    
    Args:
        foreground: Image with transparency (RGBA)
        background_data: Background image data in bytes
        add_shadow_effect: Whether to add shadow (default: True)
        shadow_blur: Shadow blur radius (default: 15)
        shadow_opacity: Shadow opacity 0-255 (default: 128)
    
    Returns:
        Composite image with optional shadow
    """
    # Add shadow if requested
    if add_shadow_effect:
        foreground = add_shadow(foreground, shadow_blur=shadow_blur, shadow_opacity=shadow_opacity)
    
    # Open background image
    background = Image.open(io.BytesIO(background_data))
    
    # Convert background to RGB if necessary
    if background.mode != 'RGB':
        background = background.convert('RGB')
    
    # Resize background to match foreground size
    if background.size != foreground.size:
        background = background.resize(foreground.size, Image.Resampling.LANCZOS)
    
    # Ensure foreground is in RGBA mode
    if foreground.mode != 'RGBA':
        foreground = foreground.convert('RGBA')
    
    # Paste foreground onto background using alpha channel as mask
    background.paste(foreground, (0, 0), foreground)
    
    return background
