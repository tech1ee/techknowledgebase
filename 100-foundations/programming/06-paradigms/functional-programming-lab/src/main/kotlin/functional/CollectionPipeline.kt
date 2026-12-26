package functional

fun visibleLabels(labels: Iterable<String>): List<String> =
    labels.map(String::trim)
        .filter(String::isNotEmpty)
        .map(String::uppercase)

fun countLongLabels(labels: Iterable<String>): Int =
    labels.fold(0) { count, label ->
        if (label.length >= 4) count + 1 else count
    }
