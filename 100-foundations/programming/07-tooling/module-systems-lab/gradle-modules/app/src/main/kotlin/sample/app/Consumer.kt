package sample.app

import sample.model.UserId
import sample.network.UserClient

fun requestBytes(id: UserId): ByteArray = UserClient().encode(id)
