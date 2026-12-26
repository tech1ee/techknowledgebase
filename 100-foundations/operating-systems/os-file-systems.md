---
title: "Filesystems: names, objects and durable updates"
created: 2025-12-02
modified: 2026-10-30
type: deep-dive
status: published
area: operating-systems
confidence: high
tags:
  - topic/os
  - filesystem
  - storage
  - io
  - type/deep-dive
  - level/intermediate
related:
  - "[[os-overview]]"
  - "[[os-io-devices]]"
  - "[[database-design-optimization]]"
prerequisites:
  - "[[os-processes-threads]]"
  - "[[os-memory-management]]"
reading_time: 30
difficulty: 7
---

# Filesystems: names, objects and durable updates

An editor saves a new configuration while a server still has the old file open. After the save, a new reader sees the new configuration, but the server continues reading the old contents. Both observations can be correct: a pathname names an object at lookup time, while an open descriptor retains access to the object it opened.

A filesystem organizes names, file objects, metadata and storage, and defines how operations interact with caching and failures. It may use a local block device, a network service or another backing mechanism. Begin with [[os-processes-threads]] for descriptors and [[os-memory-management]] for cached and mapped data. This chapter follows one configuration update from pathname lookup through persistence and recovery; [[os-io-devices]] continues into the device path.

## Names lead to objects; descriptors retain open state

A directory associates names with file objects. In a traditional Unix design, the association contains an inode number, while the inode holds the file's type, ownership, permissions, timestamps, size and storage mapping. Multiple directory entries can name the same inode. The useful identity is scoped to a filesystem: an inode number alone is not globally unique, and it can be reused after the object's lifetime ends.

