# noinspection PyUnusedImports
import common_tools as tools
# noinspection PyUnusedImports
from action_callback import register_telegram_callback
from imports_base import *

from entities.entity import entity
from entities.ha import HA
# noinspection PyUnusedImports
from entities.msg_bucket import MsgBucket, DiscordMsgBucket

ha = HA()


def entity_not_exists(entity_id):
    _ = entity(entity_id)
    # return f"hass.states.get(f'{entity_id}') in {UNK_S} "
    # return f"{entity_id} in {UNK_S} "
    return f"(hass.states.get('{entity_id}') in {UNK_S}) "


def entity_exists_1(entity_id, debug=False):
    _ = entity(entity_id)
    # Keep the hass.states.get half. pyscript gives None for a missing entity only when the trigger watches its name.
    # In a @state_trigger with `watch=` that omits this entity, the bare name raises NameError.
    # The first half is false for a missing entity, so `and` never reads the bare name then.
    output = f"(hass.states.get('{entity_id}') not in {UNK_S} and {entity_id} not in {UNK_S}) "
    # output = f"{entity_id}.has_value()"
    if debug:
        log.debug(
            f"entity_exists: {output} entity {entity_id} state: {hass.states.get(entity_id)}"
        )

    return output


def entity_exists(*entity_ids, debug=False):
    if len(entity_ids) == 1:
        return entity_exists_1(entity_ids[0], debug=debug)

    output = ''
    for entity_id in entity_ids:
        _ = entity(entity_id)
        if output:
            output += " and "
        output += entity_exists_1(entity_id)

    if debug:
        log.debug(f"entity_exists: {output}")
        for entity_id in entity_ids:
            log.debug(f"entity {entity_id} state: {hass.states.get(entity_id)}")
    return output


def entity_on(entity_id, debug=False):
    e = entity(entity_id)
    if debug:
        estate = e.state()
        log.debug(f"entity_on for {entity_id}: {e}: {estate}")

    return f"({entity_id} in ('on', 'home')) "


def entity_changed(entity_id, to='on', old=None):
    """
    Return the trigger expression for one change of the entity to the state `to`.

    With `old`, the state before the change must be `old`. Without it, the state before must differ from `to`.

    @state_trigger(entity_changed(POWER, to='on', old='off'), watch=[POWER])
    """
    _ = entity(entity_id)
    if old is None:
        return f"({entity_id} == '{to}' and {entity_id}.old != '{to}') "

    return f"({entity_id} == '{to}' and {entity_id}.old == '{old}') "


def entity_not_on(entity_id):
    _ = entity(entity_id)
    # return f"(hass.states.get('{entity_id}') not in ('on', 'home') or {entity_id} not in ('on', 'home')) "
    return f"{entity_id} not in ('on', 'home') "


def entity_off(entity_id):
    _ = entity(entity_id)
    return f"({entity_id} in ('off', 'away')) "


def entity_not_off(entity_id):
    _ = entity(entity_id)
    # return f"(hass.states.get('{entity_id}') not in ('off', 'away') or {entity_id} not in ('off', 'away'))"
    return f"{entity_id} not in ('off', 'away') "


def speaker_idle(entity_id):
    _ = entity(entity_id)
    return f"({entity_id} in ('off', 'on', 'idle'))"


def entity_last_seen_not_older_than(entity_id: str, **kwargs):
    e = entity(entity_id)
    last_seen_older, _ = e.last_active_older_than(**kwargs)
    return not last_seen_older
