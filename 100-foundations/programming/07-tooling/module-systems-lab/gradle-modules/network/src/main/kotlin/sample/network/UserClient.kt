package sample.network

import sample.codec.CodecEngine
import sample.model.UserId

internal class RequestPolicy(val timeoutMillis: Long = 2_000)

class UserClient {
    private val codec = CodecEngine()
    private val policy = RequestPolicy()

    fun encode(id: UserId): ByteArray {
        require(policy.timeoutMillis > 0)
        return codec.encode(id.value)
    }
}
