from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton, QComboBox, QMessageBox
from PySide6.QtCore import Qt
import requests

class SettingsScreen(QWidget):
    def __init__(self, parent_app):
        super().__init__()
        self.parent_app = parent_app
        self.settings = {}
        self.init_ui()
        self.load_settings()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)

        # Title
        self.title_label = QLabel(self.parent_app.translate("settings_title"))
        self.title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.title_label)

        # Language setting
        lang_label = QLabel(self.parent_app.translate("language_setting_label"))
        layout.addWidget(lang_label)
        self.language_combo = QComboBox()
        self.language_combo.addItems(["English", "日本語"])
        current_index = 0 if self.parent_app.current_language == "en" else 1
        self.language_combo.setCurrentIndex(current_index)
        self.language_combo.currentTextChanged.connect(self.change_language)
        layout.addWidget(self.language_combo)

        # Storage usage (placeholder)
        storage_label = QLabel(self.parent_app.translate("storage_usage_label"))
        layout.addWidget(storage_label)
        self.storage_info = QLabel("Calculating...")
        layout.addWidget(self.storage_info)

        # Cloud connection status (placeholder)
        cloud_label = QLabel(self.parent_app.translate("cloud_status_label"))
        layout.addWidget(cloud_label)
        self.cloud_status = QLabel(self.parent_app.translate("cloud_disconnected"))
        layout.addWidget(self.cloud_status)

        # Save button
        save_button = QPushButton(self.parent_app.translate("save_settings_button"))
        save_button.clicked.connect(self.save_settings)
        layout.addWidget(save_button)

        # Back button
        back_button = QPushButton(self.parent_app.translate("back_button"))
        back_button.clicked.connect(self.back_to_dashboard)
        layout.addWidget(back_button)

    def load_settings(self):
        # Load from backend (placeholder for now)
        try:
            headers = {"Authorization": f"Bearer {self.parent_app.token}"}
            response = requests.get("http://127.0.0.1:8000/settings/", headers=headers, timeout=5)  # Assuming a settings endpoint
            if response.status_code == 200:
                self.settings = response.json()
                # Update UI with loaded settings
            else:
                # Default settings
                pass
        except requests.RequestException:
            pass  # Use defaults

        # Update storage and cloud placeholders
        self.storage_info.setText("100 MB used")  # Placeholder
        self.cloud_status.setText(self.parent_app.translate("cloud_connected"))  # Placeholder

    def change_language(self, text):
        lang = "en" if text == "English" else "ja"
        self.parent_app.change_language(lang)

    def save_settings(self):
        # Save to backend (placeholder)
        QMessageBox.information(self, self.parent_app.translate("info_title"), self.parent_app.translate("settings_saved"))

    def back_to_dashboard(self):
        self.parent_app.show_dashboard()

    def update_ui(self):
        # Re-translate all text using keys
        self.title_label.setText(self.parent_app.translate("settings_title"))