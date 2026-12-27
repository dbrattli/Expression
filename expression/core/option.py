"""Closed optional values and pipe-friendly operations.

``Option[T]`` is the union of ``Some[T]`` and the singleton case ``Nothing``.
Match the case classes to access their payloads. Iteration and awaiting retain
the computation-expression protocol, including short-circuiting on Nothing.
"""

# `Option` is one combinator API over a single type; its methods mirror the
# pipe-friendly module functions.
# The imports re-export the private
# synchronous helpers as that public surface.
# esa-ignore-file: coherence

from __future__ import annotations

import builtins
from collections.abc import Awaitable, Callable, Generator
from typing import (
    TYPE_CHECKING,
    Annotated,
    ClassVar,
    Final,
    Generic,
    Literal,
    Never,
    TypeAlias,
    Unpack,
    final,
)

from typing_extensions import TypeVar

from ._serialization import encode
from ._union_schema import UnionSchema
from .error import EffectError
from .pipe import PipeMixin
from .tagged_union import case, tag


if TYPE_CHECKING:
    from expression.collections.seq import Seq
    from expression.core.result import Error, Ok, Result


_TSourceOut = TypeVar("_TSourceOut", covariant=True)


@final
@case
class Some(PipeMixin, Generic[_TSourceOut]):  # noqa: UP046 - Preserve explicit covariance.
    """An optional value that is present, including when its payload is None."""

    some: _TSourceOut
    tag: Literal["some"] = tag()

    def unwrap_or(self, value: object) -> _TSourceOut:
        """Return the present value."""
        return self.some

    default_value = unwrap_or

    def unwrap_or_else(self, getter: Callable[[], object]) -> _TSourceOut:
        """Return the present value without evaluating the fallback."""
        return self.some

    default_with = unwrap_or_else

    def unwrap(self) -> _TSourceOut:
        """Return the present value."""
        return self.some

    def expect(self, message: str) -> _TSourceOut:
        """Return the present value."""
        return self.some

    def map_or[TDefault, TResult](self, default: TDefault, mapper: Callable[[_TSourceOut], TResult]) -> TResult:
        """Transform the present value, ignoring the default."""
        return mapper(self.some)

    def map_or_else[TDefault, TResult](
        self, default: Callable[[], TDefault], mapper: Callable[[_TSourceOut], TResult]
    ) -> TResult:
        """Transform the present value without evaluating the default factory."""
        return mapper(self.some)

    def inspect(self, action: Callable[[_TSourceOut], object]) -> Some[_TSourceOut]:
        """Call the action with the present value, then return this option unchanged."""
        action(self.some)
        return self

    def is_some_and(self, predicate: Callable[[_TSourceOut], bool]) -> bool:
        """Return whether the present value satisfies the predicate."""
        return predicate(self.some)

    def is_none_or(self, predicate: Callable[[_TSourceOut], bool]) -> bool:
        """Return whether the present value satisfies the predicate."""
        return predicate(self.some)

    def zip[T2](self, other: Option[T2]) -> Option[tuple[_TSourceOut, T2]]:
        """Pair the present value with another present value, or return Nothing."""
        return other.map(lambda value: (self.some, value))

    def flatten[TInner](self: Some[Option[TInner]]) -> Option[TInner]:
        """Remove one level of option nesting."""
        return self.some

    def and_[TOption: Some[object] | Nothing](self, other: TOption) -> TOption:
        """Return the other option."""
        return other

    def or_(self, other: Option[object]) -> Some[_TSourceOut]:
        """Keep the present value."""
        return self

    or_else = or_

    def xor(self, other: Option[object]) -> Option[_TSourceOut]:
        """Keep the present value only when the other option is empty."""
        return self if isinstance(other, Nothing) else NOTHING

    def transpose[TOk, TError](self: Some[Result[TOk, TError]]) -> Result[Option[TOk], TError]:
        """Turn a present result into a result holding an option."""
        from expression.core.result import Ok

        match self.some:
            case Ok(ok=value):
                return Ok(Some(value))
            case error:
                return error

    def map[TResult](self, mapper: Callable[[_TSourceOut], TResult]) -> Some[TResult]:
        """Transform the present value."""
        return Some(mapper(self.some))

    async def amap[TResult](self, mapper: Callable[[_TSourceOut], Awaitable[TResult]]) -> Some[TResult]:
        """Await a mapper and wrap its value, propagating exceptions and cancellation."""
        return Some(await mapper(self.some))

    async def abind[TOption: Some[object] | Nothing](
        self, mapper: Callable[[_TSourceOut], Awaitable[TOption]]
    ) -> TOption:
        """Await an option-returning callback without wrapping its result."""
        return await mapper(self.some)

    def map2[T2, TResult](self, mapper: Callable[[_TSourceOut, T2], TResult], other: Option[T2]) -> Option[TResult]:
        """Transform two present values, or return Nothing."""
        return other.map(lambda value: mapper(self.some, value))

    def apply[TResult](self, function: Option[Callable[[_TSourceOut], TResult]]) -> Option[TResult]:
        """Apply an optional function to the present value."""
        match function:
            case Some(some=mapper):
                return Some(mapper(self.some))
            case _:
                return NOTHING

    def starmap[*P, TResult](self: Some[tuple[*P]], mapper: Callable[[Unpack[P]], TResult]) -> Some[TResult]:
        """Apply a function to the unpacked tuple payload."""
        return Some(mapper(*self.some))

    def and_then[TOption: Some[object] | Nothing](self, mapper: Callable[[_TSourceOut], TOption]) -> TOption:
        """Apply a function returning another option."""
        return mapper(self.some)

    bind = and_then

    def or_else_with(self, if_none: Callable[[], Option[object]]) -> Some[_TSourceOut]:
        """Keep the present value without evaluating the fallback."""
        return self

    def filter(self, predicate: Callable[[_TSourceOut], bool]) -> Option[_TSourceOut]:
        """Keep the value when the predicate holds."""
        return self if predicate(self.some) else NOTHING

    def to_list[TSource](self: Some[TSource]) -> list[TSource]:
        """Return a one-element list."""
        return [self.some]

    def to_seq[TSource](self: Some[TSource]) -> Seq[TSource]:
        """Return a one-element sequence."""
        from expression.collections.seq import Seq

        return Seq.of(self.some)

    def is_some(self) -> bool:
        """Return True; use isinstance or the free guard for narrowing."""
        return True

    def is_none(self) -> bool:
        """Return False."""
        return False

    def to_optional(self) -> _TSourceOut:
        """Return the present value, erasing the option wrapper."""
        return self.some

    def ok_or(self, error: object) -> Ok[_TSourceOut]:
        """Return the present value as a successful result."""
        from expression.core.result import Ok

        return Ok(self.some)

    to_result = ok_or

    def ok_or_else(self, error: Callable[[], object]) -> Ok[_TSourceOut]:
        """Return a successful result without evaluating the error factory."""
        from expression.core.result import Ok

        return Ok(self.some)

    to_result_with = ok_or_else

    def dict(self) -> builtins.dict[str, object]:
        """Encode a tagged value, preserving None and nested option cases."""
        return {"tag": "some", "some": encode(self.some)}

    @property
    def value(self) -> _TSourceOut:
        """Return the payload; use matching when the case is not known."""
        return self.some

    def __iter__(self) -> Generator[_TSourceOut, object, _TSourceOut]:
        yield self.some
        return self.some

    def __await__(self) -> Generator[_TSourceOut, object, _TSourceOut]:
        if False:
            yield
        return self.some

    def __str__(self) -> str:
        return f"Some {self.some}"


