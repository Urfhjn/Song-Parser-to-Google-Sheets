import os
import re
from dotenv import load_dotenv
import gspread
from google.oauth2.service_account import Credentials

script_dir = os.path.dirname(os.path.abspath(__file__))
file_path = os.path.join(script_dir, "service_account.json")

load_dotenv(os.path.join(script_dir, ".env"))
spreadsheet_key = os.getenv("SPREADSHEET_KEY")

if not spreadsheet_key:
  raise ValueError("SPREADSHEET_KEY is not set in the .env file.")
if not os.path.exists(file_path):
  raise FileNotFoundError(f"Service account file not found at {file_path}")

try:
  scope = ["https://www.googleapis.com/auth/spreadsheets"]
  creds = Credentials.from_service_account_file(file_path, scopes=scope)
  client = gspread.authorize(creds)
  spreadsheet = client.open_by_key(spreadsheet_key)
  main_sheet = spreadsheet.worksheet("LIST")

  print("Spreadsheet accessed successfully.")

except gspread.exceptions.SpreadsheetNotFound:
    print("Spreadsheet not found or not shared with the service account.")
except Exception as e:
    print(f"An error occurred: {e}")