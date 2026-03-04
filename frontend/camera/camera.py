import cv2
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton, QMessageBox, QComboBox
from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QImage, QPixmap
import requests
import os
import time

try:
    from pygrabber.dshow_graph import FilterGraph
    PYGRABBER_AVAILABLE = True
except ImportError:
    PYGRABBER_AVAILABLE = False

class CameraScreen(QWidget):
    def __init__(self, parent_app, project_id):
        super().__init__()
        self.parent_app = parent_app
        self.project_id = project_id
        self.cap = None
        self.timer = QTimer()
        self.available_cameras = []
        self.init_ui()
        self.detect_cameras()
        self.start_camera()

    def init_ui(self):
        layout = QVBoxLayout(self)

        # Title
        title_label = QLabel(self.parent_app.translate("camera_title"))
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)

        # Camera selection dropdown
        self.camera_combo = QComboBox()
        self.camera_combo.currentIndexChanged.connect(self.change_camera)
        layout.addWidget(self.camera_combo)

        # Refresh cameras button
        refresh_button = QPushButton(self.parent_app.translate("refresh_cameras"))
        refresh_button.clicked.connect(self.detect_cameras)
        layout.addWidget(refresh_button)

        # Camera preview
        self.camera_label = QLabel()
        self.camera_label.setFixedSize(640, 480)
        layout.addWidget(self.camera_label)

        # Capture button
        capture_button = QPushButton(self.parent_app.translate("capture_button"))
        capture_button.clicked.connect(self.capture_image)
        layout.addWidget(capture_button)

        # Back button
        back_button = QPushButton(self.parent_app.translate("back_button"))
        back_button.clicked.connect(self.back_to_dashboard)
        layout.addWidget(back_button)

    def detect_cameras(self):
        self.available_cameras = []
        device_names = {}
        if PYGRABBER_AVAILABLE:
            graph = FilterGraph()
            devices = graph.get_input_devices()
            for i, device in enumerate(devices):
                device_names[i] = device
        else:
            # Fallback: Use generic names
            pass

        for i in range(3):  # Check up to 3 indices to avoid excess
            cap = cv2.VideoCapture(i)
            if cap.isOpened():
                # Test multiple frames for stability
                valid = True
                for _ in range(3):
                    ret, _ = cap.read()
                    if not ret:
                        valid = False
                        break
                    time.sleep(0.1)  # Small delay
                if valid:
                    name = device_names.get(i, f"Camera {i} (Index {i})")
                    # Skip virtual cameras
                    if "VCAMDS" not in name:
                        self.available_cameras.append((i, name))
                cap.release()
        self.camera_combo.clear()
        if self.available_cameras:
            for idx, name in self.available_cameras:
                self.camera_combo.addItem(name, idx)
        else:
            self.camera_combo.addItem(self.parent_app.translate("no_cameras_found"), 0)
        # Auto-select first available
        if self.available_cameras:
            self.camera_combo.setCurrentIndex(0)

    def change_camera(self):
        if self.cap:
            self.cap.release()
        selected_index = self.camera_combo.currentData()
        self.start_camera(selected_index)

    def start_camera(self, index=None):
        if index is None and self.available_cameras:
            index = self.available_cameras[0][0]
        elif not self.available_cameras:
            index = 0  # Default
        self.cap = cv2.VideoCapture(index)
        if not self.cap.isOpened():
            QMessageBox.warning(self, self.parent_app.translate("error_title"), self.parent_app.translate("camera_error"))
            return
        self.timer.timeout.connect(self.update_frame)
        self.timer.start(30)

    def update_frame(self):
        if self.cap and self.cap.isOpened():
            ret, frame = self.cap.read()
            if ret:
                frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                h, w, ch = frame.shape
                bytes_per_line = ch * w
                qt_image = QImage(frame.data, w, h, bytes_per_line, QImage.Format_RGB888)
                pixmap = QPixmap.fromImage(qt_image)
                self.camera_label.setPixmap(pixmap.scaled(640, 480, Qt.KeepAspectRatio))
            else:
                # If no frame, show error and stop
                self.camera_label.setText(self.parent_app.translate("camera_no_frame"))
                self.timer.stop()
        else:
            self.camera_label.setText(self.parent_app.translate("camera_error"))

    def capture_image(self):
        if self.cap and self.cap.isOpened():
            ret, frame = self.cap.read()
            if ret:
                project_dir = os.path.join("storage", "projects", str(self.project_id))
                os.makedirs(project_dir, exist_ok=True)
                timestamp = int(time.time())  # Unique timestamp
                filename = f"capture_{timestamp}.jpg"
                filepath = os.path.join(project_dir, filename)
                cv2.imwrite(filepath, frame)

                headers = {"Authorization": f"Bearer {self.parent_app.token}"}
                with open(filepath, "rb") as f:
                    files = {"file": (filename, f, "image/jpeg")}
                    response = requests.post(f"http://127.0.0.1:8000/images/upload/{self.project_id}", headers=headers, files=files, timeout=10)
                if response.status_code == 200:
                    QMessageBox.information(self, self.parent_app.translate("info_title"), self.parent_app.translate("capture_success"))
                else:
                    QMessageBox.warning(self, self.parent_app.translate("error_title"), self.parent_app.translate("upload_error"))
            else:
                QMessageBox.warning(self, self.parent_app.translate("error_title"), self.parent_app.translate("capture_error"))
        else:
            QMessageBox.warning(self, self.parent_app.translate("error_title"), self.parent_app.translate("camera_error"))

    def back_to_dashboard(self):
        self.timer.stop()
        if self.cap:
            self.cap.release()
        self.parent_app.show_dashboard()

    def closeEvent(self, event):
        self.timer.stop()
        if self.cap:
            self.cap.release()
        event.accept()
