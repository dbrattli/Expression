"""Private synchronous functional helpers for Option."""

# One private operation class per curried Option function, kept together as the
# implementation of the public `option` module.
# esa-ignore-file: coherence

from __future__ import annotations

import builtins
from collections.abc import Callable
from typing import TYPE_CHECKING, Never, TypeGuard, Unpack, overload

from typing_extensions import TypeVar

from .curry import curry_flip
from .option import NOTHING, Nothing, Option, Some


if TYPE_CHECKING:
    from expression.collections.seq import Seq
    from expression.core.result import Error, Ok, Result


_TEmpty = TypeVar("_TEmpty", default=Never)


def bind[TOption: Some[object] | Nothing, TSource](
    mapper: Callable[[TSource], TOption],
) -> Callable[[Option[TSource]], TOption | Nothing]:
    """Apply an option-returning function to a present value."""

    def apply(source: Option[TSource]) -> TOption | Nothing:
        return source.bind(mapper)

    return apply


class _DefaultValue[T1]:
    def __init__(self, value: T1) -> None:
        self._value = value

    @overload
    def __call__[TSource](self, source: Some[TSource]) -> TSource: ...

    @overload
    def __call__(self, source: Nothing) -> T1: ...

    def __call__[TSource](self, source: Option[TSource]) -> TSource | T1:
        return source.default_value(self._value)


def default_value[T1](value: T1) -> _DefaultValue[T1]:
    """Return an operation selecting the payload or a fallback value."""
    return _DefaultValue(value)


class _DefaultWith[T1]:
    def __init__(self, getter: Callable[[], T1]) -> None:
        self._getter = getter

    @overload
    def __call__[TSource](self, source: Some[TSource]) -> TSource: ...

    @overload
    def __call__(self, source: Nothing) -> T1: ...

    def __call__[TSource](self, source: Option[TSource]) -> TSource | T1:
        return source.default_with(self._getter)


def default_with[T1](getter: Callable[[], T1]) -> _DefaultWith[T1]:
    """Return an operation selecting the payload or evaluating a fallback."""
    return _DefaultWith(getter)


def is_none(option: Option[object]) -> TypeGuard[Nothing]:
    """Narrow an option to its empty case."""
    return isinstance(option, Nothing)


def is_some[TSource](option: Option[TSource]) -> TypeGuard[Some[TSource]]:
    """Narrow an option to its present case."""
    return isinstance(option, Some)


@curry_flip(1)
def map[TSource, TResult](option: Option[TSource], mapper: Callable[[TSource], TResult]) -> Option[TResult]:
    return option.map(mapper)


@curry_flip(2)
def map2[T1, T2, TResult](opt1: Option[T1], opt2: Option[T2], mapper: Callable[[T1, T2], TResult]) -> Option[TResult]:
    return opt1.map2(mapper, opt2)


@overload
def apply(function: Nothing) -> Callable[[Option[object]], Nothing]: ...


@overload
def apply[TSource, TResult](
    function: Option[Callable[[TSource], TResult]],
) -> Callable[[Option[TSource]], Option[TResult]]: ...


def apply[TSource, TResult](
    function: Option[Callable[[TSource], TResult]],
) -> Callable[[Option[TSource]], Option[TResult]]:
    """Apply an optional function to an optional value."""

    def apply(source: Option[TSource]) -> Option[TResult]:
        return source.apply(function)

    return apply


@curry_flip(1)
def starmap[*P, TResult](option: Option[tuple[*P]], mapper: Callable[[Unpack[P]], TResult]) -> Option[TResult]:
    return option.starmap(mapper)


class _OrElse[TOption: Some[object] | Nothing]:
    def __init__(self, if_none: TOption) -> None:
        self._if_none = if_none

    @overload
    def __call__[TSource](self, source: Some[TSource]) -> Some[TSource]: ...

    @overload
    def __call__(self, source: Nothing) -> TOption: ...

    @overload
    def __call__[TSource](self, source: Option[TSource]) -> Some[TSource] | TOption: ...

    def __call__[TSource](self, source: Option[TSource]) -> Some[TSource] | TOption:
        return source.or_else(self._if_none)


def or_else[TOption: Some[object] | Nothing](if_none: TOption) -> _OrElse[TOption]:
    """Return an operation keeping a present option or returning the fallback option."""
    return _OrElse(if_none)


class _OrElseWith[TOption: Some[object] | Nothing]:
    def __init__(self, if_none: Callable[[], TOption]) -> None:
        self._if_none = if_none

    @overload
    def __call__[TSource](self, source: Some[TSource]) -> Some[TSource]: ...

    @overload
    def __call__(self, source: Nothing) -> TOption: ...

    @overload
    def __call__[TSource](self, source: Option[TSource]) -> Some[TSource] | TOption: ...

    def __call__[TSource](self, source: Option[TSource]) -> Some[TSource] | TOption:
        return source.or_else_with(self._if_none)


def or_else_with[TOption: Some[object] | Nothing](if_none: Callable[[], TOption]) -> _OrElseWith[TOption]:
    """Return an operation keeping a present option or evaluating the fallback factory."""
    return _OrElseWith(if_none)


def to_list(option: Option[_TEmpty]) -> list[_TEmpty]:
    match option:
        case Some(some=value):
            return [value]
        case _:
            return []


def to_seq(option: Option[_TEmpty]) -> Seq[_TEmpty]:
    from expression.collections.seq import Seq

    return Seq(option.to_list())


