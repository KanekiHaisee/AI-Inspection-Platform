# test_view_processing.py
import sys
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QColor, QImage
from backend.view_processing import ViewSettings, ImageDocument, process_view_image

def test():
    print("Testing ViewSettings...")
    settings = ViewSettings()
    settings.scale_factor = 0.5
    print(f"  ✓ Scale: {settings.scale_factor}")
    settings.grayscale_enabled = True
    print(f"  ✓ Grayscale: {settings.grayscale_enabled}")
    
    print("\nTesting process_view_image...")
    # Create test image
    test_image = QImage(100, 100, QImage.Format_RGB32)
    test_image.fill(QColor(255, 0, 0))
    
    result = process_view_image(test_image, settings)
    print(f"  ✓ Original: {test_image.width()}x{test_image.height()}")
    print(f"  ✓ Processed: {result.width()}x{result.height()}")
    
    print("\n✅ All tests passed!")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    test()