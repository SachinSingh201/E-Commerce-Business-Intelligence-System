import os
from pathlib import Path
from flask import Flask, render_template

BASE_DIR = Path(__file__).resolve().parent
app = Flask(
    __name__,
    template_folder=str(BASE_DIR / "templates"),
    static_folder=str(BASE_DIR / "static"),
)

# PUBLIC_API_URL is what the browser calls; falls back to API_URL or relative/localhost
PUBLIC_API_URL = os.getenv("PUBLIC_API_URL", "http://localhost:8000/api")
PUBLIC_WS_URL = os.getenv(
    "PUBLIC_WS_URL",
    PUBLIC_API_URL.replace("https://", "wss://").replace("http://", "ws://") + "/ws",
)


@app.context_processor
def inject_api_config():
    return {
        "api_url": PUBLIC_API_URL,
        "ws_url": PUBLIC_WS_URL,
    }


@app.route("/")
def index():
    return render_template("dashboard.html", active_page="dashboard")


@app.route("/operations")
def operations():
    return render_template("operations.html", active_page="operations")


@app.route("/customers")
def customers():
    return render_template("customers.html", active_page="customers")


@app.route("/forecast")
def forecast():
    return render_template("forecast.html", active_page="forecast")


@app.route("/upload")
def upload():
    return render_template("upload.html", active_page="upload")


@app.route("/health")
def health():
    return {"status": "healthy", "service": "ecommerce-bi-frontend"}


if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    debug = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    app.run(host="0.0.0.0", port=port, debug=debug)
