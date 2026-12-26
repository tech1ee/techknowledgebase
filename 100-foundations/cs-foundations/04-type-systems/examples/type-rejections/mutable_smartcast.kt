class Box(var value: Any)
fun length(box: Box): Int {
    if (box.value is String) return box.value.length
    return 0
}
