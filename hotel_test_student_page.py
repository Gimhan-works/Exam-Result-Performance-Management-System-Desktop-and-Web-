import sys
import os
import sqlite3
import csv
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QFrame, 
    QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView, 
    QDialog, QFormLayout, QLineEdit, QComboBox, QGraphicsDropShadowEffect, 
    QSpinBox, QFileDialog
)
from PySide6.QtCore import Qt, QRegularExpression, QTimer
from PySide6.QtGui import (
    QColor, QFont, QIntValidator, QRegularExpressionValidator, 
    QShortcut, QKeySequence, QDoubleValidator
)

# ==========================================
# CONSTANTS & STYLES (SHARED)
# ==========================================

def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

# --- Theme Colors ---
COLOR_PRIMARY_BG = "#f8fafc"       
COLOR_DIALOG_BG = "#f1f5f9"        
COLOR_HEADER_START = "#1e1b4b"     
COLOR_HEADER_MID = "#312e81"       
COLOR_HEADER_END = "#4c1d95"       
COLOR_ACCENT_BLUE = "#3b82f6"      
COLOR_ACCENT_GREEN = "#10b981"     
COLOR_ACCENT_RED = "#ef4444"       
COLOR_ACCENT_ORANGE = "#f59e0b"    
COLOR_ACCENT_PURPLE = "#8b5cf6"    
COLOR_TEXT_MAIN = "#0f172a"        
COLOR_TEXT_MUTED = "#64748b"       

FONT_FAMILY = "Segoe UI"

# --- Stylesheets ---
STYLE_DASHBOARD_BG = f"background-color: {COLOR_PRIMARY_BG};"

STYLE_ACTION_BTN = """
    QPushButton {{
        background-color: {color};
        color: white;
        border: none;
        padding: 6px 16px; 
        border-radius: 6px;
        font-family: '{font}';
        font-weight: 600;
        font-size: 10pt;
        min-width: 80px; 
    }}
    QPushButton:hover {{
        background-color: {hover_color};
        margin-top: -2px;
    }}
    QPushButton:pressed {{
        background-color: {pressed_color};
        margin-top: 0px;
    }}
    QPushButton:focus {{
        outline: none;
        border: 2px solid #cbd5e1; 
    }}
"""

STYLE_INPUT = f"""
    QLineEdit, QComboBox, QDateEdit, QSpinBox {{
        border: 1px solid #cbd5e1;
        border-radius: 6px;
        padding: 6px 10px; 
        font-size: 10pt; 
        font-family: '{FONT_FAMILY}';
        background-color: #ffffff;
        color: {COLOR_TEXT_MAIN};
    }}
    QLineEdit:focus, QComboBox:focus, QDateEdit:focus, QSpinBox:focus {{
        border: 1px solid {COLOR_ACCENT_BLUE};
        background-color: #ffffff;
        outline: none;
    }}
    QComboBox::drop-down {{ border: none; }}
"""

STYLE_TABLE = f"""
    QTableWidget {{
        background-color: white;
        alternate-background-color: #f8fafc;
        gridline-color: #e2e8f0;
        border: 1px solid #cbd5e1;
        border-radius: 8px;
        font-family: '{FONT_FAMILY}';
        font-size: 10pt;
        outline: none; 
    }}
    QTableWidget::item:focus {{
        border: none;
        outline: none;
    }}
    QHeaderView::section {{
        background-color: #334155; 
        color: white;
        padding: 8px;
        border: none;
        border-right: 1px solid #475569;
        font-weight: 600;
        font-family: '{FONT_FAMILY}';
    }}
    QTableWidget::item {{
        padding: 6px;
        border-bottom: 1px solid #f1f5f9;
        color: {COLOR_TEXT_MAIN};
    }}
    QTableWidget::item:selected {{
        background-color: #e0e7ff; 
        color: {COLOR_HEADER_MID};
        border: none;
    }}
"""

def add_shadow(widget, blur=30, opacity=40, y_offset=8):
    shadow = QGraphicsDropShadowEffect(widget)
    shadow.setBlurRadius(blur)
    shadow.setColor(QColor(0, 0, 0, opacity))
    shadow.setOffset(0, y_offset)
    widget.setGraphicsEffect(shadow)

