"""Read-only, synthetic customer funnel analytics exposed via MCP."""
from typing import Literal
from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

mcp = FastMCP("Behavioral Insights")
Segment = Literal["new", "returning", "loyal"]
PERIOD = "2026-11-01 to 2026-11-30"
# Synthetic counts of distinct visitors in a nested, ordered funnel.
DATA = {
    "new": {"visitors": 1200, "product_view": 720, "add_to_cart": 240, "purchase": 84},
    "returning": {"visitors": 800, "product_view": 600, "add_to_cart": 360, "purchase": 180},
    "loyal": {"visitors": 400, "product_view": 340, "add_to_cart": 240, "purchase": 160},
}
STAGES = ("visitors", "product_view", "add_to_cart", "purchase")
READ_ONLY = ToolAnnotations(readOnlyHint=True, destructiveHint=False,
                            idempotentHint=True, openWorldHint=False)


def rate(numerator: int, denominator: int) -> float | None:
    return round(100 * numerator / denominator, 2) if denominator else None


def funnel(segment: Segment) -> dict:
    counts = DATA[segment]
    transitions = [
        {"from": a, "to": b, "conversion_pct": rate(counts[b], counts[a]),
         "drop_off_pct": rate(counts[a] - counts[b], counts[a])}
        for a, b in zip(STAGES, STAGES[1:])
    ]
    return {"segment": segment, "period": PERIOD, "synthetic": True,
            "counts": dict(counts), "purchase_conversion_pct":
            rate(counts["purchase"], counts["visitors"]),
            "transitions": transitions}


@mcp.tool(annotations=READ_ONLY)
def get_funnel(segment: Segment) -> dict:
    """Return unique visitor counts, conversion rates and funnel drop-offs for a segment."""
    return funnel(segment)


@mcp.tool(annotations=READ_ONLY)
def compare_segments() -> dict:
    """Compare purchase conversion and visitor volume across all synthetic segments."""
    rows = [funnel(s) for s in DATA]
    return {"period": PERIOD, "synthetic": True,
            "segments": [{"segment": row["segment"],
                          "visitors": row["counts"]["visitors"],
                          "purchase_conversion_pct": row["purchase_conversion_pct"]}
                         for row in rows],
            "note": "Descriptive comparison only; segment mix may confound differences."}


@mcp.tool(annotations=READ_ONLY)
def propose_experiment(segment: Segment) -> dict:
    """Draft an A/B test for the largest funnel drop-off; never launch a campaign."""
    result = funnel(segment)
    bottleneck = max(result["transitions"], key=lambda t: t["drop_off_pct"] or 0)
    ideas = {
        "product_view": "Test clearer product discovery and navigation.",
        "add_to_cart": "Test clearer value proposition and delivery information on product pages.",
        "purchase": "Test clearer checkout costs and delivery expectations.",
    }
    return {"segment": segment, "synthetic": True, "evidence": bottleneck,
            "hypothesis": ideas[bottleneck["to"]],
            "design": "Randomly assign eligible visitors 1:1 to control or treatment; predefine sample size and duration.",
            "primary_metric": f"{bottleneck['to']} / {bottleneck['from']} conversion",
            "secondary_metric": "Purchases / eligible visitors",
            "guardrails": ["Refund rate", "Customer complaints", "Page performance"],
            "status": "DRAFT_ONLY", "requires_human_review": True,
            "limitations": "Synthetic baseline; no effect-size estimate or causal claim. Review consent, feasibility and statistical power before launch."}


if __name__ == "__main__":
    mcp.run(transport="stdio")
