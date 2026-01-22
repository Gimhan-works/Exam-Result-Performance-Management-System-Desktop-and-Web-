import sys
import os
import shutil
import sqlite3
import json
import time 
import ctypes # අලුතින් එකතු කළා (Taskbar Icon fix සඳහා)

# Suppress GRPC/ALTS Warnings
os.environ["GRPC_VERBOSITY"] = "ERROR"
os.environ["GRPC_POLL_STRATEGY"] = "epoll1"

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QPushButton, QLabel, QFrame, QStackedWidget, QGridLayout, 
    QScrollArea, QDialog, QProgressBar, QGraphicsDropShadowEffect
)
from PySide6.QtCore import Qt, Signal, QTimer, QThread, QObject, QSize
from PySide6.QtGui import QLinearGradient, QColor, QPainter, QFont, QIcon, QPixmap

# --- IMPORTS ---
from hotel_test_student_page import *
from hotel_test_analysis_page import AnalysisPage 
from hotel_test_cloud_manager import CloudManager 

# ==========================================
# PATH HANDLING FOR EXE
# ==========================================
def get_base_path():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    else:
        return os.path.dirname(os.path.abspath(__file__))

def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

# ==========================================
# CONSTANTS & STYLES
# ==========================================
STYLE_SCROLLBAR = """
    QScrollBar:vertical {
        border: none;
        background: #f1f5f9;
        width: 10px;
        border-radius: 5px;
    }
    QScrollBar::handle:vertical {
        background: #cbd5e1;
        min-height: 20px;
        border-radius: 5px;
    }
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
        height: 0px;
    }
"""

# ==========================================
# WORKER THREAD
# ==========================================
class LoadingWorker(QThread):
    progress_update = Signal(int, str)
    finished_loading = Signal()

    def run(self):
        steps = [
            (10, "Initializing UI Components..."),
            (30, "Importing Modules..."),
            (50, "Connecting to Database..."),
            (70, "Checking Cloud Services..."),
            (90, "Finalizing Setup..."),
            (100, "Starting GIMI Hotel Test...")
        ]
        
        for progress, msg in steps:
            time.sleep(0.4) 
            self.progress_update.emit(progress, msg)
        
        time.sleep(0.5)
        self.finished_loading.emit()

