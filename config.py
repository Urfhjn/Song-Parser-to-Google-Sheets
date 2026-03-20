import os

from dotenv import load_dotenv


SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SERVICE_PATH = os.path.join(SCRIPT_DIR, "service_account.json")
SONGS_DIR = os.path.join(SCRIPT_DIR, "Songs")
PROCESSED_PATH = os.path.join(SCRIPT_DIR, "processed_songs.json")
EXPECTED_SECTIONS = ["Verse 1", "PreChorus", "Chorus", "Verse 2", "Bridge", "Ending"]
SONG_MARKERS = {
  "Verse 1": "V1",
  "PreChorus": "PC",
  "Chorus": "C",
  "Verse 2": "V2",
  "Bridge": "B",
  "Ending": "E",
}


def load_settings():
  load_dotenv(os.path.join(SCRIPT_DIR, ".env"))
  spreadsheet_key = os.getenv("SPREADSHEET_KEY")

  if not spreadsheet_key:
    raise ValueError("SPREADSHEET_KEY is not set in the .env file.")

  if not os.path.exists(SERVICE_PATH):
    raise FileNotFoundError(f"Service account file not found at {SERVICE_PATH}")

  return spreadsheet_key
