import os
import json
import sqlite3
import urllib.request
import urllib.error
import time
import firebase_admin
from firebase_admin import credentials, firestore
from PySide6.QtWidgets import QDialog, QVBoxLayout, QPushButton, QLabel
from PySide6.QtCore import Qt, QCoreApplication

# Import styles from student page
from hotel_test_student_page import (
    BaseModernDialog, ModernMessageDialog, 
    COLOR_ACCENT_BLUE, COLOR_ACCENT_ORANGE, COLOR_ACCENT_RED, COLOR_TEXT_MUTED
)

# ==========================================
# GITHUB CONFIGURATION
# ==========================================
# ඔබේ GitHub දත්ත මෙතැනට ඇතුළත් කරන්න
GITHUB_TOKEN = "gh"  # උදා: ghp_xxxxxxxxxxxx
GIST_ID = "d7ec1"       # උදා: 8f7d5...
GIST_FILENAME = "status.json"            # Gist එකේ ඇති ෆයිල් එකේ නම

# ==========================================
# FIREBASE INIT
# ==========================================
def initialize_firebase():
    """Initializes Firebase app only once"""
    if not firebase_admin._apps:
        try:
            if not os.path.exists("serviceAccountKey.json"):
                return False
            cred = credentials.Certificate("serviceAccountKey.json")
            firebase_admin.initialize_app(cred)
            return True
        except Exception as e:
            print(f"Firebase Init Error: {e}")
            return False
    return True

