"""
Input/output utilities for image processing and file handling.
"""

import os
import hashlib
import shutil
from pathlib import Path
from core.state import PantryState
from typing import List, Optional, Tuple
from PIL import Image, ImageEnhance, ImageFilter
import cv2
import numpy as np
from loguru import logger


class ImageProcessor:
    """
    Image processing utilities for food/ingredient recognition.
    """
    
    def __init__(self, max_size: int = 1024, quality: int = 85):
        self.max_size = max_size
        self.quality = quality
        self.supported_formats = os.getenv("SUPPORTED_FORMATS", "jpg,jpeg,png,webp").split(",")
    
    def validate_image(self, image_path: str) -> bool:
        """
        Validate if image file is supported and readable.
        
        Args:
            image_path: Path to image file
            
        Returns:
            True if image is valid
        """
        try:
            if not os.path.exists(image_path):
                return False
            
            # Check file extension
            ext = Path(image_path).suffix.lower().lstrip('.')
            if ext not in self.supported_formats:
                return False
            
            # Try to open image
            with Image.open(image_path) as img:
                img.verify()
            
            return True
        
        except Exception as e:
            logger.warning(f"Image validation failed for {image_path}: {e}")
            return False
    
    def preprocess_image(self, image_path: str, output_path: str = None) -> str:
        """
        Preprocess image for better recognition results.
        
        Args:
            image_path: Input image path
            output_path: Output path (optional, will generate if not provided)
            
        Returns:
            Path to processed image
        """
        try:
            if not self.validate_image(image_path):
                raise ValueError(f"Invalid image: {image_path}")
            
            # Generate output path if not provided
            if output_path is None:
                input_path = Path(image_path)
                output_path = input_path.parent / f"{input_path.stem}_processed{input_path.suffix}"
            
            with Image.open(image_path) as img:
                # Convert to RGB if necessary
                if img.mode != 'RGB':
                    img = img.convert('RGB')
                
                # Resize if too large
                if max(img.size) > self.max_size:
                    img.thumbnail((self.max_size, self.max_size), Image.Resampling.LANCZOS)
                    logger.debug(f"Resized image from {Image.open(image_path).size} to {img.size}")
                
                # Enhance image for better recognition
                img = self._enhance_image(img)
                
                # Save processed image
                img.save(output_path, format='JPEG', quality=self.quality, optimize=True)
                
                logger.debug(f"Processed image saved to: {output_path}")
                return str(output_path)
        
        except Exception as e:
            logger.error(f"Image preprocessing failed: {e}")
            raise
    
    def _enhance_image(self, img: Image.Image) -> Image.Image:
        """
        Apply image enhancements for better recognition.
        
        Args:
            img: PIL Image object
            
        Returns:
            Enhanced PIL Image
        """
        # Enhance contrast slightly
        enhancer = ImageEnhance.Contrast(img)
        img = enhancer.enhance(1.1)
        
        # Enhance sharpness slightly
        enhancer = ImageEnhance.Sharpness(img)
        img = enhancer.enhance(1.1)
        
        # Apply slight noise reduction
        img = img.filter(ImageFilter.MedianFilter(size=3))
        
        return img
    
    def extract_regions(self, image_path: str) -> List[str]:
        """
        Extract distinct regions from image that might contain different ingredients.
        
        Args:
            image_path: Path to image file
            
        Returns:
            List of paths to extracted region images
        """
        try:
            # Load image with OpenCV
            img = cv2.imread(image_path)
            if img is None:
                raise ValueError(f"Could not load image: {image_path}")
            
            # Convert to RGB
            img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            
            # Simple region extraction based on contours
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            
            # Apply Gaussian blur to reduce noise
            blurred = cv2.GaussianBlur(gray, (5, 5), 0)
            
            # Apply threshold to get binary image
            _, thresh = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            
            # Find contours
            contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            # Filter contours by area
            min_area = (img.shape[0] * img.shape[1]) * 0.01  # At least 1% of image
            large_contours = [c for c in contours if cv2.contourArea(c) > min_area]
            
            # Extract regions
            region_paths = []
            input_path = Path(image_path)
            
            for i, contour in enumerate(large_contours[:5]):  # Limit to 5 regions
                # Get bounding rectangle
                x, y, w, h = cv2.boundingRect(contour)
                
                # Add some padding
                padding = 10
                x = max(0, x - padding)
                y = max(0, y - padding)
                w = min(img.shape[1] - x, w + 2 * padding)
                h = min(img.shape[0] - y, h + 2 * padding)
                
                # Extract region
                region = img_rgb[y:y+h, x:x+w]
                
                # Save region
                region_path = input_path.parent / f"{input_path.stem}_region_{i}{input_path.suffix}"
                region_pil = Image.fromarray(region)
                region_pil.save(region_path, format='JPEG', quality=self.quality)
                
                region_paths.append(str(region_path))
            
            logger.debug(f"Extracted {len(region_paths)} regions from {image_path}")
            return region_paths
        
        except Exception as e:
            logger.error(f"Region extraction failed: {e}")
            # Return original image if extraction fails
            return [image_path]


