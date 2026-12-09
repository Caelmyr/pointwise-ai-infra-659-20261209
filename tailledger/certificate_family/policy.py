from tailledger.assignment_space import mask_union


def combined(active,items):
    """Exact union of assignment bits for active certificates plus items."""
    return mask_union(entry.tail for entry in (*active,*items))


def fits(experiment,mask):
    """A family mask is admissible only within the declared assignment cap."""
    return mask.bit_count()<=experiment.cap


def select(experiment,active,items):
    """Stable offer selection over exact integer assignment masks.

    ``items`` keeps the submission order of the two offered reports. When both
    reports together with every active report stay inside the cap, both are
    returned. Otherwise the earliest submitted report that can still be issued
    alone is returned and the remaining report is left pending.
    """
    base=mask_union(entry.tail for entry in active)
    if fits(experiment,combined(active,items)):
        return tuple(items)
    chosen=[]
    for entry in items:
        if fits(experiment,base | mask_union(item.tail for item in chosen) | entry.tail.bits):
            chosen.append(entry)
    return tuple(chosen)


def can_claim(experiment,active,entry):
    """A pending report is re-judged against all currently active reports."""
    base=mask_union(report.tail for report in active)
    return fits(experiment,base | entry.tail.bits)
