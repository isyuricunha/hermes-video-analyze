import importlib.util
import sys
from pathlib import Path
import unittest
from unittest.mock import Mock, patch
ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("plugin_under_test", ROOT / "__init__.py", submodule_search_locations=[str(ROOT)])
plugin = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = plugin
spec.loader.exec_module(plugin)

import json
import tempfile
from types import SimpleNamespace
from unittest.mock import AsyncMock

class VideoTests(unittest.IsolatedAsyncioTestCase):
    def test_incompatible_host_keeps_builtin(self):
        ctx=Mock()
        with patch.object(plugin,"_host",side_effect=ImportError("missing helpers")):
            plugin.register(ctx)
        ctx.register_tool.assert_not_called()
    async def test_native_materialization_and_dedicated_route(self):
        ctx=Mock()
        ctx.llm.acomplete=AsyncMock(return_value=SimpleNamespace(text="<think>hidden</think>Observed scene",provider="fixture",model="video"))
        with tempfile.TemporaryDirectory() as directory:
            temp=Path(directory)/"clip.mp4";temp.write_bytes(b"fixture")
            async def materialize(url,task_id,paths):
                paths.append(temp)
                return temp
            native=SimpleNamespace(_materialize_video=materialize,_detect_video_mime_type=lambda p:"video/mp4",
                _video_to_base64_data_url=lambda p,mime_type:"data:video/mp4;base64,Zml4dHVyZQ==",
                _MAX_VIDEO_BASE64_BYTES=10000, _media_messages=Mock(return_value=[]),
                VIDEO_ANALYZE_SCHEMA={"description":"Analyze video"})
            with patch.object(plugin,"_host",return_value=native):
                plugin.register(ctx)
            handler=ctx.register_tool.call_args.kwargs["handler"]
            result=json.loads(await handler({"video_url":"clip.mp4","question":"What is visible?"}))
            self.assertTrue(result["success"])
            self.assertEqual(result["analysis"],"Observed scene")
            self.assertFalse(temp.exists())
            self.assertEqual(ctx.llm.acomplete.call_args.kwargs["task"],"video")
            self.assertTrue(ctx.register_tool.call_args.kwargs["override"])
            self.assertTrue(ctx.register_skill.call_args.args[1].is_file())
            self.assertFalse(json.loads(await handler({}))["success"])
