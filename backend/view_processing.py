"""
View Processing Module
Non-destructive image transformations for viewing purposes.
Does NOT modify original images.
"""

from PySide6.QtGui import QImage
from PySide6.QtCore import Qt, QSize
import os


class ViewSettings:
    """
    Stores view transformation settings.
    """
    # Predefined scale factors (as fraction of original)
    SCALE_OPTIONS = [
        (1.0, "1x (Original)"),
        (0.5, "1/2"),
        (0.25, "1/4"),
        (0.125, "1/8"),
        (1/16, "1/16"),
        (1/32, "1/32"),
        (1/64, "1/64"),
        (1/128, "1/128"),
    ]
    
    def __init__(self):
        self._scale_factor = 1.0
        self._grayscale_enabled = False
        self._apply_to_all = False
        
    @property
    def scale_factor(self) -> float:
        return self._scale_factor
    
    @scale_factor.setter
    def scale_factor(self, value: float):
        # Clamp to valid options
        valid_scales = [s[0] for s in self.SCALE_OPTIONS]
        if value not in valid_scales:
            # Find closest valid scale
            value = min(valid_scales, key=lambda x: abs(x - value))
        self._scale_factor = value
        
    @property
    def grayscale_enabled(self) -> bool:
        return self._grayscale_enabled
    
    @grayscale_enabled.setter
    def grayscale_enabled(self, value: bool):
        self._grayscale_enabled = value
        
    @property
    def apply_to_all(self) -> bool:
        return self._apply_to_all
    
    @apply_to_all.setter
    def apply_to_all(self, value: bool):
        self._apply_to_all = value
        
    def copy(self) -> 'ViewSettings':
        new_settings = ViewSettings()
        new_settings._scale_factor = self._scale_factor
        new_settings._grayscale_enabled = self._grayscale_enabled
        new_settings._apply_to_all = self._apply_to_all
        return new_settings
    
class ImageDocument:
    """
    Represents a single image with original and processed versions.
    """
    def __init__(self, image_path: str):
        if not os.path.exists(image_path):
            raise FileNotFoundError(f"Image not found: {image_path}")
            
        self._original_image = QImage(image_path)
        self._image_path = image_path
        self._filename = os.path.basename(image_path)
        self._processed_image = None
        self._annotations = []
        self._settings = ViewSettings()
        
    @property
    def original_image(self) -> QImage:
        return self._original_image
    
    @property
    def processed_image(self) -> QImage:
        return self._processed_image
    
    @property
    def image_path(self) -> str:
        return self._image_path
    
    @property
    def filename(self) -> str:
        return self._filename
    
    @property
    def annotations(self):
        return self._annotations
    
    @annotations.setter
    def annotations(self, value):
        self._annotations = value
        
    @property
    def settings(self) -> ViewSettings:
        return self._settings
    
    def update_processed_image(self):
        """Regenerate processed image based on current settings"""
        self._processed_image = process_view_image(
            self._original_image, 
            self._settings
        )
        
    def get_display_image(self) -> QImage:
        """Returns processed image, generating if needed"""
        if self._processed_image is None:
            self.update_processed_image()
        return self._processed_image


def process_view_image(original: QImage, settings: ViewSettings) -> QImage:
    """
    Generate processed view image from original.
    Never modifies the original image.
    """
    result = original.copy()
    
    # Apply resolution scaling
    if settings.scale_factor != 1.0:
        new_width = int(original.width() * settings.scale_factor)
        new_height = int(original.height() * settings.scale_factor)
        new_size = QSize(new_width, new_height)
        result = result.scaled(
            new_size, 
            Qt.KeepAspectRatio, 
            Qt.SmoothTransformation
        )
    
    # Apply grayscale
    if settings.grayscale_enabled:
        result = result.convertToFormat(QImage.Format_Grayscale8)
    
    return result


# Global settings for apply_to_all mode
_global_settings = ViewSettings()
_global_apply_to_all = False

def get_global_settings() -> ViewSettings:
    return _global_settings

def set_global_scale(scale: float):
    _global_settings.scale_factor = scale
    
def set_global_grayscale(enabled: bool):
    _global_settings.grayscale_enabled = enabled
    
def set_global_apply_to_all(enabled: bool):
    global _global_apply_to_all
    _global_apply_to_all = enabled

def is_global_apply_to_all() -> bool:
    return _global_apply_to_all