# ==========================================
# SYNC DIALOG
# ==========================================
class SyncOptionDialog(BaseModernDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.choice = None 
        self.setup_ui("Cloud Sync Options", "Choose an action for this folder.")
        
        btn_layout = QVBoxLayout()
        btn_layout.setSpacing(12)

        # Update
        self.btn_update = QPushButton("⚡ Update (Sync Changes)")
        self.btn_update.setCursor(Qt.PointingHandCursor)
        self.btn_update.setFixedHeight(45)
        self.btn_update.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLOR_ACCENT_BLUE}; color: white;
                border-radius: 8px; font-weight: bold; font-size: 11pt;
                text-align: left; padding-left: 20px;
            }}
            QPushButton:hover {{ background-color: #2563eb; }}
        """)
        self.btn_update.clicked.connect(lambda: self.set_choice('update'))
        
        lbl_update = QLabel("• Add new students & update existing marks only.")
        lbl_update.setStyleSheet(f"color: {COLOR_TEXT_MUTED}; font-size: 9pt; margin-bottom: 5px;")

        # Replace
        self.btn_replace = QPushButton("🧹 Full Replace (Clean & Upload)")
        self.btn_replace.setCursor(Qt.PointingHandCursor)
        self.btn_replace.setFixedHeight(45)
        self.btn_replace.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLOR_ACCENT_ORANGE}; color: white;
                border-radius: 8px; font-weight: bold; font-size: 11pt;
                text-align: left; padding-left: 20px;
            }}
            QPushButton:hover {{ background-color: #d97706; }}
        """)
        self.btn_replace.clicked.connect(lambda: self.set_choice('replace'))
        
        lbl_replace = QLabel("• Deletes ALL cloud data first, then uploads local data.")
        lbl_replace.setStyleSheet(f"color: {COLOR_TEXT_MUTED}; font-size: 9pt; margin-bottom: 5px;")

        # Delete (Icon Changed to ⛔)
        self.btn_delete = QPushButton("⛔ Cloud Delete (Remove Year)") 
        self.btn_delete.setCursor(Qt.PointingHandCursor)
        self.btn_delete.setFixedHeight(45)
        self.btn_delete.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLOR_ACCENT_RED}; color: white;
                border-radius: 8px; font-weight: bold; font-size: 11pt;
                text-align: left; padding-left: 20px;
            }}
            QPushButton:hover {{ background-color: #dc2626; }}
        """)
        self.btn_delete.clicked.connect(lambda: self.set_choice('delete'))

        btn_layout.addWidget(self.btn_update)
        btn_layout.addWidget(lbl_update)
        btn_layout.addWidget(self.btn_replace)
        btn_layout.addWidget(lbl_replace)
        btn_layout.addWidget(self.btn_delete)

        self.body_layout.addLayout(btn_layout)
        self.add_button("Cancel", "#cbd5e1", self.reject, is_primary=False)

    def set_choice(self, choice):
        self.choice = choice
        self.accept()

# ==========================================
# CLOUD MANAGER CLASS
# ==========================================
class CloudManager:
    def __init__(self, parent_widget):
        self.parent = parent_widget
        self.db = None
        self.data_path = getattr(parent_widget, 'data_path', "")

    def connect_db(self):
        if not initialize_firebase():
            ModernMessageDialog("Firebase Error", "Could not initialize Firebase.\nMake sure 'serviceAccountKey.json' is in the folder.", "error", self.parent).exec()
            return False
        self.db = firestore.client()
        return True

    def get_local_data(self, folder_name):
        folder_path = os.path.join(self.data_path, folder_name)
        db_path = os.path.join(folder_path, "hotel_data.db")
        json_path = os.path.join(folder_path, f"{folder_name}.json")

        if not os.path.exists(db_path):
            return None, None

        results_data = []
        conn = None
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            # Ensure table exists
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='results'")
            if not cursor.fetchone():
                return [], {}

            cursor.execute("SELECT * FROM results")
            columns = [description[0] for description in cursor.description]
            rows = cursor.fetchall()
            
            for row in rows:
                results_data.append(dict(zip(columns, row)))
                
        except Exception as e:
            print(f"DB Error: {e}")
            return [], {}
        finally:
            if conn: conn.close()

        json_data = {}
        if os.path.exists(json_path):
            try:
                with open(json_path, 'r', encoding='utf-8') as f:
                    json_data = json.load(f)
            except: pass
            
        return results_data, json_data

    # --- GITHUB GIST HANDLING (RELEASE & VERSIONING) ---
    def handle_github_release(self):
        """
        GitHub Gist එක check කර status එක toggle කරයි.
        Release කරන විට පමණක් Version එක වැඩි කරයි.
        """
        if not GITHUB_TOKEN or not GIST_ID:
             ModernMessageDialog("Configuration Error", "Please set the GITHUB_TOKEN and GIST_ID in the code.", "error", self.parent).exec()
             return

        try:
            # 1. Get Current Status & Version
            url = f"https://api.github.com/gists/{GIST_ID}"
            headers = {
                "Authorization": f"token {GITHUB_TOKEN}",
                "Accept": "application/vnd.github.v3+json"
            }

            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req) as response:
                gist_data = json.loads(response.read().decode())

            # Find the file inside the gist
            files = gist_data.get('files', {})
            target_file = files.get(GIST_FILENAME)
            
            # If filename not found, pick the first one
            if not target_file and files:
                target_file = list(files.values())[0]
                
            if not target_file:
                ModernMessageDialog("Error", "No files found in the Gist.", "error", self.parent).exec()
                return

            # Parse content
            raw_content = target_file.get('content', '{}')
            try:
                json_content = json.loads(raw_content)
            except:
                json_content = {"released": False, "version": 1} # Default

            current_status = json_content.get("released", False)
            current_version = json_content.get("version", 1)

            timestamp = None

            # 2. Ask User to Toggle
            if current_status:
                # currently released -> STOP
                msg = "Result releasing is currently **ACTIVE** (Released).\nDo you want to **STOP** (Hide) results?"
                new_status = False
                action_text = "STOP Releasing"
                color = COLOR_ACCENT_RED
            else:
                # currently stopped -> RELEASE
                msg = "Result releasing is currently **STOPPED** (Hidden).\nDo you want to **RELEASE** results with a 1-Minute Countdown?"
                new_status = True
                action_text = "🚀 RELEASE (1 Min Timer)" # Added Rocket Icon
                color = "#4b0082"  # Indigo
                # Set timestamp to 60 seconds from now
                timestamp = int(time.time() * 1000) + 60000 

            dlg = ModernMessageDialog("Release Manager", msg, "question", self.parent, action_text=action_text, action_color=color)
            
            if dlg.exec() == QDialog.Accepted:
                # 3. Determine New Version (Only Increment if Releasing)
                if new_status:
                    new_version = current_version + 1
                else:
                    new_version = current_version # Stop කරන විට Version එක වෙනස් නොවේ

                self.update_gist_status(new_status, new_version, timestamp, list(files.keys())[0])

        except urllib.error.HTTPError as e:
            ModernMessageDialog("Connection Error", f"GitHub API Error: {e.code}\n{e.reason}", "error", self.parent).exec()
        except Exception as e:
            ModernMessageDialog("Error", f"An error occurred:\n{str(e)}", "error", self.parent).exec()

    def update_gist_status(self, new_status, new_version, timestamp, filename_key):
        """
        නව status සහ version එක Gist එකට upload කරයි.
        """
        url = f"https://api.github.com/gists/{GIST_ID}"
        headers = {
            "Authorization": f"token {GITHUB_TOKEN}",
            "Accept": "application/vnd.github.v3+json",
            "Content-Type": "application/json"
        }

        # නව content එක
        new_content_obj = {
            "released": new_status,
            "version": new_version
        }
        # Add release_time only if releasing
        if timestamp:
            new_content_obj["release_time"] = timestamp

        new_content_str = json.dumps(new_content_obj, indent=4)

        # Payload structure
        payload = {
            "files": {
                filename_key: {
                    "content": new_content_str
                }
            }
        }
        
        try:
            data_bytes = json.dumps(payload).encode('utf-8')
            req = urllib.request.Request(url, data=data_bytes, headers=headers, method='PATCH')
            
            with urllib.request.urlopen(req) as response:
                if response.getcode() == 200:
                    status_text = "RELEASED (Countdown Started)" if new_status else "STOPPED"
                    ModernMessageDialog("Success", f"Status updated: {status_text}\nVersion: {new_version}", "success", self.parent).exec()
                else:
                    raise Exception("Failed to update gist.")
                    
        except Exception as e:
             ModernMessageDialog("Update Failed", f"Could not update status: {e}", "error", self.parent).exec()

    # --- MAIN SYNC HANDLER (FIREBASE) ---
    def handle_sync(self, folder_name):
        dlg = SyncOptionDialog(self.parent)
        if dlg.exec() != QDialog.Accepted or not dlg.choice:
            return

        if not self.connect_db(): return

        students = []
        stats = {}
        
        # Only load data if we are sending data
        if dlg.choice in ['update', 'replace']:
            students, stats = self.get_local_data(folder_name)
            if not students and not stats:
                 ModernMessageDialog("Data Empty", "No calculated results found.\nPlease click 'Calculate' first.", "error", self.parent).exec()
                 return

        try:
            QCoreApplication.processEvents()

            batch = self.db.batch()
            batch_count = 0
            MAX_BATCH = 400 

            # 1. DELETE/CLEAN
            if dlg.choice in ['delete', 'replace']:
                # Delete Student Docs
                docs = self.db.collection(folder_name).stream()
                for doc in docs:
                    batch.delete(doc.reference)
                    batch_count += 1
                    if batch_count >= MAX_BATCH:
                        batch.commit()
                        batch = self.db.batch()
                        batch_count = 0
                
                # Delete Class Stat
                stat_ref = self.db.collection("Classes").document(folder_name)
                batch.delete(stat_ref)
                batch_count += 1

                if batch_count > 0:
                    batch.commit()
                    batch = self.db.batch()
                    batch_count = 0
                
                if dlg.choice == 'delete':
                    ModernMessageDialog("Success", f"Cloud data for '{folder_name}' has been deleted.", "success", self.parent).exec()
                    return

            # 2. UPLOAD
            if dlg.choice in ['update', 'replace']:
                col_ref = self.db.collection(folder_name)
                
                for student in students:
                    doc_ref = col_ref.document(str(student['student_id']))
                    batch.set(doc_ref, student, merge=True)
                    batch_count += 1
                    
                    if batch_count >= MAX_BATCH:
                        batch.commit()
                        batch = self.db.batch()
                        batch_count = 0
                
                if stats:
                    stat_ref = self.db.collection("Classes").document(folder_name)
                    batch.set(stat_ref, stats, merge=True)
                    batch_count += 1

                if batch_count > 0:
                    batch.commit()

            # SUCCESS MESSAGE
            action_text = "Updated" if dlg.choice == 'update' else "Replaced"
            ModernMessageDialog("Success", f"Cloud sync ({action_text}) completed successfully!", "success", self.parent).exec()

        except Exception as e:
            ModernMessageDialog("Sync Error", f"An error occurred:\n{str(e)}", "error", self.parent).exec()
