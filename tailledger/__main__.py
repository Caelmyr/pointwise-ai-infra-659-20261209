import argparse
import json
import sys
from .console import Console

MAX_LINE=65536


def constant(name):
    raise ValueError(f'unsupported JSON constant {name}')


def pairs(items):
    result={}
    for name,value in items:
        if name in result:
            raise ValueError(f'duplicate field {name}')
        result[name]=value
    return result


def reply(console,line):
    try:
        request=json.loads(line.decode('utf-8'),object_pairs_hook=pairs,parse_constant=constant)
    except UnicodeDecodeError:
        return console.failure('invalid_encoding','requests use UTF-8')
    except (ValueError,RecursionError) as exc:
        return console.failure('invalid_json',str(exc))
    return console.run(request)


def stream(source,destination):
    console=Console()
    while True:
        line=source.readline(MAX_LINE+1)
        if not line:
            return 0
        if len(line)>MAX_LINE:
            while line and not line.endswith(b'\n'):
                line=source.readline(MAX_LINE+1)
            response=console.failure('line_limit','input line too large')
        else:
            response=reply(console,line)
        destination.write(json.dumps(response,separators=(',',':'),sort_keys=True)+'\n')
        destination.flush()


def main():
    parser=argparse.ArgumentParser(description='Exact paired experimental tail certification ledger')
    parser.add_argument('--version',action='version',version='1.0')
    parser.parse_args()
    return stream(sys.stdin.buffer,sys.stdout)


if __name__=='__main__':
    raise SystemExit(main())
