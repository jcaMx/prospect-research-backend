from ..state import ProspectState


def route_after_evaluation(state: ProspectState) -> str:
    if state.enough_information:
        return "finalize"
    
    if state.retry_count < state.max_retries:
        # Decide which retry path
        if state.retry_count == 0:
            state.next_query_type = "general"
        elif state.retry_count == 1:
            state.next_query_type = "linkedin"
        else:
            state.next_query_type = "company_site"
        return "retry"
    
    return "end"
