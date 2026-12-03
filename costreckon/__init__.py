"""costreckon — an offline auditor for LLM application spend.

Reads the request logs an app already produces and prices five waste
classes: semantic-cache candidates, static-prefix / prompt-cache
discount waste, prompt bloat, batchable traffic billed at real-time
rates, and model-routing waste. Standard library only; fully offline;
no API calls, no embeddings.
"""

__version__ = "1.0.0"
__all__ = ["__version__"]
