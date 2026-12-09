from dataclasses import dataclass
from fractions import Fraction
from tailledger.paired_records import Experiment,Report,project


@dataclass(frozen=True,slots=True)
class Tail:
    key: str
    observed: int
    bits: int
    dimensions: int

    @property
    def outcomes(self):
        return 1<<self.dimensions

    @property
    def count(self):
        return self.bits.bit_count()

    def contains(self,index):
        return bool(self.bits&(1<<index))

    def wire(self):
        return {'id':self.key,'observed':self.observed,'marginal_tail':self.count,
                'outcomes':self.outcomes,'tail_fraction':str(Fraction(self.count,self.outcomes))}


def subset_sums(values):
    sums=[0]
    for value in values:
        sums.extend(value+total for total in sums[:])
    return sums


def estimate(experiment,report):
    values=project(report,experiment)
    bits=0
    for index,total in enumerate(subset_sums(values)):
        if total<=0:
            bits |= 1<<index
    return Tail(report.key,sum(values),bits,len(experiment.subjects))


def mask_union(tails):
    bits=0
    for tail in tails:
        bits |= tail.bits
    return bits


def compare(left,right):
    if left.dimensions!=right.dimensions:
        raise ValueError('tail assignments have different sizes')
    intersection=(left.bits & right.bits).bit_count()
    union=(left.bits | right.bits).bit_count()
    return {'left':left.wire(),'right':right.wire(),'intersection':intersection,'union':union,
            'left_only':left.count-intersection,'right_only':right.count-intersection,
            'joint_fraction':str(Fraction(union,left.outcomes))}
