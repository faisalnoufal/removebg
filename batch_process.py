"""
Batch processing script for removing backgrounds from multiple images
Useful for processing images locally once a day or on-demand

Usage:
    python batch_process.py --input-dir ./images --output-dir ./output
    python batch_process.py --input-dir ./images --output-dir ./output --background-color "#FFFFFF"
    python batch_process.py --input-dir ./images --output-dir ./output --background-image bg.jpg
"""

import argparse
import logging
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Optional
import sys

from rembg import remove, new_session
from PIL import Image
from tqdm import tqdm

from config import settings
from utils import (
    apply_color_background, 
    apply_image_background, 
    apply_color_background_with_shadow,
    apply_image_background_with_shadow,
    add_shadow,
    get_image_format
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class BatchProcessor:
    """Batch image processor for background removal"""
    
    def __init__(
        self,
        input_dir: Path,
        output_dir: Path,
        background_color: Optional[str] = None,
        background_image_path: Optional[Path] = None,
        output_format: str = "png",
        workers: int = 4,
        add_shadow: bool = False,
        shadow_blur: int = 15,
        shadow_opacity: int = 128
    ):
        self.input_dir = Path(input_dir)
        self.output_dir = Path(output_dir)
        self.background_color = background_color
        self.background_image_path = Path(background_image_path) if background_image_path else None
        self.output_format = output_format
        self.workers = workers
        self.add_shadow = add_shadow
        self.shadow_blur = shadow_blur
        self.shadow_opacity = shadow_opacity
        
        # Validate paths
        if not self.input_dir.exists():
            raise ValueError(f"Input directory does not exist: {self.input_dir}")
        
        # Create output directory
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize rembg session
        logger.info(f"Loading model: {settings.REMBG_MODEL}")
        self.session = new_session(settings.REMBG_MODEL)
        
        # Load background image if provided
        self.background_image = None
        if self.background_image_path:
            if not self.background_image_path.exists():
                raise ValueError(f"Background image not found: {self.background_image_path}")
            self.background_image = Image.open(self.background_image_path)
            logger.info(f"Loaded background image: {self.background_image_path}")
    
    def get_image_files(self):
        """Get all image files from input directory"""
        image_files = []
        for ext in settings.SUPPORTED_FORMATS:
            image_files.extend(self.input_dir.glob(f"*.{ext}"))
            image_files.extend(self.input_dir.glob(f"*.{ext.upper()}"))
        return sorted(set(image_files))
    
    def process_image(self, image_path: Path) -> dict:
        """
        Process a single image
        
        Args:
            image_path: Path to input image
        
        Returns:
            Result dictionary with status and details
        """
        try:
            # Open image
            input_image = Image.open(image_path)
            
            # Remove background
            output_image = remove(input_image, session=self.session)
            
            # Apply new background if specified
            if self.background_color:
                if self.add_shadow:
                    output_image = apply_color_background_with_shadow(
                        output_image, 
                        self.background_color,
                        add_shadow_effect=True,
                        shadow_blur=self.shadow_blur,
                        shadow_opacity=self.shadow_opacity
                    )
                else:
                    output_image = apply_color_background(output_image, self.background_color)
            elif self.background_image:
                # Resize background to match foreground
                bg_resized = self.background_image.resize(output_image.size, Image.Resampling.LANCZOS)
                if bg_resized.mode != 'RGB':
                    bg_resized = bg_resized.convert('RGB')
                if output_image.mode != 'RGBA':
                    output_image = output_image.convert('RGBA')
                    
                if self.add_shadow:
                    # Add shadow to foreground first
                    from utils import add_shadow as add_shadow_func
                    output_image = add_shadow_func(
                        output_image,
                        shadow_blur=self.shadow_blur,
                        shadow_opacity=self.shadow_opacity
                    )
                    
                bg_resized.paste(output_image, (0, 0), output_image)
                output_image = bg_resized
            elif self.add_shadow:
                # Just add shadow without background
                from utils import add_shadow as add_shadow_func
                output_image = add_shadow_func(
                    output_image,
                    shadow_blur=self.shadow_blur,
                    shadow_opacity=self.shadow_opacity
                )
            
            # Generate output filename
            output_filename = f"{image_path.stem}_processed.{self.output_format}"
            output_path = self.output_dir / output_filename
            
            # Save output
            if self.output_format.lower() in ['jpg', 'jpeg']:
                # Convert to RGB for JPEG
                if output_image.mode == 'RGBA':
                    rgb_image = Image.new('RGB', output_image.size, (255, 255, 255))
                    rgb_image.paste(output_image, mask=output_image.split()[3])
                    output_image = rgb_image
                output_image.save(output_path, 'JPEG', quality=settings.JPEG_QUALITY)
            else:
                output_image.save(output_path, get_image_format(self.output_format))
            
            return {
                'status': 'success',
                'input': str(image_path),
                'output': str(output_path)
            }
            
        except Exception as e:
            logger.error(f"Error processing {image_path}: {str(e)}")
            return {
                'status': 'error',
                'input': str(image_path),
                'error': str(e)
            }
    
    def process_all(self):
        """Process all images in the input directory"""
        image_files = self.get_image_files()
        
        if not image_files:
            logger.warning(f"No images found in {self.input_dir}")
            return
        
        logger.info(f"Found {len(image_files)} images to process")
        logger.info(f"Using {self.workers} workers")
        
        results = {'success': 0, 'error': 0}
        
        # Process images with progress bar
        with ThreadPoolExecutor(max_workers=self.workers) as executor:
            futures = {executor.submit(self.process_image, img): img for img in image_files}
            
            with tqdm(total=len(image_files), desc="Processing images") as pbar:
                for future in as_completed(futures):
                    result = future.result()
                    if result['status'] == 'success':
                        results['success'] += 1
                    else:
                        results['error'] += 1
                    pbar.update(1)
        
        # Print summary
        logger.info("=" * 50)
        logger.info("Processing complete!")
        logger.info(f"Total images: {len(image_files)}")
        logger.info(f"Successful: {results['success']}")
        logger.info(f"Errors: {results['error']}")
        logger.info(f"Output directory: {self.output_dir}")
        logger.info("=" * 50)


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description="Batch process images to remove backgrounds",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Remove backgrounds only
  python batch_process.py --input-dir ./images --output-dir ./output
  
  # Remove backgrounds and apply white background
  python batch_process.py --input-dir ./images --output-dir ./output --background-color "#FFFFFF"
  
  # Remove backgrounds and apply custom image background
  python batch_process.py --input-dir ./images --output-dir ./output --background-image bg.jpg
  
  # Process with 8 workers (faster)
  python batch_process.py --input-dir ./images --output-dir ./output --workers 8
        """
    )
    
    parser.add_argument(
        '--input-dir',
        '-i',
        type=str,
        required=True,
        help='Input directory containing images'
    )
    
    parser.add_argument(
        '--output-dir',
        '-o',
        type=str,
        required=True,
        help='Output directory for processed images'
    )
    
    parser.add_argument(
        '--background-color',
        '-c',
        type=str,
        help='Hex color code for background (e.g., #FFFFFF)'
    )
    
    parser.add_argument(
        '--background-image',
        '-b',
        type=str,
        help='Path to background image'
    )
    
    parser.add_argument(
        '--output-format',
        '-f',
        type=str,
        default='png',
        choices=['png', 'jpg', 'jpeg', 'webp'],
        help='Output image format (default: png)'
    )
    
    parser.add_argument(
        '--workers',
        '-w',
        type=int,
        default=settings.BATCH_DEFAULT_WORKERS,
        help=f'Number of parallel workers (default: {settings.BATCH_DEFAULT_WORKERS})'
    )
    
    parser.add_argument(
        '--model',
        '-m',
        type=str,
        default='u2net',
        choices=['u2net', 'u2netp', 'u2net_human_seg', 'u2net_cloth_seg', 'silueta'],
        help='Rembg model to use (default: u2net)'
    )
    
    parser.add_argument(
        '--shadow',
        '-s',
        action='store_true',
        help='Add shadow effect to the removed background object'
    )
    
    parser.add_argument(
        '--shadow-blur',
        type=int,
        default=15,
        help='Shadow blur radius (default: 15)'
    )
    
    parser.add_argument(
        '--shadow-opacity',
        type=int,
        default=128,
        help='Shadow opacity 0-255 (default: 128)'
    )
    
    args = parser.parse_args()
    
    # Update model if specified
    if args.model:
        settings.REMBG_MODEL = args.model
    
    # Validate arguments
    if args.background_color and args.background_image:
        logger.error("Cannot specify both --background-color and --background-image")
        sys.exit(1)
    
    try:
        # Create processor and run
        processor = BatchProcessor(
            input_dir=args.input_dir,
            output_dir=args.output_dir,
            background_color=args.background_color,
            background_image_path=args.background_image,
            output_format=args.output_format,
            workers=args.workers,
            add_shadow=args.shadow,
            shadow_blur=args.shadow_blur,
            shadow_opacity=args.shadow_opacity
        )
        
        processor.process_all()
        
    except Exception as e:
        logger.error(f"Fatal error: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()