@final
@case
class Nothing(PipeMixin):
    """The empty option case, constructed and matched as ``Nothing()``.

    Construction, copying, pickling, and Option decoding preserve one canonical
    instance. Use ``NOTHING`` to reuse it without calling the constructor.
    """

    tag: Literal["none"] = tag()
    _instance: ClassVar[Nothing | None] = None

    def __new__(cls) -> Nothing:
        if cls._instance is None:
            cls._instance = object.__new__(cls)
        return cls._instance

    def unwrap_or[TResult](self, value: TResult) -> TResult:
        """Return the fallback value."""
        return value

    default_value = unwrap_or

    def unwrap_or_else[TResult](self, getter: Callable[[], TResult]) -> TResult:
        """Evaluate the fallback factory."""
        return getter()

    default_with = unwrap_or_else

    def unwrap(self) -> Never:
        """Raise ValueError because this option has no payload."""
        raise ValueError("called `unwrap` on Nothing")

    def expect(self, message: str) -> Never:
        """Raise ValueError with the supplied message."""
        raise ValueError(message)

    def map_or[TDefault](self, default: TDefault, mapper: Callable[[Never], object]) -> TDefault:
        """Return the default without evaluating the mapper."""
        return default

    def map_or_else[TDefault](self, default: Callable[[], TDefault], mapper: Callable[[Never], object]) -> TDefault:
        """Evaluate the default factory without evaluating the mapper."""
        return default()

    def inspect(self, action: Callable[[Never], object]) -> Nothing:
        """Keep the empty option without calling the action."""
        return self

    def is_some_and(self, predicate: Callable[[Never], bool]) -> bool:
        """Return False."""
        return False

    def is_none_or(self, predicate: Callable[[Never], bool]) -> bool:
        """Return True."""
        return True

    def zip(self, other: Option[object]) -> Nothing:
        """Keep the empty option."""
        return self

    def flatten(self) -> Nothing:
        """Keep the empty option."""
        return self

    def and_(self, other: Option[object]) -> Nothing:
        """Keep the empty option."""
        return self

    def or_[TOption: Some[object] | Nothing](self, other: TOption) -> TOption:
        """Return the other option."""
        return other

    or_else = or_

    def xor[TOption: Some[object] | Nothing](self, other: TOption) -> TOption:
        """Return the other option."""
        return other

    def transpose(self) -> Ok[Nothing]:
        """Turn the empty option into a successful result holding Nothing."""
        from expression.core.result import Ok

        return Ok(self)

    def map(self, mapper: Callable[[Never], object]) -> Nothing:
        """Keep the empty option without evaluating the mapper."""
        return self

    async def amap(self, mapper: Callable[[Never], Awaitable[object]]) -> Nothing:
        """Return Nothing without invoking the callback."""
        return self

    async def abind[TOption: Some[object] | Nothing](self, mapper: Callable[[Never], Awaitable[TOption]]) -> Nothing:
        """Return Nothing without invoking the continuation."""
        return self

    def map2[T2](self, mapper: Callable[[Never, T2], object], other: Option[T2]) -> Nothing:
        """Keep the empty option without evaluating the mapper."""
        return self

    def apply(self, function: Option[Callable[[Never], object]]) -> Nothing:
        """Keep the empty option without invoking the optional function."""
        return self

    def starmap(self, mapper: Callable[..., object]) -> Nothing:
        """Keep the empty option without evaluating the mapper."""
        return self

    def and_then[TOption: Some[object] | Nothing](self, mapper: Callable[[Never], TOption]) -> Nothing:
        """Keep the empty option without evaluating the continuation."""
        return self

    bind = and_then

    def or_else_with[TOption: Some[object] | Nothing](self, if_none: Callable[[], TOption]) -> TOption:
        """Evaluate the fallback option factory."""
        return if_none()

    def filter(self, predicate: Callable[[Never], bool]) -> Nothing:
        """Keep the empty option without evaluating the predicate."""
        return self

    def to_list[TEmpty](self) -> list[TEmpty]:
        """Return an empty list."""
        return []

    def to_seq[TEmpty](self) -> Seq[TEmpty]:
        """Return an empty sequence."""
        from expression.collections.seq import Seq

        return Seq()

    def is_some(self) -> bool:
        """Return False."""
        return False

    def is_none(self) -> bool:
        """Return True; use isinstance or the free guard for narrowing."""
        return True

    def to_optional(self) -> None:
        """Return None."""
        return None

    def ok_or[TError](self, error: TError) -> Error[TError]:
        """Return the supplied error as a failed result."""
        from expression.core.result import Error

        return Error(error)

    to_result = ok_or

    def ok_or_else[TError](self, error: Callable[[], TError]) -> Error[TError]:
        """Evaluate the error factory and return a failed result."""
        from expression.core.result import Error

        return Error(error())

    to_result_with = ok_or_else

    def dict(self) -> builtins.dict[str, object]:
        """Encode the empty case with an explicit tag."""
        return {"tag": "none"}

    @property
    def value(self) -> Never:
        """Raise ValueError because this option has no payload."""
        raise ValueError("There is no value.")

    def __iter__(self) -> Generator[Never, object, Never]:
        if False:
            yield
        raise EffectError(self)

    def __await__(self) -> Generator[Never, object, Never]:
        if False:
            yield
        raise EffectError(self)

    def __str__(self) -> str:
        return "Nothing"


