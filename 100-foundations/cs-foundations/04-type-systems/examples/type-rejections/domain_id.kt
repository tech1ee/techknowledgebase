@JvmInline value class CustomerId(val value: String)
@JvmInline value class OrderId(val value: String)
fun findCustomer(id: CustomerId) = id.value
fun broken() = findCustomer(OrderId("O-7"))
