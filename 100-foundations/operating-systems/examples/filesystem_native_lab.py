"""Owned POSIX file experiments and a trusted-directory replacement example.

Successful synchronization calls are observations, not power-loss testing.
The replacement routine assumes one cooperating writer and a trusted directory.
It requests new-inode mode 0600 subject to umask; original metadata is not preserved.
"""
import errno
import json
import os
from pathlib import Path
import platform
import stat
import tempfile
import uuid


class PublicationError(OSError):
    def __init__(self, phase, original):
        super().__init__(original.errno, f"{phase}: {original}")
        self.phase = phase


def write_all(fd, data, write=os.write):
    pending = memoryview(data)
    while pending:
        try:
            written = write(fd, pending)
        except InterruptedError:
            continue
        if not 0 < written <= len(pending):
            raise OSError(errno.EIO, "write made invalid progress")
        pending = pending[written:]


def replace_trusted(directory_fd, name, data, *, sync_file=os.fsync,
                    sync_directory=os.fsync):
    """Publish within an already-owned trusted directory, without a chdir.

    Failures after rename do not roll back the published value. The exception
    phase tells the caller whether publication has happened. No multi-writer,
    hostile-path, ACL/xattr preservation, or cross-platform durability promise.
    """
    if not isinstance(name, str) or name in ('', '.', '..') or '/' in name or '\x00' in name:
        raise ValueError("one trusted filename component required")
    temporary = '.replace-' + uuid.uuid4().hex
    fd = None
    published = False
    created = False
    phase = 'before publication'
    try:
        fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600,
                     dir_fd=directory_fd)
        created = True
        write_all(fd, data)
        sync_file(fd)
        # Detach ownership before close: a failed close is not blindly retried.
        closing, fd = fd, None
        os.close(closing)
        os.replace(temporary, name, src_dir_fd=directory_fd, dst_dir_fd=directory_fd)
        published = True
        phase = 'published; directory persistence uncertain'
        sync_directory(directory_fd)
    except OSError as error:
        raise PublicationError(phase, error) from error
    finally:
        try:
            if fd is not None:
                os.close(fd)
        finally:
            if created and not published:
                try:
                    os.unlink(temporary, dir_fd=directory_fd)
                except FileNotFoundError:
                    pass


