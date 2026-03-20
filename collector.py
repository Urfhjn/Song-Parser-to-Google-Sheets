from parser import has_song_lyrics, parse_song_file
from storage import normalize_title


def print_upload_summary(appended_song_files):
  if not appended_song_files:
    print("No songs queued for upload.")
    return

  print("Songs ready for upload:")
  for song_file in appended_song_files:
    print(f"- {song_file['title']}")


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
      unknown_sections = ", ".join(song_data["Unknown Sections"])
      print(f"Warning: Unknown sections in {song_data['Title']}: {unknown_sections}")

    if not has_song_lyrics(song_data):
      print(f"Warning: No lyrics found for {song_data['Title']}")

    new_rows.append([song_data.get(header, "") for header in headers])
    appended_song_files.append(song_file)
    print(f"Processing: {song_data['Title']}")

  return new_rows, appended_song_files, skipped_existing_sheet_files
