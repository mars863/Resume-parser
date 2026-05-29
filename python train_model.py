from flask import Flask, request, jsonify
import pickle
import pandas as pd

app = Flask(__name__)

# Load trained model
with open("model.pkl", "rb") as f:
    model = pickle.load(f)

@app.route("/")
def home():
    return "AI Hiring Backend Running"

@app.route("/predict", methods=["POST"])
def predict():

    data = request.json

    input_data = pd.DataFrame([data])

    prediction = model.predict(input_data)[0]

    probability = model.predict_proba(input_data)[0][1]

    result = {
        "prediction": int(prediction),
        "probability": round(float(probability) * 100, 2)
    }

    return jsonify(result)

if __name__ == "__main__":
    app.run(debug=True)