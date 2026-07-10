import functools
from collections.abc import Callable, Coroutine
from typing import Any

from asgiref.sync import async_to_sync


def async_task(
    func: Callable[..., Coroutine[Any, Any, None]],
) -> Callable[..., None]:
    """Adapt an `async def` into a sync callable that Celery can register.

    Celery runs tasks synchronously, so asgiref bridges to the coroutine.
    `functools.wraps` restores `__name__`/signature, which Celery needs to
    build the task. Lets a task body stay plain async:

        @shared_task(name=...)
        @async_task
        async def my_task(...): ...
    """
    sync_func = async_to_sync(func)
    functools.wraps(func)(sync_func)
    return sync_func
