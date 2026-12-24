"""Standalone host for the AstrBot handlers. Does not import or patch AstrBot."""
import logging
from dataclasses import dataclass
from types import SimpleNamespace

logger = logging.getLogger("bili")
Context = object


class Star:
    def __init__(self, context):
        self.context = context


def register(*metadata):
    def decorate(cls):
        cls.metadata = metadata
        return cls
    return decorate


class filter:
    EventMessageType = SimpleNamespace(ALL="all")
    PermissionType = SimpleNamespace(ADMIN="admin")

    @staticmethod
    def command(name, alias=()):
        def decorate(fn):
            fn.commands = {name, *alias}
            return fn
        return decorate

    @staticmethod
    def permission_type(role):
        def decorate(fn):
            fn.role = role
            return fn
        return decorate

    @staticmethod
    def event_message_type(kind):
        def decorate(fn):
            fn.event_kind = kind
            return fn
        return decorate


def segment(kind, value):
    return {"type": kind, "data": {"text" if kind == "text" else "file": value}}


class Comp:
    Plain = staticmethod(lambda text: segment("text", text))
    Image = SimpleNamespace(fromURL=lambda url: segment("image", url))
    Video = SimpleNamespace(fromFileSystem=lambda path: segment("video", path))


@dataclass
class MessageChain:
    chain: list


class AstrMessageEvent:
    def __init__(self, text, raw, group, send):
        self.message_str = text
        self.message_obj = SimpleNamespace(raw_message=raw, group_id=group, message=[])
        self.send = send
        self.stopped = False

    def stop_event(self):
        self.stopped = True

    def plain_result(self, text):
        return MessageChain([Comp.Plain(text)])

    def image_result(self, path):
        return MessageChain([segment("image", path)])

    def chain_result(self, chain):
        return MessageChain(chain)


async def dispatch(plugin, event, admin=False, handler=None):
    if handler is None:
        command = event.message_str.strip().lstrip("/!！").split(maxsplit=1)
        handler = plugin.on_message
        for name, fn in vars(type(plugin)).items():
            if command and command[0] in getattr(fn, "commands", ()):
                handler = getattr(plugin, name)
                break
    if getattr(handler, "role", None) and (not admin or event.message_obj.group_id):
        return
    async for result in handler(event):
        await event.send(result)
