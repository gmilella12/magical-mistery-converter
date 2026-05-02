from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QScrollArea, QGroupBox,
    QComboBox, QTextEdit, QProgressBar, QSpinBox, QAbstractItemView,
    QCheckBox, QFrame
)

from PySide6.QtCore import Qt, QCoreApplication, Signal, QUrl
QCoreApplication.setAttribute(Qt.AA_ShareOpenGLContexts)

from PySide6.QtGui import QDesktopServices, QFont

from widgets import DropTableWidget
from converter import Converter, resource_path

class AudioConverter(Converter):
    processMetadata = Signal(int, str)

    def __init__(self):
        super().__init__()

        self.setWindowTitle("Audio Converter")
        self.resize(720, 520)
        self.setObjectName("main_background")

        self.media_type = "audio"
        self.file_filter = "Audio (*.mp3 *.wav *.flac *.aac *.m4a *.ogg *.aiff)"

        self.allowed_ext = {".mp3", ".wav", ".flac", ".aac", ".m4a", ".ogg", ".aiff"}

    def init_ui(self):

        layout = QVBoxLayout()
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(12)

        container = QWidget()
        container.setLayout(layout)

        # wrap in scroll area
        scroll = QScrollArea()
        scroll.setWidget(container)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)  # no border around scroll area

        # set scroll area as the main layout
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)

        main_row = QHBoxLayout()
        main_row.setSpacing(12)

        label = QLabel("Drag & drop audio files in the table or use the buttom below")
        label.setObjectName("label")
        label.setAlignment(Qt.AlignCenter)
        label.setFont(QFont("Arial", 16)) 
        layout.addWidget(label)

        # ── LEFT PANEL
        left_panel = QVBoxLayout()
        left_panel.setSpacing(8)

        drop_box = QFrame()
        drop_box.setObjectName("drop_box")
        # drop_box.setFrameShape(QFrame.StyledPanel)
        drop_box.setMinimumWidth(160)
        drop_box.setMinimumHeight(180)

        drop_box_layout = QVBoxLayout(drop_box)
        drop_box_layout.setAlignment(Qt.AlignCenter)
        drop_box_layout.setSpacing(12)

        add_btn = QPushButton("Add files")
        add_btn.clicked.connect(self.select_files)

        add_folder_btn = QPushButton("Add folder")
        add_folder_btn.clicked.connect(self.select_folder)

        drop_box_layout.addWidget(add_btn)
        drop_box_layout.addWidget(add_folder_btn)

        left_panel.addWidget(drop_box)
        left_panel.addStretch()

        # ── RIGHT PANEL
        right_panel = QVBoxLayout()
        right_panel.setSpacing(8)

        top_bar = QHBoxLayout()
        top_bar.addStretch()

        clear_sel_btn = QPushButton("Clear selected")
        clear_sel_btn.clicked.connect(self.clear_selected_files)

        clear_btn = QPushButton("Clear all")
        clear_btn.clicked.connect(self.clear_files)

        top_bar.addWidget(clear_sel_btn)
        top_bar.addWidget(clear_btn)

        # Table
        self.table = DropTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(["Name", "Duration", "Bitrate", "Sample rate", "Path", "Status"])
        self.table.pathsDropped.connect(self.add_paths)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        self.table.setMinimumHeight(180)
        self.table.deletePressed.connect(self.clear_selected_files)

        right_panel.addLayout(top_bar)
        right_panel.addWidget(self.table, 1)

        main_row.addLayout(left_panel)
        main_row.addLayout(right_panel, 1)

        layout.addLayout(main_row, 1)

        # settings
        settings = QHBoxLayout()

        self.format_box = QComboBox()
        self.format_box.addItems(["mp3", "wav", "flac", "m4a", "ogg", "aiff"])
        self.format_box.currentTextChanged.connect(self.update_bitrate_ui)

        self.bitrate_box = QSpinBox()
        self.bitrate_box.setRange(64, 320)
        self.bitrate_box.setValue(320)
        self.bitrate_box.setSuffix(" kbps")

        label_settings = QLabel("Conversion format: ")
        label_settings.setFont(QFont("Arial", 16))
        settings.addWidget(label_settings)
        settings.addWidget(self.format_box)

        settings.addWidget(QLabel("MP3 bitrate"))
        settings.addWidget(self.bitrate_box)

        settings.setSpacing(12)
        layout.addLayout(settings)

        # --- advance settings
        advanced_btn = QCheckBox("Advanced settings")
        advanced_btn.setFont(QFont("Arial", 16))

        advanced_settings = QGroupBox()
        advanced_settings.hide()  # hidden at start

        advanced_btn.toggled.connect(advanced_settings.setVisible)

        advanced_settings_layout = QVBoxLayout()
        advanced_settings.setLayout(advanced_settings_layout)

        samplerate_row = QHBoxLayout()
        samplerate_row.addWidget(QLabel("Sample rate:"))
        self.samplerate_box = QComboBox()
        self.samplerate_box.addItems(["Original", "44100 Hz", "48000 Hz", "88200 Hz", "96000 Hz", "192000 Hz"])
        samplerate_row.addWidget(self.samplerate_box)
        advanced_settings_layout.addLayout(samplerate_row)
        
        bitdepth_raw = QHBoxLayout()
        bitdepth_raw.addWidget(QLabel("Bit depth:"))
        self.bitdepth_box = QComboBox()
        self.bitdepth_box.addItems(["Original", "16 bit", "24 bit", "32 bit float"])
        bitdepth_raw.addWidget(self.bitdepth_box)
        advanced_settings_layout.addLayout(bitdepth_raw)

        self.format_box.currentTextChanged.connect(self.update_advanced_ui)

        layout.addWidget(advanced_btn)
        layout.addWidget(advanced_settings)

        advanced_settings_layout = QVBoxLayout()
        advanced_settings.setLayout(advanced_settings_layout)

        # ---

        output = QHBoxLayout()
        self.output_label = QLabel("Selected output folder: same as source")
        self.output_label.setFont(QFont("Arial", 16))

        output_btn = QPushButton("Select output folder")
        output_btn.clicked.connect(self.select_output_folder)
        output_btn.setFixedWidth(180)

        output.addWidget(self.output_label)
        output.addWidget(output_btn)

        layout.addLayout(output)

        self.delete_input_checkbox = QCheckBox("Delete after conversion")
        self.delete_input_checkbox.setFont(QFont("Arial", 15))
        layout.addWidget(self.delete_input_checkbox)

        layout.addSpacing(20)

        # convert button
        self.convert_btn = QPushButton("Convert all")
        self.convert_btn.clicked.connect(self.start_conversion)
        self.convert_btn.setFixedHeight(48)
        self.convert_btn.setFixedWidth(180)
        self.convert_btn.setFont(QFont("Arial", 16))

        self.convert_selected_btn = QPushButton("Convert selected")
        self.convert_selected_btn.clicked.connect(self.start_conversion_selected)

        btn_col = QVBoxLayout()
        btn_col.setAlignment(Qt.AlignHCenter)  # centers all widgets horizontally
        btn_col.addWidget(self.convert_btn)
        btn_col.addWidget(self.convert_selected_btn)
        layout.addLayout(btn_col)

        # progress
        self.progress = QProgressBar()
        # self.progress.setFixedHeight(40)

        self.stop_btn = QPushButton("Stop conversion")
        self.stop_btn.clicked.connect(self.stop_conversion)
        self.stop_btn.setFixedWidth(120)

        progress_col = QVBoxLayout()
        progress_col.setSpacing(6)
        progress_col.addWidget(self.progress)
        progress_col.addWidget(self.stop_btn, alignment=Qt.AlignRight)

        layout.addLayout(progress_col)

        # log
        self.show_log_checkbox = QCheckBox("Show detailed log")
        self.show_log_checkbox.stateChanged.connect(self.toggle_log)
        layout.addWidget(self.show_log_checkbox)

        self.user_log = QTextEdit()
        self.user_log.setReadOnly(True)
        self.user_log.hide()
        # self.user_log.setMaximumHeight(120)
        layout.addWidget(self.user_log)

        self.detailed_log = QTextEdit()
        self.detailed_log.setReadOnly(True)
        self.detailed_log.hide()
        # layout.addWidget(self.detailed_log)

        self.setLayout(layout)

        layout.addSpacing(25)

        help_btn = QPushButton("Help")
        help_btn.clicked.connect(self.open_help)
        help_btn.setFixedWidth(80)
        help_btn.setFixedHeight(28)

        bottom_row = QHBoxLayout()
        bottom_row.addStretch()
        bottom_row.addWidget(help_btn)

        layout.addLayout(bottom_row)

    def update_bitrate_ui(self):
        """
       it enables the bitrate button in case of mp3 conversion
        """
        fmt = self.format_box.currentText()

        if fmt == "mp3":
            self.bitrate_box.setEnabled(True)
        else:
            self.bitrate_box.setEnabled(False)

    def update_advanced_ui(self):
        """
       it enables the advance settings button in case of lossless conversion
        """
        fmt = self.format_box.currentText()

        if fmt in {"wav", "flac", "aiff"}:
            self.bitdepth_box.setEnabled(True)
            self.samplerate_box.setEnabled(True)
        else:
            self.bitdepth_box.setEnabled(False)
            self.samplerate_box.setEnabled(False)

    def build_cmd(self, file, output, fmt):
        ffmpeg_path = resource_path("ffmpeg")
        cmd = [
                str(ffmpeg_path), "-y", "-i", file, 
                "-map", "0",
                "-map_metadata", "0",
            ]

        if fmt == "mp3":
            bitrate = self.bitrate_box.value()
            cmd += ["-b:a", f"{bitrate}k"]

        samplerate = self.samplerate_box.currentText()
        if samplerate != "Original":
            cmd += ["-ar", samplerate.replace(" Hz", "")]

        # bit depth
        bitdepth_map = {
            "16 bit": "pcm_s16le",
            "24 bit": "pcm_s24le",
            "32 bit float": "pcm_f32le",
        }
        bitdepth = self.bitdepth_box.currentText()
        if bitdepth != "Original":
            cmd += ["-c:a", bitdepth_map[bitdepth]]

        cmd.append(output)
        
        return cmd

    def toggle_log(self):

        if self.show_log_checkbox.isChecked():
            # self.detailed_log.show()
            self.user_log.show()
        else:
            # self.detailed_log.hide()
            self.user_log.hide()

    def read_log(self):

        process = self.sender()
        text = process.readAllStandardError().data().decode()
        
        if not text.strip():
            return

        lower_text = text.lower()

        self.detailed_log.append(text)

        if "error" in lower_text or "invalid" in lower_text or "failed" in lower_text:
            self.user_log.append(f"Error: {text.strip()}")

        elif "warning" in lower_text:
            self.user_log.append(f"Warning: {text.strip()}")

    def open_help(self):
        help_file = resource_path("helper/guide.html")

        if help_file.exists():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(help_file)))
        else:
            self.user_log.append(f"Help file not found: {help_file}")
            self.detailed_log.append(f"Help file not found: {help_file}")
