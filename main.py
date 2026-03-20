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
EXPECTED_SECTIONS = ["Verse 1", "PreChorus", "Chorus", "Verse 2", "Bridge", "Ending"]
SONG_MARKERS = {
  "Verse 1": "V1",
  "PreChorus": "PC",
  "Chorus": "C",
  "Verse 2": "V2",
  "Bridge": "B",
  "Ending": "E",
}


def parse_song_file(file_path):
  song_data = {
      "Composed By": "",
      "Title": "",
      "FreeWorship": "",
      **{section: "" for section in EXPECTED_SECTIONS},
  }
  section_lines = {section: [] for section in EXPECTED_SECTIONS}
  section_order = []
  unknown_sections = set()
  current_section = None

  with open(file_path, "r", encoding="utf-8") as file:
    for raw_line in file:
      line = raw_line.strip()

      if line.startswith("Composed by:"):
        song_data["Composed By"] = line.split(":", 1)[1].strip()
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
          unknown_sections.add(section_name)
          current_section = None
        continue

      if current_section is not None:
        section_lines[current_section].append(line)

  for section, lines in section_lines.items():
    song_data[section] = "\n".join(lines).strip().upper()

  if not song_data["Title"]:
    song_data["Title"] = os.path.splitext(os.path.basename(file_path))[0]
  
  song_data["FreeWorship"] = "->".join(SONG_MARKERS[section] for section in section_order)
  song_data["Unknown Sections"] = sorted(unknown_sections)

  return song_data


def build_row_data(rows):
  return [
    {
      "values": [
        {
          "userEnteredValue": {
            "stringValue": "" if value is None else str(value)
          }
        }
        for value in row
      ]
    }
    for row in rows
  ]


def get_table_metadata(worksheet):
  metadata = worksheet.spreadsheet.fetch_sheet_metadata()

  for sheet in metadata.get("sheets", []):
    properties = sheet.get("properties", {})
    if properties.get("sheetId") == worksheet.id:
      tables = sheet.get("tables", [])
      if not tables:
        raise ValueError("No Google Sheets table was found on this worksheet.")

      return {
        "table": tables[0],
        "banded_ranges": sheet.get("bandedRanges", []),
      }

  raise ValueError("Worksheet metadata could not be found.")


def validate_table_setup(worksheet):
  table_info = get_table_metadata(worksheet)
  table = table_info["table"]
  table_name = table.get("name", "<unnamed table>")
  print(f"Using Google Sheets table: {table_name}")
  return table_info


def sync_table_range(worksheet, table_info, actual_row_count):
  table = table_info["table"]
  table_range = table["range"]
  current_end_row = table_range["endRowIndex"]
  num_columns = table_range["endColumnIndex"] - table_range["startColumnIndex"]
  requests = []

  if actual_row_count > current_end_row:
    requests.append({
      "updateTable": {
        "table": {
          "tableId": table["tableId"],
          "name": table.get("name"),
          "range": {
            "sheetId": worksheet.id,
            "startRowIndex": table_range["startRowIndex"],
            "endRowIndex": actual_row_count,
            "startColumnIndex": table_range["startColumnIndex"],
            "endColumnIndex": table_range["endColumnIndex"],
          },
        },
        "fields": "range",
      }
    })

  for banded_range in table_info["banded_ranges"]:
    banded_range_reference = banded_range.get("bandedRangeReference")
    banded_range_data = banded_range.get("range", {})

    if (
      banded_range_reference
      or banded_range_data.get("sheetId") != worksheet.id
      or banded_range_data.get("startColumnIndex") != 0
      or banded_range_data.get("endColumnIndex") != num_columns
    ):
      continue

    if banded_range_data.get("startRowIndex", 0) >= current_end_row:
      requests.append({
        "deleteBanding": {
          "bandedRangeId": banded_range["bandedRangeId"]
        }
      })

  if requests:
    worksheet.spreadsheet.batch_update({"requests": requests})


