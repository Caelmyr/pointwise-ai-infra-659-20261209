from dataclasses import dataclass
from .contracts import RecordError,Report,named,record


@dataclass(frozen=True,slots=True)
class Partition:
    source: str
    observations: Report

    @classmethod
    def decode(cls,raw,experiment,key):
        item=record(raw,('source','differences'))
        name=named(item['source'])
        return cls(name,Report.decode({'id':key,'differences':item['differences']},experiment))


def merge(experiment,key,raw):
    key=named(key)
    if not isinstance(raw,list) or not 1<=len(raw)<=len(experiment.subjects):
        raise RecordError('invalid_record','partition list must fit registered subjects')
    parts=[Partition.decode(item,experiment,key) for item in raw]
    sources=set()
    seen=set()
    merged=[]
    summary=[]
    for part in parts:
        if part.source in sources:
            raise RecordError('duplicate_source','partition source appears twice')
        sources.add(part.source)
        current={entry.subject for entry in part.observations.differences}
        if seen&current:
            raise RecordError('duplicate_subject','sample partitions are not disjoint')
        seen.update(current)
        merged.extend(part.observations.differences)
        summary.append({'source':part.source,'subjects':len(current),'observed':part.observations.observed})
    report=Report(key,tuple(merged))
    return {'report':report.wire(),'source_stats':summary,'observed':report.observed,
            'missing':[subject for subject in experiment.subjects if subject not in seen]}
