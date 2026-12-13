# Hermes Video Analyze

Route Hermes' video_analyze tool to a dedicated auxiliary.video model instead of the shared image-vision route. This plugin deliberately reuses native video materialization, MIME detection, payload limits and URL safety; it does not provide a new video downloader.

## Purpose and use cases

Keep image and video analysis routes separate while reusing Hermes' native video processing and safety helpers. Use an explicitly authorized model and tool-override permission rather than a parallel download pipeline.

Typical use cases:

- Analyze an approved video clip with a video-capable model.
- Keep the existing image-vision model while selecting a different model for video.
- Ask targeted questions about visual activity in an authorized video input.

## Install

    hermes plugins install isyuricunha/hermes-video-analyze --no-enable

Requires Hermes Agent 1.0.0 or a compatible later 1.x release exposing the native vision_tools helpers and auxiliary task API. Configure the dedicated video model and explicitly permit the built-in tool override:

    auxiliary:
      video:
        provider: auto
        model: ""
        timeout: 180
    plugins:
      entries:
        video-analyze:
          allow_tool_override: true

Replace auto and the empty model with an authorized configured video-capable route. After reviewing and explicitly granting the override, enable the plugin:

    hermes plugins enable video-analyze --allow-tool-override

Enable the video toolset through native Hermes settings. This override is intentional; do not grant unrelated plugins override permission. Provider/model capabilities and pricing must be verified by the operator. Without compatible host helpers, the plugin leaves the built-in tool untouched.

## Usage and boundaries

Use video_analyze with video_url and question. Supported inputs and sizes depend on the native Hermes video helpers. Authorized video data is sent to the configured video model. A model response is not proof of accuracy. The plugin returns success, analysis and model, preserves image vision settings, and removes native temporary video files. No paid calls are made by the offline tests.

The bundled skill video-analyze:analyzing-video is available through skill_view. Test with python -B -m unittest discover -s tests. Native compatibility should be validated on the actual Hermes build before enabling the override.

## License

AGPL-3.0-only.

### Hermes 1.0 compatibility

In Hermes 1.0.3, the built-in video handler still invokes the vision auxiliary lane. Keep this dedicated video route when image and video providers differ. The isolated Plugin Doctor deliberately does not load operator override grants; the native compatibility suite verifies both denied and explicitly granted registration. No provider inference is required by those tests.

## Release automation

After the test jobs pass on `main`, the workflow runs `@semantic-release/core` with locked dependencies under `release/`. Conventional Commits determine the next stable version. A release updates the version stamps and changelog, then verifies the Git tag and GitHub release. CI and documentation changes alone do not require a version bump.

Run `node --test release/manifest.test.mjs` from the checkout root with Node.js 26 to check version handling without publishing. After a release, fast-forward a clean development checkout with `git pull --ff-only`. Update the installed plugin separately with `hermes plugins update video-analyze`.

If publication stops after a version commit, compare the tested commit, changelog, tag, Git notes and GitHub release before retrying. Restore only missing artifacts from the verified release commit. Never move a published tag.