NOTHING: Final = Nothing()
"""The canonical empty option, available without a constructor call."""


# Keep an evaluated alias for runtime union introspection and Pydantic schemas.
Option: TypeAlias = Annotated[Some[_TSourceOut] | Nothing, UnionSchema(canonical_values=(NOTHING,))]  # noqa: UP040


# Load functional helpers only after the cases and runtime alias exist.
# Helpers import these definitions; this order avoids partial types at startup.
from ._option_async import (  # noqa: E402
    abind,
    amap,
)
from ._option_sync import (  # noqa: E402
    and_,
    and_then,
    apply,
    bind,
    default_arg,
    default_value,
    default_with,
    dict,
    expect,
    filter,
    flatten,
    inspect,
    is_none,
    is_none_or,
    is_some,
    is_some_and,
    map,
    map2,
    map_or,
    map_or_else,
    of_obj,
    of_optional,
    of_result,
    ok_or,
    ok_or_else,
    or_,
    or_else,
    or_else_with,
    starmap,
    to_list,
    to_optional,
    to_result,
    to_result_with,
    to_seq,
    transpose,
    unwrap,
    unwrap_or,
    unwrap_or_else,
    xor,
    zip,
)


# Helpers report this module as their home (see _publish_helpers below), so pickle
# resolves callable stage classes here; keep them reachable at runtime.
if not TYPE_CHECKING:
    from ._option_async import (  # noqa: F401
        _AsyncBind,
        _AsyncMap,
    )
    from ._option_sync import (  # noqa: F401
        _DefaultValue,
        _DefaultWith,
        _OrElse,
        _OrElseWith,
    )


__all__ = [
    "NOTHING",
    "Nothing",
    "Option",
    "Some",
    "abind",
    "amap",
    "and_",
    "and_then",
    "apply",
    "bind",
    "default_arg",
    "default_value",
    "default_with",
    "dict",
    "expect",
    "filter",
    "flatten",
    "inspect",
    "is_none",
    "is_none_or",
    "is_some",
    "is_some_and",
    "map",
    "map2",
    "map_or",
    "map_or_else",
    "of_obj",
    "of_optional",
    "of_result",
    "ok_or",
    "ok_or_else",
    "or_",
    "or_else",
    "or_else_with",
    "starmap",
    "to_list",
    "to_optional",
    "to_result",
    "to_result_with",
    "to_seq",
    "transpose",
    "unwrap",
    "unwrap_or",
    "unwrap_or_else",
    "xor",
    "zip",
]


# Report extracted helpers under this public module, so pickles, reprs, and
# documentation never depend on the private helper module layout.
def _publish_helpers() -> None:
    for value in tuple(globals().values()):
        if getattr(value, "__module__", "").startswith(f"{__package__}._option_"):
            value.__module__ = __name__


_publish_helpers()
del _publish_helpers
