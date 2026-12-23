import os
import shutil
import tempfile

import yt_dlp
from pydub import AudioSegment

DOWNLOAD_DIR = "downloads"
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

# Windows laptop path. On the cloud (Linux) this path does not exist,
# so we fall back to the system ffmpeg (installed via packages.txt).
_WIN_FFMPEG_DIR = (
    r"C:\Users\ADMIN\AppData\Local\Microsoft\WinGet\Packages"
    r"\Gyan.FFmpeg.Shared_Microsoft.Winget.Source_8wekyb3d8bbwe"
    r"\ffmpeg-9.1-full_build-shared\bin"
)

if os.path.exists(os.path.join(_WIN_FFMPEG_DIR, "ffmpeg.exe")):
    FFMPEG_DIR = _WIN_FFMPEG_DIR
    AudioSegment.converter = os.path.join(FFMPEG_DIR, "ffmpeg.exe")
    AudioSegment.ffprobe = os.path.join(FFMPEG_DIR, "ffprobe.exe")
else:
    FFMPEG_DIR = None  # use ffmpeg from PATH


def _cookie_file():
    """
    Optional YouTube cookies (helps on cloud servers where YouTube blocks bots).
    - Cloud: put the cookies text in Streamlit Secrets as YT_COOKIES
    - Local: optionally set YT_COOKIES_FILE=path\\to\\cookies.txt in .env
    Returns a path to a temporary copy, or None.
    """
    text = os.getenv("YT_COOKIES", "").strip()

    if text:
        if not text.startswith("# Netscape HTTP Cookie File"):
            text = "# Netscape HTTP Cookie File\n" + text
        tmp = tempfile.NamedTemporaryFile(
            mode="w", suffix=".txt", delete=False, encoding="utf-8"
        )
        tmp.write(text + "\n")
        tmp.close()
        return tmp.name

    path = os.getenv("YT_COOKIES_FILE", "").strip()
    if path and os.path.exists(path):
        # yt-dlp may rewrite the cookie file, so work on a copy
        tmp = tempfile.NamedTemporaryFile(suffix=".txt", delete=False)
        tmp.close()
        shutil.copyfile(path, tmp.name)
        return tmp.name

    return None


def download_youtube_audio(url: str) -> str:

    output_path = os.path.join(
        DOWNLOAD_DIR, "%(title)s.%(ext)s"
    )

    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": output_path,
        "noplaylist": True,          # only the one video, never the whole playlist
        "retries": 3,
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "wav",
            }
        ],
        "quiet": True,
    }

    if FFMPEG_DIR:
        ydl_opts["ffmpeg_location"] = FFMPEG_DIR

    # yt-dlp needs a JavaScript runtime. Deno is used by default; on the cloud
    # we install nodejs, so tell yt-dlp to use it when deno is missing.
    if not shutil.which("deno") and shutil.which("node"):
        ydl_opts["js_runtimes"] = {"node": {}}

    cookie_path = _cookie_file()
    if cookie_path:
        print("Using YouTube cookies.")
        ydl_opts["cookiefile"] = cookie_path

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:

            info = ydl.extract_info(url, download=True)

            filename = ydl.prepare_filename(info)
            filename = os.path.splitext(filename)[0] + ".wav"
    finally:
        if cookie_path and os.path.exists(cookie_path):
            os.remove(cookie_path)

    if not os.path.exists(filename):
        raise FileNotFoundError(f"Downloaded WAV not found: {filename}")

    return filename


def convert_to_wav(input_path: str) -> str:

    if not os.path.exists(input_path):
        raise FileNotFoundError(f"File not found: {input_path}")

    output_path = os.path.splitext(input_path)[0] + "_converted.wav"

    audio = AudioSegment.from_file(input_path)

    audio = audio.set_channels(1).set_frame_rate(16000)

    audio.export(output_path, format="wav")

    return output_path


def chunk_audio(wav_path: str, chunk_minutes: int = 10) -> list:

    if chunk_minutes <= 0:
        raise ValueError("chunk_minutes must be greater than zero")

    audio = AudioSegment.from_wav(wav_path)

    chunk_length_ms = chunk_minutes * 60 * 1000

    chunks = []

    base_name = os.path.splitext(wav_path)[0]

    for i, start in enumerate(range(0, len(audio), chunk_length_ms)):

        chunk = audio[start:start + chunk_length_ms]

        chunk_path = f"{base_name}_chunk_{i}.wav"

        chunk.export(chunk_path, format="wav")

        chunks.append(chunk_path)

    return chunks


def process_input(source: str) -> list:

    if source.startswith(("http://", "https://")):

        print("Detected YouTube URL. Downloading audio...")

        wav_path = download_youtube_audio(source)

    else:

        print("Detected local file. Converting to WAV...")

        wav_path = convert_to_wav(source)

    print("Chunking audio...")

    chunks = chunk_audio(wav_path)

    print(f"Audio ready — {len(chunks)} chunk(s) created.")

    return chunks
