from langgraph.graph import StateGraph, START, END

from app.agents import nodes
from app.schemas.state import PRReviewState


def build_graph():
    g = StateGraph(PRReviewState)

    g.add_node("fetch_pr_metadata", nodes.fetch_pr_metadata)
    g.add_node("load_context", nodes.load_context)
    g.add_node("smart_filter", nodes.smart_filter)
    g.add_node("check_incremental", nodes.check_incremental)
    g.add_node("run_security_scan", nodes.run_security_scan)
    g.add_node("review_files", nodes.review_files)
    g.add_node("synthesize", nodes.synthesize)
    g.add_node("post_review", nodes.post_review)
    g.add_node("persist_results", nodes.persist_results)

    g.add_edge(START, "fetch_pr_metadata")
    g.add_edge("fetch_pr_metadata", "load_context")
    g.add_edge("load_context", "smart_filter")
    g.add_edge("smart_filter", "check_incremental")
    g.add_edge("check_incremental", "run_security_scan")
    g.add_edge("run_security_scan", "review_files")
    g.add_edge("review_files", "synthesize")
    g.add_edge("synthesize", "post_review")
    g.add_edge("post_review", "persist_results")
    g.add_edge("persist_results", END)

    return g.compile()


review_graph = build_graph()
