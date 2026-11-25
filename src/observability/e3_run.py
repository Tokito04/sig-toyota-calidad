"""Local run evidence: aggregate events only; do not log exception messages or DSNs."""
from contextlib import contextmanager
from datetime import datetime,timezone
from pathlib import Path
from time import perf_counter
from uuid import uuid4
import json

class Run:
    def __init__(self,folder,loader):
        self.id=uuid4().hex
        self.folder=Path(folder)/self.id
        self.folder.mkdir(parents=True)
        self.loader=loader
        self.event("run_started")
    def event(self,name,**fields):
        item={"run_id":self.id,"utc":datetime.now(timezone.utc).isoformat(),"loader":self.loader,"event":name,**fields}
        with (self.folder/"events.jsonl").open("a",encoding="utf-8") as f:
            f.write(json.dumps(item,ensure_ascii=False)+"\n")
    def report(self,name,data):
        path=self.folder/(name+".json")
        temp=path.with_suffix(".tmp")
        temp.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
        temp.replace(path)
    @contextmanager
    def stage(self,name):
        start=perf_counter()
        self.event("stage_started",stage=name)
        try:
            yield
        except Exception as e:
            self.event("stage_failed",stage=name,error_type=type(e).__name__,seconds=round(perf_counter()-start,6))
            raise
        else:
            self.event("stage_finished",stage=name,seconds=round(perf_counter()-start,6))
