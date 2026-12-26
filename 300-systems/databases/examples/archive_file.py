"""Local fixture archiver: immutable publication, identical retries, conflict refusal.

Uses local filesystem hard links and fsync; not an object-store backup client.
"""
from pathlib import Path
import os
import sys
import tempfile


def archive(source, destination):
    source, destination = Path(source), Path(destination)
    payload = source.read_bytes()
    fd, temporary = tempfile.mkstemp(prefix='.wal-', dir=destination.parent)
    try:
        with os.fdopen(fd, 'wb') as f:
            f.write(payload); f.flush(); os.fsync(f.fileno())
        try: os.link(temporary, destination)  # Atomic publication without overwriting.
        except FileExistsError:
            if destination.read_bytes() != payload:
                raise RuntimeError('archive name already exists with different bytes')
        directory = os.open(destination.parent, os.O_RDONLY)
        try: os.fsync(directory)
        finally: os.close(directory)
    finally:
        os.unlink(temporary)


if __name__ == '__main__': archive(*sys.argv[1:])
