from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QLineEdit, QPushButton, QComboBox, QMessageBox
from PySide6.QtCore import Qt
import requests

class LoginScreen(QWidget):
    def __init__(self, parent_app):
        super().__init__()
        self.parent_app = parent_app
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)

        # Welcome message
        self.welcome_label = QLabel(self.parent_app.translate("welcome_message"))
        self.welcome_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.welcome_label)

        # Username field
        self.username_label = QLabel(self.parent_app.translate("username_label"))
        layout.addWidget(self.username_label)
        self.username_input = QLineEdit()
        layout.addWidget(self.username_input)

        # Password field
        self.password_label = QLabel(self.parent_app.translate("password_label"))
        layout.addWidget(self.password_label)
        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.Password)
        layout.addWidget(self.password_input)

        # Language dropdown
        self.language_combo = QComboBox()
        self.language_combo.addItems(["English", "日本語"])
        current_index = 0 if self.parent_app.current_language == "en" else 1
        self.language_combo.setCurrentIndex(current_index)
        self.language_combo.currentTextChanged.connect(self.change_language)
        layout.addWidget(self.language_combo)

        # Login button
        self.login_button = QPushButton(self.parent_app.translate("login_button"))
        self.login_button.clicked.connect(self.handle_login)
        layout.addWidget(self.login_button)

        # Added: Register button
        self.register_button = QPushButton(self.parent_app.translate("register_button"))
        self.register_button.clicked.connect(self.show_register)
        layout.addWidget(self.register_button)

    def change_language(self, text):
        lang = "en" if text == "English" else "ja"
        self.parent_app.change_language(lang)

    def handle_login(self):
        username = self.username_input.text()
        password = self.password_input.text()
        if not username or not password:
            QMessageBox.warning(self, self.parent_app.translate("error_title"), self.parent_app.translate("empty_fields_error"))
            return

        try:
            # Added: Debug print before request
            print("Sending:", {"username": username, "password": password})
            response = requests.post("http://127.0.0.1:8000/token", json={"username": username, "password": password}, timeout=5)
            # Added: Debug print after request
            print("Response:", response.status_code, response.text)
            if response.status_code == 200:
                self.parent_app.token = response.json()["access_token"]
                self.parent_app.show_dashboard()
            else:
                QMessageBox.warning(self, self.parent_app.translate("error_title"), self.parent_app.translate("login_error"))
        except requests.RequestException:
            QMessageBox.critical(self, self.parent_app.translate("error_title"), self.parent_app.translate("connection_error"))

    def show_register(self):
        from .register import RegisterDialog
        register_dialog = RegisterDialog()
        register_dialog.exec()

    def update_ui(self):
        # Re-translate all text using keys
        self.welcome_label.setText(self.parent_app.translate("welcome_message"))
        self.username_label.setText(self.parent_app.translate("username_label"))
        self.password_label.setText(self.parent_app.translate("password_label"))
        self.login_button.setText(self.parent_app.translate("login_button"))
        # Added: Update register button text
        self.register_button.setText(self.parent_app.translate("register_button"))
        