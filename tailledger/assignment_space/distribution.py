from collections import Counter
from fractions import Fraction
from tailledger.paired_records import project,bounded,RecordError
from .tails import subset_sums,estimate

MAX_PAGE=128


def distribution(experiment,report):
    values=project(report,experiment)
    observed=sum(values)
    counts=Counter(observed-2*total for total in subset_sums(values))
    outcomes=experiment.outcomes
    rows=[]
    running=0
    for value,count in sorted(counts.items()):
        running+=count
        rows.append({'statistic':value,'frequency':count,'cumulative':running})
    expected=Fraction(sum(value*count for value,count in counts.items()),outcomes)
    second=Fraction(sum(value*value*count for value,count in counts.items()),outcomes)
    return {'id':report.key,'observed':observed,'outcomes':outcomes,'mean':str(expected),
            'variance':str(second-expected*expected),'minimum':min(counts),'maximum':max(counts),
            'frequencies':rows}


def assignments(experiment,report,indices):
    if not isinstance(indices,list) or not 1<=len(indices)<=MAX_PAGE:
        raise RecordError('invalid_record',f'expected 1 through {MAX_PAGE} assignment indices')
    values=project(report,experiment)
    observed=sum(values)
    results=[]
    for raw in indices:
        index=bounded(raw,0,experiment.outcomes-1,'assignment index')
        flipped=[subject for position,subject in enumerate(experiment.subjects) if index&(1<<position)]
        total=observed-2*sum(value for position,value in enumerate(values) if index&(1<<position))
        results.append({'index':index,'negated':flipped,'statistic':total,'tail':total>=observed})
    return {'id':report.key,'observed':observed,'assignments':results}


def percentile(experiment,report,percent):
    percentile_value=bounded(percent,0,100,'percentile')
    observed=report.observed
    values=sorted(observed-2*total for total in subset_sums(project(report,experiment)))
    position=max(0,(percentile_value*len(values)+99)//100-1)
    return {'id':report.key,'percentile':percent,'rank':position,'statistic':values[position],'outcomes':len(values)}
