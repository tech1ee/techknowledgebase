"""Bounded byte-stream framing and one-shot completion ownership models.

Neither helper implements epoll, io_uring, DMA, authorization or a network
protocol. Completion tokens model application lifetimes, not kernel handles.
"""
from dataclasses import dataclass


class FrameDecoder:
    def __init__(self, max_frame=1024, max_buffer=2048):
        if type(max_frame) is not int or type(max_buffer) is not int or max_frame < 0 or max_buffer < 4 + max_frame:
            raise ValueError('nonnegative frame size and sufficient buffer budget required')
        self.max_frame = max_frame
        self.max_buffer = max_buffer
        self.pending = bytearray()
        self.closed = False
        self.failed = False

    def feed(self, data):
        if self.closed or self.failed:
            raise ValueError('decoder is closed or failed')
        if not isinstance(data, bytes):
            raise ValueError('immutable bytes required')
        if len(self.pending) + len(data) > self.max_buffer:
            self.failed = True
            raise ValueError('input chunk exceeds retained-buffer admission budget')
        self.pending.extend(data)
        frames = []
        while len(self.pending) >= 4:
            size = int.from_bytes(self.pending[:4], 'big')
            if size > self.max_frame:
                self.failed = True
                raise ValueError('declared frame exceeds maximum')
            if len(self.pending) < 4 + size:
                break
            frames.append(bytes(self.pending[4:4 + size]))
            del self.pending[:4 + size]
        return frames

    def eof(self):
        self.closed = True
        if self.pending:
            raise ValueError('truncated frame at EOF')


def frame(payload):
    if not isinstance(payload, bytes) or len(payload) >= 2**32:
        raise ValueError('bytes fitting a four-byte length required')
    return len(payload).to_bytes(4, 'big') + payload


@dataclass(frozen=True)
class Token:
    owner: object
    slot: int
    generation: int


class CompletionLeases:
    """Finite one-shot operation ownership: request cancellation is not release.

    A supplied terminal completion releases one slot. This synchronous model
    does not infer that any real kernel request has reached terminal state.
    """
    def __init__(self, capacity, max_payload=1024):
        if type(capacity) is not int or capacity <= 0:
            raise ValueError('positive capacity required')
        if type(max_payload) is not int or max_payload < 0:
            raise ValueError('nonnegative per-operation byte limit required')
        self.owner = object()
        self.max_payload = max_payload
        self.generations = [0] * capacity
        self.live = {}
        self.closed = False

    def submit(self, payload):
        if not isinstance(payload, bytes) or len(payload) > self.max_payload:
            raise ValueError('bounded immutable payload required')
        if self.closed:
            return None
        for slot in range(len(self.generations)):
            if slot not in self.live:
                self.generations[slot] += 1
                token = Token(self.owner, slot, self.generations[slot])
                self.live[slot] = (token, payload, False)
                return token
        return None

    def _entry(self, token):
        if not isinstance(token, Token) or token.slot not in self.live or self.live[token.slot][0] != token:
            raise ValueError('current live token required')
        return self.live[token.slot]

    def request_cancel(self, token):
        current, payload, requested = self._entry(token)
        self.live[token.slot] = (current, payload, True)
        return not requested

    def complete(self, token, result):
        current, payload, requested = self._entry(token)
        if type(result) is not int or result > len(payload):
            raise ValueError('bounded byte count or negative error required')
        del self.live[token.slot]
        return {'payload': payload, 'result': result, 'cancel_requested': requested}

    def close(self):
        self.closed = True
