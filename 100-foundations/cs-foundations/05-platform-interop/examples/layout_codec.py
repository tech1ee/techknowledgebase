"""A seven-byte teaching protocol: version 1, count u32be, flags u16be.
Count is bounded to 0..1000; only flag bits 0 and 1 are defined.
Native C object layout is deliberately not this protocol.
"""
from dataclasses import dataclass
import struct
WIRE=struct.Struct('!BIH')
@dataclass(frozen=True,slots=True)
class Packet:
    count:int
    flags:int
    def __post_init__(self):
        if type(self.count)is not int or not 0<=self.count<=1000:
            raise ValueError('count must be an integer in 0..1000')
        if type(self.flags)is not int or self.flags&~3:
            raise ValueError('only integer flag bits 0 and 1 are allowed')
def encode(packet:Packet)->bytes:
    if not isinstance(packet,Packet):raise TypeError('Packet required')
    return WIRE.pack(1,packet.count,packet.flags)
def decode(data:bytes|bytearray|memoryview)->Packet:
    if not isinstance(data,(bytes,bytearray,memoryview)):raise TypeError('bytes-like input required')
    # Copy a bounded frame only after checking the buffer's byte length.
    view=memoryview(data)
    if view.nbytes!=WIRE.size:raise ValueError('exactly seven bytes required')
    version,count,flags=WIRE.unpack(view.tobytes())
    if version!=1:raise ValueError('unsupported version')
    return Packet(count,flags)