# ==========================================
# BASE DIALOGS (SHARED)
# ==========================================

class BaseModernDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Dialog)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFixedWidth(450)

    def setup_ui(self, title_text, subtitle_text=""):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)

        self.container = QFrame()
        self.container.setStyleSheet(f"""
            QFrame {{
                background-color: {COLOR_DIALOG_BG}; 
                border: 0.3px solid #cbd5e1;
                border-radius: 16px;
            }}
        """)
        add_shadow(self.container)
        
        container_layout = QVBoxLayout(self.container)
        container_layout.setContentsMargins(0, 0, 0, 0)
        container_layout.setSpacing(0)

        header = QFrame()
        header.setStyleSheet(f"""
            background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {COLOR_HEADER_START}, stop:1 {COLOR_HEADER_MID});
            border-top-left-radius: 15px;
            border-top-right-radius: 15px;
            border-bottom: none;
        """)
        header_layout = QVBoxLayout(header)
        header_layout.setContentsMargins(25, 20, 25, 20)
        
        t_lbl = QLabel(title_text)
        t_lbl.setStyleSheet(f"font-size: 14pt; font-weight: 700; color: white; font-family: '{FONT_FAMILY}'; border: none;")
        header_layout.addWidget(t_lbl)

        if subtitle_text:
            s_lbl = QLabel(subtitle_text)
            s_lbl.setStyleSheet(f"font-size: 10pt; color: #e2e8f0; font-family: '{FONT_FAMILY}'; border: none;")
            header_layout.addWidget(s_lbl)
        
        container_layout.addWidget(header)

        self.body_frame = QFrame()
        self.body_frame.setStyleSheet("border: none; background: transparent;")
        self.body_layout = QVBoxLayout(self.body_frame)
        self.body_layout.setContentsMargins(30, 25, 30, 25)
        self.body_layout.setSpacing(15)
        container_layout.addWidget(self.body_frame)

        self.footer_frame = QFrame()
        self.footer_frame.setStyleSheet(f"""
            background-color: #f8fafc; 
            border-bottom-left-radius: 15px; 
            border-bottom-right-radius: 15px; 
            border-top: 1px solid #e2e8f0;
        """)
        self.footer_layout = QHBoxLayout(self.footer_frame)
        self.footer_layout.setContentsMargins(20, 20, 20, 20)
        self.footer_layout.addStretch()
        container_layout.addWidget(self.footer_frame)

        layout.addWidget(self.container)

    def add_button(self, text, color, slot, is_primary=False):
        btn = QPushButton(text)
        btn.setCursor(Qt.PointingHandCursor)
        btn.setAutoDefault(False)
        btn.setDefault(False)
            
        bg_color = color
        hover_color = QColor(color).lighter(110).name()
        
        if not is_primary:
            style = f"""
                QPushButton {{
                    background-color: white; color: {COLOR_TEXT_MAIN};
                    border: 1px solid #cbd5e1; padding: 8px 16px;
                    border-radius: 6px; font-family: '{FONT_FAMILY}'; font-weight: 600;
                    min-width: 80px;
                }}
                QPushButton:hover {{ background-color: #f8fafc; }}
            """
        else:
            style = f"""
                QPushButton {{
                    background-color: {bg_color}; color: white;
                    border: none; padding: 8px 24px;
                    border-radius: 6px; font-family: '{FONT_FAMILY}'; font-weight: 600;
                    min-width: 90px;
                }}
                QPushButton:hover {{ background-color: {hover_color}; }}
            """
        btn.setStyleSheet(style)
        btn.clicked.connect(slot)
        self.footer_layout.addWidget(btn)
        return btn

