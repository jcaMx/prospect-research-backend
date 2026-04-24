# nodes/search_sources.py
from langgraph import Node
from ..utils import execute_serp_search

class SearchSourcesNode(Node):
    def __init__(self, api_key: str, max_results: int = 5, name="search_sources"):
        super().__init__(name)
        self.api_key = api_key
        self.max_results = max_results

    def run(self, state):
        """
        Execute the last search query via SerpAPI and append results to prospect sources.
        """
        from time import sleep

        query = getattr(state, "last_query", None)
        if not query:
            raise ValueError("No search query found in state.")

        try:
            results = execute_serp_search(query, api_key=self.api_key, max_results=self.max_results)
            state.prospect_info.sources.extend(results["snippets"])
            state.last_search_results = results
        except Exception as e:
            print(f"[search_sources] API call failed: {e}")
            state.last_search_results = {"snippets": []}
        # Optional: small delay to avoid hitting rate limits
        sleep(1)
        return state