# ==========================================
# MODERN SPLASH SCREEN
# ==========================================
# ==========================================
# MODERN SPLASH SCREEN (Updated Style)
# ==========================================
class ModernSplashScreen(QWidget):
    def __init__(self):
        super().__init__()
        # 1. Window Size එක කලින් එකේ වගේම 450x400 ලෙස සැකසීම
        self.setFixedSize(450, 400) 
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)

        # Layout Setup
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)

        # Main Background Frame
        self.frame = QFrame()
        self.frame.setStyleSheet("""
            QFrame {
                background-color: #FFFFFF;
                border-radius: 15px;
                border: none; 
            }
        """)
        
        # Drop Shadow
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(25)
        shadow.setXOffset(0)
        shadow.setYOffset(5)
        shadow.setColor(QColor(0, 0, 0, 40))
        self.frame.setGraphicsEffect(shadow)

        frame_layout = QVBoxLayout(self.frame)
        frame_layout.setContentsMargins(20, 20, 20, 20)
        frame_layout.setAlignment(Qt.AlignCenter)

        layout.addWidget(self.frame)

        # --- Logo Area ---
        self.logo_label = QLabel()
        self.logo_label.setAlignment(Qt.AlignCenter)
        
        # Resource path එක භාවිතා කර Logo එක ගැනීම
        logo_path = resource_path("logo.png")
        
        if os.path.exists(logo_path):
            pixmap = QPixmap(logo_path)
            # ZOOM: Image එකේ ප්‍රමාණය 280x280 දක්වා වැඩි කිරීම
            scaled_pixmap = pixmap.scaled(280, 280, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self.logo_label.setPixmap(scaled_pixmap)
        else:
            self.logo_label.setText("GIMI HOTEL")
            self.logo_label.setStyleSheet("font-size: 32px; font-weight: bold; color: #003366;")

        frame_layout.addWidget(self.logo_label)
        frame_layout.addSpacing(20)

        # --- Progress Bar ---
        self.progress_bar = QProgressBar()
        self.progress_bar.setFixedHeight(4)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                background-color: #ECEFF1;
                border-radius: 2px;
                border: none;
            }
            QProgressBar::chunk {
                background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:0, 
                                                  stop:0 #004e92, stop:1 #000428);
                border-radius: 2px;
            }
        """)
        frame_layout.addWidget(self.progress_bar)
        
        # --- Status Label ---
        self.status_label = QLabel("Initializing System...")
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setStyleSheet("""
            color: #78909C;
            font-family: 'Segoe UI', sans-serif;
            font-size: 10pt;
            font-weight: 500;
            margin-top: 10px;
        """)
        frame_layout.addWidget(self.status_label)

        self.center_on_screen()

        # --- Internal Animation Logic ---
        self.target_progress = 0
        self.current_progress = 0
        
        self.animation_timer = QTimer()
        self.animation_timer.timeout.connect(self._animate_progress)
        self.animation_timer.start(20)

    def center_on_screen(self):
        screen = QApplication.primaryScreen().availableGeometry()
        size = self.geometry()
        self.move(
            (screen.width() - size.width()) // 2,
            (screen.height() - size.height()) // 2
        )

    def set_target_progress(self, value, text):
        self.target_progress = value
        self.status_label.setText(text)

    def _animate_progress(self):
        if self.current_progress < self.target_progress:
            diff = self.target_progress - self.current_progress
            step = max(1, diff // 10) 
            if diff > 10: step = 2
            
            self.current_progress += step
            if self.current_progress > 100:
                self.current_progress = 100
            
            self.progress_bar.setValue(self.current_progress)
            
    def finish(self, main_window):
        self.animation_timer.stop()
        main_window.showMaximized()
        self.close()
# ==========================================
# CUSTOM WIDGETS
# ==========================================
class FolderItem(QFrame):
    clicked = Signal(object) 
    def __init__(self, name, parent=None):
        super().__init__(parent)
        self.name = name
        self.setFixedSize(140, 150)
        self.setCursor(Qt.PointingHandCursor)
        self.is_selected = False
        self.setFocusPolicy(Qt.NoFocus) 
        self.default_style = f"QFrame {{ background-color: white; border: none; border-radius: 12px; }} QFrame:hover {{ background-color: #f1f5f9; }}"
        self.selected_style = f"QFrame {{ background-color: {COLOR_ACCENT_BLUE}; border: none; border-radius: 12px; }}"
        self.setStyleSheet(self.default_style)
        layout = QVBoxLayout(self); layout.setContentsMargins(10, 15, 10, 10); layout.setSpacing(5)
        self.icon_lbl = QLabel(); self.icon_lbl.setAlignment(Qt.AlignCenter)
        
        pixmap = QPixmap(resource_path("folder.png"))
        if not pixmap.isNull(): 
             self.icon_lbl.setPixmap(pixmap.scaled(70, 70, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        else:
             self.icon_lbl.setText("📂"); 
             self.icon_lbl.setStyleSheet("font-size: 42pt; background: transparent; border: none;")
        
        self.name_lbl = QLabel(name); self.name_lbl.setAlignment(Qt.AlignCenter); self.name_lbl.setWordWrap(True)
        self.name_lbl.setStyleSheet(f"font-family: '{FONT_FAMILY}'; font-size: 11pt; font-weight: 600; color: {COLOR_TEXT_MAIN}; background: transparent; border: none;")
        layout.addWidget(self.icon_lbl); layout.addWidget(self.name_lbl)
        
    def set_selected(self, selected):
        self.is_selected = selected
        if selected:
            self.setStyleSheet(self.selected_style)
            self.name_lbl.setStyleSheet(f"font-family: '{FONT_FAMILY}'; font-size: 11pt; font-weight: 600; color: white; background: transparent; border: none;")
        else:
            self.setStyleSheet(self.default_style)
            self.name_lbl.setStyleSheet(f"font-family: '{FONT_FAMILY}'; font-size: 11pt; font-weight: 600; color: {COLOR_TEXT_MAIN}; background: transparent; border: none;")
        
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton: self.clicked.emit(self)
        super().mousePressEvent(event)

# ==========================================
# DASHBOARD PAGE
# ==========================================
class DashboardPage(QWidget):
    def __init__(self, data_path):
        super().__init__()
        self.data_path = data_path
        self.selected_folder_item = None 
        self.cloud_manager = CloudManager(self)
        if not os.path.exists(self.data_path):
            try: os.makedirs(self.data_path)
            except: pass
        self.initUI()
        self.refresh_folders()

    def initUI(self):
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.setSpacing(0)
        self.setStyleSheet(STYLE_DASHBOARD_BG)
        
        header_widget = QWidget(); header_widget.setFixedHeight(250); header_widget.setObjectName("HeaderSection")
        header_widget.setStyleSheet(f"#HeaderSection {{ background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {COLOR_HEADER_START}, stop:0.6 {COLOR_HEADER_MID}, stop:1 {COLOR_HEADER_END}); }}")
        header_layout = QVBoxLayout(header_widget); header_layout.setContentsMargins(40, 40, 40, 30); header_layout.setAlignment(Qt.AlignCenter) 
        
        title_box = QVBoxLayout(); title_box.setAlignment(Qt.AlignCenter)
        
        title = QLabel("GIMI Hotel Test Result System"); 
        title.setFont(QFont(FONT_FAMILY, 28, QFont.Bold)); 
        title.setStyleSheet("color: white; background: transparent;"); 
        title.setAlignment(Qt.AlignCenter)
        
        subtitle = QLabel("Manage student marks and generate reports efficiently."); 
        subtitle.setFont(QFont(FONT_FAMILY, 12)); 
        subtitle.setStyleSheet("color: rgba(255,255,255, 0.7); background: transparent; margin-top: 5px;"); 
        subtitle.setAlignment(Qt.AlignCenter)
        
        title_box.addWidget(title); title_box.addWidget(subtitle); 
        header_layout.addLayout(title_box)
        self.main_layout.addWidget(header_widget)
        
        content_area = QWidget(); content_layout = QVBoxLayout(content_area); content_layout.setContentsMargins(40, 30, 40, 30); content_layout.setSpacing(20)
        actions_layout = QHBoxLayout(); actions_layout.setSpacing(15)
        
        self.btn_create = self.create_action_btn("＋ Create Folder", COLOR_ACCENT_GREEN, True)
        self.btn_rename = self.create_action_btn("✏ Rename", COLOR_ACCENT_ORANGE, True)
        self.btn_delete = self.create_action_btn("🗑 Delete", COLOR_ACCENT_RED, False) 
        self.btn_calculate = self.create_action_btn("🧮 Calculate", COLOR_ACCENT_BLUE, True)
        self.btn_sync = self.create_action_btn("☁ Sync Cloud", "#6366f1", True)
        self.btn_result_release = self.create_action_btn("🚀 Result Release", "#4b0082", True) 

        self.btn_create.clicked.connect(self.on_create_folder)
        self.btn_result_release.clicked.connect(self.on_result_release)
        self.btn_delete.clicked.connect(self.on_delete_folder)
        self.btn_rename.clicked.connect(self.on_rename_folder)
        self.btn_calculate.clicked.connect(self.on_calculate)
        self.btn_sync.clicked.connect(self.on_sync_clicked)
        
        actions_layout.addWidget(self.btn_create)
        line = QFrame(); line.setFrameShape(QFrame.VLine); line.setStyleSheet("color: #cbd5e1;"); actions_layout.addWidget(line)
        actions_layout.addWidget(self.btn_rename)
        actions_layout.addWidget(self.btn_delete)
        actions_layout.addStretch()
        actions_layout.addWidget(self.btn_calculate)
        actions_layout.addWidget(self.btn_sync) 
        actions_layout.addWidget(self.btn_result_release) 
        
        content_layout.addLayout(actions_layout)
        scroll = QScrollArea(); scroll.setWidgetResizable(True); scroll.setStyleSheet(STYLE_SCROLLBAR + "QScrollArea { border: none; background: transparent; }")
        self.grid_container = QWidget(); self.grid_container.setStyleSheet("background: transparent;")
        self.folder_grid = QGridLayout(self.grid_container); self.folder_grid.setSpacing(25); self.folder_grid.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        scroll.setWidget(self.grid_container); content_layout.addWidget(scroll); self.main_layout.addWidget(content_area)
        
    def create_action_btn(self, text, color_hex, allow_enter=True):
        btn = QPushButton(text); btn.setMinimumWidth(140); btn.setFixedHeight(42); btn.setCursor(Qt.PointingHandCursor)
        btn.setAutoDefault(allow_enter)
        btn.setStyleSheet(STYLE_ACTION_BTN.format(color=color_hex, hover_color=QColor(color_hex).lighter(110).name(), pressed_color=QColor(color_hex).darker(110).name(), font=FONT_FAMILY))
        add_shadow(btn, blur=10, opacity=20, y_offset=2); return btn
        
    def refresh_folders(self):
        for i in reversed(range(self.folder_grid.count())):
            w = self.folder_grid.itemAt(i).widget(); 
            if w: w.setParent(None)
        self.selected_folder_item = None 
        try:
            items = os.listdir(self.data_path)
            folders = sorted([d for d in items if os.path.isdir(os.path.join(self.data_path, d))])
            if not folders: self.show_empty_state()
            else:
                for index, f_name in enumerate(folders):
                    item = FolderItem(f_name); item.clicked.connect(self.on_folder_selected)
                    r, c = divmod(index, 6); self.folder_grid.addWidget(item, r, c)
        except Exception as e: print(f"Error: {e}")
        
    def show_empty_state(self):
        l = QLabel("No folders found.\nCreate a new folder to get started."); l.setAlignment(Qt.AlignCenter)
        l.setStyleSheet(f"color: {COLOR_TEXT_MUTED}; font-size: 14pt; font-family: '{FONT_FAMILY}'; margin-top: 50px;")
        self.folder_grid.addWidget(l, 0, 0, 1, 4)
        
    def on_folder_selected(self, item):
        if self.selected_folder_item: self.selected_folder_item.set_selected(False)
        self.selected_folder_item = item; self.selected_folder_item.set_selected(True)
        
    def show_message(self, title, msg, mode="info"): 
        ModernMessageDialog(title, msg, mode, self).exec()
    
    def on_create_folder(self):
        dlg = ModernInputDialog("Create Folder", "Folder Name (4 Digits):", validate_folder=True, parent=self)
        if dlg.exec() == QDialog.Accepted:
            new_path = os.path.join(self.data_path, dlg.value)
            if os.path.exists(new_path): 
                self.show_message("Already Exists", "A folder with this name already exists.", "error")
            else:
                try: 
                    os.makedirs(new_path)
                    with open(os.path.join(new_path, "hotel_data.db"), 'w') as fp: pass 
                    self.refresh_folders()
                    self.show_message("Success", f"Folder '{dlg.value}' created.", "success")
                except Exception as e: 
                    self.show_message("Error", f"Could not create folder: {e}", "error")
                    if os.path.exists(new_path):
                        try: shutil.rmtree(new_path)
                        except: pass
                
    def on_delete_folder(self):
        if not self.selected_folder_item: self.show_message("Selection Required", "Please select a folder first.", "error"); return
        folder_name = self.selected_folder_item.name
        if ModernMessageDialog("Delete Folder", f"Are you sure you want to permanently delete '{folder_name}' and all its content?", "question", self).exec() == QDialog.Accepted:
            try: 
                shutil.rmtree(os.path.join(self.data_path, folder_name))
                self.refresh_folders()
                self.show_message("Deleted", "Folder deleted successfully.", "success")
            except Exception as e: self.show_message("Error", f"Could not delete folder: {e}", "error")
            
    def on_rename_folder(self):
        if not self.selected_folder_item: self.show_message("Selection Required", "Please select a folder first.", "error"); return
        old_name = self.selected_folder_item.name
        dlg = ModernInputDialog("Rename Folder", "Enter new name:", default_value=old_name, validate_folder=True, parent=self)
        if dlg.exec() == QDialog.Accepted:
            new_name = dlg.value; 
            if new_name == old_name: return
            new_path = os.path.join(self.data_path, new_name)
            if os.path.exists(new_path): self.show_message("Already Exists", "A folder with this name already exists.", "error"); return
            try: 
                old_db_path = os.path.join(self.data_path, old_name, "hotel_data.db")
                new_db_path = os.path.join(self.data_path, new_name, "hotel_data.db")
                os.rename(os.path.join(self.data_path, old_name), new_path)
                if os.path.exists(old_db_path):
                    os.rename(old_db_path, new_db_path)
                self.refresh_folders()
                self.show_message("Updated", "Folder renamed successfully.", "success")
            except Exception as e: self.show_message("Error", f"Could not rename folder: {e}", "error")
    
    def on_calculate(self):
        if not self.selected_folder_item: 
            self.show_message("Selection Required", "Please select a folder to calculate.", "error")
            return
        
        folder_name = self.selected_folder_item.name
        confirm = ModernMessageDialog(
            "Confirm Calculation", 
            f"Are you sure you want to calculate results for '{folder_name}'?\nThis will overwrite any existing calculation data.",
            "question", 
            self,
            action_text="Calculate",
            action_color=COLOR_ACCENT_BLUE
        )
        if confirm.exec() != QDialog.Accepted: return

        folder_path = os.path.join(self.data_path, folder_name)
        db_path = os.path.join(folder_path, "hotel_data.db")
        json_path = os.path.join(folder_path, f"{folder_name}.json")

        if not os.path.exists(db_path):
            self.show_message("Error", "Database file not found.", "error"); return

        conn = None
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            cursor.execute("DROP TABLE IF EXISTS results")
            cursor.execute("""
                CREATE TABLE results (
                    student_id TEXT,
                    name TEXT,
                    school TEXT,
                    mcq_marks INTEGER,
                    mcq_rank INTEGER,
                    essay_marks REAL,
                    essay_rank INTEGER,
                    total_marks REAL,
                    total_rank INTEGER
                )
            """)
            cursor.execute("SELECT id, name, school, mcq, essay FROM students")
            students = cursor.fetchall()
            if not students: self.show_message("Info", "No students found to calculate.", "info"); return

            processed_data = []
            for s in students:
                s_id, name, school, mcq, raw_essay = s
                essay_converted = round(raw_essay / 4.0, 2)
                total = mcq + essay_converted
                processed_data.append({
                    'id': s_id, 'name': name, 'school': school,
                    'mcq': mcq, 'essay': essay_converted, 'total': total,
                    'mcq_rank': 0, 'essay_rank': 0, 'total_rank': 0
                })

            def assign_ranks(data, value_key, rank_key):
                data.sort(key=lambda x: x[value_key], reverse=True)
                rank = 1
                for i in range(len(data)):
                    if i > 0 and data[i][value_key] < data[i-1][value_key]:
                        rank = i + 1
                    data[i][rank_key] = rank

            assign_ranks(processed_data, 'mcq', 'mcq_rank')
            assign_ranks(processed_data, 'essay', 'essay_rank')
            assign_ranks(processed_data, 'total', 'total_rank')

            for p in processed_data:
                cursor.execute("""
                    INSERT INTO results VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (p['id'], p['name'], p['school'], p['mcq'], p['mcq_rank'], 
                      p['essay'], p['essay_rank'], p['total'], p['total_rank']))
            conn.commit()

            count = len(processed_data)
            sum_mcq = sum(p['mcq'] for p in processed_data)
            sum_essay = sum(p['essay'] for p in processed_data)
            sum_total = sum(p['total'] for p in processed_data)
            avg_mcq = round(sum_mcq / count, 2) if count > 0 else 0
            avg_essay = round(sum_essay / count, 2) if count > 0 else 0
            avg_total = round(sum_total / count, 2) if count > 0 else 0

            def get_leaderboard(data, rank_key, mark_key):
                sorted_d = sorted(data, key=lambda x: x[rank_key])
                lb = []
                for item in sorted_d:
                    if item[rank_key] <= 10:
                        lb.append({
                            "Rank": item[rank_key],
                            "id": item['id'],
                            "name": item['name'],
                            "school": item['school'],
                            "marks": item[mark_key]
                        })
                return lb

            json_data = {
                "class_year": folder_name,
                "class_mcq_average": avg_mcq,
                "class_essay_average": avg_essay,
                "class_total_average": avg_total,
                "mcq_leaderboard": get_leaderboard(processed_data, 'mcq_rank', 'mcq'),
                "essay_leaderboard": get_leaderboard(processed_data, 'essay_rank', 'essay'),
                "total_leaderboard": get_leaderboard(processed_data, 'total_rank', 'total')
            }

            with open(json_path, 'w', encoding='utf-8') as f:
                json.dump(json_data, f, indent=4)
            self.show_message("Calculation Complete", "Results calculated and saved successfully.", "success")
        except Exception as e:
            self.show_message("Error", f"Calculation failed: {e}", "error")
        finally:
            if conn: conn.close()

    def on_result_release(self):
        self.cloud_manager.handle_github_release()

    def on_sync_clicked(self):
        if not self.selected_folder_item: self.show_message("Selection Required", "Please select a folder to sync.", "error"); return
        self.cloud_manager.handle_sync(self.selected_folder_item.name)
    
    def get_folder_list(self):
        try:
            items = os.listdir(self.data_path)
            folders = sorted([d for d in items if os.path.isdir(os.path.join(self.data_path, d))])
            return folders
        except: return []

