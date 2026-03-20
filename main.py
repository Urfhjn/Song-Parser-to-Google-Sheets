import os
import re
from dotenv import load_dotenv
import json
from datetime import date
import gspread
from google.oauth2.service_account import Credentials

script_dir = os.path.dirname(os.path.abspath(__file__))
service_path = os.path.join(script_dir, "service_account.json")
songs_dir = os.path.join(script_dir, "Songs")
processed_path = os.path.join(script_dir, "processed_songs.json")
EXPECTED_SECTIONS = ["Verse 1", "Pre-Chorus", "Chorus", "Verse 2", "Bridge", "Ending"]
SONG_MARKERS = {
  "Verse 1": "V1",
  "Pre-Chorus": "PC",
  "Chorus": "C",
  "Verse 2": "V2",
  "Bridge": "B",
  "Ending": "E",
}


def parse_song_file(file_path):
  song_data = {
      "Composed by": "",
      "Title": "",
      "FreeWorship": "",
      **{section: "" for section in EXPECTED_SECTIONS},
  }
  section_lines = {section: [] for section in EXPECTED_SECTIONS}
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
  
  song_data["FreeWorship"] = "->".join(SONG_MARKERS[section] for section in section_order)

  return song_data


def append_rows_with_format(worksheet, rows):
  if not rows:
    print("No new songs to append.")
    return 0

  all_values = worksheet.get_all_values()
  if not all_values:
    raise ValueError("The worksheet is empty. Add the header row first.")

  num_columns = len(all_values[0])
  last_existing_row = len(all_values)
  normalized_rows = []

  for row in rows:
    if len(row) < num_columns:
      row = row + [""] * (num_columns - len(row))
    elif len(row) > num_columns:
      row = row[:num_columns]
    normalized_rows.append(row)

  worksheet.append_rows(normalized_rows)

  if last_existing_row < 2:
    print("Rows appended. Formatting copy skipped because there is no previous data row.")
    return len(normalized_rows)

  worksheet.spreadsheet.batch_update({
    "requests": [
      {
        "copyPaste": {
          "source": {
            "sheetId": worksheet.id,
            "startRowIndex": last_existing_row - 1,
            "endRowIndex": last_existing_row,
            "startColumnIndex": 0,
            "endColumnIndex": num_columns,
          },
          "destination": {
            "sheetId": worksheet.id,
            "startRowIndex": last_existing_row,
            "endRowIndex": last_existing_row + len(normalized_rows),
            "startColumnIndex": 0,
            "endColumnIndex": num_columns,
          },
          "pasteType": "PASTE_FORMAT",
          "pasteOrientation": "NORMAL",
        }
      }
    ]
  })

  return len(normalized_rows)


def update_processed_songs(processed_songs, appended_song_files):
  today = date.today().isoformat()

  for song_file in appended_song_files:
    processed_songs[song_file["title"]] = {
      "file": os.path.basename(song_file["path"]),
      "date_processed": today,
    }

  with open(processed_path, "w", encoding="utf-8") as file:
    json.dump(dict(sorted(processed_songs.items())), file, indent=2, ensure_ascii=False)
    file.write("\n")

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
      for name in sorted(os.listdir(songs_dir))
      if name.endswith(".txt")
  ]

  with open(processed_path, "r", encoding="utf-8") as file:
    processed_songs = json.load(file)
    processed_titles = set(title.lower() for title in processed_songs.keys())

  headers = main_sheet.row_values(1)
  new_rows = []
  appended_song_files = []

  for song_file in song_files:
    if song_file["title"].lower() not in processed_titles:
      song_data = parse_song_file(song_file["path"])
      new_rows.append([song_data.get(header, "") for header in headers])
      appended_song_files.append(song_file)
      print(f"Processing: {song_data['Title']}")

    else:
      print(f"Already processed: {song_file['title']}")

  appended_count = append_rows_with_format(main_sheet, new_rows)

  if appended_count > 0:
    update_processed_songs(processed_songs, appended_song_files)
    print(f"Uploaded {appended_count} song(s) and updated processed_songs.json.")

except gspread.exceptions.SpreadsheetNotFound:
  print("Spreadsheet not found or not shared with the service account.")
except Exception as e:
  print(f"An error occurred: {e}")
