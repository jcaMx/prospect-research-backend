# nodes/refine_search.py
from langgraph import Node
from ..utils import build_prospect_query

class RefineSearchNode(Node):
    def __init__(self, name="refine_search"):
        super().__init__(name)

    def run(self, state):
        """
        Generate a refined search query based on current prospect info.
        Appends a simple refinement keyword to encourage missing info.
        """
        prospect = state.prospect_info
        base_query = build_prospect_query(prospect)
        # Simple refinement logic: append 'responsibilities' or 'role'
        refined_query = base_query + " responsibilities"
        state.search_queries.append(refined_query)
        state.last_query = refined_query
        return state
