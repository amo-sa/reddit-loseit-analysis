"""Reddit Username Extraction Pipeline
=====================================
Variant of process_file.py focused on extracting unique usernames from a targeted
time window (May 2023). Output CSV is used as input for the PRAW API scraping stage.

Part of the r/loseit Personality Detection research project.
Indiana University, Bloomington.

Usage:
    Configure input_file, output_file, from_date, and to_date variables before running.
    python process_usernames.py

Dependencies:
    zstandard, csv, json, datetime
    reddit_io_utils (local module)
"""

import os
import sys
import csv
import json
import zstandard
from datetime import datetime, timezone
from reddit_io_utils import (
    setup_logger, read_lines_zst, write_line_zst, 
    write_line_json, write_line_single
)

# --- Configuration ---
input_file = r"D:\FADS_data\reddit\subreddits23\loseit_submissionss.zst"
output_file = r"D:\FADS_data\updated\May_comments_test"
output_format = "csv"
single_field = None
write_bad_lines = True

from_date = datetime.strptime("2023-05-01", "%Y-%m-%d").replace(tzinfo=timezone.utc)
to_date = datetime.strptime("2023-05-31", "%Y-%m-%d").replace(tzinfo=timezone.utc)

field = None
values = ['']
values_file = None
exact_match = False

log = setup_logger("bot")

def write_line_csv_user(writer, obj):
    """Filters out deleted authors and extracts username and timestamp."""
    output_list = []
    if obj.get('author') != '[deleted]':
        output_list.append(f"u/{obj['author']}")
        output_list.append(datetime.fromtimestamp(int(obj['created_utc']), tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S"))
        writer.writerow(output_list)

def process_file(input_file, output_file, output_format, field, values, from_date, to_date, single_field, exact_match):
    output_path = f"{output_file}.{output_format}"
    log.info(f"Input: {input_file} : Output: {output_path}")
    
    writer = None
    if output_format == "zst":
        handle = zstandard.ZstdCompressor().stream_writer(open(output_path, 'wb'))
    elif output_format == "txt":
        handle = open(output_path, 'w', encoding='UTF-8')
    elif output_format == "csv":
        handle = open(output_path, 'w', encoding='UTF-8', newline='')
        writer = csv.writer(handle)
        writer.writerow(['author', 'created_utc']) 
    else:
        log.error(f"Unsupported output format {output_format}")
        sys.exit()

    file_size = os.stat(input_file).st_size
    created = None
    matched_lines = 0
    bad_lines = 0
    total_lines = 0

    for line, file_bytes_processed in read_lines_zst(input_file, logger=log):
        total_lines += 1
        if total_lines % 100000 == 0:
            log.info(f"{created.strftime('%Y-%m-%d %H:%M:%S')} : {total_lines:,} : {matched_lines:,} : {bad_lines:,} : {file_bytes_processed:,}:{(file_bytes_processed / file_size) * 100:.0f}%")

        try:
            obj = json.loads(line)
            created = datetime.fromtimestamp(int(obj['created_utc']), tz=timezone.utc)

            if created < from_date or created > to_date:
                continue

            if field is not None:
                field_value = obj[field].lower()
                matched = any(value == field_value if exact_match else value in field_value for value in values)
                if not matched:
                    continue

            matched_lines += 1
            if output_format == "zst":
                write_line_zst(handle, line)
            elif output_format == "csv":
                write_line_csv_user(writer, obj)
            elif output_format == "txt":
                if single_field is not None:
                    write_line_single(handle, obj, single_field, logger=log)
                else:
                    write_line_json(handle, obj)
        except (KeyError, json.JSONDecodeError) as err:
            bad_lines += 1
            if write_bad_lines:
                if isinstance(err, KeyError):
                    log.warning(f"Key {field} is not in the object: {err}")
                elif isinstance(err, json.JSONDecodeError):
                    log.warning(f"Line decoding failed: {err}")
                log.warning(line)

    handle.close()
    log.info(f"Complete : {total_lines:,} : {matched_lines:,} : {bad_lines:,}")

if __name__ == "__main__":
    if single_field is not None:
        log.info("Single field output mode, changing output file format to txt")
        output_format = "txt"

    if values_file is not None:
        values = []
        with open(values_file, 'r') as values_handle:
            for value in values_handle:
                values.append(value.strip().lower())
        log.info(f"Loaded {len(values)} from values file {values_file}")
    else:
        values = [value.lower() for value in values]

    log.info(f"Filtering field: {field}")
    log.info(f"Exact match {('on' if exact_match else 'off')}. Single field {single_field}.")
    log.info(f"From date {from_date.strftime('%Y-%m-%d')} to date {to_date.strftime('%Y-%m-%d')}")
    log.info(f"Output format set to {output_format}")

    input_files = []
    if os.path.isdir(input_file):
        if not os.path.exists(output_file):
            os.makedirs(output_file)
        for file in os.listdir(input_file):
            if not os.path.isdir(file) and file.endswith(".zst"):
                input_name = os.path.splitext(os.path.splitext(os.path.basename(file))[0])[0]
                input_files.append((os.path.join(input_file, file), os.path.join(output_file, input_name)))
    else:
        input_files.append((input_file, output_file))
        
    log.info(f"Processing {len(input_files)} files")
    for file_in, file_out in input_files:
        process_file(file_in, file_out, output_format, field, values, from_date, to_date, single_field, exact_match)