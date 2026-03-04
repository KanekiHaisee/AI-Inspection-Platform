from PySide6.QtWidgets import QDialog, QFormLayout, QLineEdit, QPushButton, QMessageBox, QCheckBox
from PySide6.QtCore import Qt
import requests
import json
import os

class Translator:
    def __init__(self, lang="en"):
        self.lang = lang
        self.translations = {}
        self.load_translations()

    def load_translations(self):
        path = f"./frontend/translations/{self.lang}.json"
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                self.translations = json.load(f)

    def tr(self, key):
        return self.translations.get(key, key)

    def set_language(self, lang):
        self.lang = lang
        self.load_translations()

translator = Translator()

class RegisterDialog(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(translator.tr("register_title"))
        self.setFixedSize(350, 250)
        layout = QFormLayout()
        self.username_edit = QLineEdit()
        self.password_edit = QLineEdit()
        self.password_edit.setEchoMode(QLineEdit.Password)
        self.confirm_password_edit = QLineEdit()
        self.confirm_password_edit.setEchoMode(QLineEdit.Password)
        self.show_password_checkbox = QCheckBox(translator.tr("show_password"))
        self.show_password_checkbox.stateChanged.connect(self.toggle_password_visibility)
        self.register_button = QPushButton(translator.tr("register_button"))
        layout.addRow(translator.tr("username"), self.username_edit)
        layout.addRow(translator.tr("password"), self.password_edit)
        layout.addRow(translator.tr("confirm_password"), self.confirm_password_edit)
        layout.addRow(self.show_password_checkbox)
        layout.addRow(self.register_button)
        self.setLayout(layout)
        self.register_button.clicked.connect(self.register)

    def toggle_password_visibility(self, state):
        # Fixed: Ensure both fields toggle based on checkbox state
        if self.show_password_checkbox.isChecked():
            self.password_edit.setEchoMode(QLineEdit.Normal)
            self.confirm_password_edit.setEchoMode(QLineEdit.Normal)
        else:
            self.password_edit.setEchoMode(QLineEdit.Password)
            self.confirm_password_edit.setEchoMode(QLineEdit.Password)

    def register(self):
        username = self.username_edit.text()
        password = self.password_edit.text()
        confirm_password = self.confirm_password_edit.text()
        if not username or not password or not confirm_password:
            QMessageBox.warning(self, translator.tr("error_title"), translator.tr("empty_fields_error"))
            return
        if password != confirm_password:
            QMessageBox.warning(self, translator.tr("error_title"), translator.tr("password_mismatch"))
            return
        try:
            response = requests.post("http://127.0.0.1:8000/register", json={"username": username, "password": password})
            if response.status_code == 200:
                QMessageBox.information(self, translator.tr("info_title"), translator.tr("register_success"))
                self.accept()
            else:
                error_detail = response.json().get("detail", translator.tr("register_error"))
                QMessageBox.warning(self, translator.tr("error_title"), error_detail)
        except Exception as e:
            QMessageBox.warning(self, translator.tr("error_title"), f"{translator.tr('connection_error')}: {str(e)}")