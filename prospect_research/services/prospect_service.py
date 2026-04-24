from ..api.schemas import ProspectRequest
from ..core.state import ProspectState
from .pipeline_service import run_pipeline


def run_prospect(payload: ProspectRequest) -> ProspectState:
    final_state, _ = run_pipeline(payload, save_output=False)
    return final_state


def run_prospect_with_output(payload: ProspectRequest):
    return run_pipeline(payload, save_output=True)
