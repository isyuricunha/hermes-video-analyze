---
name: analyzing-video
description: Analyze authorized videos through the configured video model.
---

# Analyzing video

Use video_analyze for questions about a video that the user has authorized the configured provider to process. The plugin routes this tool through its separate video auxiliary task rather than the image vision task.

Provide video_url (a supported URL or local path accepted by the native video tool) and a focused question. For a large or long input, select the relevant excerpt or compress a disposable copy if authorized; preserve the original. Respect the native format and payload limits.

The video is transferred to the configured auxiliary model. Do not process private footage or credentials outside the user's authorized scope. Do not change models, endpoints, or paid usage limits to work around an error. Check the returned success, analysis and model fields. Model observations can be wrong; distinguish visible evidence from inference, verify important claims, and report unsupported formats, unavailable providers or size failures accurately. Do not pass off image-only sampling as a full video analysis.
