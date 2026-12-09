from .paired_records import Experiment,Report,RecordError,named,pair,prepare,describe,merge
from .assignment_space import estimate,compare,distribution,assignments,percentile,joint_distribution,threshold_count
from .certificate_family import Ledger,FamilyError,audit,lookup,retirement_effect


def request_fields(raw,required=(),optional=()):
    expected={'op',*required}
    if not raw.keys()>=expected or raw.keys()-(expected|set(optional)):
        raise FamilyError('invalid_request',f'expected fields {", ".join(["op",*required])}')
    return raw


class Console:
    def __init__(self):
        self.ledger=None
        self.operations={'offer':self.offer,'claim':self.claim,'retire':self.retire,'read':self.read,
                         'inspect':self.inspect,'status':self.status,'history':self.history,'audit':self.audit,
                         'lookup':self.lookup,'prepare':self.prepare,'describe':self.describe,'estimate':self.estimate,
                         'compare':self.compare,'distribution':self.distribution,'assignments':self.assignments,
                         'percentile':self.percentile,'experiment':self.experiment,'close':self.close,
                         'merge':self.merge,'joint_distribution':self.joint_distribution,
                         'threshold_count':self.threshold_count,'retirement_effect':self.retirement_effect,
                         'source':self.source}

    def failure(self,code,message):
        result={'error':code,'message':message}
        if self.ledger is not None:
            result.update(self.ledger.head.wire())
        return result

    def run(self,request):
        try:
            if not isinstance(request,dict) or not isinstance(request.get('op'),str):
                raise FamilyError('invalid_request','expected an object with operation name')
            if request['op']=='open':
                return self.open(request)
            operation=self.operations.get(request['op'])
            if operation is None:
                raise FamilyError('unknown_operation','operation is not supported')
            if self.ledger is None:
                raise FamilyError('no_experiment','open an experiment first')
            return operation(request)
        except (RecordError,FamilyError) as error:
            return self.failure(error.code,str(error))

    def open(self,request):
        r=request_fields(request,('subjects','cap'))
        model=Experiment.decode(r['subjects'],r['cap'])
        self.ledger=Ledger(model)
        return self.ledger.head.wire()

    def offer(self,request):
        r=request_fields(request,('reports',))
        return self.ledger.offer(pair(r['reports'],self.ledger.experiment))

    def claim(self,request):
        r=request_fields(request,('id',))
        return self.ledger.claim(named(r['id']))

    def retire(self,request):
        r=request_fields(request,('id',))
        return self.ledger.retire(named(r['id']))

    def read(self,request):
        r=request_fields(request,('id',))
        return self.ledger.read(named(r['id']))

    def inspect(self,request):
        request_fields(request)
        return self.ledger.head.wire()

    def status(self,request):
        r=request_fields(request,('id',))
        return self.ledger.get(named(r['id'])).wire()

    def history(self,request):
        r=request_fields(request,(),('after','limit'))
        return self.ledger.history(r.get('after',-1),r.get('limit',20))

    def audit(self,request):
        source=request_fields(request,(),('after','limit'))
        return audit(self.ledger,source.get('after',-1),source.get('limit',128))

    def lookup(self,request):
        r=request_fields(request,('ids',))
        return lookup(self.ledger,r['ids'])

    def prepare(self,request):
        r=request_fields(request,('id','before','after'))
        return prepare(self.ledger.experiment,r['id'],r['before'],r['after'])

    def describe(self,request):
        r=request_fields(request,('report',))
        return describe(self.ledger.experiment,Report.decode(r['report'],self.ledger.experiment))

    def estimate(self,request):
        r=request_fields(request,('report',))
        return estimate(self.ledger.experiment,Report.decode(r['report'],self.ledger.experiment)).wire()

    def compare(self,request):
        r=request_fields(request,('reports',))
        first,second=pair(r['reports'],self.ledger.experiment)
        return compare(estimate(self.ledger.experiment,first),estimate(self.ledger.experiment,second))

    def distribution(self,request):
        r=request_fields(request,('report',))
        return distribution(self.ledger.experiment,Report.decode(r['report'],self.ledger.experiment))

    def assignments(self,request):
        r=request_fields(request,('report','indices'))
        return assignments(self.ledger.experiment,Report.decode(r['report'],self.ledger.experiment),r['indices'])

    def percentile(self,request):
        r=request_fields(request,('report','percentile'))
        return percentile(self.ledger.experiment,Report.decode(r['report'],self.ledger.experiment),r['percentile'])

    def experiment(self,request):
        request_fields(request)
        return self.ledger.experiment.export() | {'revision':self.ledger.revision}

    def close(self,request):
        request_fields(request)
        result=self.ledger.head.wire()|{'state':'closed','retired':sorted(self.ledger.retired)}
        self.ledger=None
        return result

    def merge(self,request):
        source=request_fields(request,('id','parts'))
        return merge(self.ledger.experiment,source['id'],source['parts'])

    def joint_distribution(self,request):
        source=request_fields(request,('reports',))
        first,second=pair(source['reports'],self.ledger.experiment)
        return joint_distribution(self.ledger.experiment,first,second)

    def threshold_count(self,request):
        source=request_fields(request,('report','threshold'))
        report=Report.decode(source['report'],self.ledger.experiment)
        return threshold_count(self.ledger.experiment,report,source['threshold'])

    def retirement_effect(self,request):
        source=request_fields(request,('id',))
        return retirement_effect(self.ledger,named(source['id']))

    def source(self,request):
        source=request_fields(request,('id',))
        entry=self.ledger.get(named(source['id']))
        return {'revision':self.ledger.revision,'report':entry.report.wire(),
                'receipt':entry.wire()}
