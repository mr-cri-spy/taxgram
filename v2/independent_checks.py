"""Independent arithmetic checks for the restricted 2025 MFJ model.

This module deliberately does not import the execution engine or its operations.
Shared IRS table data is used for tax-table lookups. These checks do not establish
eligibility, source completeness, or legal correctness.
"""
import csv
from decimal import Decimal, ROUND_HALF_UP
from functools import lru_cache
from pathlib import Path


def rounded_dollars(cents):
    return int((Decimal(cents) / 100).quantize(Decimal('1'), rounding=ROUND_HALF_UP)) * 100


def percentage(cents, rate):
    return rounded_dollars(Decimal(cents) * Decimal(rate))


@lru_cache(maxsize=1)
def tax_table():
    with Path(__file__).with_name('mfj2025_tax_table.csv').open() as f:
        return tuple((int(r['lower']), int(r['upper']), int(r['tax'])) for r in csv.DictReader(f))


def ordinary_tax(dollars):
    if type(dollars) is not int or dollars < 0:
        raise ValueError('Nonnegative whole dollars required')
    if dollars < 100000:
        for low, high, tax in tax_table():
            if low <= dollars < high:
                return tax
        raise ValueError('Tax table gap')
    # IRS 2025 Tax Computation Worksheet, section B.
    for ceiling, rate, subtract in (
        (206700, '.22', '10172'), (394600, '.24', '14306'),
        (501050, '.32', '45874'), (751600, '.35', '60905.50'),
        (10**12, '.37', '75937.50'),
    ):
        if dollars <= ceiling:
            return rounded_dollars((Decimal(dollars) * Decimal(rate) - Decimal(subtract)) * 100) // 100
    raise ValueError('Income outside supported range')


def qualified_tax(taxable, qualified, net_gain):
    if any(type(v) is not int or v < 0 for v in (taxable, qualified, net_gain)):
        raise ValueError('Nonnegative whole dollars required')
    # Allocate the taxable amount to ordinary and preferential bands.
    preferred = min(taxable, qualified + net_gain)
    ordinary = taxable - preferred
    zero = min(preferred, max(0, 96700 - ordinary))
    middle = min(preferred - zero, max(0, 600050 - ordinary - zero))
    top = preferred - zero - middle
    total_cents = ordinary_tax(ordinary) * 100 + middle * 15 + top * 20
    return min(rounded_dollars(total_cents), ordinary_tax(taxable) * 100)


def check_operation(op, values):
    """Return an independently computed amount, or None for an unknown operation."""
    if op == 'sum': return sum(values)
    if op == 'difference': return values[0] - values[1]
    if op == 'subtract_floor': return max(0, values[0] - values[1])
    if op == 'minimum': return min(values)
    if op == 'maximum': return max(values)
    if op == 'positive': return max(0, values[0])
    if op == 'nonnegative_minimum': return max(0, min(values))
    if op == 'twenty': return percentage(values[0], '.20')
    if op == 'half': return percentage(values[0], '.5')
    if op == 'ss_cap': return 17610000
    if op in ('med_cap', 'niit_cap'): return 25000000
    if op == 'standard_base': return 3150000
    if op == 'standard_add':
        if values[0] not in (0, 100, 200, 300, 400): raise ValueError('Invalid count')
        return values[0] * 1600
    if op == 'medical_floor': return percentage(values[0], '.075')
    if op == 'salt_cap':
        return max(1000000, 4000000 - percentage(max(0, values[0] - 50000000), '.30'))
    if op == 'qbi_threshold':
        if not 0 <= values[0] <= 39460000: raise ValueError('Unsupported QBI path')
        return values[0]
    if op == 'se_net':
        net = percentage(values[0], '.9235')
        if net < 40000: raise ValueError('Unsupported SE path')
        return net
    if op == 'ss_tax': return percentage(min(values), '.124')
    if op == 'med_tax': return percentage(values[0], '.029')
    if op == 'extra_med': return percentage(values[0], '.009')
    if op == 'niit': return percentage(values[0], '.038')
    if op == 'tax_mfj':
        if any(v < 0 or v % 100 for v in values): raise ValueError('Whole dollars required')
        return qualified_tax(*(v // 100 for v in values))
    return None
