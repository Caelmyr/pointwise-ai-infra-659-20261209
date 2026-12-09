from fractions import Fraction
from tailledger.paired_records import named
from .models import FamilyError


def audit(ledger,after=-1,limit=128):
    if type(after) is not int or not -1<=after<ledger.experiment.outcomes:
        raise FamilyError('invalid_request','assignment cursor outside the experiment')
    if type(limit) is not int or not 1<=limit<=128:
        raise FamilyError('invalid_request','audit limit must be between 1 and 128')
    union=0
    shared=0
    active=tuple(ledger.active.values())
    for entry in active:
        shared |= union & entry.tail.bits
        union |= entry.tail.bits
    cover=union.bit_count()
    shared_count=shared.bit_count()
    assignments=[]
    cursor=None
    for index in range(after+1,ledger.experiment.outcomes):
        if not union&(1<<index):
            continue
        if len(assignments)==limit:
            cursor=assignments[-1]['index']
            break
        owners=sorted(entry.key for entry in active if entry.tail.contains(index))
        assignments.append({'index':index,'reports':owners})
    return {'revision':ledger.revision,'covered':cover,'exclusive':cover-shared_count,'shared':shared_count,
            'outcomes':ledger.experiment.outcomes,'within_cap':cover<=ledger.experiment.cap,
            'family_fraction':str(Fraction(cover,ledger.experiment.outcomes)),'assignments':assignments,
            'next_after':cursor}

def lookup(ledger,names):
    if not isinstance(names,list) or not 1<=len(names)<=128:
        raise FamilyError('invalid_request','expected one through 128 report IDs')
    keys=[named(key) for key in names]
    if len(set(keys))!=len(keys):
        raise FamilyError('duplicate_report','lookup IDs must be distinct')
    results=[]
    for key in keys:
        try:
            record=ledger.get(key).wire()
        except FamilyError as error:
            if error.code!='unknown_report':
                raise
            record={'id':key,'state':'unknown'}
        results.append(record)
    return {'revision':ledger.revision,'reports':results}


def retirement_effect(ledger,name):
    if name not in ledger.active:
        raise FamilyError('not_active','report is not active')
    report=ledger.active[name]
    remaining=0
    for key,entry in ledger.active.items():
        if key!=name:
            remaining |= entry.tail.bits
    old=ledger.family_mask().bit_count()
    new=remaining.bit_count()
    return {'revision':ledger.revision,'id':name,'marginal_tail':report.tail.count,
            'family_before':old,'family_after':new,'freed_outcomes':old-new,
            'retained_overlap':(report.tail.bits&remaining).bit_count(),
            'remaining_cap':ledger.experiment.cap-new}
