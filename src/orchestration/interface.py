"""E1-facing interface v1. No Prefect dependency; exceptions fail tasks."""
import os
from src.orchestration.configuration import load_config, ConfigurationError, VERSION
from src.orchestration import e3_pipeline

INTERFACE_VERSION="e1-e3-1"

class PipelineError(RuntimeError):
    def __init__(self, code, stage, message, *, retryable=False):
        self.code=code
        self.stage=stage
        self.retryable=retryable
        super().__init__(message)

    def as_dict(self):
        return {"status":"failed","interface_version":INTERFACE_VERSION,
                "error_code":self.code,"stage":self.stage,
                "message":str(self),"retryable":self.retryable}

def run_pipeline(config_path=None, *, overrides=None, execute_writes=False):
    """Validated config, explicit write consent, DSN only from environment."""
    try:
        config=load_config(config_path,overrides=overrides)
    except ConfigurationError as exc:
        raise PipelineError(exc.code,"configuration",str(exc)) from None
    if type(execute_writes) is not bool:
        raise PipelineError("E3-CONFIG-003","configuration","Explicit boolean authorization required")
    dsn=os.getenv("E3_REPRO_POSTGRES_DSN") if execute_writes else None
    if execute_writes:
        if not dsn:
            raise PipelineError("E3-CONFIG-001","configuration","E3_REPRO_POSTGRES_DSN is missing")
        try:
            e3_pipeline.validate_dsn(dsn)
        except Exception:
            raise PipelineError("E3-CONFIG-002","configuration","Only local sig_toyota_repro is authorized") from None
    try:
        result=e3_pipeline.execute(dsn=dsn,execute_writes=execute_writes,**config.arguments())
    except e3_pipeline.StageError as exc:
        raise PipelineError(exc.code,exc.stage,exc.message,retryable=False) from None
    except Exception:
        raise PipelineError("E3-RUN-001","execution","Unexpected execution failure; inspect local environment") from None
    return {**result,"interface_version":INTERFACE_VERSION,"configuration_version":VERSION}