# ==========================================
# NAVIGATION
# ==========================================
class NavigationButton(QPushButton):
    def __init__(self, text, icon="", parent=None):
        super().__init__(parent)
        self.setText(f"{icon}  {text}")
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.NoFocus)

        self.default_style = """
        QPushButton {
            background-color: transparent;
            color: rgba(255, 255, 255, 0.85);
            text-align: left;
            padding: 14px 24px;
            margin: 4px 16px;
            border-radius: 8px;
            font-family: 'Segoe UI', Arial, sans-serif;
            font-size: 12pt;
            border: none;
            outline: none;
        }
        """
        self.hover_style = """
        QPushButton {
            background-color: rgba(255, 255, 255, 0.12);
            color: white;
            text-align: left;
            padding: 14px 24px;
            margin: 4px 16px;
            border-radius: 8px;
            font-family: 'Segoe UI', Arial, sans-serif;
            font-size: 12pt;
            border: none;
            outline: none;
        }
        """
        self.active_style = """
        QPushButton {
            background-color: rgba(255, 255, 255, 0.28);
            color: white;
            text-align: left;
            padding: 14px 24px;
            margin: 4px 16px;
            border-radius: 8px;
            font-family: 'Segoe UI', Arial, sans-serif;
            font-size: 12pt;
            font-weight: 600;
            border: none;
            outline: none;
        }
        """
        self.setStyleSheet(self.default_style)
        self.active = False

    def setActive(self, active):
        self.active = active
        self.setStyleSheet(self.active_style if active else self.default_style)
    def enterEvent(self, event):
        if not self.active: self.setStyleSheet(self.hover_style)
    def leaveEvent(self, event):
        if not self.active: self.setStyleSheet(self.default_style)

