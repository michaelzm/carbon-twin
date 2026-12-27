"""Carbon Twin for Hermes Agent: learns how its owner writes and thinks in the chat, and lets the agent answer the same way.
This file only connects the engine with Hermes: three hooks, one command, the Hermes model."""
import json
import logging
import re

log = logging.getLogger("carbon-twin")


def _typed_by_a_person(ctx):
    """no sub-agent, no background job, no notice of a machine, no group chat"""
    if ctx.in_delegated_child() or ctx.fork_origin() or ctx.turn_origin(): return False
    try:
        from gateway.session_context import get_session_env
        return (get_session_env("HERMES_SESSION_CHAT_TYPE", "") or "dm") == "dm"
    except ImportError: return True


def _language(ctx):
    want = str(ctx.get_config("language", "auto") or "auto").lower()
    if want == "auto":
        try:
            from hermes_cli.config import load_config
            want = str(((load_config() or {}).get("display") or {}).get("language") or "en").lower()
        except Exception: want = "en"
    return want[:2] if want[:2] in ("en", "de") else "en"


def _ask(ctx):
    def ask(instructions, text, schema, max_tokens):
        """one structured answer from the model Hermes uses; a second try with a little more freedom if it was not usable"""
        for temperature in (.3, .6):
            r = ctx.llm.complete_structured(instructions=instructions, input=[{"type": "text", "text": text}], json_schema=schema, schema_name="carbon_twin",
                                            temperature=temperature, max_tokens=max_tokens, timeout=180, purpose="carbon-twin")
            got = r.parsed
            if not isinstance(got, dict) and (m := re.search(r"\{.*\}", r.text or "", re.S)):
                try: got = json.loads(m[0])
                except ValueError: got = None
            if isinstance(got, dict): return got
        return None
    return ask


def register(ctx):
    from .archive import past
    from .engine import Twin
    chats = {str(p).lower() for p in ctx.get_config("platforms", None) or ["signal"]}
    twin = Twin(ctx.state.data_dir, _ask(ctx), _language(ctx), 60 * float(ctx.get_config("quiet_minutes", 3)), past if ctx.get_config("read_archive", True) else None)

    def before(user_message=None, platform="", sender_id="", session_id="", turn_id="", conversation_history=(), **_):
        try:
            p = str(platform or "").lower()
            if p not in chats or not turn_id or not _typed_by_a_person(ctx): return None
            text = twin.incoming(user_message, p, sender_id, session_id, turn_id, conversation_history)
            return {"context": text} if text else None
        except Exception: log.warning("skipped for this message", exc_info=True)

    def finished(response_text=None, turn_id="", **_):
        try: return twin.outgoing(response_text, turn_id)
        except Exception: log.warning("reply left as it is", exc_info=True)

    def after(turn_id="", **_): twin.done(turn_id)

    def command(raw_args="", source=None, platform="", **_):
        p = str(getattr(getattr(source, "platform", None), "value", None) or platform or "cli").lower()
        return twin.command(raw_args, p, getattr(source, "user_id", "") or "")

    ctx.register_hook("pre_llm_call", before)
    ctx.register_hook("transform_llm_output", finished)         # without hold_stream: if this ever fails, the reply goes out as it was
    ctx.register_hook("post_llm_call", after)
    de = twin.ui == "de"
    ctx.register_command("twin", command, description="Was Carbon Twin über deine Art zu schreiben weiß" if de else "What Carbon Twin knows about the way you write",
                         args_hint="[aus|leicht|voll|vergiss 2|lernen|karte|löschen]" if de else "[off|light|full|forget 2|learn|card|delete]", busy_policy="dispatch")
    ctx.on_unload(twin.stop)
    return twin
