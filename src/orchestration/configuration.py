"""Strict versioned configuration; paths relative to repository root, secrets external."""
import json
from pathlib import Path
from dataclasses import dataclass, asdict

ROOT=Path(__file__).resolve().parents[2]
DEFAULTS={"e2_package":"data/interim/e2/handoff_v4","taxonomy":"taxonomy_provisional.json",
          "ewr":"data/calibrated/ewr_production.json","fleet":"config/fleet_survival_sources.json",
          "finance":"config/recall_finance_references.json","catalog":None,
          "output":"data/e3_runs","loader":"baseline"}
VERSION="e3-pipeline-1"

class ConfigurationError(ValueError):
    """Safe static error; never include supplied values."""
    def __init__(self, code, message):
        self.code=code
        super().__init__(message)

def unique_object(pairs):
    result={}
    for k,v in pairs:
        if k in result:
            raise ConfigurationError("E3-CONFIG-003","Duplicate JSON key")
        result[k]=v
    return result

@dataclass(frozen=True)
class PipelineConfig:
    e2_package: str
    taxonomy: str
    ewr: str
    fleet: str
    finance: str
    catalog: str | None
    output: str
    loader: str

    def arguments(self):
        return asdict(self)

def load_config(path=None, *, overrides=None, root=ROOT):
    root=Path(root).resolve()
    values=dict(DEFAULTS)
    if path is not None:
        try:
            p=Path(path)
            if not p.is_absolute(): p=root/p
            obj=json.loads(p.read_text(encoding="utf-8"),object_pairs_hook=unique_object)
        except ConfigurationError:
            raise
        except (OSError,ValueError,TypeError):
            raise ConfigurationError("E3-CONFIG-003","Cannot read valid configuration JSON") from None
        if not isinstance(obj,dict) or obj.get("version")!=VERSION:
            raise ConfigurationError("E3-CONFIG-003","Unsupported configuration version")
        if set(obj)-({"version"}|set(DEFAULTS)):
            raise ConfigurationError("E3-CONFIG-003","Unknown configuration key; secrets and execution flags forbidden")
        values.update({k:v for k,v in obj.items() if k!="version"})
    if overrides is not None:
        if set(overrides)-set(DEFAULTS):
            raise ConfigurationError("E3-CONFIG-003","Unknown override")
        values.update(overrides)
    if values["loader"] not in ("baseline","optimized"):
        raise ConfigurationError("E3-CONFIG-003","Invalid loader")
    for key in set(DEFAULTS)-{"loader"}:
        v=values[key]
        if key=="catalog" and v is None: continue
        if not isinstance(v,str) or not v.strip() or any(ord(c)<32 for c in v):
            raise ConfigurationError("E3-CONFIG-003","Invalid path value")
        if "://" in v:
            raise ConfigurationError("E3-CONFIG-003","Only local filesystem paths allowed")
        p=Path(v)
        # Preserve symlink checks in preflight (do not resolve input symlinks).
        values[key]=str(p if p.is_absolute() else root/p)
    return PipelineConfig(**values)
