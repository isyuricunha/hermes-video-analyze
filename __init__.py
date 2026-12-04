"""video-analyze: give ``video_analyze`` its own auxiliary route.

The built-in tool sends video through ``auxiliary.vision`` (``task="vision"``), so a vision
backend that cannot read video (Codex Responses, most image-only models) makes it fail and there
is no way to point video at a different provider. This plugin replaces the built-in handler with
one that calls the plugin-registered ``auxiliary.video`` slot instead:

    auxiliary:
      video:
        provider: auto
        model: ""
        timeout: 180

Configure an authorized video-capable model explicitly before using the tool.

Source resolution (local path, terminal backend, HTTP download, SSRF guard, 50 MB cap) is reused
from ``tools.vision_tools`` so behaviour matches the built-in tool. Needs
``plugins.entries.video-analyze.allow_tool_override: true`` and the ``video`` toolset enabled.
"""
from __future__ import annotations

import json
import logging
import re
from typing import Any

logger = logging.getLogger(__name__)

TASK_KEY = "video"
TOOL_NAME = "video_analyze"
TOOLSET = "video"
DEFAULTS = {"provider": "auto", "model": "", "timeout": 180}

PROMPT = (
    "Describe what happens in this video: visual content, motion, on-screen text and scene "
    "changes, in the order they occur. Report only what is actually visible or audible; if "
    "something is unclear, say so instead of guessing. Then answer this question:\n\n{question}"
)

_THINK = re.compile(r"<think>.*?</think>", re.S)


def _host() -> Any:
    """The Hermes internals this plugin reuses, in one place. A Hermes update that moves them
    fails here (at load), and the plugin then leaves the built-in tool untouched."""
    from tools import vision_tools as vt
    for name in ("_materialize_video", "_detect_video_mime_type", "_video_to_base64_data_url",
                 "_media_messages", "_unsupported_video_format", "_MAX_VIDEO_BASE64_BYTES",
                 "VIDEO_ANALYZE_SCHEMA"):
        if not hasattr(vt, name):
            raise ImportError(f"tools.vision_tools.{name} is gone")
    return vt


def _fail(message: str) -> str:
    return json.dumps({"success": False, "error": message, "analysis": message}, ensure_ascii=False)


def register(ctx: Any) -> None:
    try:
        vt = _host()
    except Exception as exc:
        logger.warning("video-analyze: host helpers unavailable (%s); built-in video_analyze kept", exc)
        return

    from pathlib import Path
    ctx.register_skill('analyzing-video', Path(__file__).resolve().parent / "skills" / 'analyzing-video' / "SKILL.md", description='Analyze authorized videos through the configured video model.')
    ctx.register_auxiliary_task(
        TASK_KEY,
        display_name="Video",
        description="Video understanding for the video_analyze tool",
        defaults=dict(DEFAULTS),
    )

    async def handle(args: dict, **kw: Any) -> str:
        args = args or {}
        video_url = str(args.get("video_url") or "").strip()
        question = str(args.get("question") or "").strip()
        if not video_url:
            return _fail("video_url is required")
        temp_paths: list = []
        try:
            path = await vt._materialize_video(video_url, kw.get("task_id"), temp_paths)
            mime = vt._detect_video_mime_type(path)
            if not mime:
                return _fail(vt._unsupported_video_format(path.suffix))
            data_url = vt._video_to_base64_data_url(path, mime_type=mime)
            if len(data_url) > vt._MAX_VIDEO_BASE64_BYTES:
                return _fail(
                    f"Video too large: base64 payload is {len(data_url) / (1024 * 1024):.1f} MB "
                    f"(limit {vt._MAX_VIDEO_BASE64_BYTES / (1024 * 1024):.0f} MB). Compress or trim it and retry.")
            messages = vt._media_messages(PROMPT.format(question=question), "video_url", data_url)
            result = await ctx.llm.acomplete(messages, task=TASK_KEY, purpose="video_analyze")
            analysis = _THINK.sub("", getattr(result, "text", "") or "").strip()
            model = "/".join(p for p in (getattr(result, "provider", ""), getattr(result, "model", "")) if p)
            if not analysis:
                return _fail(f"The video model ({model or 'unknown'}) returned an empty reply.")
            return json.dumps({"success": True, "analysis": analysis, "model": model}, ensure_ascii=False)
        except Exception as exc:
            logger.warning("video_analyze failed (%s)", type(exc).__name__)
            return _fail("Video analysis failed; check the configured provider, format and native limits")
        finally:
            for p in temp_paths:
                try:
                    if p and p.exists():
                        p.unlink()
                except Exception:
                    pass

    ctx.register_tool(
        name=TOOL_NAME, toolset=TOOLSET, schema=vt.VIDEO_ANALYZE_SCHEMA, handler=handle,
        is_async=True, description=vt.VIDEO_ANALYZE_SCHEMA["description"], emoji="🎬", override=True,
    )
