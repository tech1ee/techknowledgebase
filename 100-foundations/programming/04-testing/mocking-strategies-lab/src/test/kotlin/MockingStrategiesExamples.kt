import java.time.Instant

data class Member(val email: String, val createdAt: Instant)

interface MemberRepository {
    fun save(member: Member)
    fun findByEmail(email: String): Member?
}

class InMemoryMembers : MemberRepository {
    private val members = mutableMapOf<String, Member>()

    override fun save(member: Member) {
        members[member.email] = member
    }

    override fun findByEmail(email: String): Member? = members[email]
}

fun interface Clock {
    fun now(): Instant
}

class MemberService(
    private val members: MemberRepository,
    private val clock: Clock,
) {
    fun register(rawEmail: String): Member {
        val email = rawEmail.trim().lowercase()
        require(email.contains('@')) { "Email must contain @" }
        require(members.findByEmail(email) == null) { "Member already exists" }
        return Member(email, clock.now()).also(members::save)
    }
}

fun main() {
    val repository = InMemoryMembers()
    val fixedTime = Instant.parse("2026-01-02T03:04:05Z")
    val service = MemberService(repository, Clock { fixedTime })

    val created = service.register("  Ada@Example.COM  ")
    check(created.email == "ada@example.com")
    check(created.createdAt == fixedTime)
    check(repository.findByEmail("ada@example.com") == created)

    val duplicateRejected = runCatching {
        service.register("ADA@example.com")
    }.exceptionOrNull()
    check(duplicateRejected is IllegalArgumentException)
    check(repository.findByEmail("ada@example.com") == created)
    println("5 contract checks passed")
}
