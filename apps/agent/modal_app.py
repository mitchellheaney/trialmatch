"""Modal entrypoint for the agent service.

Dev:    uv run modal serve modal_app.py   (hot-reloading dev URL)
Deploy: uv run modal deploy modal_app.py
"""

import modal

image = (
    modal.Image.debian_slim(python_version="3.13")
    .uv_sync()
    .add_local_python_source("trialmatch_agent")
)

app = modal.App("trialmatch-agent", image=image)


@app.function()
@modal.asgi_app()
def api():
    from trialmatch_agent.api import app as fastapi_app

    return fastapi_app
