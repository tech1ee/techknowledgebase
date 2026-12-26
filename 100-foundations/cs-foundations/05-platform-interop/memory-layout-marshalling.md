---
title: "Memory Layout and Marshalling: Values, Objects and Wire Formats"
created: 2026-01-04
modified: 2026-10-30
type: deep-dive
reading_time: 27
difficulty: 7
status: published
tags:
  - topic/cs-foundations
  - type/deep-dive
  - level/advanced
related:
  - "[[memory-model-fundamentals]]"
  - "[[abi-calling-conventions]]"
  - "[[ffi-foreign-function-interface]]"
  - "[[bridges-bindings-overview]]"
prerequisites:
  - "[[memory-model-fundamentals]]"
  - "[[cpu-architecture-basics]]"
  - "[[ffi-foreign-function-interface]]"
---

# Memory Layout and Marshalling: Values, Objects and Wire Formats

A record with a one-byte version, a four-byte count and two-byte flags contains seven bytes of fields. It need not occupy seven bytes as a C object. A serialized version of the record can nevertheless be exactly seven bytes, with different field offsets from the native object. A managed wrapper for the same values may have another representation again.

The distinction is between **values**, their **in-memory objects**, and their **external encoding**. Memory layout describes where object data resides, including alignment, field offsets and padding. Marshalling adapts a representation across a boundary; it may copy, encode, allocate or borrow. Serialization defines an external representation for storage or communication. These terms overlap in practice, but a native layout declaration does not automatically define a portable serialization format.

Read [[abi-calling-conventions]] for structure classification at calls and [[ffi-foreign-function-interface]] for pointer lifetimes and ownership. This chapter makes the layout assumptions measurable and develops a small binary protocol that can be checked across languages. [[bridges-bindings-overview]] then explains how generators and adapters expose such contracts.

## Measure size, alignment, offsets and stride separately

An object's **alignment** constrains its address: `address % alignment == 0`. Its **size** describes its storage footprint. Alignment is not generally equal to size. A three-byte array of characters can have alignment one, while a larger structure containing an eight-byte-aligned member can occupy 24 bytes with alignment eight.

