from tailledger.assignment_space import mask_union


def combined(active,items):
    return mask_union(entry.tail for entry in (*active,*items))


def eligible(experiment,active,items):
    return all(entry.tail.count<=experiment.cap for entry in items)


def select(experiment,active,items):
    return tuple(entry for entry in items if eligible(experiment,active,(entry,)))


def can_claim(experiment,active,entry):
    return entry.tail.count<=experiment.cap