class ModernMessageDialog(BaseModernDialog):
    def __init__(self, title, message, mode="info", parent=None, action_text=None, action_color=None):
        super().__init__(parent)
        subtitle_map = {"info": "Information", "success": "Success!", "error": "Error", "question": "Confirmation Required"}
        self.setup_ui(title, subtitle_map.get(mode, ""))
        content_box = QHBoxLayout()
        content_box.setSpacing(20)
        icon_lbl = QLabel()
        icon_char = "ℹ️"; color = COLOR_ACCENT_BLUE
        
        if mode == "error": icon_char, color = "⚠️", COLOR_ACCENT_RED
        elif mode == "success": icon_char, color = "✅", COLOR_ACCENT_GREEN
        elif mode == "question": 
            icon_char, color = "🗑️", COLOR_ACCENT_RED
            if action_text == "Replace": icon_char, color = "🔄", COLOR_ACCENT_ORANGE
                
        icon_lbl.setText(icon_char)
        icon_lbl.setStyleSheet(f"font-size: 32pt; background: transparent; border: none;")
        content_box.addWidget(icon_lbl, alignment=Qt.AlignTop)
        msg_lbl = QLabel(message); msg_lbl.setWordWrap(True)
        msg_lbl.setStyleSheet(f"color: {COLOR_TEXT_MUTED}; font-size: 10pt; line-height: 1.4; font-family: '{FONT_FAMILY}'; border: none; background: transparent;")
        content_box.addWidget(msg_lbl, 1)
        self.body_layout.addLayout(content_box)
        
        if mode == "question":
            self.add_button("Cancel", "#cbd5e1", self.reject, is_primary=False)
            btn_txt = action_text if action_text else "Delete"
            btn_col = action_color if action_color else COLOR_ACCENT_RED
            self.add_button(btn_txt, btn_col, self.accept, is_primary=True)
        else:
            self.btn_ok = self.add_button("OK", color, self.accept, is_primary=True)
            self.btn_ok.setDefault(True)
            self.btn_ok.setAutoDefault(True)
            self.btn_ok.setFocus()

class ModernInputDialog(BaseModernDialog):
    def __init__(self, title, label_text, default_value="", validate_folder=False, parent=None):
        super().__init__(parent)
        self.validate_folder = validate_folder
        self.value = None
        self.setup_ui(title, "Please enter the details below.")
        lbl = QLabel(label_text)
        lbl.setStyleSheet(f"color: {COLOR_TEXT_MAIN}; font-weight: 600; font-family: '{FONT_FAMILY}'; border: none; background: transparent;")
        self.body_layout.addWidget(lbl)
        self.input_field = QLineEdit(default_value)
        self.input_field.setStyleSheet(STYLE_INPUT)
        self.body_layout.addWidget(self.input_field)
        self.error_lbl = QLabel("")
        self.error_lbl.setStyleSheet(f"color: {COLOR_ACCENT_RED}; font-size: 9pt; font-family: '{FONT_FAMILY}'; border: none; background: transparent;")
        self.error_lbl.hide()
        self.body_layout.addWidget(self.error_lbl)
        self.add_button("Cancel", "#cbd5e1", self.reject, is_primary=False)
        confirm_text = "Create" if "Create" in title else "Save"
        color = COLOR_ACCENT_GREEN if "Create" in title else COLOR_ACCENT_BLUE
        
        self.btn_confirm = self.add_button(confirm_text, color, self.validate_and_accept, is_primary=True)
        self.btn_confirm.setDefault(True)
        self.btn_confirm.setAutoDefault(True)
        self.input_field.returnPressed.connect(self.btn_confirm.click) 

    def validate_and_accept(self):
        text = self.input_field.text().strip()
        if self.validate_folder:
            if len(text) != 4 or not text.isdigit():
                self.error_lbl.setText("Error: Name must be exactly 4 digits.")
                self.error_lbl.show(); return
            if text.startswith('0'):
                self.error_lbl.setText("Error: Name cannot start with 0.")
                self.error_lbl.show(); return
        elif not text:
             self.error_lbl.setText("Error: This field cannot be empty.")
             self.error_lbl.show(); return
        self.value = text
        self.accept()

# ==========================================
# STUDENT DIALOG
# ==========================================

