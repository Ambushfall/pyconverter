import sys
import os
import zlib
import tarfile
import traceback
from PyQt6.QtWidgets import QApplication, QMainWindow, QLabel, QVBoxLayout, QWidget, QFrame
from PyQt6.QtCore import Qt, QThread, pyqtSignal

class Worker(QThread):
    progress = pyqtSignal(str)
    finished = pyqtSignal(str, bool) # message, success

    def __init__(self, path):
        super().__init__()
        self.path = os.path.normpath(path)

    def run(self):
        try:
            if os.path.isfile(self.path) and self.path.endswith('.ab'):
                self.extract_ab(self.path)
            elif os.path.isdir(self.path):
                self.pack_ab(self.path)
            else:
                self.finished.emit("Unsupported file/folder. Drop an .ab file or an extracted folder.", False)
        except Exception as e:
            self.finished.emit(f"Error: {str(e)}\n{traceback.format_exc()}", False)

    def extract_ab(self, file_path):
        self.progress.emit("Reading Android Backup headers...")
        with open(file_path, 'rb') as f:
            magic = f.readline()
            if magic != b'ANDROID BACKUP\n':
                raise ValueError("Not a valid Android Backup (.ab) file.")
            
            version = f.readline()
            compressed = f.readline()
            encryption = f.readline()
            
            header = magic + version + compressed + encryption
            if encryption != b'none\n':
                raise ValueError("Encrypted backups are not supported by this tool.")

            is_compressed = (compressed == b'1\n')
            self.progress.emit("Reading archive data...")
            data = f.read()

            if is_compressed:
                self.progress.emit("Decompressing zlib stream (this may take a moment)...")
                data = zlib.decompress(data)

        out_dir = file_path + "_extracted"
        os.makedirs(out_dir, exist_ok=True)
        tar_path = os.path.join(out_dir, 'temp_archive.tar')

        self.progress.emit("Extracting files...")
        with open(tar_path, 'wb') as f:
            f.write(data)

        # Extract the tar contents
        with tarfile.open(tar_path, 'r') as tar:
            # Using data filter for safety if Python 3.12+, otherwise fallback to standard extractall
            if hasattr(tarfile, 'data_filter'):
                tar.extractall(out_dir, filter='data')
            else:
                tar.extractall(out_dir)

        # Cleanup tar and save the header flag
        os.remove(tar_path)
        with open(os.path.join(out_dir, '.ab_header'), 'wb') as f:
            f.write(header)

        self.finished.emit(f"Successfully extracted to:\n{os.path.basename(out_dir)}", True)

    def pack_ab(self, folder_path):
        header_path = os.path.join(folder_path, '.ab_header')
        if not os.path.exists(header_path):
            raise ValueError("Folder does not contain '.ab_header'. Is this a previously extracted backup?")

        self.progress.emit("Reading header flag...")
        with open(header_path, 'rb') as f:
            header = f.read()

        lines = header.split(b'\n')
        is_compressed = (lines[2] == b'1')

        tar_path = folder_path + "_temp.tar"
        self.progress.emit("Packing files into tar archive...")
        
        with tarfile.open(tar_path, 'w') as tar:
            for item in os.listdir(folder_path):
                if item == '.ab_header':
                    continue  # Skip the flag so it doesn't end up in the user's backup
                full_path = os.path.join(folder_path, item)
                tar.add(full_path, arcname=item)

        with open(tar_path, 'rb') as f:
            tar_data = f.read()
        os.remove(tar_path)

        if is_compressed:
            self.progress.emit("Compressing archive (zlib)...")
            tar_data = zlib.compress(tar_data)

        out_ab = folder_path + "_repacked.ab"
        self.progress.emit("Writing final .ab file...")
        with open(out_ab, 'wb') as f:
            f.write(header)
            f.write(tar_data)

        self.finished.emit(f"Successfully packed to:\n{os.path.basename(out_ab)}", True)


class DropZone(QFrame):
    def __init__(self):
        super().__init__()
        self.setAcceptDrops(True)
        self.setStyleSheet("""
            QFrame {
                border: 3px dashed #888;
                border-radius: 15px;
                background-color: #2b2b2b;
            }
            QFrame.hover {
                border-color: #4CAF50;
                background-color: #333333;
            }
        """)
        
        self.layout = QVBoxLayout()
        self.label = QLabel("Drag & Drop\n.ab File or Extracted Folder")
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.label.setStyleSheet("color: #ccc; font-size: 18px; font-family: sans-serif; border: none; background: transparent;")
        self.layout.addWidget(self.label)
        self.setLayout(self.layout)
        self.worker = None

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            self.setProperty("class", "hover")
            self.style().unpolish(self)
            self.style().polish(self)
            event.accept()
        else:
            event.ignore()

    def dragLeaveEvent(self, event):
        self.setProperty("class", "")
        self.style().unpolish(self)
        self.style().polish(self)

    def dropEvent(self, event):
        self.setProperty("class", "")
        self.style().unpolish(self)
        self.style().polish(self)
        
        # Prevent starting a new job if one is already running
        if self.worker is not None and self.worker.isRunning():
            return

        urls = event.mimeData().urls()
        if urls:
            path = urls[0].toLocalFile()
            self.process_path(path)

    def process_path(self, path):
        self.label.setStyleSheet("color: #64B5F6; font-size: 16px; font-family: sans-serif; border: none; background: transparent;")
        self.worker = Worker(path)
        self.worker.progress.connect(self.update_status)
        self.worker.finished.connect(self.job_finished)
        self.worker.start()

    def update_status(self, msg):
        self.label.setText(msg)

    def job_finished(self, msg, success):
        color = "#4CAF50" if success else "#EF5350"
        self.label.setStyleSheet(f"color: {color}; font-size: 16px; font-family: sans-serif; border: none; background: transparent;")
        self.label.setText(msg)


class ABConverterApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("AB Box")
        self.resize(400, 300)
        self.setStyleSheet("background-color: #1e1e1e;")

        central_widget = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        
        self.drop_zone = DropZone()
        layout.addWidget(self.drop_zone)
        
        central_widget.setLayout(layout)
        self.setCentralWidget(central_widget)


def main():
    app = QApplication(sys.argv)
    window = ABConverterApp()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()