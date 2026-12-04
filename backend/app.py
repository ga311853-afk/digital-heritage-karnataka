
from flask import Flask, jsonify
from flask_cors import CORS

app = Flask(__name__)

# Allow our React frontend to communicate with Flask
CORS(app, origins=["http://localhost:5173"])

# Test endpoint
@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({
        "status": "success",
        "message": "Digital Heritage Karnataka backend is running!"
    })

# Temporary heritage sample data
heritage_sites = [
    {
        "id": 1,
        "name": "Hampi",
        "district": "Vijayanagara",
        "category": "Monuments",
        "dynasty": "Vijayanagara Empire"
    },
    {
        "id": 2,
        "name": "Mysore Palace",
        "district": "Mysuru",
        "category": "Palaces",
        "dynasty": "Wodeyar Dynasty"
    },
    {
        "id": 3,
        "name": "Belur Temple",
        "district": "Hassan",
        "category": "Temples",
        "dynasty": "Hoysala Dynasty"
    }
]

# Heritage API
@app.route("/api/heritage", methods=["GET"])
def get_heritage():
    return jsonify(heritage_sites)

if __name__ == "__main__":
    app.run(debug=True, port=5000)