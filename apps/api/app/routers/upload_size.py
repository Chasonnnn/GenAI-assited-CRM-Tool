"""Upload size checks for `def` routes, which run in the threadpool."""

from os import SEEK_END

from fastapi import UploadFile


def upload_file_size(file: UploadFile) -> int:
    """Return the spooled upload size without reading it into memory."""
    stream = file.file
    original_pos = stream.tell()
    try:
        stream.seek(0, SEEK_END)
        return stream.tell()
    finally:
        stream.seek(original_pos)
