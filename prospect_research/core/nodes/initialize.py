from ..state import ProspectState



def initialize_state(state: ProspectState) -> ProspectState:
    # Support both current schema (prospect_info.*) and legacy flat schema.
    prospect = getattr(state, "prospect_info", None)
    if prospect is not None:
        if isinstance(prospect, dict):
            if "name" in prospect and isinstance(prospect["name"], str):
                prospect["name"] = prospect["name"].strip()
            if "title" in prospect and isinstance(prospect["title"], str):
                prospect["title"] = prospect["title"].strip()
            if "company" in prospect and isinstance(prospect["company"], str):
                prospect["company"] = prospect["company"].strip()
        else:
            if hasattr(prospect, "name") and isinstance(prospect.name, str):
                prospect.name = prospect.name.strip()
            if hasattr(prospect, "title") and isinstance(prospect.title, str):
                prospect.title = prospect.title.strip()
            if hasattr(prospect, "company") and isinstance(prospect.company, str):
                prospect.company = prospect.company.strip()

    if hasattr(state, "name") and isinstance(state.name, str):
        state.name = state.name.strip()
    if hasattr(state, "title") and isinstance(state.title, str):
        state.title = state.title.strip()
    if hasattr(state, "company") and isinstance(state.company, str):
        state.company = state.company.strip()

    return state
