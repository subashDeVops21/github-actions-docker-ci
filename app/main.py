import os
import socket
import time

from flask import Flask, jsonify

START_TIME = time.time()


def create_app() -> Flask:
    app = Flask(__name__)

    @app.get("/health")
    def health():
        return jsonify(status="ok")

    @app.get("/info")
    def info():
        return jsonify(
            host=socket.gethostname(),
            version=os.getenv("APP_VERSION", "dev"),
            uptime_seconds=int(time.time() - START_TIME),
        )

    @app.get("/disk/<path:mount>")
    def disk(mount):
        path = "/" + mount
        if not os.path.exists(path):
            return jsonify(error="path not found"), 404
        stat = os.statvfs(path) if hasattr(os, "statvfs") else None
        if stat is None:
            return jsonify(error="not supported on this OS"), 501
        free_pct = round(stat.f_bavail / stat.f_blocks * 100, 1)
        return jsonify(path=path, free_percent=free_pct)

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")))
