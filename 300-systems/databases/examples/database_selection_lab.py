"""Small decision and projection models, not a database capability registry.

Facts are trusted, operation-specific observations supplied by the caller.
Projection versions must come from one ordered authority for each entity.
"""
from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class Candidate:
    name: str
    facts: dict[str, bool | None]


def assess(candidate, required):
    failed=[];unknown=[]
    for requirement in required:
        fact=candidate.facts.get(requirement)
        if fact is False:failed.append(requirement)
        elif fact is not True:unknown.append(requirement)
    return {'eligible':not failed and not unknown,'failed':failed,'unknown':unknown}


def scenario_cost(quantities, unit_prices):
    """Illustrative dimensional sum; no bundled free tiers or actual vendor bill."""
    if quantities.keys()!=unit_prices.keys():raise ValueError('units must match')
    total=Decimal(0)
    for unit,quantity in quantities.items():
        q=Decimal(str(quantity));p=Decimal(str(unit_prices[unit]))
        if not q.is_finite() or not p.is_finite() or q<0 or p<0:
            raise ValueError('finite nonnegative assumptions required')
        total+=q*p
    return total


@dataclass(frozen=True)
class Change:
    tenant: str
    entity: str
    version: int
    value: str | None  # None is a tombstone, never an ordinary value in this model.


class Projection:
    def __init__(self):self.rows={}

    def apply(self,change):
        if type(change.version) is not int or change.version<1:raise ValueError('version')
        key=(change.tenant,change.entity);old=self.rows.get(key)
        if old is not None:
            if change.version<old.version:return 'stale'
            if change.version==old.version:
                if change!=old:raise ValueError('same version with different content')
                return 'duplicate'
        self.rows[key]=change
        return 'applied'

    def read(self,tenant,entity,minimum_version=None):
        row=self.rows.get((tenant,entity))
        if minimum_version is not None and (row is None or row.version<minimum_version):
            raise ValueError('projection has not reached required version')
        return None if row is None else row.value
