from dataclasses import replace
from tailledger.assignment_space import estimate,mask_union
from .models import Certificate,FamilyError,Snapshot,MAX_REPORTS,MAX_REVISIONS
from .policy import can_claim,select


class Ledger:
    def __init__(self,experiment):
        self.experiment=experiment
        self.active={}
        self.pending={}
        self.retired={}
        self._history=[]
        self.commit('open')

    @property
    def revision(self):
        return len(self._history)-1

    @property
    def head(self):
        return self._history[-1]

    def ensure_capacity(self,additional=0):
        if len(self._history)>=MAX_REVISIONS:
            raise FamilyError('history_full','open a new experiment before publishing another revision')
        if len(self.active)+len(self.pending)+len(self.retired)+additional>MAX_REPORTS:
            raise FamilyError('report_limit','open a new experiment before more reports enter')

    def family_mask(self):
        return mask_union(entry.tail for entry in self.active.values())

    def commit(self,operation):
        state=Snapshot(len(self._history),tuple(sorted(self.active)),tuple(sorted(self.pending)),
                       self.family_mask().bit_count(),self.experiment.outcomes,self.experiment.cap,operation)
        self._history.append(state)
        return state.wire()

    def offer(self,reports):
        self.ensure_capacity(len(reports))
        if len(reports)!=2 or reports[0].key==reports[1].key:
            raise FamilyError('duplicate_report','two distinct reports required')
        names=set(self.active)|set(self.pending)|set(self.retired)
        if any(report.key in names for report in reports):
            raise FamilyError('duplicate_report','report has already entered this experiment')
        generation=self.revision+1
        # All exact integer tail statistics and the joint-cap decision are
        # derived before any collection changes, so a failure leaves no
        # partial family state.
        entries=tuple(Certificate(report,estimate(self.experiment,report),generation) for report in reports)
        chosen=select(self.experiment,tuple(self.active.values()),entries)
        keys={entry.key for entry in chosen}
        for entry in entries:
            if entry.key in keys:
                self.active[entry.key]=replace(entry,issued_at=generation)
            else:
                self.pending[entry.key]=entry
        return self.commit('offer')

    def claim(self,key):
        if key not in self.pending:
            raise FamilyError('not_pending','report is not awaiting issuance')
        self.ensure_capacity()
        entry=self.pending[key]
        if not can_claim(self.experiment,tuple(self.active.values()),entry):
            raise FamilyError('family_budget','report does not fit the current certification family')
        self.active[key]=replace(entry,issued_at=self.revision+1)
        del self.pending[key]
        return self.commit('claim')

    def retire(self,key):
        if key not in self.active:
            raise FamilyError('not_active','report is not active')
        self.ensure_capacity()
        self.retired[key]=replace(self.active.pop(key),retired_at=self.revision+1)
        return self.commit('retire')

    def read(self,key):
        entry=self.active.get(key)
        if entry is None:
            raise FamilyError('not_active','report is not active')
        family=self.family_mask().bit_count()
        return {'revision':self.revision,'id':key,'observed':entry.tail.observed,'marginal_tail':entry.tail.count,
                'family_tail':family,'outcomes':self.experiment.outcomes,'within_cap':family<=self.experiment.cap}

    def get(self,key):
        for collection in (self.active,self.pending,self.retired):
            if key in collection:
                return collection[key]
        raise FamilyError('unknown_report','report has not entered this experiment')

    def history(self,after,limit):
        if type(after) is not int or not -1<=after<=self.revision:
            raise FamilyError('unknown_revision','invalid history cursor')
        if type(limit) is not int or not 1<=limit<=128:
            raise FamilyError('invalid_request','history limit must be between 1 and 128')
        end=min(after+1+limit,len(self._history))
        return {'revision':self.revision,'entries':[state.diagnostic() for state in self._history[after+1:end]],
                'next_after':end-1 if end<len(self._history) else None}
