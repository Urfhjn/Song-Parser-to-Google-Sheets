import os
import re
from dotenv import load_dotenv
import json
import gspread
from google.oauth2.service_account import Credentials

script_dir = os.path.dirname(os.path.abspath(__file__))
service_path = os.path.join(script_dir, "service_account.json")
songs_dir = os.path.join(script_dir, "Songs")
processed_path = os.path.join(script_dir, "processed_songs.json")


def parse_song_file(file_path):
  expected_sections = ["Verse1", "PreChorus", "Chorus", "Verse2", "Bridge", "Ending"]
  song_markers = {
    "Verse1": "V1",
    "PreChorus": "PC",
    "Chorus": "C",
    "Verse2": "V2",
    "Bridge": "B",
    "Ending": "E",
  }
  song_data = {
      "Composed by": "",
      "Title": "",
      "FreeWorship": "",
      **{section: "" for section in expected_sections},
  }
  section_lines = {section: [] for section in expected_sections}
  section_order = []
  current_section = None

  with open(file_path, "r", encoding="utf-8") as file:
    for raw_line in file:
      line = raw_line.strip()

      if line.startswith("Composed by:"):
        song_data["Composed by"] = line.split(":", 1)[1].strip()
        continue

      if line.startswith("Title:"):
        song_data["Title"] = line.split(":", 1)[1].strip()
        continue

      match = re.fullmatch(r"\[(.+?)\]", line)
      if match:
        section_name = match.group(1)
        if section_name in section_lines:
          current_section = section_name

          if section_name not in section_order:
            section_order.append(section_name)
        else:
          current_section = None
        continue

      if current_section is not None:
        section_lines[current_section].append(line)

  for section, lines in section_lines.items():
    song_data[section] = "\n".join(lines).strip().upper()

  if not song_data["Title"]:
    song_data["Title"] = os.path.splitext(os.path.basename(file_path))[0]
  
  song_data["FreeWorship"] = "->".join(song_markers[section] for section in section_order)

  return song_data

load_dotenv(os.path.join(script_dir, ".env"))
spreadsheet_key = os.getenv("SPREADSHEET_KEY")

if not spreadsheet_key:
  raise ValueError("SPREADSHEET_KEY is not set in the .env file.")
if not os.path.exists(service_path):
  raise FileNotFoundError(f"Service account file not found at {service_path}")

try:
  scope = ["https://www.googleapis.com/auth/spreadsheets"]
  creds = Credentials.from_service_account_file(service_path, scopes=scope)
  client = gspread.authorize(creds)
  spreadsheet = client.open_by_key(spreadsheet_key)
  main_sheet = spreadsheet.worksheet("LIST")

  print("Spreadsheet accessed successfully.")

  song_files = [
      {
          "title": os.path.splitext(name)[0],
          "path": os.path.join(songs_dir, name),
      }
      for name in os.listdir(songs_dir)
      if name.endswith(".txt")
  ]

  with open(processed_path, "r", encoding="utf-8") as file:
    processed_songs = json.load(file)
    processed_titles = set(title.lower() for title in processed_songs.keys())


  for song_file in song_files:
    if song_file["title"].lower() not in processed_titles:
      song_data = parse_song_file(song_file["path"])
      print(f"Processing: {song_data['Title']}")
      print(song_data)

    else:
      print(f"Already processed: {song_file['title']}")
    

except gspread.exceptions.SpreadsheetNotFound:
  print("Spreadsheet not found or not shared with the service account.")
except Exception as e:
  print(f"An error occurred: {e}")


