from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QSlider,
    QComboBox, QTextEdit, QProgressBar, QSpinBox, QAbstractItemView, QGroupBox,
    QCheckBox, QFrame, QLineEdit, QScrollArea
)

from PySide6.QtCore import Qt, QCoreApplication, Signal, QUrl
QCoreApplication.setAttribute(Qt.AA_ShareOpenGLContexts)

from PySide6.QtGui import QDesktopServices, QFont

from widgets import DropTableWidget

from converter import Converter, resource_path

class VideoConverter(Converter):
    processMetadata = Signal(int, str)

    def __init__(self):
        super().__init__()

        self.setWindowTitle("Video Converter")
        self.resize(720, 520)
        self.setObjectName("main_background")

        self.media_type = "video"
        self.file_filter = "Video (*.mp4 *.mkv *.avi *.mov *.wmv *.flv *.webm *.m4v)"

        self.allowed_ext = {".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv", ".webm", ".m4v", ".mpeg", ".mpg", ".3gp"}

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

        label = QLabel("Drag & drop video files in the table or use the buttom below")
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
        self.table.setHorizontalHeaderLabels(["Name", "Duration", "Resolution", "FPS", "Codec", "Path", "Status"])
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

        # standard settings
        settings = QHBoxLayout()

        label_settings = QLabel("Conversion format: ")
        label_settings.setFont(QFont("Arial", 16))
        settings.addWidget(label_settings)

        self.format_box = QComboBox()
        self.format_box.addItems(["mp4", "mkv", "avi", "mov", "wmv", "webm", "flv"])
        settings.addWidget(self.format_box)

        label_res = QLabel("Resolution:")
        label_res.setFont(QFont("Arial", 16))
        settings.addWidget(label_res)

        self.resolution_box = QComboBox()
        self.resolution_box.addItems(["Original", "4K", "1080p", "720p", "480p", "360p"])
        settings.addWidget(self.resolution_box)

        label_crf = QLabel("Quality:")
        label_crf.setFont(QFont("Arial", 16))
        settings.addWidget(label_crf)

        self.crf_slider = QSlider(Qt.Horizontal)
        self.crf_slider.setRange(0, 51)
        self.crf_slider.setValue(23)
        self.crf_slider.setFixedWidth(100)
        settings.addWidget(QLabel("Lossless"))
        settings.addWidget(self.crf_slider)
        settings.addWidget(QLabel("Worst"))

        layout.addLayout(settings)

        # advance settings
        advanced_btn = QCheckBox("Advanced settings")
        advanced_btn.setFont(QFont("Arial", 16))

        advanced_settings = QGroupBox()
        advanced_settings.hide()  # hidden at start

        advanced_btn.toggled.connect(advanced_settings.setVisible)

        layout.addWidget(advanced_btn)
        layout.addWidget(advanced_settings)

        advanced_settings_layout = QVBoxLayout()
        advanced_settings.setLayout(advanced_settings_layout)

        # video codec
        codec_row = QHBoxLayout()
        codec_row.addWidget(QLabel("Video codec:"))
        self.codec_box = QComboBox()
        self.codec_box.addItems(["H.264", "H.265/HEVC", "VP9", "AV1", "ProRes"])
        codec_row.addWidget(self.codec_box)
        advanced_settings_layout.addLayout(codec_row)

        # fps
        fps_row = QHBoxLayout()
        fps_row.addWidget(QLabel("FPS:"))
        self.fps_box = QComboBox()
        self.fps_box.addItems(["Original", "24", "30", "60"])
        fps_row.addWidget(self.fps_box)
        advanced_settings_layout.addLayout(fps_row)

        # audio codec
        audio_codec_row = QHBoxLayout()
        audio_codec_row.addWidget(QLabel("Audio codec:"))
        self.audio_codec_box = QComboBox()
        self.audio_codec_box.addItems(["Copy", "AAC", "MP3", "Opus", "FLAC"])
        audio_codec_row.addWidget(self.audio_codec_box)
        advanced_settings_layout.addLayout(audio_codec_row)

        # trim
        trim_row = QHBoxLayout()
        trim_row.addWidget(QLabel("Trim start:"))
        self.trim_start = QLineEdit()
        self.trim_start.setPlaceholderText("00:00:00")
        self.trim_start.setFixedWidth(80)
        trim_row.addWidget(self.trim_start)
        trim_row.addWidget(QLabel("Trim end:"))
        self.trim_end = QLineEdit()
        self.trim_end.setPlaceholderText("00:00:00")
        self.trim_end.setFixedWidth(80)
        trim_row.addWidget(self.trim_end)
        advanced_settings_layout.addLayout(trim_row)

        # remove audio
        self.remove_audio_checkbox = QCheckBox("Remove audio track")
        advanced_settings_layout.addWidget(self.remove_audio_checkbox)

        # hardware acceleration
        self.hw_accel_checkbox = QCheckBox("Hardware acceleration")
        advanced_settings_layout.addWidget(self.hw_accel_checkbox)

        layout.addWidget(advanced_settings)

        layout.addSpacing(25)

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

    def build_cmd(self, file, output, fmt):
        ffmpeg_path = resource_path("ffmpeg")
        cmd = [str(ffmpeg_path), "-y"]

        # hardware acceleration (before -i)
        if self.hw_accel_checkbox.isChecked():
            cmd += ["-hwaccel", "auto"]

        cmd += ["-i", file]

        # trim
        if self.trim_start.text():
            cmd += ["-ss", self.trim_start.text()]
        if self.trim_end.text():
            cmd += ["-to", self.trim_end.text()]

        # video codec
        codec_map = {
            "H.264": "libx264",
            "H.265/HEVC": "libx265",
            "VP9": "libvp9",
            "AV1": "libaom-av1",
            "ProRes": "prores_ks",
        }
        codec = codec_map[self.codec_box.currentText()]
        cmd += ["-c:v", codec]

        # crf (not for ProRes)
        if self.codec_box.currentText() != "ProRes":
            cmd += ["-crf", str(self.crf_slider.value())]

        # resolution
        res_map = {
            "1080p": "scale=-2:1080",
            "720p": "scale=-2:720",
            "480p": "scale=-2:480",
            "360p": "scale=-2:360",
            "4K": "scale=-2:2160",
        }
        res = self.resolution_box.currentText()
        if res in res_map:
            cmd += ["-vf", res_map[res]]
        if res == "Original":
            cmd += ["-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2"]

        # fps
        fps = self.fps_box.currentText()
        if fps != "Original":
            cmd += ["-r", fps]

        # audio
        if self.remove_audio_checkbox.isChecked():
            cmd += ["-an"]
        else:
            audio_codec_map = {
                "Copy": "copy",
                "AAC": "aac",
                "MP3": "libmp3lame",
                "Opus": "libopus",
                "FLAC": "flac",
            }
            cmd += ["-c:a", audio_codec_map[self.audio_codec_box.currentText()]]

        # metadata
        cmd += ["-map_metadata", "0"]

        cmd.append(str(output))
        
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
