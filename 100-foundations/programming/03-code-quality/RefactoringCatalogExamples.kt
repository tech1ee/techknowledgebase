import java.time.LocalDate
import java.time.temporal.ChronoUnit

data class RenewalAccount(val isActive: Boolean, val expiresOn: LocalDate)

fun renewalIsDue(account: RenewalAccount, renewalDate: LocalDate): Boolean {
    val eligibleForRenewal = account.isActive && account.expiresOn <= renewalDate
    return eligibleForRenewal
}

// 1. Extract Function: orchestration names the steps.
data class RefactorLine(val quantity: Int, val unitPriceCents: Long)

fun lineTotalCents(line: RefactorLine): Long {
    require(line.quantity >= 0) { "Quantity must not be negative" }
    require(line.unitPriceCents >= 0) { "Unit price must not be negative" }
    return Math.multiplyExact(line.quantity.toLong(), line.unitPriceCents)
}

fun invoiceTotalCents(lines: List<RefactorLine>): Long =
    lines.sumOf(::lineTotalCents)

// 2. Introduce Parameter Object: use one consistent half-open interval.
data class BillingPeriod(val start: LocalDate, val endExclusive: LocalDate) {
    init {
        require(!start.isAfter(endExclusive)) { "End must not precede start" }
    }

    operator fun contains(date: LocalDate): Boolean =
        !date.isBefore(start) && date.isBefore(endExclusive)

    fun overlaps(other: BillingPeriod): Boolean =
        start.isBefore(other.endExclusive) && other.start.isBefore(endExclusive)

    fun dayCount(): Long = ChronoUnit.DAYS.between(start, endExclusive)
}

// 3. Replace Magic Literal: name policy and its unit.
const val MAX_RETRY_ATTEMPTS = 3

fun mayRetry(completedAttempts: Int, failureIsRetryable: Boolean): Boolean =
    completedAttempts in 0 until MAX_RETRY_ATTEMPTS && failureIsRetryable

// 4. Move presentation logic to an extension without pretending it is a member.
data class ReceiptView(val orderId: String, val customerName: String, val totalCents: Long)

fun ReceiptView.formatForDisplay(): String =
    "Order " + orderId + " for " + customerName + ": " + totalCents + " cents"

// 5. Keep a one-time calculation local; expose a pure query when useful.
data class PriceLine(val quantity: Int, val unitPriceCents: Long)

fun PriceLine.subtotalCents(): Long {
    require(quantity >= 0 && unitPriceCents >= 0)
    return Math.multiplyExact(quantity.toLong(), unitPriceCents)
}

fun discountedTotalCents(line: PriceLine, discountBasisPoints: Int): Long {
    require(discountBasisPoints in 0..10_000)
    val subtotal = line.subtotalCents()
    val retainedBasisPoints = (10_000 - discountBasisPoints).toLong()
    return Math.multiplyExact(subtotal, retainedBasisPoints) / 10_000
}

// 6. Decompose a decision and make invalid input explicit.
data class ShippingRequest(val weightGrams: Int, val express: Boolean, val localRegion: Boolean)

fun shippingFeeCents(request: ShippingRequest): Long {
    require(request.weightGrams > 0) { "Weight must be positive" }
    val kilogramsRoundedUp = 1 + (request.weightGrams - 1) / 1_000
    return when {
        request.express && request.localRegion -> 700L + 120L * kilogramsRoundedUp
        request.express -> 1_000L + 200L * kilogramsRoundedUp
        request.localRegion -> 300L + 80L * kilogramsRoundedUp
        else -> 600L + 150L * kilogramsRoundedUp
    }
}

// 7. A closed type can carry variant-specific data and behavior.
sealed interface DeliveryPlan {
    fun quoteCents(weightGrams: Int): Long

    data object Pickup : DeliveryPlan {
        override fun quoteCents(weightGrams: Int): Long {
            require(weightGrams >= 0)
            return 0L
        }
    }

    data class Courier(val baseFeeCents: Long, val perKilogramCents: Long) : DeliveryPlan {
        init {
            require(baseFeeCents >= 0 && perKilogramCents >= 0)
        }

        override fun quoteCents(weightGrams: Int): Long {
            require(weightGrams > 0)
            val kilogramsRoundedUp = 1 + (weightGrams - 1) / 1_000
            val variableFee = Math.multiplyExact(perKilogramCents, kilogramsRoundedUp.toLong())
            return Math.addExact(baseFeeCents, variableFee)
        }
    }
}

fun deliveryLabel(plan: DeliveryPlan): String = when (plan) {
    DeliveryPlan.Pickup -> "pickup"
    is DeliveryPlan.Courier -> "courier"
}

// 8. Absence is a domain alternative only when the domain says so.
sealed interface Visitor {
    data object Guest : Visitor
    data class Registered(val displayName: String) : Visitor
}

fun greeting(visitor: Visitor): String = when (visitor) {
    Visitor.Guest -> "Welcome, guest."
    is Visitor.Registered -> "Welcome back, " + visitor.displayName + "."
}

