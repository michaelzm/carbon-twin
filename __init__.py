"""Carbon Twin for Hermes Agent: learns how its owner writes and thinks in the chat, and lets the agent answer the same way.
This file only connects the engine with Hermes through the plugin SDK: three hooks, one command, the model Hermes uses."""
import json
import logging
import re

from hermes_sdk import CommandContext, HookContext, ModelOutput, Plugin, SetupContext, model, turn
from hermes_sdk.hooks import AddContext, TurnInput, TurnReply

from . import archive
from .engine import Twin

log = logging.getLogger("carbon-twin")
plugin = Plugin()
twins = {}                          # one per Hermes profile, made in setup
NO_CHAT = {"email", "homeassistant", "ntfy", "a2a", "raft"}        # platforms where nobody chats: letters, events, other agents


def _language(services):
    want = str(services.settings.get("language", "auto") or "auto").lower()
    if want == "auto": want = str(services.host_settings.get("display.language") or "en").lower()
    return want[:2] if want[:2] in ("en", "de") else "en"


def _ask(llm):
    def ask(instructions, text, schema, max_tokens):
        """one structured answer from the model Hermes uses; a second try with a little more freedom if it was not usable"""
        for temperature in (.3, .6):
            try: r = llm.structured(instructions, [text], schema=schema, max_tokens=max_tokens, temperature=temperature, timeout=180, purpose="carbon-twin")
            except ValueError: continue                                  # JSON, but not in the form that was asked for
            got = r.data
            if not isinstance(got, dict) and (m := re.search(r"\{.*\}", r.text or "", re.S)):
                try: got = json.loads(m[0])
                except ValueError: got = None
            if isinstance(got, dict): return got
        return None
    return ask


@plugin.setup
def start(ctx: SetupContext):
    s = ctx.services
    archive.move(s.legacy_data_dir, s.data_dir)
    twin = Twin(s.data_dir, _ask(s.llm), _language(s), 60 * float(s.settings.get("quiet_minutes", 3)), archive.reader(s.sessions), bool(s.settings.get("read_archive", False)))
    twin.places = {str(p).lower() for p in s.settings.get("platforms", None) or []}
    twins[s.profile] = twin

    def stop():
        twin.stop()
        if twins.get(s.profile) is twin: del twins[s.profile]
    ctx.on_cleanup(stop)


def _here(twin, chat, platform):
    """the platforms from the settings; without a list every messenger, but not the terminal"""
    return platform in twin.places if twin.places else bool(chat.origin) and platform not in NO_CHAT


def _typed_by_a_person(chat):
    """no sub-agent, no background job, no notice of a machine, no group chat"""
    return not (chat.in_delegated_child() or chat.fork_origin or chat.turn_origin or chat.cron) and (chat.chat_type or "dm") == "dm"


@plugin.on(turn.before_start)
def before(ctx: HookContext, event: TurnInput):
    try:
        twin, p = twins[ctx.services.profile], str(event.platform or "").lower()
        if not event.turn_id or not _here(twin, ctx.session, p) or not _typed_by_a_person(ctx.session): return None
        text = twin.incoming(event.user_message, p, event.sender_id, event.session_id, event.turn_id, event.conversation_history)
        return AddContext(text) if text else None
    except Exception: log.warning("skipped for this message", exc_info=True)


@plugin.on(model.output)            # without hold_stream: if this ever fails, the reply goes out as it was
def finished(ctx: HookContext, event: ModelOutput):
    try: return twins[ctx.services.profile].outgoing(event.response_text, event.turn_id)
    except Exception: log.warning("reply left as it is", exc_info=True)


@plugin.on(turn.reply_ready)
def after(ctx: HookContext, event: TurnReply):
    if twin := twins.get(ctx.services.profile): twin.done(event.turn_id)


@plugin.command("twin", "What Carbon Twin knows about the way you write", args_hint="[off|light|full|forget 2|learn|import|card|delete]", busy_policy="dispatch")
def command(ctx: CommandContext, raw_args: str):
    chat = ctx.session.origin       # None in a terminal or in the app: one person, no sender
    return twins[ctx.services.profile].command(raw_args, (chat.platform if chat else ctx.platform or "cli").lower(), chat.user_id if chat else "")
