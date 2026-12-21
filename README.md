# Behavioral Insights MCP

A small, independent AI product prototype exploring how an agent can turn behavioral data into a product experiment. Built with Python and the official Model Context Protocol SDK. It is an AI-assisted portfolio exercise.

## Product question

A product manager needs to identify friction in a customer journey without manually comparing dashboards. How can an agent discover reliable funnel metrics, explain an opportunity, and draft an experiment while keeping the decision with a human?

## Architecture

MCP host / agent → MCP client (stdio) → FastMCP server → synthetic funnel data

The server exposes typed tools; deterministic Python calculations produce the evidence, and an external agent can interpret it. No API key, LLM provider, customer identifiers, external API or network service is required for the local demo.

| Tool | Purpose |
| --- | --- |
| `compare_segments` | Compare visitor volume and purchase conversion across segments. |
| `get_funnel(segment)` | Retrieve counts and stage-to-stage conversion/drop-off rates. |
| `propose_experiment(segment)` | Draft a test addressing the largest relative drop-off, including metrics and guardrails. |

## Run locally

Requires Python 3.11+ (tested with Python 3.12).

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m unittest -v test_mcp.py
```

For an MCP-compatible host using stdio, configure the server with the absolute paths to the virtual environment's Python and server.py, e.g.:

```json
{
  "mcpServers": {
    "behavioral-insights": {
      "command": "/absolute/path/.venv/bin/python",
      "args": ["/absolute/path/server.py"]
    }
  }
}
```

Example agent prompt: "Compare customer segments, inspect the new visitor funnel, and draft an experiment. Cite the observed counts and rates; clearly distinguish the synthetic baseline from a hypothesis. Do not execute anything."

## Example output

| Segment | Visitors | Purchases / visitors |
| --- | ---: | ---: |
| New | 1,200 | 7.0% |
| Returning | 800 | 22.5% |
| Loyal | 400 | 40.0% |

For new visitors, 720 viewed a product and 240 added to cart: 33.33% stage conversion, or 66.67% drop-off. The prototype suggests testing clearer value and delivery information on product pages. It proposes a randomized A/B test with add-to-cart conversion as the primary metric; purchases as secondary; refunds, complaints and performance as guardrails.

No uplift or causal relationship has been established. All counts are synthetic, distinct visitors in a nested ordered funnel. Segment comparisons are descriptive.

## Demo workflow: from signal to product decision

The following walkthrough is a reproducible scenario using the synthetic data above, not a recording of an autonomous agent session.

```mermaid
flowchart LR
    A[PM asks a product question] --> B[compare_segments]
    B --> C[get_funnel]
    C --> D[propose_experiment]
    D --> E[Human reviews draft]
```

| Step | MCP interaction | PM decision |
| --- | --- | --- |
| 1. Discover | `compare_segments()` | New visitors convert at 7.0%; investigate their journey first, rather than assuming the segment explains the difference. |
| 2. Diagnose | `get_funnel(segment)` | Product view → add-to-cart has 66.67% drop-off (480 of 720 viewers). Explore this friction point. |
| 3. Propose | `propose_experiment(segment)` | Draft a test of clearer product value and delivery information. |
| 4. Review | No execution tool | Check tracking quality, eligibility, sample size, feasibility and guardrails before approving any separate implementation. |

**Decision brief:** Test whether clearer value and delivery information improves add-to-cart conversion among eligible new visitors. Synthetic baseline: 33.33% of product viewers. Primary metric: add-to-cart conversion; secondary: purchase conversion; guardrails: refunds, complaints and site performance. The hypothesis and decision are separate from the observed data. No target uplift is claimed.

**Next validation:** Compare this workflow against manual funnel analysis using time-to-insight and task accuracy; evaluate whether PMs can correctly distinguish observations from hypotheses.

## Human-in-the-loop by design

All tools are read-only; the experiment is returned as DRAFT_ONLY. There is deliberately no campaign execution or write tool. A human must review the experiment, eligibility/consent, sample size, feasibility and metrics before any independent implementation. The review flag is informational; the absence of an execution path is the actual safety boundary.

## Validation and product decisions

- Acceptance criteria: tools discoverable via MCP, metrics reproducible, invalid segments rejected, recommendations anchored in evidence, drafts never trigger side effects.
- Integration test: starts the actual server subprocess, initializes MCP, lists tools, calls each tool, checks three conversions and the experiment output, rejects an invalid segment.
- Trade-off: aggregate synthetic data keeps the scope small and privacy-preserving; real behavioral segmentation, event deduplication, identity resolution, time windows, authentication and statistical inference remain out of scope.
- Next step: validate event semantics with analysts, test real anonymized event aggregates, measure time-to-insight and task accuracy against manual analysis, then decide whether to add human-approved write actions.

This is a deterministic tool server and protocol demo, not an autonomous LLM agent. An MCP host is needed to exercise model-selected tool calling.

SDK: [Model Context Protocol Python SDK](https://github.com/modelcontextprotocol/python-sdk).
