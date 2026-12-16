"""In process event bus used by the API to tell the audit log and notifications what happened."""
from collections import defaultdict

_handlers = defaultdict(list)


def subscribe(kind, handler):
    _handlers[kind].append(handler)


def publish(kind, **payload):
    for handler in list(_handlers[kind]):
        handler(kind, payload)


def clear():
    _handlers.clear()
