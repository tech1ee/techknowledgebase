package functional

fun normalizeLabel(raw: String): String =
    raw.trim().lowercase()

fun displayName(raw: String?): String =
    raw?.trim()?.takeIf(String::isNotEmpty) ?: "Guest"
