# noinspection PyUnusedImports
from random import randint, choice
# noinspection PyUnusedImports
from pprint import pprint, pformat
from pathlib import Path
# noinspection PyUnusedImports
from functools import lru_cache, partial
# noinspection PyUnusedImports
from datetime import datetime, timedelta, date
# noinspection PyUnusedImports
from typing import TYPE_CHECKING, Iterable, List, Dict, Collection, Callable, Any, Literal, Optional
# noinspection PyUnusedImports
from copy import copy
# noinspection PyUnusedImports
from homeassistant.util import dt as dt_util
# noinspection PyUnusedImports
from homeassistant.const import EVENT_CALL_SERVICE

# https://github.com/home-assistant/core/blob/master/homeassistant/helpers/template.py
# noinspection PyUnusedImports
import homeassistant.helpers.template as template

# https://github.com/home-assistant/core/blob/master/homeassistant/helpers/entity.py
# noinspection PyUnusedImports
import homeassistant.helpers.entity as entity_helper

import functools
# noinspection PyUnusedImports
from constants import *
# noinspection PyUnusedImports
from stubs.pyscript_builtins import *
# noinspection PyUnusedImports
from stubs.pyscript_generated import *

UNK_O = ('unavailable', 'unknown', 'null', None, 'none', 'None')
UNK_S = str(UNK_O)

UNK_O_OFF = (*UNK_O, 'off')
UNK_S_OFF = str(UNK_O_OFF)

MEDIA_PATH_BASE = Path('/config/www/media')
EXTERNAL_MEDIA_BASE = '/local/media/'


def _condition_true(expr):
    """Return the value of a condition expression right now, with the rules of a trigger expression."""
    try:
        return bool(eval(expr))
    except (NameError, AttributeError):
        # eval raises for a missing entity and for `.old`; a trigger expression gives None for both
        pass
    except Exception as e:
        log.warning(f"conditional: cannot evaluate {expr}: {type(e)} {e}")
        return True

    try:
        # a zero timeout is no timeout, so the wait gets a small one
        trig = task.wait_until(state_trigger=expr, state_check_now=True, timeout=0.01)
    except Exception as e:
        log.warning(f"conditional: cannot evaluate {expr}: {type(e)} {e}")
        return True

    return trig['trigger_type'] != 'timeout'


def conditional(*conditions, and_=True, debug=False):
    """
    @conditional(
        "sensor.example1 == 'on'",
        "sensor.example2 == 'off'",
        "sensor.example3 == 'on'",
    )

    The conditions apply to each trigger and to a service call of the function.
    """

    if not conditions:

        def decorator(fn):
            # pyscript runs the body of a functools.wraps wrapper, so pass on each trigger argument
            @functools.wraps(fn)
            def wrapper(*args, **kwargs):
                return fn(*args, **kwargs)

            return wrapper

        return decorator

    def decorator(fn):
        joint = 'and' if and_ else 'or'
        expr = ''
        for condition in conditions:
            if expr:
                expr += f" {joint} "

            # each condition in parentheses, so an `or` inside one condition cannot break the `and` between them
            expr += f"({condition})"

        if debug:
            log.debug(f"conditional: {expr}")
        expr = expr.strip()

        # pyscript runs the body of a functools.wraps wrapper, so pass on each trigger argument
        @functools.wraps(fn)
        @state_active(expr)
        def wrapper(*args, **kwargs):
            # pyscript does not apply @state_active to a service call, so test the conditions here
            if kwargs.get('trigger_type') == 'service' and not _condition_true(expr):
                log.info(f"{getattr(fn, '__name__', fn)}: service call dropped, a condition is false: {expr}")
                return None

            return fn(*args, **kwargs)

        return wrapper

    return decorator


def float_(obj, default=None):
    try:
        return float(obj)
    except:
        if default is not None:
            return default
        return -666.0


def int_(obj, default=None):
    try:
        return int(float(obj))
    except:
        if default is not None:
            return default
        return -666
