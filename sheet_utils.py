from storage import normalize_title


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


def get_existing_sheet_titles(worksheet):
  return set(
    normalize_title(title)
    for title in worksheet.col_values(2)[1:]
    if title.strip()
  )
