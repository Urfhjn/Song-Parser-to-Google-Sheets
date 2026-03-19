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

  song_titles = [os.path.splitext(name)[0].lower() for name in os.listdir(songs_dir)]
  

  with open(processed_path, "r", encoding="utf-8") as file:
    processed_songs = json.load(file)
    processed_titles = set(title.lower() for title in processed_songs.keys())

  for title in song_titles:
    if title not in processed_titles:
      print(f"Processing: {title}")

    else:
      print(f"Already processed: {title}")
    

except gspread.exceptions.SpreadsheetNotFound:
  print("Spreadsheet not found or not shared with the service account.")
except Exception as e:
  print(f"An error occurred: {e}")


