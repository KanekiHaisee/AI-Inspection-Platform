from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QListWidget, QComboBox, QMessageBox, QInputDialog, QFileDialog
from PySide6.QtCore import Qt
import requests
import os

class DashboardScreen(QWidget):
    def __init__(self, parent_app):
        super().__init__()
        self.parent_app = parent_app
        self.projects = []
        self.init_ui()
        self.load_projects()

    def init_ui(self):
        layout = QVBoxLayout(self)

        # Title
        self.title_label = QLabel(self.parent_app.translate("dashboard_title"))
        self.title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.title_label)

        # Top bar
        top_layout = QHBoxLayout()
        top_layout.addStretch()
        self.language_combo = QComboBox()
        self.language_combo.addItems(["English", "日本語"])
        current_index = 0 if self.parent_app.current_language == "en" else 1
        self.language_combo.setCurrentIndex(current_index)
        self.language_combo.currentTextChanged.connect(self.change_language)
        top_layout.addWidget(self.language_combo)
        self.settings_button = QPushButton(self.parent_app.translate("settings_button"))
        self.settings_button.clicked.connect(self.show_settings)
        top_layout.addWidget(self.settings_button)
        self.logout_button = QPushButton(self.parent_app.translate("logout"))
        top_layout.addWidget(self.logout_button)
        self.logout_button.clicked.connect(self.logout)
        layout.addLayout(top_layout)

        # Main content
        main_layout = QHBoxLayout()

        # Left panel
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setAlignment(Qt.AlignTop)
        self.create_project_btn = QPushButton(self.parent_app.translate("create_project_button"))
        self.create_project_btn.clicked.connect(self.create_project)
        left_layout.addWidget(self.create_project_btn)
        self.view_projects_btn = QPushButton(self.parent_app.translate("view_projects_button"))
        self.view_projects_btn.clicked.connect(self.load_projects)
        left_layout.addWidget(self.view_projects_btn)
        self.upload_images_btn = QPushButton(self.parent_app.translate("upload_images_button"))
        self.upload_images_btn.clicked.connect(self.upload_images)
        left_layout.addWidget(self.upload_images_btn)
        self.capture_camera_btn = QPushButton(self.parent_app.translate("capture_camera_button"))
        self.capture_camera_btn.clicked.connect(self.capture_camera)
        left_layout.addWidget(self.capture_camera_btn)
        self.view_images_btn = QPushButton(self.parent_app.translate("view_images_button"))
        self.view_images_btn.clicked.connect(self.view_images)
        left_layout.addWidget(self.view_images_btn)
        left_panel.setFixedWidth(240)
        main_layout.addWidget(left_panel)

        # Right panel
        self.right_panel = QWidget()
        self.right_layout = QVBoxLayout(self.right_panel)
        self.project_list = QListWidget()
        self.project_list.itemDoubleClicked.connect(self.open_project)
        self.right_layout.addWidget(self.project_list)
        main_layout.addWidget(self.right_panel)

        layout.addLayout(main_layout)

    def logout(self):
        # Fixed: Use self.hide() for QWidget, and assume parent_app handles login switch
        self.hide()
        if hasattr(self.parent_app, 'show_login'):
            self.parent_app.show_login()
        else:
            # Fallback: Assume parent_app has a login method
            self.parent_app.show_login_window()

    def change_language(self, text):
        lang = "en" if text == "English" else "ja"
        self.parent_app.change_language(lang)

    def load_projects(self):
        try:
            headers = {"Authorization": f"Bearer {self.parent_app.token}"}
            url = "http://127.0.0.1:8000/projects"
            print(f"Debug: Calling URL: {url}")
            print(f"Debug: Loading projects with token: {self.parent_app.token[:20]}...")
            response = requests.get(url, headers=headers, timeout=5)
            print(f"Debug: Response status: {response.status_code}, body: {response.text[:100]}")
            if response.status_code == 200:
                self.projects = response.json()
                self.project_list.clear()
                for i, project in enumerate(self.projects, start=1):  # Start numbering from 1
                    self.project_list.addItem(f"{i}. {project['name']}")
            else:
                QMessageBox.warning(self, self.parent_app.translate("error_title"), self.parent_app.translate("load_projects_error"))
        except requests.RequestException as e:
            print(f"Debug: Connection error: {e}")
            QMessageBox.critical(self, self.parent_app.translate("error_title"), self.parent_app.translate("connection_error"))

    def create_project(self):
        name, ok = QInputDialog.getText(self, "Create Project", "Enter project name:")
        if ok and name:
            try:
                headers = {"Authorization": f"Bearer {self.parent_app.token}"}
                response = requests.post("http://127.0.0.1:8000/projects", json={"name": name}, headers=headers, timeout=5)
                if response.status_code == 200:
                    QMessageBox.information(self, "Success", "Project created successfully")
                    self.load_projects()  # Refresh immediately
                else:
                    QMessageBox.warning(self, self.parent_app.translate("error_title"), "Failed to save project")
            except requests.RequestException:
                QMessageBox.critical(self, self.parent_app.translate("error_title"), self.parent_app.translate("connection_error"))

    def open_project(self, item):
        text = item.text()
        try:
            # Extract the number (e.g., "3. Name" -> 3)
            number = int(text.split('.')[0])
            project = self.projects[number - 1]  # 0-based index
            self.parent_app.show_project_view(project['id'])
        except (IndexError, ValueError):
            QMessageBox.warning(self, self.parent_app.translate("error_title"), self.parent_app.translate("invalid_project_error"))

    # In delete_project (assuming it's in project_view.py or similar)
    # After successful delete: self.parent_app.show_dashboard()  # This will reload projects
    def upload_images(self):
        selected_item = self.project_list.currentItem()
        if not selected_item:
            QMessageBox.warning(self, self.parent_app.translate("error_title"), self.parent_app.translate("select_project_error"))
            return
        text = selected_item.text()
        try:
            number = int(text.split('.')[0])
            project = self.projects[number - 1]
            project_id = project['id']
        except (IndexError, ValueError):
            QMessageBox.warning(self, self.parent_app.translate("error_title"), self.parent_app.translate("select_project_error"))
            return

        # Open file dialog for multiple image selection
        file_dialog = QFileDialog(self)
        file_dialog.setFileMode(QFileDialog.FileMode.ExistingFiles)
        file_dialog.setNameFilter("Images (*.png *.jpg *.jpeg *.bmp *.gif)")
        if file_dialog.exec():
            file_paths = file_dialog.selectedFiles()
            for file_path in file_paths:
                self.upload_single_image(file_path, project_id)

    def upload_single_image(self, file_path, project_id):
        try:
            headers = {"Authorization": f"Bearer {self.parent_app.token}"}
            with open(file_path, 'rb') as f:
                files = {'file': (os.path.basename(file_path), f, 'image/jpeg')}
                response = requests.post(f"http://127.0.0.1:8000/images/upload/{project_id}", headers=headers, files=files, timeout=10)  # Fixed endpoint
            if response.status_code == 200:
                QMessageBox.information(self, "Success", f"Uploaded {os.path.basename(file_path)} successfully")
            else:
                QMessageBox.warning(self, self.parent_app.translate("error_title"), f"Failed to upload {os.path.basename(file_path)}")
        except requests.RequestException:
            QMessageBox.critical(self, self.parent_app.translate("error_title"), self.parent_app.translate("connection_error"))
    def capture_camera(self):
        selected_item = self.project_list.currentItem()
        if not selected_item:
            QMessageBox.warning(self, self.parent_app.translate("error_title"), self.parent_app.translate("select_project_error"))
            return
        text = selected_item.text()
        try:
            number = int(text.split('.')[0])
            project = self.projects[number - 1]
            project_id = project['id']
            self.parent_app.show_camera(project_id)
        except (IndexError, ValueError):
            QMessageBox.warning(self, self.parent_app.translate("error_title"), self.parent_app.translate("select_project_error"))

    def view_images(self):
        selected_item = self.project_list.currentItem()
        if not selected_item:
            QMessageBox.warning(self, self.parent_app.translate("error_title"), self.parent_app.translate("select_project_error"))
            return
        text = selected_item.text()
        try:
            number = int(text.split('.')[0])
            project = self.projects[number - 1]
            project_id = project['id']
            self.parent_app.show_image_viewer(project_id)
        except (IndexError, ValueError):
            QMessageBox.warning(self, self.parent_app.translate("error_title"), self.parent_app.translate("select_project_error"))

    def open_project(self, item):
        selected_item = self.project_list.currentItem()
        if not selected_item:
            QMessageBox.warning(self, self.parent_app.translate("error_title"), self.parent_app.translate("select_project_error"))
            return
        text = selected_item.text()
        try:
            number = int(text.split('.')[0])
            project = self.projects[number - 1]
            self.parent_app.show_project_view(project['id'])
        except (IndexError, ValueError):
            QMessageBox.warning(self, self.parent_app.translate("error_title"), self.parent_app.translate("invalid_project_error"))
    def show_settings(self):
        self.parent_app.show_settings()

    def update_ui(self):
        # Re-translate all text using keys
        self.title_label.setText(self.parent_app.translate("dashboard_title"))
        self.settings_button.setText(self.parent_app.translate("settings_button"))
        self.create_project_btn.setText(self.parent_app.translate("create_project_button"))
        self.view_projects_btn.setText(self.parent_app.translate("view_projects_button"))
        self.upload_images_btn.setText(self.parent_app.translate("upload_images_button"))
        self.capture_camera_btn.setText(self.parent_app.translate("capture_camera_button"))
        self.view_images_btn.setText(self.parent_app.translate("view_images_button"))
        self.logout_button.setText(self.parent_app.translate("logout"))