// 9. Factory function makes units and validation visible.
class GeoCoordinate private constructor(val latitude: Double, val longitude: Double) {
    companion object {
        fun fromDegrees(latitude: Double, longitude: Double): GeoCoordinate {
            require(latitude.isFinite() && latitude in -90.0..90.0)
            require(longitude.isFinite() && longitude in -180.0..180.0)
            return GeoCoordinate(latitude, longitude)
        }

        fun fromRadians(latitude: Double, longitude: Double): GeoCoordinate =
            fromDegrees(Math.toDegrees(latitude), Math.toDegrees(longitude))
    }
}

// 10. Compare eager collection transforms with a lazy sequence.
data class DirectoryUser(val email: String, val active: Boolean)

fun activeEmails(users: List<DirectoryUser>): List<String> =
    users.filter { it.active }
        .map { it.email.trim().lowercase() }
        .filter { it.isNotEmpty() }

fun firstActiveEmail(users: List<DirectoryUser>): String? =
    users.asSequence()
        .filter { it.active }
        .map { it.email.trim().lowercase() }
        .firstOrNull { it.isNotEmpty() }

// 11. Preserve the explicitly chosen search priority.
fun firstPreferredPresent(input: List<String>, preference: List<String>): String? =
    preference.firstOrNull { it in input }

fun firstMatchingInput(input: List<String>, preference: Set<String>): String? =
    input.firstOrNull { it in preference }

// 12. Encapsulate mutation and return a defensive snapshot.
class Playlist(initialTracks: List<String>) {
    private val tracks = initialTracks.toMutableList()

    fun add(track: String) {
        require(track.isNotBlank())
        tracks.add(track)
    }

    fun snapshot(): List<String> = tracks.toList()
}

fun main() {
    check(renewalIsDue(RenewalAccount(true, LocalDate.parse("2026-04-01")), LocalDate.parse("2026-04-01")))
    check(!renewalIsDue(RenewalAccount(false, LocalDate.parse("2026-04-01")), LocalDate.parse("2026-04-01")))
    check(invoiceTotalCents(listOf(RefactorLine(2, 125), RefactorLine(1, 50))) == 300L)
    check(runCatching { lineTotalCents(RefactorLine(-1, 10)) }.isFailure)

    val april = BillingPeriod(LocalDate.parse("2026-04-01"), LocalDate.parse("2026-05-01"))
    val may = BillingPeriod(LocalDate.parse("2026-05-01"), LocalDate.parse("2026-06-01"))
    check(april.dayCount() == 30L)
    check(LocalDate.parse("2026-04-30") in april)
    check(LocalDate.parse("2026-05-01") !in april)
    check(!april.overlaps(may))
    check(runCatching { BillingPeriod(may.endExclusive, may.start) }.isFailure)

    check(mayRetry(0, true))
    check(mayRetry(2, true))
    check(!mayRetry(MAX_RETRY_ATTEMPTS, true))
    check(!mayRetry(-1, true))
    check(!mayRetry(0, false))
    check(ReceiptView("A-1", "Rin", 250).formatForDisplay() == "Order A-1 for Rin: 250 cents")

    check(discountedTotalCents(PriceLine(2, 500), 1_000) == 900L)
    check(shippingFeeCents(ShippingRequest(1_001, true, true)) == 940L)
    check(runCatching { shippingFeeCents(ShippingRequest(0, false, false)) }.isFailure)

    check(DeliveryPlan.Pickup.quoteCents(0) == 0L)
    check(DeliveryPlan.Courier(300, 100).quoteCents(1_001) == 500L)
    check(runCatching { DeliveryPlan.Courier(Long.MAX_VALUE, 1).quoteCents(1_001) }.isFailure)
    check(deliveryLabel(DeliveryPlan.Pickup) == "pickup")
    check(greeting(Visitor.Guest) == "Welcome, guest.")
    check(greeting(Visitor.Registered("Ari")) == "Welcome back, Ari.")

    check(GeoCoordinate.fromDegrees(37.7, -122.4).latitude == 37.7)
    check(kotlin.math.abs(GeoCoordinate.fromRadians(Math.PI / 2, 0.0).latitude - 90.0) < 1e-10)
    check(runCatching { GeoCoordinate.fromDegrees(91.0, 0.0) }.isFailure)

    val users = listOf(
        DirectoryUser(" SKIP@example.test ", false),
        DirectoryUser(" Keep@example.test ", true),
        DirectoryUser("  ", true)
    )
    check(activeEmails(users) == listOf("keep@example.test"))
    check(firstActiveEmail(users) == "keep@example.test")

    val input = listOf("Kent", "Don")
    val preference = listOf("Don", "John", "Kent")
    check(firstPreferredPresent(input, preference) == "Don")
    check(firstMatchingInput(input, preference.toSet()) == "Kent")

    val original = mutableListOf("one")
    val playlist = Playlist(original)
    original.add("outside mutation")
    val snapshot = playlist.snapshot()
    check(snapshot == listOf("one"))
    check(runCatching { (snapshot as MutableList<String>).add("mutated") }.isFailure)
    check(playlist.snapshot() == listOf("one"))

    println("Refactoring catalog lab passed 34 assertions")
}
