"""Validate E2 manifest against aggregate counts; never persist source errors."""
import json
from pathlib import Path
from src.quality.e3_quality import inspect_input

def check_handoff(path,manifest_path,taxonomy):
    quality=inspect_input(path,taxonomy)
    m=json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    issues=[]
    if m.get("narratives_included_provisionally") is not False: issues.append("narratives_not_disabled")
    if m.get("errors") != []: issues.append("source_errors_or_unknown")
    if m.get("clean_records")!=quality["input"]: issues.append("count_mismatch")
    expected=m.get("unique_records_per_kind")
    if not isinstance(expected,dict) or any(expected.get(k,0)!=quality[k] for k in ("complaints","recalls")):
        issues.append("type_count_mismatch")
    if not quality["complaints"] or not quality["recalls"]: issues.append("missing_record_type")
    if quality["duplicates"]: issues.append("duplicate_input")
    return {"quality":quality,"issues":issues,"blocked":bool(issues or quality["blocked"])}