def append_rows_to_table(worksheet, rows):
  if not rows:
    print("No new songs to append.")
    return 0

  all_values = worksheet.get_all_values()
  if not all_values:
    raise ValueError("The worksheet is empty. Add the header row first.")

  table_info = validate_table_setup(worksheet)
  table_range = table_info["table"]["range"]
  num_columns = table_range["endColumnIndex"] - table_range["startColumnIndex"]
  normalized_rows = []

  for row in rows:
    if len(row) < num_columns:
      row = row + [""] * (num_columns - len(row))
    elif len(row) > num_columns:
      row = row[:num_columns]
    normalized_rows.append(row)

  sync_table_range(worksheet, table_info, len(all_values))

  worksheet.spreadsheet.batch_update({
    "requests": [
      {
        "appendCells": {
          "sheetId": worksheet.id,
          "tableId": table_info["table"]["tableId"],
          "rows": build_row_data(normalized_rows),
          "fields": "userEnteredValue",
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


def normalize_title(title):
  return title.strip().lower()


def load_settings():
  load_dotenv(os.path.join(script_dir, ".env"))
  spreadsheet_key = os.getenv("SPREADSHEET_KEY")

  if not spreadsheet_key:
    raise ValueError("SPREADSHEET_KEY is not set in the .env file.")

  if not os.path.exists(service_path):
    raise FileNotFoundError(f"Service account file not found at {service_path}")

  return spreadsheet_key


def get_song_files():
  return [
    {
      "title": os.path.splitext(name)[0],
      "path": os.path.join(songs_dir, name),
    }
    for name in sorted(os.listdir(songs_dir))
    if name.endswith(".txt")
  ]


def load_processed_songs():
  with open(processed_path, "r", encoding="utf-8") as file:
    processed_songs = json.load(file)

  processed_titles = set(normalize_title(title) for title in processed_songs.keys())
  return processed_songs, processed_titles


def get_existing_sheet_titles(worksheet):
  return set(
    normalize_title(title)
    for title in worksheet.col_values(2)[1:]
    if title.strip()
  )


def print_upload_summary(appended_song_files):
  if not appended_song_files:
    print("No songs queued for upload.")
    return

  print("Songs ready for upload:")
  for song_file in appended_song_files:
    print(f"- {song_file['title']}")


def has_song_lyrics(song_data):
  return any(song_data.get(section, "").strip() for section in EXPECTED_SECTIONS)


def collect_new_song_rows(song_files, processed_titles, existing_sheet_titles, headers):
  new_rows = []
  appended_song_files = []
  skipped_existing_sheet_files = []

  for song_file in song_files:
    normalized_song_title = normalize_title(song_file["title"])

    if normalized_song_title in processed_titles:
      print(f"Already processed: {song_file['title']}")
      continue

    if normalized_song_title in existing_sheet_titles:
      skipped_existing_sheet_files.append(song_file)
      print(f"Already in sheet: {song_file['title']}")
      continue

    song_data = parse_song_file(song_file["path"])

    if song_data["Unknown Sections"]:
      print(f"Warning: Unknown sections in {song_data['Title']}: {', '.join(song_data['Unknown Sections'])}")

    if not has_song_lyrics(song_data):
      print(f"Warning: No lyrics found for {song_data['Title']}")

    new_rows.append([song_data.get(header, "") for header in headers])
    appended_song_files.append(song_file)
    print(f"Processing: {song_data['Title']}")

  return new_rows, appended_song_files, skipped_existing_sheet_files


def main():
  spreadsheet_key = load_settings()
  scope = ["https://www.googleapis.com/auth/spreadsheets"]
  creds = Credentials.from_service_account_file(service_path, scopes=scope)
  client = gspread.authorize(creds)
  spreadsheet = client.open_by_key(spreadsheet_key)
  main_sheet = spreadsheet.worksheet("LIST")

  print("Spreadsheet accessed successfully.")

  song_files = get_song_files()
  processed_songs, processed_titles = load_processed_songs()
  headers = main_sheet.row_values(1)
  existing_sheet_titles = get_existing_sheet_titles(main_sheet)
  new_rows, appended_song_files, skipped_existing_sheet_files = collect_new_song_rows(
    song_files,
    processed_titles,
    existing_sheet_titles,
    headers,
  )
  print_upload_summary(appended_song_files)

  appended_count = append_rows_to_table(main_sheet, new_rows)

  if appended_count > 0:
    update_processed_songs(processed_songs, appended_song_files)
    print(f"Uploaded {appended_count} song(s) and updated processed_songs.json.")

  if skipped_existing_sheet_files:
    update_processed_songs(processed_songs, skipped_existing_sheet_files)
    print(f"Synced {len(skipped_existing_sheet_files)} song(s) already found in the sheet to processed_songs.json.")

try:
  main()
except gspread.exceptions.SpreadsheetNotFound:
  print("Spreadsheet not found or not shared with the service account.")
except Exception as e:
  print(f"An error occurred: {e}")
