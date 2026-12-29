"""Carbon Twin for Hermes Agent: learns how its owner writes and thinks in the chat, and lets the agent answer the same way.
This file only connects the engine with Hermes through the plugin SDK: three hooks, one correction of the request, one command, the model Hermes uses."""
import contextvars
import json
import logging
import re
import threading

from hermes_sdk import CommandContext, HookContext, ModelOutput, Plugin, SetupContext, middleware, model, turn
from hermes_sdk.hooks import AddContext, TurnInput, TurnReply

from . import archive
from .engine import Twin, whole

log = logging.getLogger("carbon-twin")
plugin = Plugin()
twins = {}                          # one per Hermes profile, made in setup
WAIT = 24                           # seconds for saying a reply again. Hermes gives a plugin 30 and then throws the whole reply away; so rather the reply as it is, in time
NO_CHAT = {"email", "homeassistant", "ntfy", "a2a", "raft"}        # platforms where nobody chats: letters, events, other agents


# Its own entry under "auxiliary" in config.yaml: somebody is waiting for the pen, so the model answers at once instead of thinking first. Another model can be set there, too
plugin.auxiliary_task("carbon_twin", display_name="Carbon Twin", description="Says replies the way you would, and learns from your messages", defaults={"reasoning_effort": "none"})
# The pen for those who would rather wait a little longer: /twin think on. A call cannot choose how much the model thinks, only its task can
plugin.auxiliary_task("carbon_twin_think", display_name="Carbon Twin, thinking", description="Says replies the way you would, after thinking a little (/twin think on)", defaults={"reasoning_effort": "low"})


def _language(services):
    want = str(services.settings.get("language", "auto") or "auto").lower()
    if want == "auto": want = str(services.host_settings.get("display.language") or "en").lower()
    return want[:2] if want[:2] in ("en", "de") else "en"


def _ask(llm):
    def ask(instructions, text, schema, max_tokens, temperature=None, think=False):
        """one structured answer from the model Hermes uses. With a temperature somebody is waiting: one try, and not for long; otherwise a second one with a little more freedom"""
        for heat in (.3, .6) if temperature is None else (temperature,):
            try: r = llm.structured(instructions, [text], schema=schema, max_tokens=max_tokens, temperature=heat, timeout=180 if temperature is None else 25, purpose="carbon-twin", task="carbon_twin_think" if think else "carbon_twin")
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


@plugin.middleware(middleware.llm_request)
def history(ctx: middleware.MiddlewareContext, event: middleware.ModelRequest):
    """the agent sees its own replies whole, not only the last of the separate messages. It must never fail: Hermes would not send the request then"""
    try:
        messages = event.request.get("messages")
        new = whole(messages) if isinstance(messages, list) else None
        return middleware.ReplaceRequest(request={**event.request, "messages": new}) if new else None
    except Exception: log.warning("history left as it is", exc_info=True)


def in_time(work, seconds=None):
    """what work(late) returns, or None if it takes too long (a busy model, a busy disk): it goes on by itself then, and nobody waits for it"""
    got, late, run = [], threading.Event(), contextvars.copy_context().run

    def job():
        try: got.append(run(work, late.is_set))
        except Exception: log.warning("reply left as it is", exc_info=True); got.append(None)
    t = threading.Thread(target=job, daemon=True, name="carbon-twin-pen")
    t.start(); t.join(WAIT if seconds is None else seconds)
    if got: return got[0]
    late.set(); log.warning("saying it again took too long, reply left as it is")


@plugin.on(model.output, hold_stream=True)      # the pen says the reply again, so nobody should see the first version
def finished(ctx: HookContext, event: ModelOutput):
    try:
        twin, text, turn = twins[ctx.services.profile], event.response_text, event.turn_id
        apart = bool(ctx.services.settings.get("separate_messages", True))
        new = in_time(lambda late: twin.outgoing(text, turn, late, apart))
        if not new: return None
        if not apart: return "\n".join(new)                             # switched off: one message, a line for each
        for i, message in enumerate(new[:-1]):                          # one after the other, the way they type; the last one is the reply itself
            if not ctx.session.post(message).ok: return "\n".join(new[i:])
        return new[-1]
    except Exception: log.warning("reply left as it is", exc_info=True)


@plugin.on(turn.reply_ready)
def after(ctx: HookContext, event: TurnReply):
    if twin := twins.get(ctx.services.profile): twin.done(event.turn_id)


@plugin.command("twin", "What Carbon Twin knows about the way you write and think", args_hint="[ask ...|ideas|why|off|light|full|forget 2|learn|import|card|delete]", busy_policy="dispatch")
def command(ctx: CommandContext, raw_args: str):
    chat = ctx.session.origin       # None in a terminal or in the app: one person, no sender
    return twins[ctx.services.profile].command(raw_args, (chat.platform if chat else ctx.platform or "cli").lower(), chat.user_id if chat else "")
