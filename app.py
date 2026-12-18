
from flask import Flask, request, jsonify, send_from_directory

from main import (
    process_repository,
    get_file_content,
    answer_question
)

app = Flask(__name__)


# Display frontend
@app.route("/")
def home():
    return send_from_directory("templates", "final.html")


# Analyze GitHub repository
@app.route("/api/analyze", methods=["POST"])
def analyze_repository():
    try:
        data = request.get_json(silent=True) or {}

        repo_url = data.get("repo_url")

        if not repo_url:
            return jsonify({"error": "Repository URL is required"}), 400

        result = process_repository(repo_url)

        return jsonify(result)

    except Exception as e:
        print("ANALYZE ERROR:", repr(e))
        return jsonify({"error": str(e)}), 500


# Get selected file
@app.route("/api/file", methods=["POST"])
def get_file():
    try:
        data = request.get_json(silent=True) or {}

        file_path = data.get("file_path")

        if not file_path:
            return jsonify({"error": "File path is required"}), 400

        content = get_file_content(file_path)

        return jsonify({"content": content})

    except Exception as e:
        print("FILE ERROR:", repr(e))
        return jsonify({"error": str(e)}), 500


# Ask AI question
@app.route("/api/chat", methods=["POST"])
def chat():
    try:
        data = request.get_json(silent=True) or {}

        question = data.get("question")
        selected_file = data.get("selected_file")

        if not question:
            return jsonify({"error": "Question is required"}), 400

        answer = answer_question(question, selected_file)

        return jsonify({"answer": answer})

    except Exception as e:
        print("CHAT ERROR:", repr(e))
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(debug=True, port=5001, use_reloader=False)
