struct Example { var a: UInt8; var value: Double; var b: UInt8 }
// These are observations of this compilation, not a public Swift layout promise.
let size = MemoryLayout<Example>.size
let stride = MemoryLayout<Example>.stride
let alignment = MemoryLayout<Example>.alignment
precondition(size == 17 && stride == 24 && alignment == 8)
precondition(stride % alignment == 0 && stride >= size)
print("{\"Swift_checks\":2,\"size\":\(size),\"stride\":\(stride),\"alignment\":\(alignment)}")
