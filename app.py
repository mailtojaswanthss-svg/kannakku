"""Flask routes only. The real work lives in the kannakku/ package."""

from flask import Flask, jsonify

app = Flask(__name__)


@app.get("/")
def index():
    return app.send_static_file("index.html")


@app.get("/health")
def health():
    return jsonify(ok=True)


@app.post("/api/turn")
def turn():
    return jsonify(error="/api/turn is not built yet"), 501


@app.post("/api/speak")
def speak():
    return jsonify(error="/api/speak is not built yet"), 501


if __name__ == "__main__":
    app.run()
