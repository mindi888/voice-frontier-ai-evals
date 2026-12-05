# first-eval

A minimal Valkyrie evaluation: one agent, one task.

- `agent/` - agent that makes one model call and saves the answer
- `tasks/` - dataset; each subfolder is a task, `metric.py` averages rewards

## Setup
- Valkyrie org: team-50. Sandbox provider: modal.
- Model: nvidia/GLM-5.3-Flash-NVFP4 on the Modal shared endpoint `glm-flash`.
- The key is the Valkyrie secret `modal-model-key`. Never put key values in files.

## Commands
    valk dataset check tasks
    valk agent push agent
    valk dataset push first-eval/smoke tasks
    valk run start --agent simple-agent --dataset first-eval/smoke --provider modal --task-range 0:1 --concurrency 1 --follow

Runs cost money. Try one task before running more.
