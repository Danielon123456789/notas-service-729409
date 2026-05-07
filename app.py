from flask import Flask, jsonify
from routes.notas import notas_bp
from metrics import cloudwatch_metrics
from config import APP_PORT, ENVIRONMENT

app = Flask(__name__)
app.register_blueprint(notas_bp)

# Instrumentacion automatica de metricas en TODAS las rutas
cloudwatch_metrics.install_flask_middleware(app)


@app.route('/health', methods=['GET'])
def health():
    return jsonify({
        "status": "ok",
        "service": "notas-service",
        "environment": ENVIRONMENT
    }), 200


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=APP_PORT, debug=False)
