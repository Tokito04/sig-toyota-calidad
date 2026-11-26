"""CLI for isolated E3 reproduction; offline preflight by default."""
import argparse
import json
import sys
from src.orchestration.interface import run_pipeline, PipelineError

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config",help="Versioned JSON configuration; paths relative to repo root")
    for name in ("e2-package","taxonomy","ewr","fleet","finance","catalog","output"):
        p.add_argument("--"+name,default=argparse.SUPPRESS)
    p.add_argument("--loader",choices=("baseline","optimized"),default=argparse.SUPPRESS)
    p.add_argument("--target",choices=("supabase","local"),default="supabase")
    p.add_argument("--quiet",action="store_true",help="Suppress stage progress on stderr")
    p.add_argument("--execute",action="store_true",help="Authorize writes to selected isolated target")
    a=vars(p.parse_args())
    config=a.pop("config")
    execute=a.pop("execute")
    target=a.pop("target")
    quiet=a.pop("quiet")
    def progress(stage,event,seconds):
        print(f"[E3] {stage}: {event} ({seconds:.2f}s)",file=sys.stderr,flush=True)
    try:
        result=run_pipeline(config,overrides=a,execute_writes=execute,target=target,progress=None if quiet else progress)
    except KeyboardInterrupt:
        print(json.dumps({"status":"cancelled"}),file=sys.stderr)
        return 130
    except PipelineError as exc:
        print(json.dumps(exc.as_dict(),ensure_ascii=False),file=sys.stderr)
        return 1
    print(json.dumps(result,indent=2,ensure_ascii=False))
    return 0

if __name__=="__main__":
    raise SystemExit(main())
