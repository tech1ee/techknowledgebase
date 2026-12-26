"""Untrusted BLE AD/Heart Rate bytes and short ATT-value budgets;no radio I/O."""
from dataclasses import dataclass


@dataclass(frozen=True)
class AdField:
    type: int
    data: bytes


def advertising_fields(raw, *, limit=512):
    """Bounded AD structures,not a Link-Layer or encrypted-ad decoder.

    The model rejects nonzero data after a zero-length terminator. This is an
    explicit strict input policy;unknown AD types remain uninterpreted bytes.
    """
    raw = bytes(raw)
    if len(raw) > limit:
        raise ValueError('model AD limit exceeded')
    fields = []
    pos = 0
    while pos < len(raw):
        size = raw[pos]
        pos += 1
        if size == 0:
            if any(raw[pos:]):
                raise ValueError('nonzero data after terminator')
            break
        if size > len(raw) - pos:
            raise ValueError('truncated AD structure')
        fields.append(AdField(raw[pos], raw[pos+1:pos+size]))
        pos += size
    return tuple(fields)


def service_uuids16(field):
    if field.type not in (2, 3) or len(field.data) % 2:
        raise ValueError('not a complete 16-bit UUID-list field')
    return tuple(int.from_bytes(field.data[i:i+2], 'little') for i in range(0, len(field.data), 2))


@dataclass(frozen=True)
class HeartRate:
    bpm: int
    contact: bool | None
    energy_kj: int | None
    rr_seconds: tuple[float, ...]


def heart_rate(raw):
    raw = bytes(raw)
    if not raw or len(raw) > 512:
        raise ValueError('empty or oversized characteristic value')
    flags = raw[0]
    if flags & 0xe0:
        raise ValueError('reserved flags outside this HRS model')
    pos = 1

    def number(size):
        nonlocal pos
        if size > len(raw) - pos:
            raise ValueError('truncated Heart Rate field')
        value = int.from_bytes(raw[pos:pos+size], 'little')
        pos += size
        return value

    bpm = number(2 if flags & 1 else 1)
    contact = bool(flags & 2) if flags & 4 else None
    energy = number(2) if flags & 8 else None
    rr = []
    if flags & 16:
        if pos == len(raw) or (len(raw) - pos) % 2:
            raise ValueError('RR flag requires complete 16-bit intervals')
        while pos < len(raw):
            rr.append(number(2) / 1024)
    elif pos != len(raw):
        raise ValueError('undeclared trailing Heart Rate fields')
    return HeartRate(bpm, contact, energy, tuple(rr))


def short_att_value_budget(att_mtu):
    """Only simple WriteRequest/WriteCommand/Notification/Indication headers.

    No signed/prepare/read/multiple-value procedure is implied. The attribute
    maximum length remains512 even when an ATTMTU leaves more header space.
    """
    if type(att_mtu) is not int or not 23 <= att_mtu <= 517:
        raise ValueError('ATT MTU outside declared model range')
    return min(512, att_mtu - 3)
