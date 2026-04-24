from .state import ProspectState



def initialize_state(state: ProspectState) -> ProspectState:
    # Normalize inputs (very light for now)
    state.name = state.name.strip()
    state.title = state.title.strip()
    state.company = state.company.strip()

    return state
