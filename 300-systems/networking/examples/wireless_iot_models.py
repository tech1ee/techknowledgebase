"""Bounded unchunked NDEF byte models and supplied LoRa/power arithmetic.

No radio, tag, network, commissioning credential, regulation or device is used.
"""
from dataclasses import dataclass
import math


@dataclass(frozen=True)
class Record:
    tnf: int
    type: bytes
    payload: bytes
    identifier: bytes = b''


def _validate(record):
    if record.tnf not in range(6):
        raise ValueError('chunk continuation/reserved TNF unsupported')
    if record.tnf == 0 and (record.type or record.payload or record.identifier):
        raise ValueError('empty TNF must have empty fields')
    if record.tnf == 5 and record.type:
        raise ValueError('unknown TNF must not declare a type')
    if len(record.type) > 255 or len(record.identifier) > 255:
        raise ValueError('type or identifier too long')


def encode(records, *, limit=4096):
    if not records:
        raise ValueError('message needs a record')
    out = bytearray()
    for i, record in enumerate(records):
        _validate(record)
        short = len(record.payload) <= 255
        flags = record.tnf | (0x80 if i == 0 else 0) | (0x40 if i == len(records)-1 else 0)
        flags |= 0x10 if short else 0
        flags |= 0x08 if record.identifier else 0
        header_size = 2 + (1 if short else 4) + (1 if record.identifier else 0)
        if len(out) + header_size + len(record.type) + len(record.identifier) + len(record.payload) > limit:
            raise ValueError('message exceeds model limit before encoding')
        length = len(record.payload).to_bytes(1 if short else 4, 'big')
        out += bytes([flags, len(record.type)]) + length
        if record.identifier:
            out += bytes([len(record.identifier)])
        out += record.type + record.identifier + record.payload
        if len(out) > limit:
            raise ValueError('message exceeds model limit')
    return bytes(out)


def decode(raw, *, limit=4096):
    if not raw or len(raw) > limit:
        raise ValueError('empty or oversized message')
    index = 0
    records = []

    def take(size):
        nonlocal index
        if size < 0 or size > len(raw) - index:
            raise ValueError('truncated field')
        value = raw[index:index+size]
        index += size
        return value

    while index < len(raw):
        flags, type_size = take(2)
        if bool(flags & 0x80) != (not records):
            raise ValueError('message-begin flag at wrong position')
        if flags & 0x20:
            raise ValueError('chunked NDEF is outside this model')
        size = int.from_bytes(take(1 if flags & 0x10 else 4), 'big')
        id_size = take(1)[0] if flags & 0x08 else 0
        type_ = take(type_size)
        identifier = take(id_size)
        payload = take(size)
        record = Record(flags & 7, type_, payload, identifier)
        _validate(record)
        records.append(record)
        if flags & 0x40:
            if index != len(raw):
                raise ValueError('bytes after message end')
            return records
    raise ValueError('missing message-end flag')


def text(record):
    if record.tnf != 1 or record.type != b'T' or not record.payload:
        raise ValueError('not a supported Text RTD')
    status = record.payload[0]
    if status & 0x40:
        raise ValueError('reserved Text status bit')
    language_size = status & 0x3f
    if 1 + language_size > len(record.payload):
        raise ValueError('language exceeds payload')
    language = record.payload[1:1+language_size].decode('ascii')
    body = record.payload[1+language_size:]
    if status & 0x80:
        if not body.startswith((b'\xff\xfe', b'\xfe\xff')):
            raise ValueError('this UTF16 model requires an explicit BOM')
        value = body.decode('utf-16')
    else:
        value = body.decode('utf-8')
    return language, value


def uri(record):
    """Deliberately narrow URI RTD support;never opens the decoded destination."""
    if record.tnf != 1 or record.type != b'U' or not record.payload:
        raise ValueError('not a supported URI RTD')
    prefixes = {0: '', 4: 'https://'}
    code = record.payload[0]
    if code not in prefixes:
        raise ValueError('URI prefix outside the declared model subset')
    return prefixes[code] + record.payload[1:].decode('utf-8')


def lora_airtime_s(phy_bytes, *, sf, bandwidth_hz=125_000, coding_rate=1,
                   preamble_symbols=8, explicit_header=True, crc=True,
                   low_data_rate_opt=False):
    """Conventional SF7..12 LoRa model;CR1 means4/5. No LR-FHSS/FSK/range model.

    Input is radio payload bytes,not application bytes. Header/CRC options and
    low-data-rate optimization must match the supplied transmitter settings.
    """
    if type(phy_bytes) is not int or not 0 <= phy_bytes <= 255:
        raise ValueError('physical payload outside model range')
    if sf not in range(7, 13) or bandwidth_hz not in (125_000, 250_000, 500_000):
        raise ValueError('unsupported SF/bandwidth')
    if coding_rate not in range(1, 5) or preamble_symbols < 0:
        raise ValueError('invalid coding rate or preamble')
    symbol_s = (2 ** sf) / bandwidth_hz
    numerator = 8*phy_bytes - 4*sf + 28 + 16*int(crc) - 20*int(not explicit_header)
    payload_symbols = 8 + max(0, math.ceil(numerator / (4*(sf-2*int(low_data_rate_opt))))) * (coding_rate+4)
    return (preamble_symbols + 4.25 + payload_symbols) * symbol_s


def average_current_ma(phases):
    """Each phase is(duration_seconds,current_mA);supplied complete-cycle model."""
    if not phases or any(not math.isfinite(t) or not math.isfinite(current) or t < 0 or current < 0 for t, current in phases):
        raise ValueError('invalid phase')
    duration = sum(t for t, _ in phases)
    if duration <= 0:
        raise ValueError('cycle has no duration')
    return sum(t*current for t, current in phases) / duration
