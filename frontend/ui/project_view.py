from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QTextEdit, QPushButton, QMessageBox
from PySide6.QtCore import Qt
import requests

class ProjectViewScreen(QWidget):
    def __init__(self, parent_app, project_id=None):
        super().__init__()
        self.parent_app = parent_app
        self.project_id = project_id  # None for new project, ID for existing
        self.project_data = {}
        self.init_ui()
        if self.project_id:
            self.load_project()

    def init_ui(self):
        layout = QVBoxLayout(self)

        # Title
        self.title_label = QLabel(self.parent_app.translate("project_view_title"))
        self.title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.title_label)

        # Project name
        self.name_label = QLabel(self.parent_app.translate("project_name_label"))
        layout.addWidget(self.name_label)
        self.name_input = QLineEdit()
        layout.addWidget(self.name_input)

        # Project description
        self.desc_label = QLabel(self.parent_app.translate("project_desc_label"))
        layout.addWidget(self.desc_label)
        self.desc_input = QTextEdit()
        layout.addWidget(self.desc_input)

        # Buttons
        button_layout = QHBoxLayout()
        self.save_button = QPushButton(self.parent_app.translate("save_button"))
        self.save_button.clicked.connect(self.save_project)
        button_layout.addWidget(self.save_button)
        self.cancel_button = QPushButton(self.parent_app.translate("cancel_button"))
        self.cancel_button.clicked.connect(self.cancel)
        button_layout.addWidget(self.cancel_button)
        if self.project_id:
            self.delete_button = QPushButton(self.parent_app.translate("delete_button"))
            self.delete_button.clicked.connect(self.delete_project)
            button_layout.addWidget(self.delete_button)
        layout.addLayout(button_layout)

    def load_project(self):
        try:
            headers = {"Authorization": f"Bearer {self.parent_app.token}"}
            response = requests.get(f"http://127.0.0.1:8000/projects/{self.project_id}", headers=headers, timeout=5)
            if response.status_code == 200:
                self.project_data = response.json()
                self.name_input.setText(self.project_data["name"])
                self.desc_input.setPlainText(self.project_data.get("description", ""))
            else:
                QMessageBox.warning(self, self.parent_app.translate("error_title"), self.parent_app.translate("load_project_error"))
        except requests.RequestException:
            QMessageBox.critical(self, self.parent_app.translate("error_title"), self.parent_app.translate("connection_error"))

    def save_project(self):
        name = self.name_input.text()
        description = self.desc_input.toPlainText()
        if not name:
            QMessageBox.warning(self, self.parent_app.translate("error_title"), self.parent_app.translate("name_required_error"))
            return

        data = {"name": name, "description": description}
        headers = {"Authorization": f"Bearer {self.parent_app.token}"}
        try:
            if self.project_id:
                # Update existing
                response = requests.put(f"http://127.0.0.1:8000/projects/{self.project_id}", json=data, headers=headers, timeout=5)
            else:
                # Create new
                response = requests.post("http://127.0.0.1:8000/projects/", json=data, headers=headers, timeout=5)
            if response.status_code in [200, 201]:
                QMessageBox.information(self, self.parent_app.translate("info_title"), self.parent_app.translate("save_success"))
                self.parent_app.show_dashboard()  # Return to dashboard
            else:
                QMessageBox.warning(self, self.parent_app.translate("error_title"), self.parent_app.translate("save_error"))
        except requests.RequestException:
            QMessageBox.critical(self, self.parent_app.translate("error_title"), self.parent_app.translate("connection_error"))

    def delete_project(self):
        reply = QMessageBox.question(self, self.parent_app.translate("confirm_title"), self.parent_app.translate("delete_confirm"), QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            headers = {"Authorization": f"Bearer {self.parent_app.token}"}
            try:
                response = requests.delete(f"http://127.0.0.1:8000/projects/{self.project_id}", headers=headers, timeout=5)
                if response.status_code == 200:
                    QMessageBox.information(self, self.parent_app.translate("info_title"), self.parent_app.translate("delete_success"))
                    self.parent_app.show_dashboard()  # Reload dashboard
                else:
                    QMessageBox.warning(self, self.parent_app.translate("error_title"), self.parent_app.translate("delete_error"))
            except requests.RequestException:
                QMessageBox.critical(self, self.parent_app.translate("error_title"), self.parent_app.translate("connection_error"))
    def cancel(self):
        self.parent_app.show_dashboard()

    def update_ui(self):
        # Re-translate all text using keys
        self.title_label.setText(self.parent_app.translate("project_view_title"))
        self.name_label.setText(self.parent_app.translate("project_name_label"))
        self.desc_label.setText(self.parent_app.translate("project_desc_label"))
        self.save_button.setText(self.parent_app.translate("save_button"))
        self.cancel_button.setText(self.parent_app.translate("cancel_button"))
        if self.project_id:
            self.delete_button.setText(self.parent_app.translate("delete_button"))