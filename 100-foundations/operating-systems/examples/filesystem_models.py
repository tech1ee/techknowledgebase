"""Declared filesystem teaching models, not an actual crash simulator.

Persistence steps are selected whole-object events. They do not model torn
sectors, device lies, every filesystem's ordering, or multi-writer replacement.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class ReplacementCut:
    """A previously durable old file, one new inode and one directory binding.

    Without a completed barrier, this model permits either selected writeback.
    A newly published inode whose bytes were not persisted has unknown contents.
    None means unknown bytes, not necessarily a missing directory entry.
    """
    file_barrier: bool = False
    renamed: bool = False
    directory_barrier: bool = False

    def __post_init__(self):
        if any(type(x) is not bool for x in (
            self.file_barrier, self.renamed, self.directory_barrier
        )):
            raise ValueError("boolean events required")
        if self.directory_barrier and not self.renamed:
            raise ValueError("this directory barrier follows publication")

    def recover(self, *, data_writeback=False, name_writeback=False):
        if type(data_writeback) is not bool or type(name_writeback) is not bool:
            raise ValueError("boolean writeback choices required")
        name_new = self.renamed and (self.directory_barrier or name_writeback)
        if not name_new:
            return b"old"
        return b"new" if self.file_barrier or data_writeback else None

    def outcomes(self):
        return frozenset(self.recover(data_writeback=d, name_writeback=n)
                         for d in (False, True) for n in (False, True))


def pointer_capacity(block_bytes, pointer_bytes, direct=12, levels=3):
    """Payload capacity of a declared classic direct/indirect pointer layout.

    Excludes pointer-block overhead and inode/address/implementation limits.
    It does not describe modern extent-mapped ext4 or every inode format.
    """
    if any(type(x) is not int for x in (block_bytes, pointer_bytes, direct, levels)):
        raise ValueError("integer geometry required")
    if block_bytes <= 0 or pointer_bytes <= 0 or block_bytes % pointer_bytes:
        raise ValueError("positive integral pointer fanout required")
    if direct < 0 or levels < 0 or levels > 4:
        raise ValueError("nonnegative counts; at most four teaching levels")
    fanout = block_bytes // pointer_bytes
    return block_bytes * (direct + sum(fanout ** n for n in range(1, levels + 1)))


def extent_lookup(extents, logical_block):
    """Map nonoverlapping (logical_start, physical_start, length) extents.

    None represents a hole. This is address arithmetic, not allocation,
    compression, reflink reference counting, or a physical-device query.
    """
    if type(logical_block) is not int or logical_block < 0:
        raise ValueError("nonnegative logical block required")
    extents = tuple(extents)
    previous_end = 0
    for item in extents:
        if len(item) != 3 or any(type(x) is not int for x in item):
            raise ValueError("three integer extent fields required")
        logical, physical, length = item
        if logical < previous_end or physical < 0 or length <= 0:
            raise ValueError("sorted nonoverlapping positive extents required")
        previous_end = logical + length
    for logical, physical, length in extents:
        if logical <= logical_block < logical + length:
            return physical + logical_block - logical
    return None
