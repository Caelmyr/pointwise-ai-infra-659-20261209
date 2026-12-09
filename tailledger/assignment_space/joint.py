from fractions import Fraction
from collections import Counter
from tailledger.paired_records import project,RecordError,bounded
from .tails import subset_sums


def joint_distribution(experiment,left,right):
    left_values=project(left,experiment)
    right_values=project(right,experiment)
    l_observed,r_observed=sum(left_values),sum(right_values)
    outcomes=experiment.outcomes
    paired=Counter((l_observed-2*l_sum,r_observed-2*r_sum) for l_sum,r_sum in zip(
        subset_sums(left_values),subset_sums(right_values)))
    left_total=sum(l*freq for (l,_),freq in paired.items())
    right_total=sum(r*freq for (_,r),freq in paired.items())
    cross=sum(l*r*freq for (l,r),freq in paired.items())
    covariance=Fraction(cross,outcomes)-Fraction(left_total*right_total,outcomes*outcomes)
    left_tail=right_tail=both=0
    for (l,r),freq in paired.items():
        above_left=l>=l_observed
        above_right=r>=r_observed
        left_tail+=freq*above_left
        right_tail+=freq*above_right
        both+=freq*(above_left and above_right)
    return {'left':left.key,'right':right.key,'outcomes':outcomes,'covariance':str(covariance),
            'left_tail':left_tail,'right_tail':right_tail,'intersection':both,'union':left_tail+right_tail-both,
            'frequencies':[{'left':l,'right':r,'frequency':freq} for (l,r),freq in sorted(paired.items())]}


def threshold_count(experiment,report,threshold):
    threshold=bounded(threshold,-10**13,10**13,'statistic threshold')
    values=project(report,experiment)
    observed=sum(values)
    above=equal=below=0
    for total in subset_sums(values):
        statistic=observed-2*total
        if statistic>threshold:
            above+=1
        elif statistic==threshold:
            equal+=1
        else:
            below+=1
    return {'id':report.key,'threshold':threshold,'above':above,'equal':equal,'below':below,
            'at_least':above+equal,'outcomes':experiment.outcomes}