class FileManager:
    """
    File management utilities for the application.
    """
    
    def __init__(self, data_dir: str = "./data"):
        self.data_dir = Path(data_dir)
        self.uploads_dir = self.data_dir / "uploads"
        self.processed_dir = self.data_dir / "processed"
        
        # Ensure directories exist
        self.uploads_dir.mkdir(parents=True, exist_ok=True)
        self.processed_dir.mkdir(parents=True, exist_ok=True)
    
    def save_uploaded_file(self, file_data: bytes, filename: str, session_id: str) -> str:
        """
        Save uploaded file to session directory.
        
        Args:
            file_data: File content as bytes
            filename: Original filename
            session_id: Session identifier
            
        Returns:
            Path to saved file
        """
        try:
            # Create session directory
            session_dir = self.uploads_dir / session_id
            session_dir.mkdir(exist_ok=True)
            
            # Generate safe filename
            safe_filename = self._sanitize_filename(filename)
            file_path = session_dir / safe_filename
            
            # Save file
            with open(file_path, 'wb') as f:
                f.write(file_data)
            
            logger.info(f"Saved uploaded file: {file_path}")
            return str(file_path)
        
        except Exception as e:
            logger.error(f"Failed to save uploaded file: {e}")
            raise
    
    def get_file_hash(self, file_path: str) -> str:
        """
        Generate hash for file content (for caching).
        
        Args:
            file_path: Path to file
            
        Returns:
            SHA256 hash of file content
        """
        try:
            hasher = hashlib.sha256()
            with open(file_path, 'rb') as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hasher.update(chunk)
            return hasher.hexdigest()
        
        except Exception as e:
            logger.error(f"Failed to generate file hash: {e}")
            raise
    
    def cleanup_session_files(self, session_id: str, keep_original: bool = True) -> bool:
        """
        Clean up temporary files for a session.
        
        Args:
            session_id: Session identifier
            keep_original: Whether to keep original uploaded files
            
        Returns:
            True if cleanup successful
        """
        try:
            session_dir = self.uploads_dir / session_id
            
            if not session_dir.exists():
                return True
            
            # Remove processed files
            for file_path in session_dir.glob("*_processed.*"):
                file_path.unlink()
            
            for file_path in session_dir.glob("*_region_*.*"):
                file_path.unlink()
            
            # Remove original files if requested
            if not keep_original:
                shutil.rmtree(session_dir)
            
            logger.info(f"Cleaned up session files for: {session_id}")
            return True
        
        except Exception as e:
            logger.error(f"Failed to cleanup session files: {e}")
            return False
    
    def _sanitize_filename(self, filename: str) -> str:
        """
        Sanitize filename for safe storage.
        
        Args:
            filename: Original filename
            
        Returns:
            Sanitized filename
        """
        # Remove path components
        filename = os.path.basename(filename)
        
        # Replace unsafe characters
        unsafe_chars = '<>:"/\\|?*'
        for char in unsafe_chars:
            filename = filename.replace(char, '_')
        
        # Limit length
        if len(filename) > 255:
            name, ext = os.path.splitext(filename)
            filename = name[:255-len(ext)] + ext
        
        return filename
    
    def get_session_files(self, session_id: str) -> List[str]:
        """
        Get list of files for a session.
        
        Args:
            session_id: Session identifier
            
        Returns:
            List of file paths
        """
        try:
            session_dir = self.uploads_dir / session_id
            
            if not session_dir.exists():
                return []
            
            files = []
            for file_path in session_dir.iterdir():
                if file_path.is_file() and not file_path.name.startswith('.'):
                    files.append(str(file_path))
            
            return sorted(files)
        
        except Exception as e:
            logger.error(f"Failed to get session files: {e}")
            return []


# Global instances
image_processor = ImageProcessor()
file_manager = FileManager()


__all__ = ['ImageProcessor', 'FileManager', 'image_processor', 'file_manager']
