import os
import re

from config import EXPECTED_SECTIONS, SONG_MARKERS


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


def has_song_lyrics(song_data):
  return any(song_data.get(section, "").strip() for section in EXPECTED_SECTIONS)
