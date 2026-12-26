"""Declared planning calculations, not a provider router or billing engine."""
from dataclasses import dataclass
from decimal import Decimal, ROUND_CEILING
from ipaddress import ip_address, ip_network


def aws_ipv4_slots(cidr):
    """Ordinary AWS IPv4 subnet model; excludes BYOIP and non-address quotas."""
    net = ip_network(cidr)
    if net.version != 4 or not 16 <= net.prefixlen <= 28:
        raise ValueError('model expects an ordinary AWS IPv4 /16 through /28 subnet')
    return net.num_addresses - 5


def peak_addresses(steady, surge_fraction, extra):
    if not isinstance(steady, int) or not isinstance(extra, int) or steady < 0 or extra < 0:
        raise ValueError('address populations must be nonnegative integer counts')
    fraction = Decimal(surge_fraction)
    if not fraction.is_finite() or fraction < 0:
        raise ValueError('surge fraction must be finite and nonnegative')
    surge = int((steady * fraction).to_integral_value(rounding=ROUND_CEILING))
    return steady + surge + extra


def validate_subnets(parent, children):
    network = ip_network(parent)
    nets = [ip_network(cidr) for cidr in children]
    if any(n.version != network.version or not n.subnet_of(network) for n in nets):
        raise ValueError('every child must belong to the parent address family and range')
    if any(a.overlaps(b) for i, a in enumerate(nets) for b in nets[i + 1:]):
        raise ValueError('child subnets must not overlap')
    return nets


@dataclass(frozen=True)
class Route:
    cidr: str
    target: str


def select_prefix(destination, routes):
    """Only longest-prefix matching within a supplied table; no cloud precedence claim."""
    address = ip_address(destination)
    matches = [(ip_network(route.cidr), route.target) for route in routes
               if ip_network(route.cidr).version == address.version and address in ip_network(route.cidr)]
    if not matches:
        return None
    longest = max(net.prefixlen for net, _ in matches)
    winners = [(net, target) for net, target in matches if net.prefixlen == longest]
    if len(winners) != 1:
        raise ValueError('ambiguous supplied longest-prefix candidates')
    return winners[0][1]


def byte_charge(byte_count, bytes_per_unit, price_per_unit):
    if not isinstance(byte_count, int) or byte_count < 0:
        raise ValueError('byte population must be a nonnegative integer')
    if not isinstance(bytes_per_unit, int) or bytes_per_unit <= 0:
        raise ValueError('billing unit must be a positive integer number of bytes')
    price = Decimal(price_per_unit)
    if not price.is_finite() or price < 0:
        raise ValueError('price must be finite and nonnegative')
    return Decimal(byte_count) / bytes_per_unit * price


@dataclass(frozen=True)
class PathFee:
    name: str
    hours: Decimal
    hourly_rate: Decimal
    bytes: int
    bytes_per_unit: int
    unit_rate: Decimal

    def amount(self):
        if any(not x.is_finite() or x < 0 for x in (self.hours, self.hourly_rate)):
            raise ValueError('hours and hourly rate must be finite and nonnegative')
        return self.hours * self.hourly_rate + byte_charge(self.bytes, self.bytes_per_unit, self.unit_rate)


def path_total(fees):
    """Every supplied row is charged; caller owns population, tier and applicability."""
    return sum((fee.amount() for fee in fees), Decimal(0))