Opening a pathname resolves directory components and creates or obtains an open-file description. A process descriptor refers to that open state. The state includes matters such as the current offset and status flags; it is distinct from the inode and from the descriptor number in a particular process. Duplicated descriptors can share an offset, as the [[os-overview]] lab demonstrates. A separate open usually gives separate open state for the same underlying object. See [POSIX open](https://pubs.opengroup.org/onlinepubs/9799919799/functions/open.html).

```mermaid
flowchart LR
    A["Directory entry: config"] --> B["File object A"]
    C["Directory entry: backup-link"] --> B
    D["Process descriptor"] --> E["Open-file description: offset and flags"]
    E --> B
    F["Symbolic link: text config"] -->|resolve pathname| A
    B --> G["Metadata and storage mapping"]
```

The namespace is not necessarily a disk read at every slash. Linux caches directory entries, inodes and file data, and mounts join different filesystems into one visible tree. Its [VFS documentation](https://docs.kernel.org/filesystems/vfs.html) describes the common object and operation interfaces. A common API does not erase differences in case sensitivity, locking, persistence, network failures or supported operations.

Path lookup also performs permission checks. Traversing a directory requires the applicable search permission; deleting a name involves the parent directory's permissions and constraints, rather than simply the file's write bit. ACLs, mount options and security policy can add further rules. A filesystem interface is therefore both a naming mechanism and an authority boundary.

## Hard links, symbolic links and replacement

A hard link adds another name for the same file object. A write through either name changes the same contents. Ordinary hard links cannot join files across filesystems, and directory hard links are constrained to preserve filesystem structure. A symbolic link is a separate object containing pathname text. A relative target is interpreted relative to the link's containing directory; it can resolve across mounts or remain present after its target disappears. Compare [hard-link creation](https://pubs.opengroup.org/onlinepubs/9799919799/functions/link.html) with [symbolic-link behavior](https://man7.org/linux/man-pages/man7/symlink.7.html).

Unlink removes a directory entry. If the last name disappears while a process still has the object open, that process can continue accessing the object until the remaining references are released. Storage reclamation is a later concern; snapshots, clones, mappings, delayed cleanup and allocator behavior complicate any inference from a name disappearing to physical space becoming available. The [unlink contract](https://pubs.opengroup.org/onlinepubs/9799919799/functions/unlink.html) explains the open-reference case.

Rename changes namespace bindings. Replacing an existing destination lets concurrent lookups see a valid old or new binding at that name, rather than an application-created gap between unlink and creation. An already-open descriptor still refers to the previous object; another hard link to that previous object remains independent of the renamed destination. POSIX specifies [replacement visibility and open references](https://pubs.opengroup.org/onlinepubs/9799919799/functions/rename.html).

That atomic namespace change is not a multi-file transaction, a durability barrier or a promise of zero execution time. A rename across filesystem boundaries can fail with `EXDEV`; a command such as `mv` may instead perform a copy-and-remove fallback with different failure behavior. A remote operation can also have an uncertain outcome after a lost response. The [Linux rename documentation](https://man7.org/linux/man-pages/man2/rename.2.html) makes those distinctions explicit.

The [owned native lab](examples/filesystem_native_lab.py) makes the differences observable. It creates two hard links and a relative symlink, opens the old object, then replaces one name. New lookups and the symlink see the new bytes, while the held descriptor and remaining hard link see the old bytes. After the final old name is removed, its descriptor still reads successfully with link count zero. The experiment closes only its own descriptors; killing an unrelated process is unnecessary.

## Storage mapping: pointers, extents and holes

A file's logical byte offsets must map to some backing representation. A classic teaching inode uses direct pointers and several levels of indirect pointer blocks. With 4,096-byte blocks and four-byte pointers, each pointer block contains 1,024 entries. Twelve direct pointers address 49,152 bytes; one indirect level adds 4 MiB, two add 4 GiB, and three add 4 TiB. These are contributions to a declared layout, excluding pointer-block overhead and implementation limits.

```python
from filesystem_models import pointer_capacity, extent_lookup

assert pointer_capacity(4096, 4, levels=0) == 49_152
single = pointer_capacity(4096, 4, levels=1)
assert single - 49_152 == 4 * 1024**2
extents = [(0, 100, 3), (8, 900, 2)]
assert extent_lookup(extents, 2) == 102
assert extent_lookup(extents, 5) is None  # Hole: no extent backs this logical block.
assert extent_lookup(extents, 9) == 901
```

An extent stores a range mapping instead of one pointer per data block. A contiguous run of logical blocks can therefore need fewer mapping entries; fragmentation splits the run. Modern ext4 supports extent trees, so the classic fifteen-pointer diagram must not be presented as every ext4 file's current layout. The [ext4 inode mapping documentation](https://docs.kernel.org/filesystems/ext4/ifork.html) distinguishes these formats.

A hole is an unallocated logical range that reads as zeros; it need not consume physical blocks for every zero byte. Compression, shared extents and metadata add more distinctions between logical size and allocated space. The native lab writes one byte at offset 1 MiB and checks a 1,048,577-byte logical length and zero-filled unwritten range. Its observed allocation is eight 512-byte accounting units. That is one local observation, not a promise that every filesystem allocates the same amount. Linux [stat](https://man7.org/linux/man-pages/man2/stat.2.html) documents size and block accounting separately.

Reflinks and clones can give two distinct files shared backing extents until a write separates their contents. That differs from a hard link, whose names identify the same file. Copy-on-write avoids modifying a shared old extent in place, but it still needs free space and consistent metadata updates. A tiny edit can allocate more than the changed byte count.

## A successful write does not settle persistence

For ordinary buffered I/O, data can pass through a language buffer, the kernel's page cache, device queues and volatile controller or drive caches. Each layer has a different completion boundary. Flushing a Python or C stream transfers its buffered output toward the OS; it does not alone establish durable storage. A successful `write` can be shorter than requested, and an error may appear during a later synchronization call.

```mermaid
flowchart LR
    A["Application or stream buffer"] -->|flush / write| B["Kernel file state and dirty cache"]
    B -->|writeback and required ordering| C["Storage stack and device caches"]
    C -->|honored persistence contract| D["Nonvolatile state"]
    E["Directory binding"] -->|separate metadata synchronization| C
```

Avoid the opposite overstatement that every write always returns after merely copying into RAM. Synchronous flags, direct I/O, memory-backed files, remote protocols and errors change the path. State which API and object are involved. [POSIX write](https://pubs.opengroup.org/onlinepubs/9799919799/functions/write.html) defines returned byte counts and interruption behavior; it is not a universal latency table.

On Linux, `fsync` synchronizes modified file data and associated metadata, while `fdatasync` can omit metadata unnecessary for retrieving the data. A size change is relevant to retrieval, so “data only” is an inadequate description of `fdatasync`. Synchronizing a file does not necessarily synchronize the directory entry naming it; Linux documents a separate directory synchronization requirement. Errors must remain part of the application's result. See [fsync and fdatasync](https://man7.org/linux/man-pages/man2/fsync.2.html).

The storage stack must honor the requested ordering and persistence operations. A successful API return is meaningful within that contract, but it does not prove that a defective device preserves data under power loss. Conversely, calling every flush useless because hardware can fail discards the contract an application needs. PostgreSQL's [WAL reliability discussion](https://www.postgresql.org/docs/current/wal-reliability.html) explains the cache layers and hardware obligations.

macOS has a further distinction documented in Apple's archived [fsync manual](https://developer.apple.com/library/archive/documentation/System/Conceptual/ManPages_iPhoneOS/man2/fsync.2.html): `F_FULLFSYNC` asks the drive to flush buffered data to permanent storage. That historical manual informs the distinction; it does not certify every current device or mount. The lab observes ordinary file and directory `fsync` completion, without power-loss testing or an `F_FULLFSYNC` claim.

## Publish a complete replacement, then establish its persistence

For one cooperating writer in a trusted directory, a common local replacement protocol is to create an exclusive temporary file in the destination directory, write the complete new content, synchronize the new file, close it, rename it over the destination, then synchronize the containing directory where supported. Keeping both names in the same directory avoids the cross-filesystem rename problem and leaves one parent directory to consider.

The [complete replacement routine](examples/filesystem_native_lab.py) implements that sequence using directory-relative descriptors rather than changing the process working directory. Its write loop handles partial progress and interruption. It cleans up a temporary file only if this attempt created it; an exclusive-name collision must not authorize unlinking someone else's existing name. The lab explicitly injects that collision.

The routine requests creation mode `0600` for a new inode, subject to the process umask. It does not preserve the old owner's metadata, ACLs, extended attributes, hard-link relationships or open descriptors. An application that needs those properties must specify how to reproduce them safely. The trusted-directory assumption also matters: a single-component filename and random temporary name do not turn this into a hostile-path or multi-writer protocol.

```mermaid
flowchart LR
    A["Create exclusive temporary name"] --> B["Write all bytes; sync new file"]
    B --> C["Close; rename over destination"]
    C --> D["Sync parent directory"]
    B -->|failure| E["Old binding retained; remove own temporary"]
    D -->|failure| F["New binding already visible; persistence uncertain"]
    D -->|success| G["Protocol completed under storage contract"]
```

Before rename, a file-sync failure can be reported while preserving the old binding. After rename, a directory-sync failure occurs after publication: reporting “nothing changed” would be false. The lab injects both failures and checks the visible contents. It does not attempt a compensating rename that would introduce another operation and another failure window. Callers need an explicit policy for an uncertain persistence outcome.

The declared crash-order model separates the new inode's bytes from the directory binding. It assumes a previously durable old file and selected whole-object writeback events; it does not emulate a real filesystem or torn sector.

```python
from filesystem_models import ReplacementCut

assert ReplacementCut(True, True).outcomes() == {b"old", b"new"}
assert ReplacementCut(False, True, True).outcomes() == {None, b"new"}
assert ReplacementCut(True, True, True).outcomes() == {b"new"}
```

In these positional arguments, the booleans represent a completed file barrier, rename and completed directory barrier. The first case has durable new bytes but no established durable new name. The second establishes the new name without the payload barrier; `None` denotes unknown recovered bytes, not necessarily an absent pathname. The third completes both barriers under the model. Background writeback can make some incomplete protocols appear successful, which explains why repeated normal exits cannot prove crash safety.

## Journals and copy-on-write protect filesystem structure

Allocating a block can change data, an inode and free-space accounting. A crash between those updates can leave the filesystem disagreeing about who owns a block. A journal records a recoverable transaction before its updates are checkpointed to their home locations. Recovery distinguishes a complete committed transaction from an incomplete or invalid record; it does not blindly replay every unfinished intention.

Ext4's JBD2 journal uses commit records and checksums in that decision. Its default `data=ordered` mode journals metadata and orders relevant data before committing the metadata transaction; `data=writeback` relaxes that ordering, while `data=journal` journals data as well. Fast commits record a smaller metadata delta when the enabled feature and operation permit it. These are [specific ext4 mechanisms](https://docs.kernel.org/filesystems/ext4/journal.html), not generic names for every filesystem's guarantees.

Delayed allocation postpones deciding where dirty file data will live, improving allocation opportunities. It does not invalidate ordered mode's contract; it means a successful earlier buffered write was not itself a completed persistence barrier. Nor does switching journal mode automatically make a multi-file application update atomic. Check the [ext4 administration documentation](https://docs.kernel.org/admin-guide/ext4.html) for the actual mode and option interactions rather than changing a live mount to satisfy a slogan.

Copy-on-write takes another approach: write new versions of affected structures and publish a consistent root or checkpoint, retaining reachable older versions until they can be reclaimed. This is related to the immutable-version idea in databases, but application durability still needs the filesystem's API contract. Apple's [APFS format reference](https://developer.apple.com/support/downloads/Apple-File-System-Reference.pdf) describes its checkpoint objects and copy-on-write crash protection; the downloaded reference is dated 2020, not a claim to have audited every current APFS implementation detail.

A log-structured filesystem writes new segments and later cleans segments containing obsolete versions. Cleaning copies still-live data before reclaiming space, introducing a tradeoff between sequential writes, free-space availability and write amplification. That is different from assuming a small journal is the permanent home of all file data. The OSTEP implementation readings below develop both designs.

## Compare features through their recovery and operating costs

| Family | Mechanism or capability to investigate | Question that matters for a workload |
|---|---|---|
| ext4 | Extents, delayed allocation, JBD2 and optional fast commits | Which persistence operations, mount options and workload patterns apply? |
| XFS | Allocation groups, extent-based allocation and metadata logging | How do concurrency, free space and the supported feature set affect this installation? |
| Btrfs | Copy-on-write extents, subvolumes, snapshots, checksums and reflinks | Which sharing, integrity, quota and recovery properties are required? |
| OpenZFS | Pooled storage, checksums, redundancy and snapshots | Can corruption be detected and repaired from a valid redundant copy? |
| APFS | Containers, space sharing and copy-on-write checkpoint structures | Which platform APIs and volume policies define the application contract? |
| NTFS | Windows file semantics, metadata logging and access controls | Which Windows durability, permission and compatibility behaviors are required? |

The table supplies investigation questions, not a universal performance ranking. Current primary entry points include [XFS administration](https://docs.kernel.org/admin-guide/xfs.html), [Btrfs introduction](https://btrfs.readthedocs.io/en/latest/Introduction.html) and [NTFS overview](https://learn.microsoft.com/en-us/windows-server/storage/file-server/ntfs-overview). A feature present upstream may depend on a particular kernel, driver, format option or deployment policy.

Checksums detect certain corruption; correction requires an intact source of the data and a supported repair procedure. OpenZFS documents [scrubbing and repair with replicated devices](https://openzfs.github.io/openzfs-docs/man/master/8/zpool-scrub.8.html). Redundancy does not restore yesterday's intentionally deleted file. A snapshot preserves a filesystem view but can share the same device and failure domain as its origin; Btrfs explicitly explains why [a snapshot is not an independent backup](https://btrfs.readthedocs.io/en/latest/btrfs-subvolume.html). Application-consistent database recovery may require coordination beyond taking a filesystem snapshot.

Free-space diagnosis also needs several populations. Logical file sizes, allocated blocks, metadata, reserved space, quotas, inode availability and snapshot-retained extents answer different questions. A fixed inode pool can run out before data blocks on some formats; dynamic inode allocation does not remove every metadata or quota limit. Gather the relevant mount and workload information before deciding that recreating a filesystem is necessary.

## Direct and remote I/O retain their own contracts

Linux `O_DIRECT` tries to minimize cache effects. Alignment requirements depend on the file, filesystem, device and kernel; supported `statx` queries can provide alignment information. The flag alone does not provide `O_SYNC`'s data-and-required-metadata completion guarantee. It also does not imply that a device has no caches, every read contacts physical media, or filesystem journaling disappears. The [Linux open documentation](https://man7.org/linux/man-pages/man2/open.2.html) explains these boundaries and warns about mixed I/O modes.

A database's buffer pool does not imply direct I/O is its production default. The PostgreSQL documentation retrieved for this review lists `debug_io_direct` with an empty default and describes the feature as developer testing. It supports platform-specific cache-minimizing mechanisms and warns about filesystem support and performance; see [the actual parameter contract](https://www.postgresql.org/docs/current/runtime-config-developer.html). Use the installed database version's configuration, rather than copying a generic assertion about all databases.

Database WAL and filesystem journals protect different invariants. WAL can recover a database's records and indexes; a filesystem journal maintains filesystem structures. Neither is eliminated merely by bypassing one cache. Group commit can amortize synchronization over multiple transactions, so a single flush latency is not a universal transactions-per-second limit. SQLite's [atomic commit explanation](https://www.sqlite.org/atomiccommit.html) shows why ordering, file deletion and directory behavior matter to a higher-level transaction protocol.

Remote filesystems add client caches, server state, retries and network failure. NFSv4.1 distinguishes unstable writes, data-synchronous writes, file-synchronous writes and COMMIT; write verifiers help clients detect loss of uncommitted data across server events. Read [RFC 8881 §18.3 and §18.32](https://www.rfc-editor.org/rfc/rfc8881.html) for these operations. Those sections were checked here; the full RFC and a live NFS server were not validated. Local rename and append observations cannot certify a remote mount's concurrent behavior.

## Reproduce the observations, then investigate a real workload

From this chapter's directory:

```bash
python3 -m unittest discover -s examples -p 'test_filesystem_models.py' -v
python3 examples/filesystem_native_lab.py
```

The 38 standard-library tests cover replacement-order outcomes, pointer arithmetic, extent boundaries and write-loop interruption, partial progress and failures. The native program checks 31 owned file operations and failure outcomes on Python 3.14.4/macOS ARM64, including cleanup and temporary-name collision. Its source links each assertion to a concrete object or operation. The [verification record](../../900-system/_audits/filesystem-checks-2026-10-30.json) retains platform, source receipts and exact scope.

These successful file and directory synchronization calls establish observed API behavior, not power-loss recovery. No device formatting, cache dropping, mount change or foreign-file modification is part of the exercise. The [Python OS documentation](https://docs.python.org/3/library/os.html) describes the platform-dependent descriptor-relative interfaces used by the example.

For a real incident, first identify which boundary failed: pathname visibility, accepted byte count, synchronization error, allocation, remote acknowledgement or recovery. Then inspect the relevant descriptors, mount options, quota/accounting and application logs using the workload owner's operational procedure. Preserve an open-but-unlinked file's ownership context rather than truncating another process's descriptor or killing its holder as a routine demonstration.

## Reading path and connections

Remzi and Andrea Arpaci-Dusseau's *Operating Systems: Three Easy Pieces* supplies four checked chapters: [files and directories](https://pages.cs.wisc.edu/~remzi/OSTEP/file-intro.pdf), [filesystem implementation](https://pages.cs.wisc.edu/~remzi/OSTEP/file-implementation.pdf), [crash consistency and journaling](https://pages.cs.wisc.edu/~remzi/OSTEP/file-journaling.pdf), and [log-structured filesystems](https://pages.cs.wisc.edu/~remzi/OSTEP/file-lfs.pdf). Follow that sequence from interface to representation, then to interrupted updates and reclamation. This review covers those chapters, not the complete book.

Connect [[os-synchronization]] to concurrent namespace operations and ownership, [[os-memory-management]] to file mappings and cache residency, and [[os-io-devices]] to completion through the device stack. Continue through [[databases-transactions-acid]] and [[database-design-optimization]] to see how database recovery builds on storage contracts. In [[os-virtualization]], layered filesystems add copy-up and backing-store boundaries to the same questions about identity, allocation and durable state.
