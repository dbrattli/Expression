# %% [markdown]
"""
# Tutorial: write a linear fallible workflow

Use `map` and `bind` for short workflows. When a workflow has several fallible steps and
local variables improve readability, an effect builder writes the same short-circuiting
behaviour in a direct style.
"""

# %%
from collections.abc import Generator

from expression import Error, Ok, Result, effect


def parse_price(raw_price: str) -> Result[int, str]:
    return Ok(int(raw_price)) if raw_price.isdigit() else Error("Price must be numeric.")


def apply_discount(price: int, percentage: int) -> Result[int, str]:
    if not 0 <= percentage <= 100:
        return Error("Discount must be between 0 and 100.")
    return Ok(price * (100 - percentage) // 100)


@effect.result[int, str]()
def discounted_price(raw_price: str, percentage: int) -> Generator[int, int, int]:
    price = yield from iter(parse_price(raw_price))
    return (yield from iter(apply_discount(price, percentage)))


assert discounted_price("120", 25) == Ok(90)
assert discounted_price("free", 25) == Error("Price must be numeric.")
assert discounted_price("120", 200) == Error("Discount must be between 0 and 100.")

# %% [markdown]
"""
Each `yield from iter(step)` unwraps one `Result` into a local variable. An `Error`
short-circuits the builder before subsequent steps run.

Wrapping the step in `iter()` does not change the behaviour: `yield from step` runs the
same way. It is there for type checkers. Pyright loses the value's type when the step
is an `Option` or `Result` union rather than a single case, and Pyrefly needs `iter()`
to see the type at all.

The `option`, `seq`, `async_option`, `async_result`, and `async_try` builders follow the
same idea for their respective return types. Use a builder only when it makes a workflow
clearer than a chain of `bind` calls.
"""
