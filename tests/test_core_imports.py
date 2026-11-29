"""Public Option/Result imports must survive private helper module extraction."""

import subprocess
import sys

import pytest

from expression import Ok, Option, Result, Some


async def _stringify(value: int) -> str:
    return str(value)


async def _some_string(value: int) -> Option[str]:
    return Some(str(value))


async def _ok_string(value: int) -> Result[str, str]:
    return Ok(str(value))


@pytest.mark.parametrize(
    "first_import",
    [
        "expression.core.option",
        "expression.core.result",
        "expression.core._option_sync",
        "expression.core._option_async",
        "expression.core._result_sync",
        "expression.core._result_async",
    ],
)
def test_value_modules_initialize_in_fresh_interpreter(first_import: str):
    # A subprocess catches partial initialization that cached imports would hide.
    script = '''
import asyncio
import importlib
import pickle
import sys

importlib.import_module(sys.argv[1])
from expression import NOTHING, Error, Nothing, Ok, Option, Result, Some, apipe, option, pipe, result
from expression.core.option import amap as option_amap, bind as option_bind
from expression.core.result import abind as result_abind, map as result_map

assert option.amap is option_amap
assert result.abind is result_abind
assert Some.__module__ == Nothing.__module__ == "expression.core.option"
assert Ok.__module__ == Error.__module__ == "expression.core.result"
assert pickle.loads(pickle.dumps(NOTHING)) is NOTHING
assert pickle.loads(pickle.dumps(Ok(Some(1)))) == Ok(Some(1))
assert pipe(Some(1), option_bind(lambda x: Some(x + 1))) == Some(2)
assert pipe(Ok(1), result_map(str)) == Ok("1")

# Pickles written before extraction still resolve their public helper paths.
assert pickle.loads(b"cexpression.core.option\\nis_some\\n.") is option.is_some
assert pickle.loads(b"cexpression.core.result\\nis_ok\\n.") is result.is_ok

async def stringify(value: int) -> str:
    return str(value)

async def wrap(value: int) -> Result[str, str]:
    return Ok(str(value))

async def check():
    assert await apipe(Some(1), option_amap(stringify)) == Some("1")
    assert await apipe(Ok(1), result_abind(wrap)) == Ok("1")
    assert await option_amap(stringify)(NOTHING) is NOTHING
    error = Error("failure")
    assert await result_abind(wrap)(error) is error

asyncio.run(check())
'''
    completed = subprocess.run([sys.executable, "-c", script, first_import], capture_output=True, text=True, timeout=30)
    assert completed.returncode == 0, completed.stdout + completed.stderr


@pytest.mark.parametrize("module_name", ["expression.core.option", "expression.core.result"])
def test_public_helpers_report_their_public_module(module_name: str):
    import importlib
    import inspect

    module = importlib.import_module(module_name)
    private_stages = [
        name
        for name, value in vars(module).items()
        if name.startswith("_") and not name.startswith("__") and inspect.isclass(value)
    ]
    assert private_stages
    for name in [*module.__all__, *private_stages]:
        value = getattr(module, name)
        if inspect.isfunction(value) or inspect.isclass(value):
            assert value.__module__ == module_name, name


def test_new_pickles_reference_public_modules_only():
    import asyncio
    import pickle

    from expression import NOTHING, Error, Ok, Some, option, result

    stages = [
        option.is_some,
        option.default_value(7),
        option.default_with(int),
        option.amap(_stringify),
        option.abind(_some_string),
        result.is_ok,
        result.map(str),
        result.bind(Ok),
        result.default_value(7),
        result.amap(_stringify),
        result.abind(_ok_string),
    ]
    for stage in stages:
        payload = pickle.dumps(stage, protocol=0)
        assert b"_option_" not in payload and b"_result_" not in payload, payload
        assert pickle.loads(payload) is stage or type(pickle.loads(payload)) is type(stage)

    assert pickle.loads(pickle.dumps(option.default_value(7)))(NOTHING) == 7
    assert pickle.loads(pickle.dumps(result.map(str)))(Ok(1)) == Ok("1")
    assert asyncio.run(pickle.loads(pickle.dumps(option.amap(_stringify)))(Some(1))) == Some("1")
    error = Error("failure")
    assert asyncio.run(pickle.loads(pickle.dumps(result.amap(_stringify)))(error)) is error
