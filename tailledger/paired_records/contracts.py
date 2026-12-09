from dataclasses import dataclass
import re

MAX_SUBJECTS=10
MAX_DIFFERENCE=10**12
MAX_MEASUREMENT=MAX_DIFFERENCE
NAME=re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]{0,47}')


class RecordError(ValueError):
    def __init__(self,code,message):
        super().__init__(message)
        self.code=code


def named(value):
    if not isinstance(value,str) or not NAME.fullmatch(value):
        raise RecordError('invalid_record','invalid subject or report ID')
    return value


def bounded(value,lo,hi,field):
    if type(value) is not int or not lo<=value<=hi:
        raise RecordError('invalid_record',f'{field} must be an integer in [{lo}, {hi}]')
    return value


def record(value,keys):
    if not isinstance(value,dict) or value.keys()!=set(keys):
        raise RecordError('invalid_record',f'expected fields {", ".join(keys)}')
    return value


@dataclass(frozen=True,slots=True)
class Experiment:
    subjects: tuple[str,...]
    cap: int

    @classmethod
    def decode(cls,subjects,cap):
        if not isinstance(subjects,list) or not 1<=len(subjects)<=MAX_SUBJECTS:
            raise RecordError('invalid_record',f'experiment needs 1 through {MAX_SUBJECTS} subjects')
        names=tuple(map(named,subjects))
        if len(set(names))!=len(names):
            raise RecordError('duplicate_subject','subject IDs must be distinct')
        return cls(names,bounded(cap,0,1<<len(names),'cap'))

    @property
    def outcomes(self):
        return 1<<len(self.subjects)

    def export(self):
        return {'subjects':list(self.subjects),'outcomes':self.outcomes,'cap':self.cap}


@dataclass(frozen=True,slots=True)
class Difference:
    subject: str
    difference: int

    @classmethod
    def decode(cls,raw):
        source=record(raw,('subject','difference'))
        return cls(named(source['subject']),bounded(source['difference'],-MAX_DIFFERENCE,MAX_DIFFERENCE,'difference'))

    def export(self):
        return {'subject':self.subject,'difference':self.difference}


@dataclass(frozen=True,slots=True)
class Report:
    key: str
    differences: tuple[Difference,...]

    @classmethod
    def decode(cls,raw,experiment):
        source=record(raw,('id','differences'))
        key=named(source['id'])
        rows=source['differences']
        if not isinstance(rows,list) or len(rows)>len(experiment.subjects):
            raise RecordError('invalid_record','a report can contain at most one difference per subject')
        differences=tuple(map(Difference.decode,rows))
        names=[row.subject for row in differences]
        if len(set(names))!=len(names):
            raise RecordError('duplicate_subject','a report repeats a subject')
        if set(names)-set(experiment.subjects):
            raise RecordError('unknown_subject','report names a subject outside its experiment')
        return cls(key,differences)

    def wire(self):
        return {'id':self.key,'differences':[entry.export() for entry in self.differences]}

    def by_subject(self):
        return {entry.subject:entry.difference for entry in self.differences}

    @property
    def observed(self):
        return sum(entry.difference for entry in self.differences)
