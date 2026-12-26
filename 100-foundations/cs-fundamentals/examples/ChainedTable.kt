package hashtables

/** Bounded teaching implementation, not a production HashMap replacement.
 * Keys obey stable equality/hashCode contracts. Null keys and values are allowed.
 */
class ChainedTable<K, V>(initialCapacity: Int = 4, private val maxCapacity: Int = 1024) {
    init {
        require(initialCapacity in 2..1048576 && initialCapacity and (initialCapacity - 1) == 0)
        require(maxCapacity in initialCapacity..1048576 && maxCapacity and (maxCapacity - 1) == 0)
    }
    private class Entry<K, V>(val hash: Int, val key: K, var value: V)
    private var buckets = Array<MutableList<Entry<K, V>>>(initialCapacity) { mutableListOf() }
    var size = 0
        private set
    var resizes = 0
        private set
    val capacity: Int get() = buckets.size
    private fun index(hash: Int, capacity: Int = buckets.size): Int = Math.floorMod(hash, capacity)
    private fun find(key: K, hash: Int): Entry<K, V>? =
        buckets[index(hash)].firstOrNull { it.hash == hash && it.key == key }

    fun containsKey(key: K): Boolean = find(key, key.hashCode()) != null
    operator fun get(key: K): V? = find(key, key.hashCode())?.value

    fun put(key: K, value: V): V? {
        val hash = key.hashCode()
        val existing = find(key, hash)
        if (existing != null) {
            val previous = existing.value
            existing.value = value
            return previous
        }
        if (size + 1 > capacity * 3 / 4) {
            check(capacity < maxCapacity) { "Teaching table capacity limit reached" }
            val larger = Array<MutableList<Entry<K, V>>>(capacity * 2) { mutableListOf() }
            for (bucket in buckets) for (entry in bucket) larger[index(entry.hash, larger.size)].add(entry)
            buckets = larger
            resizes++
        }
        buckets[index(hash)].add(Entry(hash, key, value))
        size++
        return null
    }

    fun remove(key: K): V? {
        val hash = key.hashCode()
        val bucket = buckets[index(hash)]
        val position = bucket.indexOfFirst { it.hash == hash && it.key == key }
        if (position == -1) return null
        val removed = bucket.removeAt(position)
        size--
        return removed.value
    }

    fun bucketKeys(): List<List<K>> = buckets.map { bucket -> bucket.map { it.key } }

    fun validate() {
        check(size == buckets.sumOf { it.size })
        check(size <= capacity * 3 / 4)
        for ((i, bucket) in buckets.withIndex()) for (entry in bucket) check(index(entry.hash) == i)
    }
}
