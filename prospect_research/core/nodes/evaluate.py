from ..state import ProspectState

import logging

logging.basicConfig(level=logging.INFO, format='[%(levelname)s] %(message)s')

def evaluate_information_completeness(state: ProspectState) -> ProspectState:
    """
    Evaluate whether enough info has been gathered for a prospect.
    Uses gathered snippets, bio, and LinkedIn presence.
    """
    logging.info(f"Evaluating prospect: {state.prospect_info.name}")
    
    # Use collected info
    summary = (
        state.summary_text
        or state.bio_text
        or getattr(state.prospect_info, "summary", None)
        or ""
    )

    sources = state.search_results or []
     # If we literally have nothing to evaluate
    if not summary.strip():
        logging.info("No usable summary found.")
        state.evaluation = "retry"
        state.confidence_score = 0.0
        state.enough_information = False
        state.missing_fields = ["bio"]
        state.justification = "No usable summary available"
        return state

    
    missing = []
    if not summary:
        missing.append("bio")
    if not state.linkedin_found:
        missing.append("linkedin")
    if len(sources) < 3:  # require at least 3 meaningful snippets
        missing.append("sources")
    
    state.missing_fields = missing
    logging.info(f"Missing fields detected: {missing}")

    # Confidence heuristic
    score = 0.0
    if summary:
        score += 0.3
        logging.info("Bio text found: +0.3")
    if state.linkedin_found:
        score += 0.4
        logging.info("LinkedIn found: +0.4")
    if len(sources) >= 3:
        score += 0.3
        logging.info(f"{len(sources)} sources gathered: +0.3")
    
    state.confidence_score = min(score, 1.0)
    state.enough_information = score >= 0.7
    state.ambiguity_flag = score < 0.7
    state.evaluation = "enough_information" if state.enough_information else "retry"
    state.justification = (
        f"Evaluated using bio, LinkedIn, and number of gathered sources ({len(sources)})."
    )

    state.justification = (
        f"Summary={'yes' if summary else 'no'}, "
        f"LinkedIn={'yes' if state.linkedin_found else 'no'}, "
        f"Sources={len(sources)}"
    )

    logging.info(f"Confidence score: {state.confidence_score:.2f}")
    logging.info(f"Enough information?: {state.enough_information}")
    logging.info(f"Evaluation result: {state.evaluation}")


    return state



def evaluate_information(state: ProspectState) -> ProspectState:
    return evaluate_information_completeness(state)
