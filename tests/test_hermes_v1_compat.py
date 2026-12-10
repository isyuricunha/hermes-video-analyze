"""Offline regression checks for the installed Hermes plugin contract."""
import importlib.util
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
import tempfile
import os

spec = importlib.util.spec_from_file_location("compat_plugin", Path(__file__).resolve().parents[1] / "__init__.py", submodule_search_locations=[str(Path(__file__).resolve().parents[1])])
plugin = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = plugin
spec.loader.exec_module(plugin)

class CompatibilityTests(unittest.TestCase):
    def test_native_override_requires_operator_grant(self):
        try:
            from hermes_cli.plugin_dev import _doctor_runtime, doctor_plugin
        except ImportError:
            self.skipTest("requires a native Hermes 1.0 runtime")
        path = Path(__file__).resolve().parents[1]
        self.assertFalse(doctor_plugin(path).ok)
        config = {"plugins": {"entries": {"video-analyze": {"allow_tool_override": True}}}}
        with patch("hermes_cli.config.load_config", return_value=config):
            with _doctor_runtime(path) as host:
                self.assertEqual(host.registered_tools, ("video_analyze",))
    def test_handler_uses_video_not_vision_lane(self):
        import asyncio, json
        from types import SimpleNamespace
        from unittest.mock import AsyncMock, MagicMock
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "fixture.mp4"
            file.write_bytes(b"fixture")
            vt = MagicMock()
            vt.VIDEO_ANALYZE_SCHEMA = {"description": "fixture"}
            vt._materialize_video = AsyncMock(return_value=file)
            vt._detect_video_mime_type.return_value = "video/mp4"
            vt._video_to_base64_data_url.return_value = "data:video/mp4;base64,AAAA"
            vt._MAX_VIDEO_BASE64_BYTES = 1000
            vt._media_messages.return_value = [{"role": "user", "content": "fixture"}]
            ctx = MagicMock()
            ctx.llm.acomplete = AsyncMock(return_value=SimpleNamespace(text="Observed video", provider="fixture", model="fixture"))
            with patch.object(plugin, "_host", return_value=vt):
                plugin.register(ctx)
            handler = ctx.register_tool.call_args.kwargs["handler"]
            result = json.loads(asyncio.run(handler({"video_url": str(file), "question": "What happened?"})))
            self.assertTrue(result["success"])
            self.assertEqual(ctx.llm.acomplete.call_args.kwargs["task"], "video")
            self.assertTrue(file.exists())
