from pathlib import Path

# .../<project_root>/backend/src/app_settings/constants.py
#   parents[2] -> .../backend        (file storage lives here)
#   parents[3] -> .../<project_root>  (shared .env for frontend + backend)
BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_ROOT = Path(__file__).resolve().parents[3]

# The .env lives one level above `backend` and is shared with the frontend.
# Missing files are ignored by pydantic-settings.
# Inside Docker the values arrive as real env vars.
ENV_FILES = (PROJECT_ROOT / ".env", PROJECT_ROOT / ".env.dev")
