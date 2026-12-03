"""Price table for costreckon.

Prices are provider list prices, dated. An audit is only ever priced
against the table it names in its report; a model that is not in the
table is reported as *unpriced* (requests counted, no savings figure
invented for it). A user-supplied table (JSON, same shape) can replace
the built-in one with --prices.

Built-in table source: OpenAI published list prices, frozen
2026-12-03 — the same table the validation probe was scored against
(see tests/fixtures/manifest.json, "price_table").
"""
import json

PRICE_TABLE_NAME = "OpenAI published list prices"
PRICE_TABLE_DATE = "2026-12-03"

# input/output: USD per 1M tokens. cached_read_discount: fraction of
# the input price the provider does NOT charge for a cached-prefix
# read (0.50 = cached reads billed at 50%). batch_discount: fraction
# saved by the provider's asynchronous batch lane (0.50 = half price).
# cheaper_alternative: the named smaller tier the routing detector
# prices the spread against — never a generic multiplier.
MODELS = {
    "gpt-4o": {
        "provider": "OpenAI",
        "input_per_mtok": 2.50,
        "output_per_mtok": 10.00,
        "cached_read_discount": 0.50,
        "batch_discount": 0.50,
        "cheaper_alternative": "gpt-4o-mini",
    },
    "gpt-4o-mini": {
        "provider": "OpenAI",
        "input_per_mtok": 0.15,
        "output_per_mtok": 0.60,
        "cached_read_discount": 0.50,
        "batch_discount": 0.50,
        "cheaper_alternative": None,
    },
}


class PriceTable:
    """A dated price table. Rates are stored per token internally."""

    def __init__(self, models=None, name=PRICE_TABLE_NAME,
                 date=PRICE_TABLE_DATE):
        self.models = models if models is not None else MODELS
        self.name = name
        self.date = date

    def known(self, model):
        return model in self.models

    def cost(self, model, input_tokens, output_tokens):
        """Full synchronous cost of one request, or None if unpriced."""
        m = self.models.get(model)
        if m is None:
            return None
        return (input_tokens * m["input_per_mtok"] / 1e6
                + output_tokens * m["output_per_mtok"] / 1e6)

    def input_rate(self, model):
        """USD per input token, or None if unpriced."""
        m = self.models.get(model)
        return None if m is None else m["input_per_mtok"] / 1e6

    def cached_read_discount(self, model):
        m = self.models.get(model)
        return 0.0 if m is None else m.get("cached_read_discount", 0.0)

    def batch_discount(self, model):
        m = self.models.get(model)
        return 0.0 if m is None else m.get("batch_discount", 0.0)

    def cheaper_alternative(self, model):
        m = self.models.get(model)
        return None if m is None else m.get("cheaper_alternative")

    def describe(self):
        return f"{self.name}, dated {self.date}"


def load_price_table(path):
    """Load a user-supplied price table JSON:
    {"name": ..., "date": ..., "models": {model: {provider,
    input_per_mtok, output_per_mtok, cached_read_discount,
    batch_discount, cheaper_alternative}}}"""
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return PriceTable(models=data["models"],
                      name=data.get("name", "user-supplied price table"),
                      date=data.get("date", "undated"))
