from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QComboBox, QLabel, QPushButton, QScrollArea, QMessageBox, QCheckBox, QGraphicsView, QGraphicsScene, QGraphicsPixmapItem, QGraphicsEllipseItem, QGraphicsRectItem, QToolBar, QGraphicsItem, QGraphicsPathItem, QColorDialog, QSlider
from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QPixmap, QWheelEvent, QPen, QBrush, QColor, QAction, QPainterPath, QKeyEvent
from backend.view_processing import ImageDocument, ViewSettings

import requests
import os
import json


class ImageViewerScreen(QWidget):
    def __init__(self, parent_app, project_id):
        super().__init__()
        self.parent_app = parent_app
        self.project_id = project_id
        self.images = []
        self.selected_images = []
        self.checkboxes = []
        self.init_ui()
        self.load_images()

    def init_ui(self):
        layout = QVBoxLayout(self)

        # Title
        self.title_label = QLabel(self.parent_app.translate("image_viewer_title"))
        self.title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.title_label)

        # Buttons
        button_layout = QHBoxLayout()
        self.select_all_btn = QPushButton(self.parent_app.translate("select_all"))
        self.select_all_btn.clicked.connect(self.select_all)
        button_layout.addWidget(self.select_all_btn)
        self.delete_selected_btn = QPushButton(self.parent_app.translate("delete_selected"))
        self.delete_selected_btn.clicked.connect(self.delete_selected)
        button_layout.addWidget(self.delete_selected_btn)
        layout.addLayout(button_layout)

        # Image grid (scrollable)
        self.scroll_area = QScrollArea()
        self.image_widget = QWidget()
        self.image_layout = QVBoxLayout(self.image_widget)
        self.scroll_area.setWidget(self.image_widget)
        self.scroll_area.setWidgetResizable(True)
        layout.addWidget(self.scroll_area)

        # Back button
        back_button = QPushButton(self.parent_app.translate("back_button"))
        back_button.clicked.connect(self.back_to_dashboard)
        layout.addWidget(back_button)

    def load_images(self):
        try:
            headers = {"Authorization": f"Bearer {self.parent_app.token}"}
            response = requests.get(f"http://127.0.0.1:8000/images/{self.project_id}", headers=headers, timeout=5)
            if response.status_code == 200:
                self.images = response.json()
                print(f"Debug: Loaded {len(self.images)} images for project {self.project_id}")
                for img in self.images:
                    exists = os.path.exists(img['filepath'])
                    print(f"Debug: Image ID: {img['id']}, Path: {img['filepath']}, Exists: {exists}")
                    if not exists:
                        print(f"Debug: File missing for {img['filepath']}, skipping in selection")
                self.display_images()
            else:
                QMessageBox.warning(self, self.parent_app.translate("error_title"), self.parent_app.translate("load_images_error"))
        except requests.RequestException:
            QMessageBox.critical(self, self.parent_app.translate("error_title"), self.parent_app.translate("connection_error"))

    def display_images(self):
        while self.image_layout.count():
            child = self.image_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()
        self.checkboxes = []
        self.selected_images = []  # Reset selection

        # Group images into rows of 3
        images_per_row = 3
        for row_start in range(0, len(self.images), images_per_row):
            row_images = self.images[row_start:row_start + images_per_row]
            row_layout = QHBoxLayout()
            for image in row_images:
                if not os.path.exists(image['filepath']):
                    continue  # Skip missing files
                image_container = QWidget()
                container_layout = QVBoxLayout(image_container)
                checkbox = QCheckBox()
                checkbox.stateChanged.connect(lambda state, img=image, cb=checkbox: self.on_checkbox_changed(cb, img))
                self.checkboxes.append(checkbox)
                container_layout.addWidget(checkbox)
                image_label = QLabel()
                pixmap = QPixmap(image["filepath"])
                if not pixmap.isNull():
                    image_label.setPixmap(pixmap.scaled(200, 200, Qt.KeepAspectRatio))
                else:
                    image_label.setText(self.parent_app.translate("image_load_error"))
                    print(f"Debug: Failed to load pixmap for {image['filepath']}")
                image_label.setFixedSize(200, 200)
                image_label.mouseDoubleClickEvent = lambda event, img=image: self.open_image(img)
                container_layout.addWidget(image_label)
                row_layout.addWidget(image_container)
            self.image_layout.addLayout(row_layout)

    def on_checkbox_changed(self, checkbox, image):
        if checkbox.isChecked():
            if image not in self.selected_images:
                self.selected_images.append(image)
        else:
            if image in self.selected_images:
                self.selected_images.remove(image)
        print(f"Debug: Selected images: {[img['id'] for img in self.selected_images]}")

    def select_all(self):
        if len(self.selected_images) == len([img for img in self.images if os.path.exists(img['filepath'])]):
            # Unselect all
            self.selected_images = []
            for cb in self.checkboxes:
                cb.setChecked(False)
        else:
            # Select all existing
            self.selected_images = [img for img in self.images if os.path.exists(img['filepath'])]
            for cb in self.checkboxes:
                cb.setChecked(True)
        print(f"Debug: After select all: {[img['id'] for img in self.selected_images]}")

    def delete_selected(self):
        if not self.selected_images:
            QMessageBox.warning(self, self.parent_app.translate("error_title"), self.parent_app.translate("no_images_selected"))
            return
        reply = QMessageBox.question(self, self.parent_app.translate("confirm_title"), self.parent_app.translate("delete_confirm_images"), QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            deleted_ids = []
            for image in self.selected_images[:]:
                try:
                    headers = {"Authorization": f"Bearer {self.parent_app.token}"}
                    response = requests.delete(f"http://127.0.0.1:8000/images/{image['id']}", headers=headers, timeout=5)
                    if response.status_code == 200:
                        if os.path.exists(image["filepath"]):
                            os.remove(image["filepath"])
                            print(f"Debug: Deleted file {image['filepath']}")
                        deleted_ids.append(image['id'])
                    else:
                        print(f"Debug: Backend delete failed for {image['id']}: {response.text}")
                except requests.RequestException as e:
                    print(f"Debug: Connection error deleting {image['id']}: {e}")
            print(f"Debug: Successfully deleted IDs: {deleted_ids}")
            self.load_images()

    def open_image(self, image):
        self.zoom_window = ZoomWindow(image, self.parent_app)
        self.zoom_window.show()

    def back_to_dashboard(self):
        self.parent_app.show_dashboard()


class ResizableRectItem(QGraphicsRectItem):
    def __init__(self, x, y, w, h, pen):
        super().__init__(x, y, w, h)
        self.setPen(pen)
        self.setBrush(QBrush(Qt.NoBrush))
        self.setFlags(
            QGraphicsItem.ItemIsSelectable |
            QGraphicsItem.ItemIsMovable
        )
        self.setAcceptHoverEvents(True)
        self.resizing = False
        self.resize_margin = 8
        
        # Store original position and size for resize
        self.original_rect = QRectF(x, y, w, h)
        self.resize_start_pos = QPointF()

    def hoverMoveEvent(self, event):
        rect = self.rect()
        pos = event.pos()
        if abs(pos.x() - rect.right()) < self.resize_margin and abs(pos.y() - rect.bottom()) < self.resize_margin:
            self.setCursor(Qt.SizeFDiagCursor)
        else:
            self.setCursor(Qt.ArrowCursor)
        super().hoverMoveEvent(event)

    def mousePressEvent(self, event):
        rect = self.rect()
        pos = event.pos()
        
        # Check if clicking on resize handle (bottom-right corner)
        if abs(pos.x() - rect.right()) < self.resize_margin and abs(pos.y() - rect.bottom()) < self.resize_margin:
            self.resizing = True
            self.resize_start_pos = event.screenPos()  # Store screen position for resize
            self.original_rect = QRectF(rect)  # Store original rect
        else:
            self.resizing = False
        
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.resizing:
            # Calculate delta from original position, not current
            screen_delta = event.screenPos() - self.resize_start_pos
            
            # Get the view to convert screen delta to scene delta
            view = self.scene().views()[0] if self.scene().views() else None
            if view:
                # Convert screen pixels to scene units (approximate)
                scale_factor = view.transform().m11()
                delta_x = screen_delta.x() / scale_factor
                delta_y = screen_delta.y() / scale_factor
                
                # Calculate new size from original, not from current (which keeps growing)
                new_width = max(10, self.original_rect.width() + delta_x)
                new_height = max(10, self.original_rect.height() + delta_y)
                
                # Set new rect keeping original top-left position
                self.setRect(self.original_rect.x(), self.original_rect.y(), new_width, new_height)
        else:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self.resizing = False
        super().mouseReleaseEvent(event)
        
        views = self.scene().views()
        if views:
            view = views[0]
            if hasattr(view, "push_state"):
                view.push_state()


class DrawingGraphicsView(QGraphicsView):
    def __init__(self, scene, parent=None):
        super().__init__(scene, parent)

        self.drawing = False
        self.last_point = QPointF()
        self.current_tool = "select"

        # Translucent red color (150/255 = ~60% opaque)
        self.current_color = QColor(255, 0, 0, 150)
        self.pen_size = 2

        self.start_rect = QPointF()
        self.current_rect_item = None

        self.drawn_items = []
        self.current_path = None
        self.path_item = None

        self.erase_path = None
        self.erase_path_item = None
        
        # Eraser visual
        self.eraser_visual = None
        self.eraser_radius = 10
        
        # For continuous eraser drawing
        self.eraser_path = None
        self.eraser_path_item = None
        
        self.undo_stack = []
        self.redo_stack = []
        self.has_unsaved_changes = False

        self.panning = False
        self.last_pan_point = QPointF()
    # ==============================
    # HELPER METHODS
    # ==============================

    def _save_color_with_alpha(self, color: QColor) -> str:
        """Save color with alpha channel (HexArgb format)"""
        return color.name(QColor.HexArgb)

    def _load_color_from_ann(self, ann: dict, key: str) -> QColor:
        """Load color from annotation dict"""
        return QColor(ann[key])
    # ==============================
    # TOOL SETTINGS
    # ==============================

    def set_tool(self, tool):
        self.current_tool = tool

        if tool == "select":
            self.setDragMode(QGraphicsView.RubberBandDrag)
            self.setCursor(Qt.ArrowCursor)
            if self.eraser_visual:
                self.eraser_visual.hide()

        elif tool == "hand":
            self.setDragMode(QGraphicsView.ScrollHandDrag)
            self.setCursor(Qt.OpenHandCursor)
            if self.eraser_visual:
                self.eraser_visual.hide()

        elif tool in ["pen", "rect", "selection_erase"]:
            self.setDragMode(QGraphicsView.NoDrag)
            self.setCursor(Qt.CrossCursor)
            if self.eraser_visual:
                self.eraser_visual.hide()

        elif tool == "eraser":
            self.setDragMode(QGraphicsView.NoDrag)
            self.setCursor(Qt.CrossCursor)
            # Create eraser visual if not exists
            if not self.eraser_visual:
                self.eraser_visual = QGraphicsEllipseItem(-self.eraser_radius, -self.eraser_radius, self.eraser_radius * 2, self.eraser_radius * 2)
                self.eraser_visual.setPen(QPen(QColor(255, 0, 0, 128), 2))
                self.eraser_visual.setBrush(QBrush(QColor(255, 0, 0, 50)))
                self.eraser_visual.setZValue(1000)
                self.scene().addItem(self.eraser_visual)
            self.eraser_visual.show()

        elif tool == "fill":
            self.setDragMode(QGraphicsView.NoDrag)
            self.setCursor(Qt.PointingHandCursor)
            if self.eraser_visual:
                self.eraser_visual.hide()

    def set_current_color(self, color):
        """Set current color with transparency"""
        c = QColor(color)
        c.setAlpha(150)  # Always ~60% opaque
        self.current_color = c

    def set_pen_size(self, size):
        self.pen_size = size
        # Update eraser visual size if exists
        if self.eraser_visual:
            self.eraser_visual.setRect(-size, -size, size * 2, size * 2)
            self.eraser_radius = size

    # ==============================
    # MOUSE EVENTS
    # ==============================

    def mousePressEvent(self, event):

        # CTRL + Drag Pan
        if event.button() == Qt.LeftButton and event.modifiers() & Qt.ControlModifier:
            self.panning = True
            self.last_pan_point = event.pos()
            self.viewport().setCursor(Qt.ClosedHandCursor)
            return

        scene_pos = self.mapToScene(event.pos())

        # =====================
        # FILL TOOL
        # =====================
        if event.button() == Qt.LeftButton and self.current_tool == "fill":

            item = self.scene().itemAt(scene_pos, self.transform())

            if item in self.drawn_items:
                # Clear existing brush first to prevent layering
                item.setBrush(QBrush(Qt.NoBrush))
                # Apply fill using current color
                item.setBrush(QBrush(self.current_color))
                self.push_state()

            return

        # =====================
        # DRAWING
        # =====================
        if event.button() == Qt.LeftButton and self.current_tool in ["pen", "rect", "eraser", "selection_erase"]:
            
            # Always allow drawing - even on top of existing items
            # (Selection/move is only enabled in "select" tool)

            self.drawing = True
            self.last_point = scene_pos

            if self.current_tool == "pen":
                self.current_path = QPainterPath(self.last_point)
                self.path_item = QGraphicsPathItem(self.current_path)
                self.path_item.setPen(QPen(self.current_color, self.pen_size))
                self.path_item.setBrush(QBrush(Qt.NoBrush))
                self.scene().addItem(self.path_item)
                self.drawn_items.append(self.path_item)

            elif self.current_tool == "rect":
                self.start_rect = scene_pos
                self.current_rect_item = ResizableRectItem(
                    self.start_rect.x(),
                    self.start_rect.y(),
                    0,
                    0,
                    QPen(self.current_color, self.pen_size)
                )
                self.current_rect_item.setBrush(QBrush(Qt.NoBrush))
                self.scene().addItem(self.current_rect_item)
                self.drawn_items.append(self.current_rect_item)

            elif self.current_tool == "eraser":
                # Start eraser path for continuous erasing
                self.eraser_path = QPainterPath(scene_pos)
                self.eraser_path_item = QGraphicsPathItem(self.eraser_path)
                # Use the pen size for eraser width
                eraser_pen = QPen(QColor(255, 255, 255, 0), self.pen_size * 2)
                self.eraser_path_item.setPen(eraser_pen)
                self.eraser_path_item.setBrush(QBrush(Qt.NoBrush))
                self.erase_at_position(scene_pos)

            elif self.current_tool == "selection_erase":
                self.erase_path = QPainterPath(self.last_point)
                self.erase_path_item = QGraphicsPathItem(self.erase_path)
                # Translucent red pen for visibility
                translucent_pen = QPen(QColor(255, 0, 0, 128), self.pen_size)
                self.erase_path_item.setPen(translucent_pen)
                self.erase_path_item.setBrush(QBrush(Qt.NoBrush))
                self.scene().addItem(self.erase_path_item)

        super().mousePressEvent(event)
    
    def mouseMoveEvent(self, event):
        
        if self.panning:
            delta = event.pos() - self.last_pan_point
            self.last_pan_point = event.pos()
            self.horizontalScrollBar().setValue(self.horizontalScrollBar().value() - delta.x())
            self.verticalScrollBar().setValue(self.verticalScrollBar().value() - delta.y())
            return

        scene_pos = self.mapToScene(event.pos())

        # --- Eraser visual ---
        if self.current_tool == "eraser" and self.eraser_visual:
            self.eraser_visual.setPos(
                scene_pos.x() - self.eraser_radius,
                scene_pos.y() - self.eraser_radius
            )

        # Only draw new shapes if we're actually drawing AND not just moving existing items
        if self.drawing:

            if self.current_tool == "pen" and self.current_path:
                self.current_path.lineTo(scene_pos)
                self.path_item.setPath(self.current_path)

            elif self.current_tool == "rect" and self.current_rect_item:
                rect = QRectF(self.start_rect, scene_pos).normalized()
                self.current_rect_item.setRect(rect)

            elif self.current_tool == "eraser":
                # Extend eraser path and erase
                if self.eraser_path:
                    self.eraser_path.lineTo(scene_pos)
                self.erase_at_position(scene_pos)

            elif self.current_tool == "selection_erase" and self.erase_path:
                self.erase_path.lineTo(scene_pos)
                self.erase_path_item.setPath(self.erase_path)

        super().mouseMoveEvent(event)

    def erase_at_position(self, scene_pos):
        """Erase parts of items at the given position - MS Paint style"""
        eraser_radius = self.pen_size  # Use pen size as eraser radius
        
        for item in list(self.drawn_items):
            if isinstance(item, QGraphicsPathItem):
                # Create a small circle path for the eraser at this position
                eraser_circle = QPainterPath(scene_pos)
                eraser_circle.addEllipse(scene_pos.x() - eraser_radius, scene_pos.y() - eraser_radius, 
                                        eraser_radius * 2, eraser_radius * 2)
                
                # Subtract eraser from item path
                original_path = item.path()
                new_path = self.subtract_paths(original_path, eraser_circle)
                
                if not new_path.isEmpty():
                    item.setPath(new_path)
                else:
                    # Fully erased - remove item
                    self.scene().removeItem(item)
                    self.drawn_items.remove(item)
                    
            elif isinstance(item, ResizableRectItem):
                # Create eraser circle
                eraser_circle = QPainterPath(scene_pos)
                eraser_circle.addEllipse(scene_pos.x() - eraser_radius, scene_pos.y() - eraser_radius,
                                        eraser_radius * 2, eraser_radius * 2)
                
                # Convert rect to path
                rect_path = QPainterPath()
                rect_path.addRect(item.rect())
                
                # Subtract eraser
                new_path = self.subtract_paths(rect_path, eraser_circle)
                
                if not new_path.isEmpty():
                    # Replace rect with path
                    new_item = QGraphicsPathItem(new_path)
                    new_item.setPen(item.pen())
                    new_item.setBrush(item.brush())
                    self.scene().addItem(new_item)
                    self.drawn_items.append(new_item)
                
                # Remove original rect
                self.scene().removeItem(item)
                self.drawn_items.remove(item)

    def mouseReleaseEvent(self, event):

        if self.panning and event.button() == Qt.LeftButton:
            self.panning = False
            self.viewport().unsetCursor()
            return

        if event.button() == Qt.LeftButton and self.drawing:
            self.drawing = False

            # Only reset pen path, not erase path
            if self.current_tool == "pen":
                self.current_path = None
                self.path_item = None
            
            # Handle selection_erase on release
            if self.current_tool == "selection_erase" and self.erase_path_item:
                self.apply_selection_erase()
            
            # Reset eraser path
            if self.current_tool == "eraser":
                self.eraser_path = None
                self.eraser_path_item = None
            
            self.push_state()

        super().mouseReleaseEvent(event)

    def apply_selection_erase(self):
        """Apply the selection erase to intersecting items"""
        if not self.erase_path_item:
            return
            
        for item in list(self.drawn_items):
            if isinstance(item, QGraphicsPathItem):
                # Subtract erase path from item path
                new_path = self.subtract_paths(item.path(), self.erase_path)
                if not new_path.isEmpty():
                    item.setPath(new_path)
                else:
                    # Remove if fully erased
                    self.scene().removeItem(item)
                    self.drawn_items.remove(item)
            elif isinstance(item, ResizableRectItem):
                # For rects, create a path from rect and subtract
                rect_path = QPainterPath()
                rect_path.addRect(item.rect())
                new_path = self.subtract_paths(rect_path, self.erase_path)
                if not new_path.isEmpty():
                    # Replace rect with path item for complex shapes
                    new_item = QGraphicsPathItem(new_path)
                    new_item.setPen(item.pen())
                    new_item.setBrush(item.brush())
                    self.scene().addItem(new_item)
                    self.drawn_items.append(new_item)
                self.scene().removeItem(item)
                self.drawn_items.remove(item)
        
        # Remove the erase path item
        if self.erase_path_item:
            self.scene().removeItem(self.erase_path_item)
            self.erase_path_item = None
        self.erase_path = None

    # ==============================
    # UNDO / REDO
    # ==============================
    def subtract_paths(self, original_path, erase_path):
        """Subtract erase_path from original_path"""
        result_path = QPainterPath(original_path)
        result_path = result_path.subtracted(erase_path)
        return result_path
    
    def push_state(self):
        """Save current state to undo stack"""
        state = []

        for item in self.drawn_items:

            if isinstance(item, QGraphicsPathItem):

                path_data = []
                for i in range(item.path().elementCount()):
                    element = item.path().elementAt(i)
                    path_data.append([float(element.x), float(element.y), element.type.value])

                # Save color with alpha (HexArgb includes transparency)
                pen_color = item.pen().color()
                fill_color = None
                if item.brush().style() != Qt.NoBrush:
                    fill_color = self._save_color_with_alpha(item.brush().color())

                state.append({
                    "type": "path",
                    "path": path_data,
                    "color": self._save_color_with_alpha(pen_color),
                    
                    "width": item.pen().width(),
                    "fill": fill_color
                })

            elif isinstance(item, ResizableRectItem):

                rect = item.rect()

                # Save color with alpha (HexArgb includes transparency)
                pen_color = item.pen().color()
                fill_color = None
                if item.brush().style() != Qt.NoBrush:
                    fill_color = self._save_color_with_alpha(item.brush().color())

                state.append({
                    "type": "rect",
                    "x": float(rect.x()),
                    "y": float(rect.y()),
                    "w": float(rect.width()),
                    "h": float(rect.height()),
                    "color": self._save_color_with_alpha(pen_color),
                    "width": item.pen().width(),
                    "fill": fill_color
                })

        self.undo_stack.append(state)
        self.redo_stack.clear()
        self.has_unsaved_changes = True
        
    def undo(self):
        """Undo last action"""
        if len(self.undo_stack) > 1:
            self.redo_stack.append(self.undo_stack.pop())
            self.restore_state(self.undo_stack[-1])
            self.has_unsaved_changes = True

    def redo(self):
        """Redo last undone action"""
        if self.redo_stack:
            state = self.redo_stack.pop()
            self.undo_stack.append(state)
            self.restore_state(state)
            self.has_unsaved_changes = True

    def restore_state(self, state):
        """Restore items from saved state"""
        for item in self.drawn_items[:]:
            self.scene().removeItem(item)
        self.drawn_items.clear()

        for ann in state:
            if ann["type"] == "path":
                path = QPainterPath()
                for elem in ann["path"]:
                    if elem[2] == 0:
                        path.moveTo(elem[0], elem[1])
                    elif elem[2] == 1:
                        path.lineTo(elem[0], elem[1])

                item = QGraphicsPathItem(path)
                
                # Load color with alpha (HexArgb format)
                color = self._load_color_from_ann(ann, "color")
                item.setPen(QPen(color, ann["width"]))

                if ann.get("fill"):
                    fill_color = self._load_color_from_ann(ann, "fill")
                    item.setBrush(QBrush(fill_color))
                else:
                    item.setBrush(QBrush(Qt.NoBrush))

                item.setFlag(QGraphicsItem.ItemIsMovable, False)
                self.scene().addItem(item)
                self.drawn_items.append(item)

            elif ann["type"] == "rect":
                # Load color with alpha (HexArgb format)
                color = self._load_color_from_ann(ann, "color")
                rect = ResizableRectItem(
                    ann["x"], ann["y"], ann["w"], ann["h"],
                    QPen(color, ann["width"])
                )

                if ann.get("fill"):
                    fill_color = self._load_color_from_ann(ann, "fill")
                    rect.setBrush(QBrush(fill_color))
                else:
                    rect.setBrush(QBrush(Qt.NoBrush))

                self.scene().addItem(rect)
                self.drawn_items.append(rect)
                
    # ==============================
    # SAVE / LOAD
    # ==============================

    def keyPressEvent(self, event: QKeyEvent):
        if event.key() == Qt.Key_Z and event.modifiers() & Qt.ControlModifier:
            self.undo()
        elif event.key() == Qt.Key_Y and event.modifiers() & Qt.ControlModifier:
            self.redo()
        elif event.key() == Qt.Key_S and event.modifiers() & Qt.ControlModifier:
            parent = self.parent()
            if parent and hasattr(parent, "save_annotations"):
                parent.save_annotations()

        elif event.key() == Qt.Key_A and event.modifiers() & Qt.ControlModifier:
            for item in self.drawn_items:
                item.setSelected(True)
        elif event.key() == Qt.Key_Delete:
            selected = self.scene().selectedItems()
            if selected:
                for item in selected:
                    if item in self.drawn_items:
                        self.scene().removeItem(item)
                        self.drawn_items.remove(item)
                self.push_state()
        elif event.key() == Qt.Key_Escape:
            # Close window with save check
            parent = self.parent()
            if parent and isinstance(parent, ZoomWindow):
                parent.close()
            else:
                # Fallback: just clear selection
                self.scene().clearSelection()
        super().keyPressEvent(event)
    
    def wheelEvent(self, event: QWheelEvent):
        if event.modifiers() & Qt.ControlModifier:
            scale_factor = 1.25 if event.angleDelta().y() > 0 else 1 / 1.25
            self.scale(scale_factor, scale_factor)
            event.accept()
        else:
            super().wheelEvent(event)


    def save_annotations(self, filepath):
        """Save annotations to file"""
        annotations = []

        for item in self.drawn_items:

            if isinstance(item, QGraphicsPathItem):

                path_data = []
                for i in range(item.path().elementCount()):
                    element = item.path().elementAt(i)
                    path_data.append([float(element.x), float(element.y), element.type.value])

                # Save color with alpha (HexArgb includes transparency)
                pen_color = item.pen().color()
                fill_color = None
                if item.brush().style() != Qt.NoBrush:
                    fill_color = self._save_color_with_alpha(item.brush().color())

                annotations.append({
                    "type": "path",
                    "path": path_data,
                    "color": self._save_color_with_alpha(pen_color),
                    "width": item.pen().width(),
                    "fill": fill_color
                })

            elif isinstance(item, ResizableRectItem):

                rect = item.rect()

                # Save color with alpha (HexArgb includes transparency)
                pen_color = item.pen().color()
                fill_color = None
                if item.brush().style() != Qt.NoBrush:
                    fill_color = self._save_color_with_alpha(item.brush().color())

                annotations.append({
                    "type": "rect",
                    "x": float(rect.x()),
                    "y": float(rect.y()),
                    "w": float(rect.width()),
                    "h": float(rect.height()),
                    "color": self._save_color_with_alpha(pen_color),
                    "width": item.pen().width(),
                    "fill": fill_color
                })

        try:
            with open(filepath, "w") as f:
                json.dump(annotations, f, indent=4)
            self.has_unsaved_changes = False
        except Exception as e:
            print("Save error:", e)

    def load_annotations(self, filepath):
        """Load annotations from file"""
        if os.path.exists(filepath):
            try:
                with open(filepath, "r") as f:
                    annotations = json.load(f)
                for ann in annotations:
                    if ann["type"] == "path":
                        path = QPainterPath()
                        for elem in ann["path"]:
                            if elem[2] == 0:
                                path.moveTo(elem[0], elem[1])
                            elif elem[2] == 1:
                                path.lineTo(elem[0], elem[1])
                        item = QGraphicsPathItem(path)
                        
                        # Load color with alpha (HexArgb format)
                        color = self._load_color_from_ann(ann, "color")
                        item.setPen(QPen(color, ann["width"]))

                        # Load fill color with alpha
                        if ann.get("fill"):
                            fill_color = self._load_color_from_ann(ann, "fill")
                            item.setBrush(QBrush(fill_color))

                        item.setFlag(QGraphicsItem.ItemIsSelectable, self.current_tool == "select")
                        item.setFlag(QGraphicsItem.ItemIsMovable, False)
                        self.scene().addItem(item)
                        self.drawn_items.append(item)
                    elif ann["type"] == "rect":
                        # Load color with alpha (HexArgb format)
                        color = self._load_color_from_ann(ann, "color")
                        rect = ResizableRectItem(ann["x"], ann["y"], ann["w"], ann["h"], QPen(color, ann["width"]))

                        # Load fill color with alpha
                        if ann.get("fill"):
                            fill_color = self._load_color_from_ann(ann, "fill")
                            rect.setBrush(QBrush(fill_color))

                        self.scene().addItem(rect)
                        self.drawn_items.append(rect)
                
                # Save initial empty state for undo
                self.undo_stack.clear()
                self.redo_stack.clear()
                self.push_state()
                self.has_unsaved_changes = False
            except json.JSONDecodeError:
                print(f"Debug: Invalid JSON in {filepath}, skipping")


class ZoomWindow(QWidget):
    def __init__(self, image, parent_app):
        super().__init__()
        self.image = image
        self.parent_app = parent_app
        self.document = None  
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        self.setWindowTitle(self.image["filename"])

        # =========================
        # TOOLBAR
        # =========================
        self.toolbar = QToolBar("Drawing Tools")

        self.select_action = QAction("Select", self)
        self.select_action.triggered.connect(lambda: self.graphics_view.set_tool("select"))
        self.toolbar.addAction(self.select_action)

        self.hand_action = QAction("Hand", self)
        self.hand_action.triggered.connect(lambda: self.graphics_view.set_tool("hand"))
        self.toolbar.addAction(self.hand_action)

        self.pen_action = QAction("Pen", self)
        self.pen_action.triggered.connect(lambda: self.graphics_view.set_tool("pen"))
        self.toolbar.addAction(self.pen_action)

        self.eraser_action = QAction("Eraser", self)
        self.eraser_action.triggered.connect(lambda: self.graphics_view.set_tool("eraser"))
        self.toolbar.addAction(self.eraser_action)

        self.rect_action = QAction("Rectangle", self)
        self.rect_action.triggered.connect(lambda: self.graphics_view.set_tool("rect"))
        self.toolbar.addAction(self.rect_action)

        self.fill_action = QAction("Fill", self)
        self.fill_action.triggered.connect(lambda: self.graphics_view.set_tool("fill"))
        self.toolbar.addAction(self.fill_action)    

        self.selection_erase_action = QAction("Selection Erase", self)
        self.selection_erase_action.triggered.connect(lambda: self.graphics_view.set_tool("selection_erase"))
        self.toolbar.addAction(self.selection_erase_action)

        # =========================
        # SIZE SLIDER
        # =========================
        self.size_slider = QSlider(Qt.Horizontal)
        self.size_slider.setRange(1, 20)
        self.size_slider.setValue(2)
        self.toolbar.addWidget(self.size_slider)

        # =========================
        # SINGLE COLOR BUTTON
        # =========================
        self.color_button = QPushButton("Color")
        self.color_button.clicked.connect(self.choose_color)
        self.toolbar.addWidget(self.color_button)

        # =========================
        # VIEW SETTINGS TOOLS
        # =========================
        
        # Resolution dropdown
        self.resolution_label = QLabel("Resolution:")
        self.toolbar.addWidget(self.resolution_label)
        
        self.resolution_combo = QComboBox()
        for scale, label in ViewSettings.SCALE_OPTIONS:
            self.resolution_combo.addItem(label, scale)  # Store scale as user data
        self.resolution_combo.setCurrentIndex(0)  # Default to 1x
        self.resolution_combo.currentIndexChanged.connect(self.on_resolution_changed)
        self.toolbar.addWidget(self.resolution_combo)

        # Grayscale toggle
        self.grayscale_action = QAction("Grayscale", self)
        self.grayscale_action.setCheckable(True)
        self.grayscale_action.triggered.connect(self.toggle_grayscale)
        self.toolbar.addAction(self.grayscale_action)

        # Save action
        self.save_action = QAction("Save", self)
        self.save_action.triggered.connect(self.save_annotations)
        self.toolbar.addAction(self.save_action)

        # Clear All action
        self.clear_action = QAction("Clear All", self)
        self.clear_action.triggered.connect(self.clear_annotations)
        self.toolbar.addAction(self.clear_action)

        layout.addWidget(self.toolbar)

        # =========================
        # SCENE WITH IMAGEDOCUMENT
        # =========================
        self.scene = QGraphicsScene()
        
        # Create ImageDocument for this image
        self.document = ImageDocument(self.image["filepath"])
        
        # Get processed image for display
        display_pixmap = QPixmap.fromImage(self.document.get_display_image())
        self.pixmap_item = QGraphicsPixmapItem(display_pixmap)
        self.scene.addItem(self.pixmap_item)

        self.graphics_view = DrawingGraphicsView(self.scene, self)
        self.graphics_view.setScene(self.scene)
        self.graphics_view.set_tool("select")
        self.graphics_view.setFocus()

        self.size_slider.valueChanged.connect(self.graphics_view.set_pen_size)

        base, _ = os.path.splitext(self.image["filepath"])
        annotation_file = base + "_annotations.json"
        self.graphics_view.load_annotations(annotation_file)

        layout.addWidget(self.graphics_view)

    # =========================
    # VIEW SETTINGS METHODS
    # =========================
    def on_resolution_changed(self, index):
        """Handle resolution dropdown change"""
        if self.document and self.resolution_combo:
            scale = self.resolution_combo.itemData(index)
            self.document.settings.scale_factor = scale
            self.document.update_processed_image()
            self.refresh_display()
            print(f"Resolution changed to: {self.resolution_combo.itemText(index)}")

    def refresh_display(self):
        """Refresh the displayed image with current settings"""
        if self.document:
            # Get processed image (reduced pixel dimensions)
            processed_image = self.document.get_display_image()
            
            # Get original dimensions
            original_width = self.document.original_image.width()
            original_height = self.document.original_image.height()
            
            # Get processed dimensions
            processed_width = processed_image.width()
            processed_height = processed_image.height()
            
            # Calculate scale factor to maintain display size
            if processed_width > 0 and processed_height > 0:
                scale_x = original_width / processed_width
                scale_y = original_height / processed_height
                # Use the smaller scale to maintain aspect ratio
                display_scale = max(scale_x, scale_y)
            else:
                display_scale = 1.0
            
            # Create pixmap and set scale
            pixmap = QPixmap.fromImage(processed_image)
            self.pixmap_item.setPixmap(pixmap)
            self.pixmap_item.setScale(display_scale)
            
            print(f"Display: {processed_width}x{processed_height}px -> scaled {display_scale:.2f}x to maintain size")

    def set_resolution(self, scale: float):
        """Set resolution scale for the image"""
        if self.document:
            self.document.settings.scale_factor = scale
            self.document.update_processed_image()
            self.refresh_display()
            # Update dropdown to match
            for i in range(self.resolution_combo.count()):
                if self.resolution_combo.itemData(i) == scale:
                    self.resolution_combo.setCurrentIndex(i)
                    break

    def toggle_grayscale(self, enabled: bool):
        """Toggle grayscale view"""
        if self.document:
            self.document.settings.grayscale_enabled = enabled
            self.document.update_processed_image()
            self.refresh_display()
            print(f"Grayscale: {enabled}")

    # =========================
    # COLOR PICKER
    # =========================
    def choose_color(self):
        color = QColorDialog.getColor()
        if color.isValid():
            # Make the selected color translucent (150/255 = ~60% opaque)
            color.setAlpha(150)
            self.graphics_view.set_current_color(color)

    # =========================
    # ANNOTATION ACTIONS
    # =========================
    def save_annotations(self):
        base, _ = os.path.splitext(self.image["filepath"])
        annotation_file = base + "_annotations.json"
        self.graphics_view.save_annotations(annotation_file)
        QMessageBox.information(self, "Success", "Annotations saved")

    def clear_annotations(self):
        """Clear all annotations with confirmation"""
        if not self.graphics_view.drawn_items:
            return
            
        reply = QMessageBox.question(
            self, "Clear All",
            "Are you sure you want to clear all annotations?",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            for item in self.graphics_view.drawn_items[:]:
                self.graphics_view.scene().removeItem(item)
            self.graphics_view.drawn_items.clear()
            self.graphics_view.push_state()
            print("All annotations cleared")

    def closeEvent(self, event):
        if self.graphics_view.has_unsaved_changes:
            reply = QMessageBox.question(
                self, "Unsaved Changes",
                "You have unsaved changes. Save before closing?",
                QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel
            )
            if reply == QMessageBox.Save:
                self.save_annotations()
                event.accept()
            elif reply == QMessageBox.Discard:
                event.accept()
            else:
                event.ignore()
        else:
            event.accept()