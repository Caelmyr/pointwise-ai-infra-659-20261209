from dataclasses import dataclass
from fractions import Fraction
from tailledger.paired_records import Report
from tailledger.assignment_space import Tail

MAX_REPORTS=256
MAX_REVISIONS=1024


class FamilyError(ValueError):
    def __init__(self,code,message):
        super().__init__(message)
        self.code=code


@dataclass(frozen=True,slots=True)
class Certificate:
    report: Report
    tail: Tail
    received_at: int
    issued_at: int|None = None
    retired_at: int|None = None

    @property
    def key(self):
        return self.report.key

    @property
    def state(self):
        if self.retired_at is not None:
            return 'retired'
        if self.issued_at is not None:
            return 'active'
        return 'pending'

    def wire(self):
        return self.tail.wire() | {'state':self.state,'received_at':self.received_at,
                                   'issued_at':self.issued_at,'retired_at':self.retired_at}


@dataclass(frozen=True,slots=True)
class Snapshot:
    revision: int
    active: tuple[str,...]
    pending: tuple[str,...]
    family_tail: int
    outcomes: int
    cap: int
    operation: str

    def wire(self):
        return {'revision':self.revision,'active':list(self.active),'pending':list(self.pending),
                'family_tail':self.family_tail,'outcomes':self.outcomes,'cap':self.cap}

    def diagnostic(self):
        return self.wire() | {'operation':self.operation,'family_fraction':str(Fraction(self.family_tail,self.outcomes))}