For ordinary C structures, non-bit-field members occur in declaration order, and implementations may insert padding between members and at the end. Member alignment and the target ABI determine the concrete offsets. The stable language rules are documented in the [WG14 C11 committee draft N1570](https://www.open-std.org/jtc1/sc22/wg14/www/docs/n1570.pdf), particularly sections 6.2.6.1, 6.2.8 and 6.7.2.1. That document is a historical public draft, not a claim to reproduce the latest paid ISO edition. The examples deliberately compile as C17 and measure their target-specific layout.

The [native fixture](examples/layout_native.c) uses this record:

```c
struct LayoutPacket {
    uint8_t version;
    uint32_t count;
    uint16_t flags;
};
```

This excerpt needs `<stdint.h>`; [the complete header](examples/layout_contract.h) supplies its declarations and contracts. On the tested Darwin ARM64 target, the structure's size is 12, alignment is four, and member offsets are zero, four and eight. Three bytes precede `count` so it meets its alignment. Two trailing bytes complete the 12-byte object, allowing the next array element to begin at another suitable address.

```mermaid
flowchart LR
  subgraph N["Observed native C object: 12 bytes"]
    A["0: version, 1 byte"] --> P["1-3: padding"] --> B["4-7: count"] --> C["8-9: flags"] --> T["10-11: tail padding"]
  end
  subgraph W["Explicit wire record: 7 bytes"]
    X["0: version"] --> Y["1-4: count, big-endian"] --> Z["5-6: flags, big-endian"]
  end
```

C array elements are contiguous, so the distance between consecutive `LayoutPacket` objects is `sizeof(struct LayoutPacket)`, including its tail padding. A raw allocation for several elements must account for the whole stride, not merely the sum of field widths. The lab checks the observed pointer distance as well as `sizeof`, `_Alignof` and `offsetof`.

Other languages can expose size and stride separately. For a Swift value with `UInt8`, `Double`, `UInt8` properties, this Swift 6.4 compilation reports size 17, stride 24 and alignment eight. `MemoryLayout<T>.size` does not represent the full array spacing; use stride when allocating consecutive values. For a class type, it also does not measure every heap allocation reachable through the reference. These are observations of the fixture and the API's meanings, not a promise that arbitrary Swift types have stable C layout. [Swift size](https://developer.apple.com/documentation/swift/memorylayout/size) and [stride](https://developer.apple.com/documentation/swift/memorylayout/stride) distinguish the quantities.

## Reordering fields is a tradeoff at an interface

The layout `uint8_t, double, uint8_t` occupies 24 bytes in the C fixture. Grouping it as `double, uint8_t, uint8_t` reduces that to 16, with the same eight-byte alignment. This is a useful optimization when an application owns the representation. It can reduce the footprint of a large array without requiring packed accesses.

Reordering does not always save space. A `char` followed by a four-byte-aligned `int` often occupies eight bytes, and placing the `int` first can still leave three bytes of tail padding. “Sort fields by decreasing size” is therefore a heuristic, not a proof. Measure actual sizes, access patterns and cache effects before choosing a layout; [[cpu-architecture-basics]] gives the relevant cache model.

The public-interface consequence comes first: changing field offsets breaks clients that already compiled assumptions about them. Generated accessors built against a header are also consumers of those assumptions. Preserve a published layout, add a new version, or keep representation behind an opaque handle. A smaller structure is not automatically a compatible replacement.

## Equal values need not have equal object bytes

Padding bytes do not carry the record's semantic fields. In C, their values can become unspecified when objects or members are stored, so serializing the whole object can transmit irrelevant or stale bytes. Initializing fields is not a portable guarantee that every padding byte has a chosen canonical value.

The native demonstration makes the distinction explicit: it creates two records with equal field values, then writes different bytes only into known padding positions through character access. The fields still compare equal, while `memcmp` of their whole object representations differs. This is a controlled target-specific demonstration, not a reliance on accidentally uninitialized padding.

Consequently, hashing a native structure's raw bytes is not generally a value hash, and `memcmp` is not a generic structure-equality operator. Even scalar representations require care: IEEE binary floating-point has positive and negative zero, which compare numerically equal while having different encodings. If a format needs canonical bytes, specify normalization and semantic rules as part of that format. The [C draft's object-representation rules](https://www.open-std.org/jtc1/sc22/wg14/www/docs/n1570.pdf) explain the padding problem; Python's [standard `struct` formats](https://docs.python.org/3/library/struct.html) specify the floating-point encodings used by the runnable example below.

## Packed layout does not remove access obligations

A compiler-specific packed record can suppress ordinary padding. In the Clang fixture, the packed version of `LayoutPacket` has size seven and alignment one, placing the four-byte count at offset one. Matching an external format's offsets does not make a pointer to that member satisfy ordinary `uint32_t` alignment requirements.

Code that casts arbitrary input bytes to a `uint32_t *` also assumes sufficient storage, alignment and valid object access. Hardware support for some unaligned loads does not make every such C access valid. The exact consequences and performance depend on the instruction, memory region and target; a universal “two times slower” rule is unjustified.

For an existing packed native object, the lab copies the member's bytes with `memcpy` into an aligned local before interpreting the value. A compiler may lower that copy efficiently while preserving the language-level contract. For an external big-endian record, copying to a native integer still leaves byte-order conversion to perform. The [Clang attribute reference](https://clang.llvm.org/docs/AttributeReference.html) lists supported packed spellings but supplies no description at that entry. [GCC's attribute guide](https://gcc.gnu.org/onlinedocs/gcc/Common-Attributes.html#Common-Type-Attributes) explains its packing extension; the Clang fixture measures the behavior of the compiler actually used. Meanwhile, [Rust's unaligned-access documentation](https://doc.rust-lang.org/std/ptr/fn.read_unaligned.html) illustrates another language's stricter distinction between raw access and forming a misaligned reference.

Packed layout is useful when a real interface specifies it. It is a poor default for every in-memory data structure: the representation can constrain access and does not settle byte order, integer interpretation, validation or ownership. An explicit encoder often provides a clearer contract for bytes crossing a file or network boundary.

## Byte order is a property of the chosen encoding

For the 32-bit value `0x12345678`, little-endian byte order is `78 56 34 12`, while big-endian order is `12 34 56 78`. The labels describe the relative significance of bytes in a multibyte quantity. They do not reverse the characters in a text string, and they do not require every field or bit sequence in every protocol to follow one global rule.

Many Internet protocol integer fields use network byte order, but “network” is not a universal serialization format. A format may choose little-endian fields, variable-length integers or a mixture defined by its schema. File formats can also carry an explicit byte-order marker. Decode according to the actual specification rather than the host CPU's usual mode.

Danny Cohen's [*On Holy Wars and a Plea for Peace*, IEN 137](https://www.rfc-editor.org/ien/ien137.txt), dated April 1, 1980, connects the endian terminology to Jonathan Swift's *Gulliver's Travels* and discusses communication conventions. It supplies the historical explanation; the working rule is to state the encoding precisely. Multibyte UTF-8 sequences have their own defined structure and should not be byte-swapped as native integers. [RFC 3629](https://www.rfc-editor.org/rfc/rfc3629.html) defines UTF-8.

## Build a protocol rather than dumping a structure

Our teaching format is exactly seven bytes: version one in byte zero, an unsigned 32-bit big-endian count in bytes one through four, and unsigned 16-bit big-endian flags in bytes five and six. Its semantic contract further limits count to 0–1000 and defines only flag bits zero and one. Fitting in a machine integer is necessary but not sufficient to be a valid record.

Python's format `!BIH` expresses the widths and big-endian byte order without native alignment padding. `@` mode instead requests native size/alignment behavior for that format, while `=` uses native byte order with standard sizes and no alignment padding. Neither should be selected accidentally for a portable protocol. Even native `struct` mode does not automatically model every C compiler's tail padding. [Python's byte-order and alignment rules](https://docs.python.org/3/library/struct.html) define the modes.

The [Python codec](examples/layout_codec.py) constructs a validated `Packet` from the decoded fields. It refuses truncated and trailing input, unsupported versions, excessive count and reserved flags. Its constructor also rejects booleans as integer fields despite Python's `bool` being an `int` subtype. That is a deliberate schema decision. A decoded immutable value does not retain a borrowed view of a mutable input buffer.

```mermaid
flowchart TD
  B["Untrusted input buffer"] --> L{"Exactly seven bytes?"}
  L -->|No| E["Reject without publishing a record"]
  L -->|Yes| D["Decode explicit widths and byte order"]
  D --> V{"Version, count and flags valid?"}
  V -->|No| E
  V -->|Yes| P["Construct semantic Packet"]
  P --> C["Caller can use validated values"]
```

The [C codec](examples/layout_contract.c) follows the same field encoding and domain rules. It first checks lengths and pointers, decodes into a local candidate, validates the candidate, and only then writes the caller's output record. Rejection leaves the destination unchanged, which the fixture verifies byte for byte. Callers must still provide valid, correctly aligned native objects and valid nonoverlapping input/output storage. A supplied length is a claim about an allocation, not proof of its existence.

For count 42 and flags three, the golden wire bytes are `01 00 00 00 2a 00 03`. The host-native object still has 12 bytes and different offsets. Cross-language tests compare the seven encoded bytes and the decoded semantic fields, never assume that `ctypes.Structure` bytes equal this wire format, and never transmit padding.

Here is a complete Python example. Run it from this chapter's `examples` directory, where `layout_codec.py` is available:

```python
import struct
from layout_codec import Packet, encode, decode
packet = Packet(count=42, flags=3)
wire = encode(packet)
assert wire == bytes.fromhex("01 00 00 00 2a 00 03")
assert len(wire) == 7 and decode(wire) == packet
try:
    decode(wire + b"\x00")
except ValueError:
    pass
else:
    raise AssertionError("trailing bytes must be refused")
assert 0.0 == -0.0
assert struct.pack("!d", 0.0) != struct.pack("!d", -0.0)
print(wire.hex(" "))
```

The final two assertions distinguish numerical equality from byte identity. They do not mean that the record protocol contains floating-point fields. The example keeps that counterexample separate from the integer record's schema.

## Marshalling also includes runtime and lifetime choices

To marshal an object, access its values through supported language and runtime APIs. “Remove the object header” is not a general conversion algorithm: the object may contain references, compressed pointers, padding, out-of-line storage or runtime-specific field ordering. A Kotlin data class, Swift struct and C struct with similar source properties are not automatically interchangeable in memory.

JVM object headers are also implementation details rather than a fixed language-wide 12- or 16-byte tax. Runtime version, architecture and configuration matter. [JEP 519](https://openjdk.org/jeps/519) made compact object headers a product feature in JDK 25 and explicitly did not make that layout the default as part of that change. Measure the selected runtime rather than applying an old diagram to every JVM. This chapter executes no JVM object-size estimator and makes no universal header-size claim.

Rust's `repr(C)` requests a C-compatible layout for the relevant kind of type under its documented rules; it does not transform every contained Rust value into a valid foreign type. A Rust `String` remains a Rust-owned abstraction, and an arbitrary byte pattern is not a valid instance of every Rust type. The [Rust type-layout reference](https://doc.rust-lang.org/reference/type-layout.html) separates representation, alignment and validity obligations. Equivalent ownership questions arise when Swift or Kotlin/Native exposes a value through a C-shaped wrapper.

Microsoft uses **blittable** for types whose relevant managed/unmanaged representations do not require conversion under its interop rules. It does not mean “identical layout on every platform” or guarantee that every call performs zero copying. Arrays of suitable primitives and arrays of object references have different treatment; a managed array header is not what the native function receives as an element buffer. Boolean and character marshalling need particular care. The [blittable-types guide](https://learn.microsoft.com/en-us/dotnet/framework/interop/blittable-and-non-blittable-types) is scoped to its .NET interop model; it is not a cross-language classification table.

Zero-copy designs still need agreement about layout, lifetime, mutation and synchronization. A pinning interval must cover native access; a scoped native allocation must remain alive until the last user finishes; a view must not outlive the storage it describes. Copying can deliberately establish independent ownership or an immutable snapshot, although concurrent source mutation still needs coordination. [[ffi-foreign-function-interface]] provides the runnable ownership examples behind these choices.

Strings add unit conversions as well as allocation. A count of UTF-16 code units, Unicode scalar values and UTF-8 bytes can differ. Byte length controls buffer capacity, while the application may separately limit characters or normalized text. An embedded zero can be valid data in a length-delimited field and a terminator in a C string. Specify encoding, units, allowed values and ownership together; an address alone provides none of them.

## Reproduce the measurements and test the assumptions

Run `python3 check_layout_contracts.py` from this chapter's `examples` directory. The runner requires macOS ARM64, Xcode tools and Python. It executes the protocol's 22 named standard-library tests, the C layout/codec fixture under UndefinedBehaviorSanitizer, a Swift layout observation, and C/Python protocol interoperability in an owned child process. It checks source hashes before and after compilation and removes temporary executables and libraries after their users exit.

The C checks include field offsets, array stride, a three-byte alignment counterexample, field reordering, packed access through a copy, semantic versus byte equality, golden encoding and unchanged output on rejection. Cross-language packets cover both semantic boundaries and the golden example. The tests validate this teaching contract; they do not certify every compiler, architecture, wire format or language runtime. The [evidence record](../../../900-system/_audits/layout-marshalling-checks-2026-10-30.json) records the actual counts, toolchains, source revisions and visual inspection.

Before using raw bytes at an interface, predict what changes if a field moves, the host's byte order differs, or an invalid flag is set. A native layout query can answer the first question for a selected target. The protocol definition answers the second, and the validator answers the third. Keep those responsibilities separate as you continue into [[bridges-bindings-overview]] and generated interfaces.
