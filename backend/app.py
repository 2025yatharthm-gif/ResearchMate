"""Flask application factory and entry point for ResearchMate AI."""

from flask import Flask, jsonify
from flask_cors import CORS

from config import Config
from routes.health import health_bp
from routes.research import research_bp


def create_app(config_class=Config) -> Flask:
    """Create and configure the Flask application instance."""
    app = Flask(__name__)
    app.config.from_object(config_class)

    CORS(
        app,
        resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}},
    )

    app.register_blueprint(health_bp)
    app.register_blueprint(research_bp)

    @app.get("/")
    def index():
        return jsonify(
            {
                "service": "ResearchMate AI API",
                "status": "running",
                "health_endpoint": "/api/health",
            }
        )

    @app.errorhandler(404)
    def handle_not_found(_err):
        return jsonify({"error": "Endpoint not found.", "error_code": "NOT_FOUND"}), 404

    @app.errorhandler(405)
    def handle_method_not_allowed(_err):
        return (
            jsonify(
                {
                    "error": "HTTP method not allowed on this endpoint.",
                    "error_code": "METHOD_NOT_ALLOWED",
                }
            ),
            405,
        )

    return app


app = create_app()

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=app.config["PORT"],
        debug=app.config["FLASK_ENV"] == "development",
    )
