
import sys
import os
from pathlib import Path
from PySide6.QtWidgets import QWidget, QFileDialog, QTableWidgetItem, QMessageBox
from PySide6.QtCore import QProcess, Qt, QThread, QCoreApplication, QUrl
QCoreApplication.setAttribute(Qt.AA_ShareOpenGLContexts)
from PySide6.QtGui import QDesktopServices

from utils import get_audio_info, format_time, FolderScanner, MetadataWorker, LOSSLESS, LOSSY

if getattr(sys, "frozen", False):
    os.chdir(Path.home())

def resource_path(relative_path: str) -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS) / relative_path
    return Path(__file__).resolve().parent / relative_path

class Converter(QWidget):
    def __init__(self):
        super().__init__()
        
        self.files = []
        self.files_seen = set()
        self.current_index = 0
        self.queue_rows = []
        self.output_dir = ""
        self.stop_requested = False
        """
        Parallelization of the conversion: N Qt processes in parallel
        """
        self.max_parallel = 4
        self.active_processes = []

        """
        thread to deal with the metadata and getting audio info for each file:
        add_file → GUI updated → ffprobe in background → metadata updated
        """
        self.meta_thread = QThread()
        self.meta_worker = MetadataWorker()
        self.meta_worker.moveToThread(self.meta_thread)
        self.processMetadata.connect(self.meta_worker.process)
        self.meta_worker.metadataReady.connect(self.update_metadata)
        self.meta_thread.start()

        self.init_ui()

    def init_ui(self):
        raise NotImplementedError

    def add_file(self, file):
        """
        it adds the path's files to the list/set
        """
        if file in self.files_seen:
            return

        self.files_seen.add(file)
        self.files.append(file)

        name = Path(file).name

        row = self.table.rowCount()
        self.table.insertRow(row)

        items = [
            QTableWidgetItem(name),
            QTableWidgetItem("..."),
            QTableWidgetItem("..."),
            QTableWidgetItem("..."),
            QTableWidgetItem(str(file)),
            QTableWidgetItem("queued"),
        ]

        for col, it in enumerate(items):
            if col in (1, 2, 3):
                it.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            self.table.setItem(row, col, it)

        self.processMetadata.emit(row, file) #updating metadata in background, working on the worker thread

    def add_paths(self, paths):
        # """
        # it expands the paths and calls the add_file function
        # """
        # for f in expand_paths(paths):
        #     self.add_file(f)

        """
        it expands the paths and calls the add_file function
        """
        self.scan_thread = QThread()
        self.scanner = FolderScanner(self.allowed_ext)

        self.scanner.moveToThread(self.scan_thread)

        self.scan_thread.started.connect(lambda: self.scanner.scan(paths))
        self.scanner.fileFound.connect(self.add_file)

        self.scanner.finished.connect(self.scan_thread.quit)
        self.scanner.finished.connect(self.scanner.deleteLater)
        self.scan_thread.finished.connect(self.scan_thread.deleteLater)

        self.scan_thread.start()
        
    def select_files(self):
        """
        it adds the files/directories by browsing
        """
        files, _ = QFileDialog.getOpenFileNames(
            self,
            f"Select {self.media_type} files",
            "",
            self.file_filter,
            options=QFileDialog.DontUseNativeDialog
        )
        for f in files:
            self.add_file(f)

    def select_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Select folder",
        options=QFileDialog.DontUseNativeDialog
        )

        if folder:
            self.add_paths([folder])
    
    def clear_files(self):

        self.files = []
        self.files_seen.clear()
        # self.file_list.clear()
        self.table.setRowCount(0)

    def clear_selected_files(self):

        rows = {item.row() for item in self.table.selectedItems()}

        if not rows:
            return

        for row in sorted(rows, reverse=True):

            path = self.table.item(row, 4).text()

            if path in self.files_seen:
                self.files_seen.remove(path)

            if path in self.files:
                self.files.remove(path)

            self.table.removeRow(row)

    def start_conversion(self):

        if not self.files:
            self.user_log.append("No files selected\n")
            self.detailed_log.append("No files selected\n")
            return

        self.stop_requested = False

        self.queue_rows = list(range(len(self.files)))

        self.current_index = 0
        self.progress.setMaximum(len(self.files))
        self.convert_next()

    def start_conversion_selected(self):
        
        self.stop_requested = False

        rows = sorted({item.row() for item in self.table.selectedItems()})

        if not rows:
            return

        self.queue_rows = rows

        self.current_index = 0
        self.progress.setMaximum(len(self.queue_rows))
        self.convert_next()

    def convert_next(self):

        if self.stop_requested:
            self.user_log.append("Conversion cancelled")
            self.detailed_log.append("Conversion cancelled")
            return

        if self.current_index >= len(self.queue_rows) and not self.active_processes:
            self.user_log.append("\nConversion finished")
            self.detailed_log.append("\nConversion finished")
            self.final_pop_window()
            return

        while (
            self.current_index < len(self.queue_rows)
            and len(self.active_processes) < self.max_parallel
        ):

            row = self.queue_rows[self.current_index]
            file = self.files[row]
            path = Path(file)

            fmt = self.format_box.currentText()

            input_ext = path.suffix.lower().replace(".", "")

            if input_ext in LOSSY and fmt in LOSSLESS:
                msg = f"Warning: converting {input_ext} → {fmt} will not recover lost quality — the output will be lossless but not better than the lossy source"
                self.user_log.append(msg)
                if self.current_index == 0:
                    # QMessageBox.warning(self, "Warning", msg)
                    reply = QMessageBox.question(self, "Warning", f"{msg}. Do you want to continue?")
                    if reply == QMessageBox.No:
                        self.stop_requested = True
                        return
            
            if self.output_dir:
                output = Path(self.output_dir) / f"{path.stem}.{fmt}"
            else:
                output = path.with_suffix(f".{fmt}")

            if output.resolve() == path.resolve():
                output = output.with_name(f"{path.stem}_converted.{fmt}")


            cmd = self.build_cmd(file, str(output), fmt)

            self.user_log.append(
                f"Converting: {path.name} → {output.name}"
            )
            self.user_log.append(
                f"Output: {output}"
            )
            self.detailed_log.append(" ".join(cmd))

            self.table.item(row, 5).setText("converting")

            process = QProcess()
            process.row = row
            process.input_file = file
            process.output_file = str(output)

            process.finished.connect(self.process_finished)
            process.readyReadStandardError.connect(self.read_log)

            process.start(cmd[0], cmd[1:])

            self.active_processes.append(process)

            self.current_index += 1

    def process_finished(self, exit_code, exit_status):

        process = self.sender()

        row = process.row
        input_file = process.input_file
        output_file = process.output_file

        if exit_code == 0:
            self.table.item(row, 5).setText("done")

            output_path = Path(output_file)

            self.user_log.append("Complete\n")
            self.detailed_log.append("Complete\n")

            if not output_path.exists():
                self.table.item(row, 5).setText("error")

                self.user_log.append(
                    f"Conversion done but output file missing: {output_path}"
                )
                self.detailed_log.append(
                    f"Conversion done but output file missing: {output_path}"
                )

            if self.delete_input_checkbox.isChecked():
                try:
                    if Path(input_file).resolve() != Path(output_file).resolve():
                        Path(input_file).unlink()

                        self.user_log.append(f"Deleted input: {input_file}")
                        self.detailed_log.append(f"Deleted input: {input_file}")

                except Exception as e:

                    self.user_log.append(f"Could not delete input: {e}")
                    self.detailed_log.append(f"Could not delete input: {e}")

        else:
            self.table.item(row, 5).setText("error")

            self.user_log.append(f"Conversion failed: {input_file}")
            self.detailed_log.append(f"Conversion failed: {input_file}")

        if process in self.active_processes:
            self.active_processes.remove(process)

        self.progress.setValue(self.progress.value() + 1)

        if not self.stop_requested:
            self.convert_next()

    def select_output_folder(self):

        folder = QFileDialog.getExistingDirectory(self, "Select output folder")

        if folder:
            self.output_dir = folder
            self.output_label.setText(f"Output: {folder}")

    def final_pop_window(self):
        errors = [self.files[row] for row in self.queue_rows 
              if self.table.item(row, 5).text() == "error"]

        msg = QMessageBox(self)
        msg.setWindowTitle("Conversion finished")

        if errors:
            msg.setIcon(QMessageBox.Warning)
            msg.setText(f"Conversion finished with {len(errors)} error(s).")
        else:
            msg.setIcon(QMessageBox.Information)
            msg.setText("Conversion completed successfully!")

        open_btn = msg.addButton("Open folder", QMessageBox.AcceptRole)
        msg.addButton("Close", QMessageBox.RejectRole)

        msg.exec()

        if msg.clickedButton() == open_btn:
            folder = self.output_dir if self.output_dir else str(Path(self.files[0]).parent)
            QDesktopServices.openUrl(QUrl.fromLocalFile(folder))

    def build_cmd(self, file, output, fmt):
        raise NotImplementedError  # overridden in each subclass

    def stop_conversion(self):
        self.stop_requested = True

        for process in self.active_processes[:]:
            if process.state() == QProcess.Running:
                process.kill()

        self.user_log.append("Conversion stopped")
        self.detailed_log.append("Conversion stopped")

    def update_metadata(self, row, info):

        dur = format_time(info["duration"])
        br = f'{info["bitrate"]} kbps' if info.get("bitrate") else ""
        sr = f'{info["samplerate"]} Hz' if info.get("samplerate") else ""

        self.table.item(row,1).setText(dur)
        self.table.item(row,2).setText(br)
        self.table.item(row,3).setText(sr)

    def closeEvent(self, event):
        self.stop_requested = True
        
        for process in self.active_processes:
            process.kill()
            process.waitForFinished(2000)
        self.active_processes.clear()

        self.meta_thread.quit()
        self.meta_thread.wait()
        
        event.accept()