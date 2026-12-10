# Hermes Video Analyze

Route Hermes' video_analyze tool to a dedicated auxiliary.video model instead of the shared image-vision route. This plugin deliberately reuses native video materialization, MIME detection, payload limits and URL safety; it does not provide a new video downloader.

## Purpose and use cases

Keep image and video analysis routes separate while reusing Hermes' native video processing and safety helpers. Use an explicitly authorized model and tool-override permission rather than a parallel download pipeline.

Typical use cases:

- Analyze an approved video clip with a video-capable model.
- Keep the existing image-vision model while selecting a different model for video.
- Ask targeted questions about visual activity in an authorized video input.

## Install

    hermes plugins install isyuricunha/hermes-video-analyze --enable

Requires a compatible Hermes build exposing the native vision_tools helpers and auxiliary task API. Configure the dedicated video model and explicitly permit the built-in tool override:

    auxiliary:
      video:
        provider: auto
        model: ""
        timeout: 180
    plugins:
      entries:
        video-analyze:
          allow_tool_override: true

Replace auto and the empty model with an authorized configured video-capable route. Enable the video toolset through native Hermes settings. This override is intentional; do not grant unrelated plugins override permission. Provider/model capabilities and pricing must be verified by the operator. Without compatible host helpers, the plugin leaves the built-in tool untouched.

## Usage and boundaries

Use video_analyze with video_url and question. Supported inputs and sizes depend on the native Hermes video helpers. Authorized video data is sent to the configured video model. A model response is not proof of accuracy. The plugin returns success, analysis and model, preserves image vision settings, and removes native temporary video files. No paid calls are made by the offline tests.

The bundled skill video-analyze:analyzing-video is available through skill_view. Test with python -B -m unittest discover -s tests. Native compatibility should be validated on the actual Hermes build before enabling the override.

## License

AGPL-3.0-only.

### Hermes 1.0 compatibility

The built-in video handler still uses the vision provider lane. Keep this dedicated video route when image and video providers differ. The isolated Plugin Doctor deliberately does not load operator override grants; the native compatibility suite verifies both denied and explicitly granted registration. No provider inference is required by those tests.
