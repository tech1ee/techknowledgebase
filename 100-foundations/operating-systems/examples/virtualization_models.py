"""Declared fixed-page translation, UID mapping and CPU-ceiling models.

These calculate relationships; they do not configure kernels, authorize users,
reserve CPU time, or demonstrate a virtualization security boundary.
"""
from dataclasses import dataclass
from fractions import Fraction


@dataclass(frozen=True)
class Page:
    frame: int
    readable: bool = True
    writable: bool = False


class TranslationFault(ValueError):
    def __init__(self, stage, reason):
        super().__init__(f'{stage}: {reason}')
        self.stage = stage
        self.reason = reason


def translate(table, address, access, *, stage, page_bytes=4096):
    if type(address) is not int or address < 0 or access not in ('read', 'write'):
        raise ValueError('nonnegative byte address and read/write access required')
    if type(page_bytes) is not int or page_bytes <= 0 or page_bytes & (page_bytes - 1):
        raise ValueError('positive power-of-two page size required')
    number, offset = divmod(address, page_bytes)
    entry = table.get(number)
    if entry is None:
        raise TranslationFault(stage, 'unmapped')
    if not isinstance(entry, Page) or type(entry.frame) is not int or entry.frame < 0:
        raise ValueError('nonnegative modeled frame required')
    if type(entry.readable) is not bool or type(entry.writable) is not bool:
        raise ValueError('boolean permissions required')
    if not (entry.readable if access == 'read' else entry.writable):
        raise TranslationFault(stage, 'permission')
    return entry.frame * page_bytes + offset


def nested_translate(guest, second_stage, address, access='read', page_bytes=4096):
    physical = translate(guest, address, access, stage='guest', page_bytes=page_bytes)
    return translate(second_stage, physical, access, stage='second stage', page_bytes=page_bytes)


class UIDMapping:
    def __init__(self, ranges):
        self.ranges = tuple(ranges)
        for item in self.ranges:
            if len(item) != 3 or any(type(x) is not int or x < 0 for x in item) or item[2] == 0:
                raise ValueError('inside,outside,count must be nonnegative integers;positive count')
        for axis in (0, 1):
            ordered = sorted(self.ranges, key=lambda x: x[axis])
            if any(a[axis] + a[2] > b[axis] for a, b in zip(ordered, ordered[1:])):
                raise ValueError('mapping ranges must not overlap on either side')

    def outside(self, inside_uid):
        if type(inside_uid) is not int or inside_uid < 0:
            raise ValueError('nonnegative modeled UID required')
        for inside, outside, count in self.ranges:
            if inside <= inside_uid < inside + count:
                return outside + inside_uid - inside
        return None


def cpu_ceiling(allowed_logical_cpus, quota_periods):
    """Idealized long-run upper bound in CPU-seconds per wall second.

    Fractional cap only, not quota-period timing, CPU reservation, sibling
    entitlement, scheduling-class behavior, steal-time or burst simulation.
    """
    if type(allowed_logical_cpus) is not int or allowed_logical_cpus <= 0:
        raise ValueError('positive allowed logical CPU count required')
    bounds = [Fraction(allowed_logical_cpus)]
    for item in quota_periods:
        if item is None:
            continue
        if len(item) != 2:
            raise ValueError('quota/period pair required')
        quota, period = item
        if type(quota) is not int or type(period) is not int or quota <= 0 or period <= 0:
            raise ValueError('positive integer quota and period required')
        bounds.append(Fraction(quota, period))
    return min(bounds)
