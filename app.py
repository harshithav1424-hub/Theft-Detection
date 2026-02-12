from flask import Flask, render_template, jsonify
import subprocess
import sys

app = Flask(__name__)

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/run", methods=["POST"])
def run_webcam():
    try:
        subprocess.Popen([sys.executable, "webcam_test.py"])
        return jsonify({"message": "Webcam program started"})
    except Exception as e:
        return jsonify({"message": str(e)}), 500

if __name__ == "__main__":
    app.run(debug=True)
