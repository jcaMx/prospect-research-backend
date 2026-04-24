
from langgraph.graph import StateGraph

from .state import ProspectState, validate_state_schema
from .nodes.initialize import initialize_state
from .nodes.gather_info import gather_basic_info
from .nodes.evaluate import evaluate_information_completeness
from .nodes.finalize import finalize_decision
from .nodes.summarize import summarize_sources
from .nodes.profile_enrichment import profile_enrichment
from .nodes.company_enrichment import company_enrichment
    
def build_graph():
    validate_state_schema()
    # Use ProspectState as the state type
    graph = StateGraph(ProspectState)

    # Nodes
    graph.add_node("initialize", initialize_state)
    graph.add_node("gather", gather_basic_info)
    graph.add_node("company_enrichment", company_enrichment)

    graph.add_node("profile_enrichment", profile_enrichment)
    graph.add_node("summarize", summarize_sources)
    graph.add_node("evaluate", evaluate_information_completeness)
    graph.add_node("finalize", finalize_decision)

    # Entry point
    graph.set_entry_point("initialize")

    # Standard edges
    graph.add_edge("initialize", "gather")
    graph.add_edge("gather", "company_enrichment")
    graph.add_edge("company_enrichment", "profile_enrichment")

    graph.add_edge("profile_enrichment", "summarize")
    graph.add_edge("summarize", "evaluate")
    
    # Conditional retry loop: evaluate → gather or finalize
    def route_after_eval(state: ProspectState) -> str:
        # If confidence >= 0.7, finalize
        if state.confidence_score and state.confidence_score >= 0.7:
            return "finalize"
        # If retries left, gather again
        elif state.retry_count < state.max_retries:
            return "gather"
        # Otherwise, finalize anyway
        else:
            return "finalize"

    graph.add_conditional_edges("evaluate", route_after_eval)

    

    compiled = graph.compile()
    return _GraphAppAdapter(compiled)


class _GraphAppAdapter:
    """Keep notebook usage ergonomic by returning ProspectState on invoke()."""

    def __init__(self, compiled_graph):
        self._compiled_graph = compiled_graph

    def invoke(self, state):
        result = self._compiled_graph.invoke(state)
        if isinstance(result, ProspectState):
            return result
        return ProspectState.model_validate(result)

    def __getattr__(self, name):
        return getattr(self._compiled_graph, name)