def run():
    results = []
    def check(value, description):
        if not value:
            raise AssertionError(description)
        results.append(description)

    with tempfile.TemporaryDirectory(prefix='tech-fs-owned-') as path:
        root = Path(path)
        original, alias, symbolic = root/'original', root/'alias', root/'symbolic'
        original.write_bytes(b'old')
        os.link(original, alias)
        a, b = original.stat(), alias.stat()
        check((a.st_dev, a.st_ino) == (b.st_dev, b.st_ino), 'hard links share device/inode identity')
        check(a.st_nlink == 2, 'two directory links counted')
        with alias.open('r+b') as stream:
            stream.write(b'OLD')
        check(original.read_bytes() == b'OLD', 'hard-link mutation reaches same object')
        os.symlink('original', symbolic)
        check(stat.S_ISLNK(symbolic.lstat().st_mode), 'lstat observes symlink object')
        check(os.readlink(symbolic) == 'original', 'symlink stores relative target text')
        check(symbolic.read_bytes() == b'OLD', 'symlink follows target in its parent directory')
        held = os.open(original, os.O_RDONLY)
        try:
            new = root/'new'
            new.write_bytes(b'new')
            os.replace(new, original)
            check(not new.exists() and original.read_bytes() == b'new', 'rename replaces destination binding')
            check(os.read(held, 3) == b'OLD', 'preexisting descriptor retains old object')
            check(alias.read_bytes() == b'OLD', 'other hard link retains old object after replacement')
            check(symbolic.read_bytes() == b'new', 'symlink resolves new destination binding')
            check(os.fstat(held).st_nlink == 1, 'replaced old object retains only alias link')
            os.unlink(alias)
            check(os.fstat(held).st_nlink == 0, 'unlinked open object has zero directory links')
            os.lseek(held, 0, os.SEEK_SET)
            check(os.read(held, 3) == b'OLD', 'unlinked open descriptor remains readable')
        finally:
            os.close(held)
        os.unlink(original)
        check(symbolic.is_symlink() and not symbolic.exists(), 'dangling symlink survives target unlink')
        try:
            fd = os.open(symbolic, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError:
            check(True, 'exclusive creation refuses existing dangling symlink')
        else:
            os.close(fd)
            raise AssertionError('exclusive creation followed symlink')

        sparse = os.open(root/'sparse', os.O_RDWR | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            offset = 1024 * 1024
            os.lseek(sparse, offset, os.SEEK_SET)
            write_all(sparse, b'Z')
            check(os.fstat(sparse).st_size == offset + 1, 'logical length includes unwritten range')
            os.lseek(sparse, offset - 4, os.SEEK_SET)
            check(os.read(sparse, 5) == b'\0\0\0\0Z', 'unwritten range reads as zero bytes')
            sparse_report = {'logical_bytes': os.fstat(sparse).st_size,
                             'allocated_512_byte_units': os.fstat(sparse).st_blocks}
            os.fsync(sparse)
            check(True, 'owned file fsync completed; no crash claim')
        finally:
            os.close(sparse)

        directory = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
        try:
            replace_trusted(directory, 'config', b'version=1\n')
            check((root/'config').read_bytes() == b'version=1\n', 'trusted-directory replacement observable')
            check(stat.S_IMODE((root/'config').stat().st_mode) == 0o600, 'new inode uses explicit mode0600')
            check(not list(root.glob('.replace-*')), 'successful replacement leaves no temporary name')
            def fail_sync(fd):
                raise OSError(errno.EIO, 'injected sync failure')
            try:
                replace_trusted(directory, 'config', b'version=2\n', sync_file=fail_sync)
            except PublicationError as error:
                check(error.phase == 'before publication', 'prepublication file-sync failure classified')
            else:
                raise AssertionError('file sync failure hidden')
            check((root/'config').read_bytes() == b'version=1\n', 'prepublication refusal retains old binding')
            check(not list(root.glob('.replace-*')), 'prepublication failure removes own temporary name')
            try:
                replace_trusted(directory, 'config', b'version=3\n', sync_directory=fail_sync)
            except PublicationError as error:
                check(error.phase == 'published; directory persistence uncertain', 'postpublication failure classified without rollback claim')
            else:
                raise AssertionError('directory sync failure hidden')
            check((root/'config').read_bytes() == b'version=3\n', 'new value visible after postpublication sync failure')
            check(not list(root.glob('.replace-*')), 'postpublication failure leaves no stale temporary name')
            from types import SimpleNamespace
            from unittest.mock import patch
            collision = root/'.replace-collision'
            collision.write_bytes(b'preexisting')
            with patch.object(uuid, 'uuid4', return_value=SimpleNamespace(hex='collision')):
                try:
                    replace_trusted(directory, 'config', b'collision payload')
                except PublicationError as error:
                    check(error.errno == errno.EEXIST, 'exclusive temporary-name collision surfaced')
                else:
                    raise AssertionError('temporary collision hidden')
            check(collision.read_bytes() == b'preexisting', 'failed creation does not unlink a preexisting name')
            before = os.getcwd()
            fd = os.open('relative', os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600, dir_fd=directory)
            os.close(fd)
            check((root/'relative').exists() and os.getcwd() == before, 'directory-relative creation leaves process cwd unchanged')
        finally:
            os.close(directory)

    check(not root.exists(), 'owned temporary directory cleaned')
    return {'platform': platform.platform(), 'python': platform.python_version(),
            'checks': len(results), 'assertions': results, 'sparse_observation': sparse_report,
            'scope': 'Actual owned file APIs and injected callback failures, not power loss/device persistence, mounted ext4/XFS/Btrfs/ZFS/NFS or hostile concurrent paths.',
            'cleanup': 'All owned descriptors and temporary files closed/removed. No foreign file, mount, service, VM, cache drop, device, mkfs or global setting touched.'}


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
