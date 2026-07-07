# AB Box

A minimalistic, drag-and-drop desktop application to extract and repack Android Backup (`.ab`) files. 

AB Box processes everything locally. It safely strips and saves the Android Backup headers, extracts the internal archive, and allows you to seamlessly repack the folder back into a fully functional `.ab` file when you are done making modifications.

##  Features
* **Drag and Drop Interface:** No command line arguments needed.
* **Smart Extraction:** Automatically handles zlib decompression and tar extraction.
* **Lossless Repacking:** Saves original backup headers in a `.ab_header` flag file to ensure the repacked archive perfectly matches your device's expected format.
* **Asynchronous Processing:** GUI remains fully responsive during heavy compression tasks.

## How to Use
1. **To Extract:** Drag any valid `.ab` file onto the application window. It will create a new folder named `[filename]_extracted` containing your backup files.
2. **Modify:** Make any necessary changes to the files inside the extracted folder. *(Do not delete the `.ab_header` file).*
3. **To Repack:** Drag the extracted folder back onto the application window. It will compress and repack the contents into a new `[folder_name]_repacked.ab` file.

*Note: Encrypted `.ab` files (where a backup password was set on the device) are currently not supported.*

## Installation

### Option A: Run from Source
Ensure you have Python 3 installed, then install the required dependency:
```bash
pip install -r requirements.txt
```

### Option B: Install as CLI
```bash
pip install -r requirements.txt && pip install .
```

### Option C: Install as an Executable
```bash
pip install -r requirements.txt && pip install pyinstaller && pyinstaller --onefile --windowed ab_converter.py
```