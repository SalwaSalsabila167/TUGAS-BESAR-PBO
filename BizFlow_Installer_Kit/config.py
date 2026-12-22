import os

APP_CONFIG = {
    "secret_key": os.getenv("BIZFLOW_SECRET", "bizflow-local-secret-key"),
    "host": "127.0.0.1",
    "port": 5000,
    "debug": False,
}
