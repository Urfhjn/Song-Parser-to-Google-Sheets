# 🎵 Song Lyrics to Google Sheets Automation

A Python-based automation tool that parses structured song text files and uploads them into a Google Sheets table using the Google Sheets API.

---

## 🚀 Features

- 📄 Parses `.txt` song files into structured data
- 🎼 Supports sections like:
  - Verse 1
  - PreChorus
  - Chorus
  - Verse 2
  - Bridge
  - Ending
- 🔁 Prevents duplicate uploads:
  - Tracks processed files (`processed_songs.json`)
  - Checks existing sheet entries
- 📊 Uploads data directly into a **Google Sheets Table**
- ⚡ Uses **batch API operations** for efficiency
- 🎯 Automatically formats song structure (FreeWorship sequence)

---

## 🧠 How It Works

```text
Song Files → Parse → Validate → Filter → Format → Upload → Track History