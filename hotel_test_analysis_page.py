import os
import sqlite3
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
    QComboBox, QLineEdit, QTableWidget, QTableWidgetItem, 
    QHeaderView, QFrame, QAbstractItemView, QGraphicsDropShadowEffect
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QColor

# ==========================================
# CONSTANTS & STYLES
# ==========================================
COLOR_PRIMARY_BG = "#f8fafc"
COLOR_HEADER_MID = "#312e81"
COLOR_TEXT_MAIN = "#0f172a"
FONT_FAMILY = "Segoe UI"

STYLE_DASHBOARD_BG = f"background-color: {COLOR_PRIMARY_BG};"

STYLE_INPUT = f"""
    QLineEdit, QComboBox {{
        border: 1px solid #cbd5e1;
        border-radius: 6px;
        padding: 6px 10px; 
        font-size: 10pt; 
        font-family: '{FONT_FAMILY}';
        background-color: #ffffff;
        color: {COLOR_TEXT_MAIN};
    }}
    QLineEdit:focus, QComboBox:focus {{
        border: 1px solid #3b82f6;
        background-color: #ffffff;
        outline: none;
    }}
    QComboBox::drop-down {{ border: none; }}
"""

STYLE_TABLE = f"""
    QTableWidget {{
        background-color: white;
        alternate-background-color: #f8fafc;
        gridline-color: #e2e8f0; /* Grid line color */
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
        border-bottom: 1px solid #475569;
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

def add_shadow(widget, blur=10, opacity=20, y_offset=2):
    shadow = QGraphicsDropShadowEffect(widget)
    shadow.setBlurRadius(blur)
    shadow.setColor(QColor(0, 0, 0, opacity))
    shadow.setOffset(0, y_offset)
    widget.setGraphicsEffect(shadow)

# ==========================================
# ANALYSIS PAGE CLASS
# ==========================================

class AnalysisPage(QWidget):
    def __init__(self, data_path):
        super().__init__()
        self.data_path = data_path
        self.initUI()
        
    def initUI(self):
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(30, 30, 30, 30)
        self.main_layout.setSpacing(20)
        self.setStyleSheet(STYLE_DASHBOARD_BG)

        # --- 1. Top Control Bar ---
        controls_layout = QHBoxLayout()
        controls_layout.setSpacing(15)

        # Labels style
        lbl_style = f"font-weight: 600; color: {COLOR_TEXT_MAIN}; font-size: 10pt; font-family: '{FONT_FAMILY}';"

        # Class Year Dropdown
        controls_layout.addWidget(QLabel("Class Year:", styleSheet=lbl_style))
        self.cmb_year = QComboBox()
        self.cmb_year.setPlaceholderText("Select Year")
        self.cmb_year.setFixedWidth(140)
        self.cmb_year.setFixedHeight(42)
        self.cmb_year.setStyleSheet(STYLE_INPUT)
        self.cmb_year.currentIndexChanged.connect(self.load_data)
        controls_layout.addWidget(self.cmb_year)

        # Result Type Dropdown
        controls_layout.addWidget(QLabel("Result Type:", styleSheet=lbl_style))
        self.cmb_result_type = QComboBox()
        self.cmb_result_type.addItems(["Total Result", "MCQ Result", "Essay Result"])
        self.cmb_result_type.setFixedWidth(160)
        self.cmb_result_type.setFixedHeight(42)
        self.cmb_result_type.setStyleSheet(STYLE_INPUT)
        self.cmb_result_type.currentIndexChanged.connect(self.load_data)
        controls_layout.addWidget(self.cmb_result_type)

        # Spacer
        controls_layout.addStretch()

        # Search Box
        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText("🔍 Search by Name, ID, or School...")
        self.txt_search.setMinimumWidth(300)
        self.txt_search.setFixedHeight(42)
        self.txt_search.setStyleSheet(STYLE_INPUT)
        self.txt_search.textChanged.connect(self.filter_table)
        controls_layout.addWidget(self.txt_search)

        self.main_layout.addLayout(controls_layout)

        # --- 2. Data Table ---
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["Student ID", "Student Name", "School", "Marks", "Rank"])
        
        # Apply Styles
        self.table.setStyleSheet(STYLE_TABLE)
        
        # Table Behavior
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        
        # --- CHANGES HERE ---
        self.table.setShowGrid(True) # Grid lines visible
        
        # Header Behavior
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents) # ID
        header.setSectionResizeMode(1, QHeaderView.Stretch)          # Name
        header.setSectionResizeMode(2, QHeaderView.Stretch)          # School
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents) # Marks
        header.setSectionResizeMode(4, QHeaderView.ResizeToContents) # Rank
        
        # --- CHANGES HERE ---
        header.setDefaultAlignment(Qt.AlignCenter) # Center Header Text
        
        header.setStretchLastSection(True)

        self.main_layout.addWidget(self.table)

    def showEvent(self, event):
        """Called when the tab is switched to."""
        self.refresh_years()
        super().showEvent(event)

    def refresh_years(self):
        """Scans folders and updates dropdown."""
        current_year = self.cmb_year.currentText()
        self.cmb_year.blockSignals(True)
        self.cmb_year.clear()
        
        if os.path.exists(self.data_path):
            try:
                folders = sorted([
                    d for d in os.listdir(self.data_path) 
                    if os.path.isdir(os.path.join(self.data_path, d))
                ], reverse=True)
                self.cmb_year.addItems(folders)
                
                # Restore selection
                index = self.cmb_year.findText(current_year)
                if index >= 0:
                    self.cmb_year.setCurrentIndex(index)
                elif self.cmb_year.count() > 0:
                    self.cmb_year.setCurrentIndex(0)
            except Exception:
                pass
                
        self.cmb_year.blockSignals(False)
        self.load_data()

    def load_data(self):
        """Fetches calculated results from DB."""
        folder_name = self.cmb_year.currentText()
        if not folder_name:
            self.table.setRowCount(0)
            return

        db_path = os.path.join(self.data_path, folder_name, "hotel_data.db")
        if not os.path.exists(db_path):
            self.table.setRowCount(0)
            return

        result_type = self.cmb_result_type.currentText()
        
        # Determine columns
        if result_type == "Total Result":
            col_marks = "total_marks"
            col_rank = "total_rank"
        elif result_type == "MCQ Result":
            col_marks = "mcq_marks"
            col_rank = "mcq_rank"
        else: # Essay Result
            col_marks = "essay_marks"
            col_rank = "essay_rank"

        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            # Check if results exist
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='results'")
            if not cursor.fetchone():
                self.table.setRowCount(0)
                conn.close()
                return

            query = f"SELECT student_id, name, school, {col_marks}, {col_rank} FROM results ORDER BY {col_rank} ASC"
            cursor.execute(query)
            rows = cursor.fetchall()
            conn.close()

            self.populate_table(rows)

        except Exception as e:
            print(f"Error loading analysis data: {e}")

    def populate_table(self, rows):
        self.table.setRowCount(0)
        self.table.setRowCount(len(rows))
        
        for row_idx, row_data in enumerate(rows):
            # row_data = (id, name, school, marks, rank)
            
            # ID
            self.table.setItem(row_idx, 0, QTableWidgetItem(str(row_data[0])))
            
            # Name
            self.table.setItem(row_idx, 1, QTableWidgetItem(str(row_data[1])))
            
            # School
            self.table.setItem(row_idx, 2, QTableWidgetItem(str(row_data[2])))
            
            # Marks (Centered)
            item_marks = QTableWidgetItem(str(row_data[3]))
            item_marks.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(row_idx, 3, item_marks)
            
            # Rank (Centered + Special Formatting)
            rank_val = row_data[4]
            item_rank = QTableWidgetItem(str(rank_val))
            item_rank.setTextAlignment(Qt.AlignCenter)
            
            # Rank colors
            if rank_val == 1:
                item_rank.setForeground(QColor("#d97706")) # Gold
                item_rank.setFont(QFont(FONT_FAMILY, 10, QFont.Bold))
            elif rank_val == 2:
                item_rank.setForeground(QColor("#64748b")) # Silver
                item_rank.setFont(QFont(FONT_FAMILY, 10, QFont.Bold))
            elif rank_val == 3:
                item_rank.setForeground(QColor("#b45309")) # Bronze
                item_rank.setFont(QFont(FONT_FAMILY, 10, QFont.Bold))
            else:
                 item_rank.setForeground(QColor(COLOR_TEXT_MAIN))

            self.table.setItem(row_idx, 4, item_rank)
            
        if self.txt_search.text():
            self.filter_table(self.txt_search.text())

    def filter_table(self, text):
        text = text.lower().strip()
        for row in range(self.table.rowCount()):
            match = False
            for col in range(self.table.columnCount()):
                item = self.table.item(row, col)
                if item and text in item.text().lower():
                    match = True
                    break
            self.table.setRowHidden(row, not match)
