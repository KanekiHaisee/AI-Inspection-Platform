import sys
import json
import os
from PySide6.QtWidgets import QApplication, QMainWindow, QWidget, QVBoxLayout, QLabel, QPushButton, QComboBox
from PySide6.QtCore import QTranslator, QLocale
from PySide6.QtGui import QFont
import subprocess
import requests
from frontend.ui.project_view import ProjectViewScreen
# Changed to absolute imports to avoid relative import issues
from frontend.ui.login import LoginScreen
from frontend.ui.dashboard import DashboardScreen
from frontend.ui.image_viewer import ImageViewerScreen
from frontend.ui.settings import SettingsScreen
# Add import
from frontend.camera.camera import CameraScreen

class FishGuardAIApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.translations = {}
        self.current_language = "en"
        self.backend_process = None
        self.token = None
        self.current_screen = None
        self.init_ui()
        self.load_translations()
        self.start_backend()
        self.show_login()

    def init_ui(self):
        self.setWindowTitle("FishGuard AI")
        self.setGeometry(100, 100, 800, 600)
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.layout = QVBoxLayout(self.central_widget)

    def load_translations(self):
        translations_dir = os.path.join(os.path.dirname(__file__), "translations")
        for lang in ["en", "ja"]:
            path = os.path.join(translations_dir, f"{lang}.json")
            if os.path.exists(path):
                with open(path, "r", encoding="utf-8") as f:
                    self.translations[lang] = json.load(f)

    def translate(self, key):
        return self.translations.get(self.current_language, {}).get(key, key)

    def change_language(self, lang):
        self.current_language = lang
        if self.current_screen:
            self.current_screen.update_ui()

    def start_backend(self):
        try:
            response = requests.get("http://127.0.0.1:8000/docs", timeout=2)
            if response.status_code != 200:
                raise Exception("Backend not responding")
        except:
            backend_path = os.path.join(os.path.dirname(__file__), "..", "backend", "main.py")
            self.backend_process = subprocess.Popen([sys.executable, "-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", "8000"])

    def show_login(self):
        self.clear_layout()
        self.current_screen = LoginScreen(self)
        self.layout.addWidget(self.current_screen)

    def show_dashboard(self):
        self.clear_layout()
        self.current_screen = DashboardScreen(self)
        self.layout.addWidget(self.current_screen)

    def clear_layout(self):
        while self.layout.count():
            child = self.layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

    def closeEvent(self, event):
        if self.backend_process:
            self.backend_process.terminate()
        event.accept()
    def show_project_view(self, project_id=None):
        self.clear_layout()
        self.current_screen = ProjectViewScreen(self, project_id)
        self.layout.addWidget(self.current_screen)
    def show_camera(self, project_id):
        self.clear_layout()
        self.current_screen = CameraScreen(self, project_id)
        self.layout.addWidget(self.current_screen)
    def show_image_viewer(self, project_id):
        self.clear_layout()
        self.current_screen = ImageViewerScreen(self, project_id)
        self.layout.addWidget(self.current_screen)

    def show_settings(self):
        self.clear_layout()
        self.current_screen = SettingsScreen(self)
        self.layout.addWidget(self.current_screen)
if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = FishGuardAIApp()
    window.show()
    sys.exit(app.exec())