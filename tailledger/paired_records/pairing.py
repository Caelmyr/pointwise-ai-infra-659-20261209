from dataclasses import dataclass
from .contracts import Difference,Experiment,Report,RecordError,MAX_MEASUREMENT,MAX_DIFFERENCE,bounded,named,record


def project(report,experiment):
    # Align every term to the registered subject names: row order in the
    # report is irrelevant, and a missing subject contributes a zero term.
    named=report.by_subject()
    return tuple(named.get(subject,0) for subject in experiment.subjects)


def pair(raw,experiment):
    if not isinstance(raw,list) or len(raw)!=2:
        raise RecordError('invalid_record','an offer requires exactly two reports')
    first,second=(Report.decode(item,experiment) for item in raw)
    if first.key==second.key:
        raise RecordError('duplicate_report','the two report IDs must be distinct')
    return first,second


@dataclass(frozen=True,slots=True)
class Measurement:
    subject: str
    value: int

    @classmethod
    def decode(cls,item):
        row=record(item,('subject','value'))
        return cls(named(row['subject']),bounded(row['value'],-MAX_MEASUREMENT,MAX_MEASUREMENT,'value'))


def sample_map(rows,experiment):
    if not isinstance(rows,list) or len(rows)>len(experiment.subjects):
        raise RecordError('invalid_record','measurement list exceeds registered subjects')
    indexed={}
    for item in rows:
        observation=Measurement.decode(item)
        if observation.subject not in experiment.subjects:
            raise RecordError('unknown_subject','measurement subject is not registered')
        if observation.subject in indexed:
            raise RecordError('duplicate_subject','measurement repeats a subject')
        indexed[observation.subject]=observation.value
    return indexed


def prepare(experiment,key,before,after):
    first=sample_map(before,experiment)
    second=sample_map(after,experiment)
    if first.keys()!=second.keys():
        raise RecordError('unpaired_measurement','every measured subject needs both observations')
    rows=[]
    for subject in experiment.subjects:
        if subject not in first:
            continue
        delta=bounded(second[subject]-first[subject],-MAX_DIFFERENCE,MAX_DIFFERENCE,'paired difference')
        rows.append(Difference(subject,delta))
    report=Report(named(key),tuple(rows))
    return report.wire() | {'observed':report.observed,'paired_count':len(rows)}


def describe(experiment,report):
    values=report.by_subject()
    magnitude=sum(abs(value) for value in values.values())
    return {'id':report.key,'subjects':len(experiment.subjects),'supplied':len(values),
            'nonzero':sum(value!=0 for value in values.values()),'observed':report.observed,
            'sum_absolute':magnitude,'missing':[subject for subject in experiment.subjects if subject not in values],
            'paired_rows':[{'subject':subject,'difference':values.get(subject,0)} for subject in experiment.subjects]}
