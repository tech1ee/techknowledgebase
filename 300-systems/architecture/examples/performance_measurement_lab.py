"""Explicit mathematical conventions, not measured hardware predictions."""
import math


def nonnegative(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
        raise ValueError(name + ' must be finite and nonnegative')
    return value


def nearest_rank(samples, quantile):
    values = [nonnegative(value, 'sample') for value in samples]
    if not values or isinstance(quantile, bool) or not isinstance(quantile, (int, float)) or not 0 < quantile <= 1:
        raise ValueError('nonempty samples and 0 < quantile <= 1 required')
    values.sort()
    return values[math.ceil(quantile * len(values)) - 1]


def little_average(rate_per_second, mean_seconds):
    """Stable-population averages; not an inference from a latency percentile."""
    return nonnegative(rate_per_second, 'rate') * nonnegative(mean_seconds, 'mean duration')


def amdahl(fraction, speedup):
    fraction = nonnegative(fraction, 'fraction')
    if fraction > 1 or isinstance(speedup, bool) or not isinstance(speedup, (int, float)) or not math.isfinite(speedup) or speedup <= 0:
        raise ValueError('fraction <= 1 and finite positive component speedup required')
    return 1 / ((1 - fraction) + fraction / speedup)


def mm1_response(arrival_rate, service_rate):
    """Mean sojourn time of stable ideal M/M/1; includes queue and service."""
    arrival_rate = nonnegative(arrival_rate, 'arrival rate')
    service_rate = nonnegative(service_rate, 'service rate')
    if not arrival_rate < service_rate:
        raise ValueError('positive service rate above arrival rate required')
    return 1 / (service_rate - arrival_rate)


def usl(workers, contention, coherency):
    if type(workers) is not int or workers < 1:
        raise ValueError('positive integer worker count required')
    a = nonnegative(contention, 'contention coefficient')
    b = nonnegative(coherency, 'coherency coefficient')
    return workers / (1 + a * (workers - 1) + b * workers * (workers - 1))


def at_least_one_slow(probability, branches):
    probability = nonnegative(probability, 'probability')
    if probability > 1 or type(branches) is not int or branches < 0:
        raise ValueError('probability <= 1 and nonnegative integer branches required')
    return 1 - (1 - probability) ** branches


def artifact_budget(actual_bytes, maximum_bytes):
    """One named artifact representation; callers must not mix raw and gzip sizes."""
    if type(actual_bytes) is not int or type(maximum_bytes) is not int or min(actual_bytes, maximum_bytes) < 0:
        raise ValueError('nonnegative integer byte counts required')
    return actual_bytes <= maximum_bytes
