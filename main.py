import gspread
from google.oauth2.service_account import Credentials

from collector import collect_new_song_rows, print_upload_summary
from config import SERVICE_PATH, load_settings
from sheet_utils import append_rows_to_table, get_existing_sheet_titles
from storage import get_song_files, load_processed_songs, update_processed_songs


def main():
  spreadsheet_key = load_settings()
  scope = ["https://www.googleapis.com/auth/spreadsheets"]
  creds = Credentials.from_service_account_file(SERVICE_PATH, scopes=scope)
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
