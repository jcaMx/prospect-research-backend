from ..state import ProspectState

def finalize_decision(state: ProspectState) -> ProspectState:
    score = state.confidence_score or 0.0
    if state.enough_information is None:
        state.enough_information = score >= 0.7

    if state.enough_information:
        state.decision_reason = state.decision_reason or "Sufficient public information found."
    else:
        state.decision_reason = state.decision_reason or "Not enough reliable information."

    return state
