import json
import os
from datetime import date

from config import PROCESSED_PATH, SONGS_DIR


def normalize_title(title):
  return title.strip().lower()


def get_song_files():
  return [
    {
      "title": os.path.splitext(name)[0],
      "path": os.path.join(SONGS_DIR, name),
    }
    for name in sorted(os.listdir(SONGS_DIR))
    if name.endswith(".txt")
  ]


def load_processed_songs():
  with open(PROCESSED_PATH, "r", encoding="utf-8") as file:
    processed_songs = json.load(file)

  processed_titles = set(normalize_title(title) for title in processed_songs.keys())
  return processed_songs, processed_titles


def update_processed_songs(processed_songs, appended_song_files):
  today = date.today().isoformat()

  for song_file in appended_song_files:
    processed_songs[song_file["title"]] = {
      "file": os.path.basename(song_file["path"]),
      "date_processed": today,
    }

  with open(PROCESSED_PATH, "w", encoding="utf-8") as file:
    json.dump(dict(sorted(processed_songs.items())), file, indent=2, ensure_ascii=False)
    file.write("\n")
