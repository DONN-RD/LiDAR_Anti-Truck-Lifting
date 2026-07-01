# Label Studio Semantic Task Package

- Output directory: `<REPO_ROOT>\labels\label_studio_semantic`
- Task count: 315
- Mode: full

## Files

- Import tasks: `<REPO_ROOT>\labels\label_studio_semantic\label_studio_tasks.json`
- Label config: `<REPO_ROOT>\labels\label_studio_semantic\label_config.xml`
- Profiles: `<REPO_ROOT>\labels\label_studio_semantic\profiles`
- Images: `<REPO_ROOT>\labels\label_studio_semantic\images`

## Start Label Studio

Use the generated ASCII script:

`cmd /c scripts\run_label_studio_semantic.cmd`

Then create a project, paste label_config.xml, and import label_studio_tasks.json.

## Important Boundary

- Pseudo spans are weak suggestions only.
- Gold labels are created only after human review in Label Studio.
- Event-level alarm/safe labels already exist and are not part of this semantic annotation task.
- Local file serving root should be `<REPO_ROOT>\labels`.
