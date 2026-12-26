package sample.codec

class CodecEngine {
    fun encode(value: String): ByteArray = value.encodeToByteArray()
}