class GradientFrame(QFrame):
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        gradient = QLinearGradient(0, 0, 0, self.height())
        gradient.setColorAt(0, QColor("#001733"))
        gradient.setColorAt(1, QColor("#003366"))
        painter.fillRect(self.rect(), gradient)

class NavigationPanel(QWidget):
    navigation_changed = Signal(str, str)
    def __init__(self):
        super().__init__()
        self.buttons = []
        self.current_index = 0
        self.initUI()
    def initUI(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 32, 0, 20)
        layout.setSpacing(8)
        nav_items = [("📊", "Dashboard", "dashboard"), ("👨‍🎓", "Students", "students"), ("📈", "Analysis", "analysis")]
        for icon, text, btn_id in nav_items:
            btn = NavigationButton(text, icon)
            btn.setProperty("btn_id", btn_id)
            btn.setProperty("btn_text", text)
            btn.clicked.connect(lambda _, b=btn_id, t=text: self.activate_by_id(b, t))
            layout.addWidget(btn)
            self.buttons.append(btn)
        layout.addStretch()
        version_lbl = QLabel("v1.0.1 ")
        version_lbl.setAlignment(Qt.AlignCenter)
        version_lbl.setStyleSheet("""QLabel {color: rgba(255,255,255,0.4); font-size: 9pt; padding: 12px 24px;}""")
        layout.addWidget(version_lbl)
        self.activate_index(0)
    def activate_index(self, index):
        self.current_index = index
        for btn in self.buttons: btn.setActive(False)
        btn = self.buttons[index]
        btn.setActive(True)
        self.navigation_changed.emit(btn.property("btn_id"), btn.property("btn_text"))
    def activate_by_id(self, btn_id, btn_text):
        for i, btn in enumerate(self.buttons):
            if btn.property("btn_id") == btn_id:
                self.activate_index(i)
                break