@overload
def to_optional[TSource](value: Some[TSource]) -> TSource: ...


@overload
def to_optional(value: Nothing) -> None: ...


def to_optional[TSource](value: Option[TSource]) -> TSource | None:
    """Erase the option wrapper, mapping Nothing to None."""
    return value.to_optional()


@overload
def of_optional(value: None) -> Nothing: ...


@overload
def of_optional[TSource](value: TSource | None) -> Option[TSource]: ...


def of_optional[TSource](value: TSource | None) -> Option[TSource]:
    """Wrap a value, treating None as absence."""
    return NOTHING if value is None else Some(value)


@overload
def of_obj(value: None) -> Nothing: ...


@overload
def of_obj[TSource](value: TSource | None) -> Option[TSource]: ...


def of_obj[TSource](value: TSource | None) -> Option[TSource]:
    """Wrap a value, treating None as absence."""
    return of_optional(value)


@overload
def of_result[TSource](result: Ok[TSource]) -> Some[TSource]: ...


@overload
def of_result(result: Error[object]) -> Nothing: ...


def of_result[TSource](result: Result[TSource, object]) -> Option[TSource]:
    """Keep the successful result payload, or return Nothing."""
    from expression.core.result import Ok

    return Some(result.ok) if isinstance(result, Ok) else NOTHING


@overload
def to_result[TSource](value: Some[TSource], error: object) -> Ok[TSource]: ...


@overload
def to_result[TError](value: Nothing, error: TError) -> Error[TError]: ...


def to_result[TSource, TError](value: Option[TSource], error: TError) -> Result[TSource, TError]:
    return value.to_result(error)


@overload
def to_result_with[TSource](value: Some[TSource], error: Callable[[], object]) -> Ok[TSource]: ...


@overload
def to_result_with[TError](value: Nothing, error: Callable[[], TError]) -> Error[TError]: ...


def to_result_with[TSource, TError](value: Option[TSource], error: Callable[[], TError]) -> Result[TSource, TError]:
    return value.to_result_with(error)


def dict(value: Option[object]) -> builtins.dict[str, object]:
    """Encode an option using its tagged wire representation."""
    return value.dict()


@curry_flip(1)
def filter[TSource](option: Option[TSource], predicate: Callable[[TSource], bool]) -> Option[TSource]:
    """Keep the payload only when it satisfies the predicate."""
    return option.filter(predicate)


def default_arg[TSource, T1](value: Option[TSource], default_value: T1) -> TSource | T1:
    """Return the payload or an uncurried fallback value."""
    return value.default_value(default_value)


# Rust-named aliases of the canonical F#-named functions above.
and_then = bind
unwrap_or = default_value
unwrap_or_else = default_with
or_ = or_else
ok_or = to_result
ok_or_else = to_result_with


# Operations without an F# counterpart use their Rust names.
@curry_flip(1)
def inspect[TSource](option: Option[TSource], action: Callable[[TSource], object]) -> Option[TSource]:
    """Call the action with a present value and return the option unchanged."""
    return option.inspect(action)


@curry_flip(1)
def is_some_and[TSource](option: Option[TSource], predicate: Callable[[TSource], bool]) -> bool:
    """Return whether the option is present and its value satisfies the predicate."""
    return option.is_some_and(predicate)


@curry_flip(1)
def is_none_or[TSource](option: Option[TSource], predicate: Callable[[TSource], bool]) -> bool:
    """Return whether the option is empty or its value satisfies the predicate."""
    return option.is_none_or(predicate)


@curry_flip(1)
def map_or[TSource, TDefault, TResult](
    option: Option[TSource], default: TDefault, mapper: Callable[[TSource], TResult]
) -> TDefault | TResult:
    """Transform a present value, or return the default."""
    return option.map_or(default, mapper)


@curry_flip(1)
def map_or_else[TSource, TDefault, TResult](
    option: Option[TSource], default: Callable[[], TDefault], mapper: Callable[[TSource], TResult]
) -> TDefault | TResult:
    """Transform a present value, or evaluate the default factory."""
    return option.map_or_else(default, mapper)


@curry_flip(1)
def zip[TSource, T2](option: Option[TSource], other: Option[T2]) -> Option[tuple[TSource, T2]]:
    """Pair two present values, or return Nothing."""
    return option.zip(other)


def flatten[TSource](option: Option[Option[TSource]]) -> Option[TSource]:
    """Remove one level of option nesting."""
    match option:
        case Some(some=inner):
            return inner
        case _:
            return NOTHING


@curry_flip(1)
def and_[TSource, TOption: Some[object] | Nothing](option: Option[TSource], other: TOption) -> TOption | Nothing:
    """Return the other option when this one is present."""
    return option.and_(other)


@curry_flip(1)
def xor[TSource](option: Option[TSource], other: Option[TSource]) -> Option[TSource]:
    """Return whichever option is present when exactly one is."""
    return option.xor(other)


def unwrap[TSource](option: Option[TSource]) -> TSource:
    """Return the payload, or raise ValueError when the option is empty."""
    return option.unwrap()


@curry_flip(1)
def expect[TSource](option: Option[TSource], message: str) -> TSource:
    """Return the payload, or raise ValueError with the message when the option is empty."""
    return option.expect(message)


def transpose[TOk, TError](option: Option[Result[TOk, TError]]) -> Result[Option[TOk], TError]:
    """Turn an option holding a result into a result holding an option."""
    return option.transpose()