class StudentDialog(BaseModernDialog):
    def __init__(self, year_fixed, parent=None, student_data=None):
        super().__init__(parent)
        self.student_data = {}
        title = "Edit Student" if student_data else "Add New Student"
        self.setup_ui(title, f"Class Year: {year_fixed}")
        self.year_fixed = year_fixed
        
        form = QFormLayout()
        form.setSpacing(15)
        form.setLabelAlignment(Qt.AlignLeft)
        lbl_style = f"font-weight: 600; color: {COLOR_TEXT_MAIN}; font-family: '{FONT_FAMILY}'; border: none; background: transparent;"
        
        # 1. Student ID
        self.id_edit = QLineEdit()
        self.id_edit.setStyleSheet(STYLE_INPUT)
        self.id_edit.setValidator(QRegularExpressionValidator(QRegularExpression("^[1-9][0-9]*$")))
        l1 = QLabel("Student ID: *"); l1.setStyleSheet(lbl_style); form.addRow(l1, self.id_edit)
        
        # 2. Name
        self.name_edit = QLineEdit()
        self.name_edit.setStyleSheet(STYLE_INPUT)
        self.name_edit.textEdited.connect(lambda text: self.force_title_case(self.name_edit, text))
        l2 = QLabel("Name: *"); l2.setStyleSheet(lbl_style); form.addRow(l2, self.name_edit)
        
        # 3. School
        self.school_edit = QLineEdit()
        self.school_edit.setStyleSheet(STYLE_INPUT)
        self.school_edit.textEdited.connect(lambda text: self.force_title_case(self.school_edit, text))
        l3 = QLabel("School:"); l3.setStyleSheet(lbl_style); form.addRow(l3, self.school_edit)

        # 4. MCQ Marks
        self.mcq_edit = QLineEdit()
        self.mcq_edit.setPlaceholderText("0-50")
        self.mcq_edit.setStyleSheet(STYLE_INPUT)
        self.mcq_edit.setValidator(QIntValidator(0, 50))
        l4 = QLabel("MCQ Marks (0-50): *"); l4.setStyleSheet(lbl_style); form.addRow(l4, self.mcq_edit)

        # 5. Essay Marks
        self.essay_edit = QLineEdit()
        self.essay_edit.setPlaceholderText("0-200")
        self.essay_edit.setStyleSheet(STYLE_INPUT)
        double_validator = QDoubleValidator(0.0, 200.0, 2)
        double_validator.setNotation(QDoubleValidator.StandardNotation)
        self.essay_edit.setValidator(double_validator)
        l5 = QLabel("Essay Marks (0-200): *"); l5.setStyleSheet(lbl_style); form.addRow(l5, self.essay_edit)

        self.body_layout.addLayout(form)
        
        self.add_button("Cancel", "#cbd5e1", self.reject, is_primary=False)
        self.btn_save = self.add_button("Save", COLOR_ACCENT_GREEN, self.validate_and_accept, is_primary=True)
        
        self.btn_save.setDefault(False) 
        self.btn_save.setAutoDefault(False)

        self.setTabOrder(self.id_edit, self.name_edit)
        self.setTabOrder(self.name_edit, self.school_edit)
        self.setTabOrder(self.school_edit, self.mcq_edit)
        self.setTabOrder(self.mcq_edit, self.essay_edit)
        self.setTabOrder(self.essay_edit, self.btn_save)

        self.id_edit.returnPressed.connect(self.name_edit.setFocus)
        self.name_edit.returnPressed.connect(self.school_edit.setFocus)
        self.school_edit.returnPressed.connect(self.mcq_edit.setFocus)
        self.mcq_edit.returnPressed.connect(self.essay_edit.setFocus)
        self.essay_edit.returnPressed.connect(self.btn_save.click)

        if student_data:
            self.id_edit.setText(student_data['id'])
            self.id_edit.setReadOnly(True) 
            self.name_edit.setText(student_data['name'])
            self.school_edit.setText(student_data['school'])
            self.mcq_edit.setText(str(student_data['mcq']))
            self.essay_edit.setText(str(student_data['essay']))

        QTimer.singleShot(0, self.id_edit.setFocus)

    def force_title_case(self, widget, text):
        if not text: return
        cursor_pos = widget.cursorPosition()
        formatted_text = text.title()
        if text != formatted_text:
            widget.blockSignals(True)
            widget.setText(formatted_text)
            widget.setCursorPosition(cursor_pos)
            widget.blockSignals(False)

    def validate_and_accept(self):
        sid = self.id_edit.text().strip()
        name = self.name_edit.text().strip()
        mcq_str = self.mcq_edit.text().strip()
        essay_str = self.essay_edit.text().strip()
        
        if not sid:
            ModernMessageDialog("Validation Error", "Student ID is required.", "error", self).exec()
            self.id_edit.setFocus(); return
        if not name:
            ModernMessageDialog("Validation Error", "Student Name is required.", "error", self).exec()
            self.name_edit.setFocus(); return
        if not mcq_str:
            ModernMessageDialog("Validation Error", "MCQ Marks are required.", "error", self).exec()
            self.mcq_edit.setFocus(); return
        if not essay_str:
            ModernMessageDialog("Validation Error", "Essay Marks are required.", "error", self).exec()
            self.essay_edit.setFocus(); return

        try:
            mcq = int(mcq_str)
        except ValueError:
            ModernMessageDialog("Validation Error", "MCQ Marks must be an integer.", "error", self).exec()
            self.mcq_edit.setFocus(); return

        try:
            essay = float(essay_str)
        except ValueError:
            ModernMessageDialog("Validation Error", "Essay Marks must be a number.", "error", self).exec()
            self.essay_edit.setFocus(); return

        if not (0 <= mcq <= 50):
             ModernMessageDialog("Validation Error", "MCQ Marks must be between 0 and 50.", "error", self).exec()
             self.mcq_edit.setFocus(); return

        if not (0 <= essay <= 200):
             ModernMessageDialog("Validation Error", "Essay Marks must be between 0 and 200.", "error", self).exec()
             self.essay_edit.setFocus(); return

        self.student_data = {
            "id": sid, "name": name, "school": self.school_edit.text().strip(),
            "mcq": mcq, "essay": essay, "year": self.year_fixed
        }
        self.accept()