# ==========================================
# WORKSPACE AREA
# ==========================================
class WorkspaceArea(QWidget):
    def __init__(self):
        super().__init__()
        self.stack = QStackedWidget()
        base_dir = get_base_path()
        data_path = os.path.join(base_dir, "GIMI_Data")
        self.dashboard_page = DashboardPage(data_path) 
        self.students_page = StudentsPage(data_path) 
        self.analysis_page = AnalysisPage(data_path) 
        self.stack.addWidget(self.dashboard_page) 
        self.stack.addWidget(self.students_page) 
        self.stack.addWidget(self.analysis_page) 
        self.pages = {"dashboard": self.dashboard_page, "students": self.students_page, "analysis": self.analysis_page}
        self.initUI()
    def initUI(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.stack)
    def switch_page(self, page_id, page_title):
        if page_id in self.pages: self.stack.setCurrentWidget(self.pages[page_id])

# ==========================================
# MAIN WINDOW
# ==========================================
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("GIMI Hotel Test")
        self.setWindowFlags(Qt.Window | Qt.WindowMinimizeButtonHint | Qt.WindowMaximizeButtonHint | Qt.WindowCloseButtonHint)
        self.initUI()
    def initUI(self):
        central = QWidget()
        self.setCentralWidget(central)
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        nav_bg = GradientFrame()
        nav_bg.setFixedWidth(260)
        nav_layout = QVBoxLayout(nav_bg)
        nav_layout.setContentsMargins(0, 0, 0, 0)
        self.nav = NavigationPanel()
        self.nav.navigation_changed.connect(self.on_navigation_changed)
        nav_layout.addWidget(self.nav)
        self.workspace = WorkspaceArea()
        layout.addWidget(nav_bg)
        layout.addWidget(self.workspace, 1)
    def on_navigation_changed(self, tab_id, tab_name):
        self.workspace.switch_page(tab_id, tab_name)

# ==========================================
# ENTRY POINT
# ==========================================
if __name__ == "__main__":
    # --- FIX: TASKBAR ICON ---
    # Windows Taskbar Icon Fix
    myappid = 'gimi.hotel.test.1.0' 
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)

    app = QApplication(sys.argv)
    app.setFont(QFont("Segoe UI", 10))

    # --- FIX: WINDOW ICON ---
    # Use resource_path so EXE finds it
    icon_path = resource_path("icon.ico")
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))
        
    splash = ModernSplashScreen()
    splash.show()
    
    loader = LoadingWorker()
    main_window = None 

    def on_loading_finished():
        global main_window
        main_window = MainWindow()
        #screen = app.primaryScreen()
      #  if screen:
            #screen_geometry = screen.availableGeometry()
           # main_window.setGeometry(screen_geometry)
        splash.finish(main_window)

    loader.progress_update.connect(splash.set_target_progress)
    loader.finished_loading.connect(on_loading_finished)
    
    loader.start()
    sys.exit(app.exec())
