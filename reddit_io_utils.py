"""Reddit I/O Utilities
====================
Shared utility functions for reading and decoding zstandard-compressed (.zst) 
Reddit data dumps, writing standardized outputs, and configuring logging.

Part of the r/loseit Personality Detection research project.
Indiana University, Bloomington.
"""

import os
import json
import zstandard
import logging
import logging.handlers

def setup_logger(logger_name="bot", log_dir="logs"):
    """Configures and returns a logger with both console and rotating file handlers."""
    log = logging.getLogger(logger_name)
    log.setLevel(logging.INFO)
    log_formatter = logging.Formatter('%(asctime)s - %(levelname)s: %(message)s')
    
    # Prevent adding handlers multiple times if instantiated repeatedly
    if not log.handlers:
        log_str_handler = logging.StreamHandler()
        log_str_handler.setFormatter(log_formatter)
        log.addHandler(log_str_handler)

        if not os.path.exists(log_dir):
            os.makedirs(log_dir)
            
        log_file_handler = logging.handlers.RotatingFileHandler(
            os.path.join(log_dir, f"{logger_name}.log"), 
            maxBytes=1024*1024*16, 
            backupCount=5
        )
        log_file_handler.setFormatter(log_formatter)
        log.addHandler(log_file_handler)
        
    return log

def write_line_zst(handle, line):
    """Writes a line to a zstandard compressed file."""
    handle.write(line.encode('utf-8'))
    handle.write("\n".encode('utf-8'))

def write_line_json(handle, obj):
    """Writes a python dictionary to a file as a JSON string."""
    handle.write(json.dumps(obj))
    handle.write("\n")

def write_line_single(handle, obj, field, logger=None):
    """Writes a single specific field from an object to a file."""
    if field in obj:
        handle.write(obj[field])
    else:
        if logger:
            logger.info(f"{field} not in object {obj.get('id', 'UNKNOWN')}")
    handle.write("\n")

def read_and_decode(reader, chunk_size, max_window_size, previous_chunk=None, bytes_read=0, logger=None):
    """Reads a chunk from the zst stream and safely decodes it handling unicode bounds."""
    chunk = reader.read(chunk_size)
    bytes_read += chunk_size
    if previous_chunk is not None:
        chunk = previous_chunk + chunk
    try:
        return chunk.decode()
    except UnicodeDecodeError:
        if bytes_read > max_window_size:
            raise UnicodeError(f"Unable to decode frame after reading {bytes_read:,} bytes")
        if logger:
            logger.info(f"Decoding error with {bytes_read:,} bytes, reading another chunk")
        return read_and_decode(reader, chunk_size, max_window_size, chunk, bytes_read, logger)

def read_lines_zst(file_name, logger=None):
    """Generator that yields individual JSON lines from a .zst archive."""
    with open(file_name, 'rb') as file_handle:
        buffer = ''
        reader = zstandard.ZstdDecompressor(max_window_size=2**31).stream_reader(file_handle)
        while True:
            chunk = read_and_decode(reader, 2**27, (2**29) * 2, logger=logger)
            if not chunk:
                break
            lines = (buffer + chunk).split("\n")
            for line in lines[:-1]:
                yield line.strip(), file_handle.tell()
            buffer = lines[-1]
        reader.close()