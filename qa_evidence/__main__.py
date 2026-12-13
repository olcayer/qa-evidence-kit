import argparse
import json
import sys
from pathlib import Path
from .core import load, summarize
from .ai import advise

def main(argv=None):
    p=argparse.ArgumentParser(description='Analyze test evidence locally')
    p.add_argument('report'); p.add_argument('--format',required=True,choices=['junit','playwright'])
    p.add_argument('--output'); p.add_argument('--ai',action='store_true'); p.add_argument('--fail-on-failure',action='store_true')
    a=p.parse_args(argv)
    try:
        summary=summarize(load(a.report,a.format))
        if a.ai:
            try: summary['ai_advice_unverified']=advise(summary)
            except Exception: summary['ai_warning']='AI request failed; local evidence remains available.'
        result=json.dumps(summary,indent=2,ensure_ascii=True)+'\n'
        if a.output: Path(a.output).write_text(result,encoding='utf-8')
        else: print(result,end='')
        return 1 if a.fail_on_failure and any(summary['statuses'].get(s,0) for s in ('failed','unknown')) else 0
    except (ValueError,OSError,TypeError,KeyError,AttributeError,RecursionError) as exc:
        print('Unable to process report: '+type(exc).__name__,file=sys.stderr); return 2
    except Exception as exc:
        print('Unable to process report: '+type(exc).__name__,file=sys.stderr); return 2

if __name__=='__main__': sys.exit(main())
