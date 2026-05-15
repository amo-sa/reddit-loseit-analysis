"""Reddit Data Extraction Pipeline — Full Post and Comment Data
============================================================
Extracts and processes Reddit post and comment data from compressed .zst archive files.
Applies date range filtering (January to December 2023) and outputs structured CSV files.

Part of the r/loseit Personality Detection research project.
Indiana University, Bloomington.

Usage:
    Configure input_file, output_file, from_date, and to_date variables before running.
    python process_file.py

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
input_file = r"D:\FADS_data\reddit\subreddits23\loseit_submissions.zst"
output_file = r"D:\FADS_data\updated\new_loseit_submissions23"
output_format = "csv"
single_field = None
write_bad_lines = True

from_date = datetime.strptime("2023-01-01", "%Y-%m-%d").replace(tzinfo=timezone.utc)
to_date = datetime.strptime("2023-12-31", "%Y-%m-%d").replace(tzinfo=timezone.utc)

field = None
values = ['']
values_file = None
exact_match = False

log = setup_logger("bot")

def write_line_csv(writer, obj, is_submission):
    """Maps JSON fields to structured CSV columns depending on submission or comment type."""
    output_list = []
    if is_submission:
        output_list.extend([str(obj['id']), obj['name']])
    else:
        output_list.extend([str(obj['id']), str(obj['link_id']), str(obj['parent_id'])])
        
    output_list.extend([str(obj['subreddit_id']), str(obj['score'])])
    
    if is_submission:
        output_list.append(obj['upvote_ratio'])
        
    output_list.append(datetime.fromtimestamp(int(obj['created_utc']), tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S"))
    
    if is_submission:
        output_list.append(obj['title'])
        
    output_list.append(f"u/{obj['author']}")
    
    if not is_submission:
        output_list.append(obj['is_submitter'])
        
    output_list.append(datetime.fromtimestamp(int(obj['edited']), tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S") if obj['edited'] else obj['edited'])
    output_list.append(obj['stickied'])
    
    if is_submission:
        output_list.extend([obj['num_comments'], obj['link_flair_text'], obj['author_flair_text']])
        
    output_list.append(f"https://www.reddit.com{obj['permalink']}")
    
    if is_submission:
        output_list.append(str(obj['url']))
        output_list.append(obj.get('selftext', "") if obj['is_self'] else obj['url'])
    else:
        output_list.append(obj['body'])
        
    writer.writerow(output_list)

def process_file(input_file, output_file, output_format, field, values, from_date, to_date, single_field, exact_match):
    output_path = f"{output_file}.{output_format}"
    is_submission = "submission" in input_file
    log.info(f"Input: {input_file} : Output: {output_path} : Is submission {is_submission}")
    
    writer = None
    if output_format == "zst":
        handle = zstandard.ZstdCompressor().stream_writer(open(output_path, 'wb'))
    elif output_format == "txt":
        handle = open(output_path, 'w', encoding='UTF-8')
    elif output_format == "csv":
        handle = open(output_path, 'w', encoding='UTF-8', newline='')
        writer = csv.writer(handle)
    else:
        log.error(f"Unsupported output format {output_format}")
        sys.exit()

    file_size = os.stat(input_file).st_size
    created = None
    matched_lines = 0
    bad_lines = 0
    total_lines = 0

    header_list = []
    if is_submission and output_format == 'csv':
        header_list.extend(['id', 'name', 'subreddit_id', 'score', 'upvote_ratio', 'created_utc', 
                            'title', 'author', 'edited', 'stickied', 'num_comments', 
                            'link_flair_text', 'author_flair_text', 'permalink', 'url', 'selftext'])
        writer.writerow(header_list)
    elif not is_submission and output_format == 'csv':
        header_list.extend(['id', 'link_id', 'parent_id', 'subreddit_id', 'score', 'created_utc', 
                            'author', 'is_submitter', 'edited', 'stickied', 'permalink', 'body'])
        writer.writerow(header_list)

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
                write_line_csv(writer, obj, is_submission)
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
    if len(values) <= 20:
        log.info(f"On values: {','.join(values)}")
    else:
        log.info("On values:")
        for value in values:
            log.info(value)
            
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