# ==========================================
# STUDENTS PAGE (UPDATED WITH FIXES)
# ==========================================

class StudentsPage(QWidget):
    def __init__(self, data_path):
        super().__init__()
        self.data_path = data_path
        self.initUI()
        self.setup_shortcuts() 
        
    def showEvent(self, event):
        super().showEvent(event)
        self.refresh_years()

    def setup_shortcuts(self):
        self.shortcut_add = QShortcut(QKeySequence("Ctrl+A"), self)
        self.shortcut_add.activated.connect(self.on_add_student)

        self.shortcut_search = QShortcut(QKeySequence("Ctrl+S"), self)
        self.shortcut_search.activated.connect(self.search_input.setFocus)

        self.shortcut_edit = QShortcut(QKeySequence("Ctrl+E"), self)
        self.shortcut_edit.activated.connect(self.on_edit_student)

    def initUI(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(30, 30, 30, 30)
        main_layout.setSpacing(20)
        self.setStyleSheet(STYLE_DASHBOARD_BG)

        # Toolbar
        toolbar = QHBoxLayout()
        toolbar.setSpacing(15) 

        lbl_year = QLabel("Class Year:")
        lbl_year.setStyleSheet(f"font-weight: 600; color: {COLOR_TEXT_MAIN}; font-size: 10pt;")
        self.combo_year = QComboBox()
        self.combo_year.setMinimumWidth(120)
        self.combo_year.setFixedHeight(42) 
        self.combo_year.setStyleSheet(STYLE_INPUT)
        self.combo_year.currentIndexChanged.connect(self.load_students) 

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("🔍 Search students... (Ctrl+S)")
        self.search_input.setMinimumWidth(250) 
        self.search_input.setFixedHeight(42) 
        self.search_input.setStyleSheet(STYLE_INPUT)
        self.search_input.textChanged.connect(self.filter_table)

        def create_compact_btn(text, color_hex, tooltip=""):
            btn = QPushButton(text)
            btn.setMinimumWidth(110)
            btn.setFixedHeight(42)   
            btn.setCursor(Qt.PointingHandCursor)
            btn.setToolTip(tooltip)
            btn.setStyleSheet(STYLE_ACTION_BTN.format(
                color=color_hex, 
                hover_color=QColor(color_hex).lighter(110).name(),
                pressed_color=QColor(color_hex).darker(110).name(),
                font=FONT_FAMILY
            ))
            add_shadow(btn, blur=10, opacity=20, y_offset=2)
            return btn

        self.btn_add = create_compact_btn("＋ Add", COLOR_ACCENT_GREEN, "Add Student (Ctrl+A)")
        self.btn_add.clicked.connect(self.on_add_student)

        self.btn_edit = create_compact_btn("✏ Edit", COLOR_ACCENT_ORANGE, "Edit Selected (Ctrl+E)")
        self.btn_edit.clicked.connect(self.on_edit_student)

        self.btn_delete = create_compact_btn("🗑 Delete", COLOR_ACCENT_RED, "Delete Student")
        self.btn_delete.clicked.connect(self.on_delete_student)

        self.btn_import = create_compact_btn("⬇ Import", COLOR_ACCENT_BLUE, "Import Data from Excel/CSV")
        self.btn_import.clicked.connect(self.on_import)

        toolbar.addWidget(lbl_year)
        toolbar.addWidget(self.combo_year)
        toolbar.addStretch() 
        toolbar.addWidget(self.search_input)
        
        toolbar.addWidget(self.btn_add)
        toolbar.addWidget(self.btn_edit)
        toolbar.addWidget(self.btn_delete)
        toolbar.addWidget(self.btn_import)
        
        main_layout.addLayout(toolbar)

        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["Student ID", "Student Name", "School", "MCQ Marks", "Essay Marks"])
        self.table.setStyleSheet(STYLE_TABLE)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        
        main_layout.addWidget(self.table)

    def refresh_years(self):
        current_text = self.combo_year.currentText()
        self.combo_year.blockSignals(True)
        self.combo_year.clear()
        try:
            if os.path.exists(self.data_path):
                items = os.listdir(self.data_path)
                folders = sorted([d for d in items if os.path.isdir(os.path.join(self.data_path, d))])
                self.combo_year.addItems(folders)
                idx = self.combo_year.findText(current_text)
                if idx >= 0: self.combo_year.setCurrentIndex(idx)
        except: pass
        self.combo_year.blockSignals(False)
        self.load_students() 

    # --- DATABASE HELPERS ---
    def get_db_path(self):
        year = self.combo_year.currentText()
        if not year: return None
        return os.path.join(self.data_path, year, "hotel_data.db")

    def init_db(self):
        db_path = self.get_db_path()
        if not db_path: return False
        
        conn = None
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS students (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    school TEXT,
                    mcq INTEGER,
                    essay REAL
                )
            """)
            conn.commit()
            return True
        except Exception as e:
            print(f"DB Init Error: {e}")
            return False
        finally:
            if conn: conn.close()

    def load_students(self):
        self.table.setRowCount(0)
        if not self.init_db(): return

        db_path = self.get_db_path()
        conn = None
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            # --- FIX: SORT BY ID AS INTEGER ---
            cursor.execute("SELECT id, name, school, mcq, essay FROM students ORDER BY CAST(id AS INTEGER) ASC")
            
            rows = cursor.fetchall()
            conn.close() 
            conn = None

            for row_data in rows:
                self.add_table_row(*row_data)
        except Exception as e:
            ModernMessageDialog("Database Error", f"Could not load data: {e}", "error", self).exec()
        finally:
            if conn: conn.close()

    def add_table_row(self, sid, name, school, mcq, essay):
        row = self.table.rowCount()
        self.table.insertRow(row)
        self.table.setItem(row, 0, QTableWidgetItem(str(sid)))
        self.table.setItem(row, 1, QTableWidgetItem(name))
        self.table.setItem(row, 2, QTableWidgetItem(school))
        self.table.setItem(row, 3, QTableWidgetItem(str(mcq)))
        self.table.setItem(row, 4, QTableWidgetItem(str(essay)))

    def filter_table(self, text):
        text = text.lower()
        for row in range(self.table.rowCount()):
            match = False
            for col in range(self.table.columnCount()):
                item = self.table.item(row, col)
                if item and text in item.text().lower():
                    match = True; break
            self.table.setRowHidden(row, not match)

    # --- ACTIONS (CRUD) ---
    def on_add_student(self):
        year = self.combo_year.currentText()
        if not year:
            ModernMessageDialog("Error", "Please select or create a Class Year first.", "error", self).exec()
            return
            
        dlg = StudentDialog(year, self)
        if dlg.exec() == QDialog.Accepted:
            d = dlg.student_data
            
            db_path = self.get_db_path()
            conn = None
            success = False
            try:
                conn = sqlite3.connect(db_path)
                cursor = conn.cursor()
                cursor.execute("INSERT INTO students (id, name, school, mcq, essay) VALUES (?, ?, ?, ?, ?)",
                               (d['id'], d['name'], d['school'], d['mcq'], d['essay']))
                conn.commit()
                success = True
            except sqlite3.IntegrityError:
                ModernMessageDialog("Error", f"Student ID '{d['id']}' already exists!", "error", self).exec()
            except Exception as e:
                ModernMessageDialog("Error", f"Database error: {e}", "error", self).exec()
            finally:
                if conn: conn.close()
            
            # Refresh only if successful
            if success:
                self.load_students() 
                ModernMessageDialog("Success", "Student added successfully.", "success", self).exec()

    def on_edit_student(self):
        selected = self.table.selectedItems()
        if not selected:
             ModernMessageDialog("Select Student", "Please select a row to edit.", "error", self).exec()
             return
        
        row = selected[0].row()
        current_id = self.table.item(row, 0).text()
        
        # Fetch current data
        db_path = self.get_db_path()
        current_data = {}
        conn = None
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM students WHERE id=?", (current_id,))
            res = cursor.fetchone()
            if res:
                current_data = {"id": res[0], "name": res[1], "school": res[2], "mcq": res[3], "essay": res[4]}
        except: 
            pass
        finally:
            if conn: conn.close()

        if not current_data: return

        year = self.combo_year.currentText()
        dlg = StudentDialog(year, self, current_data)
        if dlg.exec() == QDialog.Accepted:
            d = dlg.student_data
            conn = None
            success = False
            try:
                conn = sqlite3.connect(db_path)
                cursor = conn.cursor()
                cursor.execute("""
                    UPDATE students 
                    SET name=?, school=?, mcq=?, essay=? 
                    WHERE id=?
                """, (d['name'], d['school'], d['mcq'], d['essay'], d['id']))
                conn.commit()
                success = True
            except Exception as e:
                ModernMessageDialog("Error", f"Could not update: {e}", "error", self).exec()
            finally:
                if conn: conn.close()
            
            if success:
                self.load_students() # Refresh
                ModernMessageDialog("Success", "Student updated successfully.", "success", self).exec()

    def on_delete_student(self):
        selected = self.table.selectedItems()
        if not selected:
             ModernMessageDialog("Select Student", "Please select a row to delete.", "error", self).exec()
             return
        
        row = selected[0].row()
        sid = self.table.item(row, 0).text()
        
        if ModernMessageDialog("Confirm Delete", f"Delete student {sid}?", "question", self).exec() == QDialog.Accepted:
            db_path = self.get_db_path()
            conn = None
            success = False
            try:
                conn = sqlite3.connect(db_path)
                cursor = conn.cursor()
                cursor.execute("DELETE FROM students WHERE id=?", (sid,))
                conn.commit()
                success = True
            except Exception as e:
                ModernMessageDialog("Error", f"Could not delete: {e}", "error", self).exec()
            finally:
                if conn: conn.close()

            if success:
                self.load_students() # Refresh
                ModernMessageDialog("Deleted", "Student deleted successfully.", "success", self).exec()

    def on_import(self):
        year = self.combo_year.currentText()
        if not year:
            ModernMessageDialog("Error", "Please select a Class Year first.", "error", self).exec()
            return

        file_path, _ = QFileDialog.getOpenFileName(
            self, "Import Data", "", "Excel Files (*.xlsx);;CSV Files (*.csv)"
        )
        if not file_path: return

        db_path = self.get_db_path()
        if not db_path: return

        imported_count = 0
        updated_count = 0
        
        try:
            data_to_import = [] # List of tuples: (id, name, school)
            
            # --- STRATEGY 1: CSV ---
            if file_path.lower().endswith('.csv'):
                with open(file_path, mode='r', encoding='utf-8-sig', newline='') as f:
                    # Use DictReader to find columns by name irrespective of order
                    reader = csv.DictReader(f)
                    # Normalize field names (lowercase) to find 'id', 'name', 'school'
                    field_map = {}
                    if reader.fieldnames:
                        for fn in reader.fieldnames:
                            ln = fn.lower()
                            if "id" in ln: field_map['id'] = fn
                            elif "name" in ln: field_map['name'] = fn
                            elif "school" in ln: field_map['school'] = fn
                    
                    if 'id' not in field_map or 'name' not in field_map:
                         # Fallback if headers not found, try index? No, safer to ask user to fix headers
                         # But let's try a simpler approach if headers are missing
                         pass

                    for row in reader:
                        # Extract data safely
                        sid = row.get(field_map.get('id', 'id'), "").strip()
                        name = row.get(field_map.get('name', 'name'), "").strip()
                        school = row.get(field_map.get('school', 'school'), "").strip()
                        
                        if sid and name:
                            data_to_import.append((sid, name, school))

            # --- STRATEGY 2: EXCEL (.xlsx) ---
            elif file_path.lower().endswith('.xlsx'):
                try:
                    import openpyxl
                    wb = openpyxl.load_workbook(file_path, data_only=True)
                    sheet = wb.active
                    
                    # Find headers in first row
                    headers = {}
                    for col_idx, cell in enumerate(sheet[1], 1):
                        if cell.value:
                            val = str(cell.value).lower()
                            if "id" in val: headers['id'] = col_idx
                            elif "name" in val: headers['name'] = col_idx
                            elif "school" in val: headers['school'] = col_idx

                    # Iterate rows starting from 2
                    for row in sheet.iter_rows(min_row=2, values_only=True):
                        # row is a tuple, index = col_idx - 1
                        sid = str(row[headers.get('id', 1)-1]).strip() if headers.get('id') else ""
                        name = str(row[headers.get('name', 2)-1]).strip() if headers.get('name') else ""
                        school = str(row[headers.get('school', 3)-1]).strip() if headers.get('school') else ""
                        
                        # Cleanup "None" strings
                        if sid == "None": sid = ""
                        if name == "None": name = ""
                        if school == "None": school = ""

                        if sid and name:
                             data_to_import.append((sid, name, school))
                             
                except ImportError:
                    ModernMessageDialog("Missing Library", "Please install 'openpyxl' to read .xlsx files.\nRun: pip install openpyxl", "error", self).exec()
                    return
                except Exception as e:
                    ModernMessageDialog("Error", f"Error reading Excel: {e}", "error", self).exec()
                    return

            # --- PROCESS DATA INTO DB ---
            if not data_to_import:
                 ModernMessageDialog("Info", "No valid data found to import.", "info", self).exec()
                 return

            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            for item in data_to_import:
                sid, name, school = item
                
                # Check if exists
                cursor.execute("SELECT 1 FROM students WHERE id = ?", (sid,))
                exists = cursor.fetchone()
                
                if exists:
                    # Update details, PRESERVE marks
                    cursor.execute("UPDATE students SET name=?, school=? WHERE id=?", (name, school, sid))
                    updated_count += 1
                else:
                    # Insert new, marks = 0
                    cursor.execute("INSERT INTO students (id, name, school, mcq, essay) VALUES (?, ?, ?, 0, 0)", 
                                   (sid, name, school))
                    imported_count += 1
            
            conn.commit()
            conn.close()
            
            self.load_students()
            ModernMessageDialog("Import Complete", 
                                f"Successfully imported.\nNew: {imported_count}\nUpdated: {updated_count}", 
                                "success", self).exec()

        except Exception as e:
            ModernMessageDialog("Import Error", f"An error occurred: {e}", "error", self).exec()
