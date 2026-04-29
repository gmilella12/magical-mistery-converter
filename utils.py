import os
import sys
import subprocess
import json

from pathlib import Path
from PySide6.QtCore import QObject, Signal, Slot

LOSSY = {"mp3", "ogg", "m4a", "aac", "mp4", "mov", "avi", }
LOSSLESS = {"wav", "flac", "aiff", "mkv", "prores"}

def resource_path(relative_path: str) -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS) / relative_path
    return Path(__file__).resolve().parent / relative_path

class MetadataWorker(QObject):

    metadataReady = Signal(int, dict)

    @Slot(int, str)
    def process(self, row, file):

        info = get_audio_info(file)

        self.metadataReady.emit(row, info)

class FolderScanner(QObject):
    def __init__(self, allowed_ext):
        super().__init__()
        self.allowed_ext = allowed_ext

    fileFound = Signal(str)
    finished = Signal()

    def scan(self, paths, recursive=True):

        for p in paths:

            path = Path(p)

            if path.is_file() and path.suffix.lower() in self.allowed_ext:
                self.fileFound.emit(str(path))

            elif path.is_dir():

                it = path.rglob("*") if recursive else path.glob("*")

                for f in it:
                    if f.is_file() and f.suffix.lower() in self.allowed_ext:
                        self.fileFound.emit(str(f))

        self.finished.emit()

# def expand_paths(paths, exts=AUDIO_EXT, recursive=True):
#     """
#     paths: list of files o directories
#     return: list of audio/video files found
#     """
#     out = []

#     for p in paths:
#         path = Path(p)

#         if path.is_file():
#             if path.suffix.lower() in exts:
#                 out.append(str(path))
#             continue

#         if path.is_dir():
#             it = path.rglob("*") if recursive else path.glob("*")
#             for f in it:
#                 if f.is_file() and f.suffix.lower() in exts:
#                     out.append(str(f))

#     return out

# def verify_format(file):
#     cmd = [
#         "ffprobe", "-v", "error",
#         "-print_format", "json",
#         "-show_format", "-show_streams",
#         file
#     ]
#     res = subprocess.run(cmd, capture_output=True, text=True, check=True)
#     return json.loads(res.stdout)

def get_audio_info(file):

    ffprobe_path = resource_path("ffprobe")
    cmd = [
        str(ffprobe_path),
        "-v", "quiet",
        "-print_format", "json",
        "-show_format",
        "-show_streams",
        file
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)

    data = json.loads(result.stdout)

    format_data = data.get("format", {})
    streams = data.get("streams", [])

    duration = float(format_data.get("duration", 0))

    bitrate = None
    samplerate = None

    for stream in streams:
        if stream.get("codec_type") == "audio":

            bitrate = (
                int(stream["bit_rate"]) // 1000
                if stream.get("bit_rate")
                else None
            )

            samplerate = (
                int(stream["sample_rate"])
                if stream.get("sample_rate")
                else None
            )

            break

    return {
        "duration": duration,
        "bitrate": bitrate,
        "samplerate": samplerate,
    }

def get_video_info(file):

    ffprobe_path = resource_path("ffprobe")
    cmd = [
        str(ffprobe_path),
        "-v", "quiet",
        "-print_format", "json",
        "-show_format",
        "-show_streams",
        file
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)
    data = json.loads(result.stdout)

    format_data = data.get("format", {})
    streams = data.get("streams", [])

    duration = float(format_data.get("duration", 0))

    # video stream
    video_codec = None
    resolution = None
    fps = None

    for stream in streams:
        if stream.get("codec_type") == "video":
            video_codec = stream.get("codec_name")
            width = stream.get("width")
            height = stream.get("height")
            if width and height:
                resolution = f"{width}x{height}"
            # fps is a fraction string like "30000/1001"
            r_frame_rate = stream.get("r_frame_rate", "")
            if "/" in r_frame_rate:
                num, den = r_frame_rate.split("/")
                if int(den) != 0:
                    fps = round(int(num) / int(den), 2)
            break

    # audio stream
    bitrate = None
    samplerate = None

    for stream in streams:
        if stream.get("codec_type") == "audio":
            bitrate = (
                int(stream["bit_rate"]) // 1000
                if stream.get("bit_rate")
                else None
            )
            samplerate = (
                int(stream["sample_rate"])
                if stream.get("sample_rate")
                else None
            )
            break

    return {
        "duration": duration,
        "video_codec": video_codec,
        "resolution": resolution,
        "fps": fps,
        "bitrate": bitrate,
        "samplerate": samplerate,
    }

def format_time(seconds):

    seconds = int(seconds)
    m = seconds // 60
    s = seconds % 60

    return f"{m}:{s:02d}"