import os
import json
import pandas as pd
import joblib
from flask import Flask, request, jsonify, render_template

from model_pipeline import build_and_train_pipeline, TextCombiner, EmailFeatureExtractor
from features import get_email_features

app = Flask(__name__)

DATASET_PATH = "emails_dataset.csv"
MODEL_PATH = "pipeline.joblib"
METRICS_PATH = "metrics.json"

# State variables for loaded model and metrics
model_pipeline = None
model_metrics = None

def init_model(force_retrain=False):
    """
    Initializes the model. If dataset or model doesn't exist, generates/trains them.
    Loads the trained model pipeline and saved metrics into memory.
    """
    global model_pipeline, model_metrics
    
    # 1. Ensure dataset exists
    if not os.path.exists(DATASET_PATH):
        print("Dataset not found. Running generate_dataset.py...")
        import generate_dataset
        generate_dataset.main()
        
    # 2. Train if model or metrics file doesn't exist, or if forced
    if force_retrain or not os.path.exists(MODEL_PATH) or not os.path.exists(METRICS_PATH):
        print("Model or metrics not found, or retraining requested. Training model...")
        model_pipeline, metrics = build_and_train_pipeline(DATASET_PATH, MODEL_PATH)
        model_metrics = metrics
        with open(METRICS_PATH, "w") as f:
            json.dump(metrics, f, indent=4)
        print("Training complete and metrics saved.")
    else:
        # Load from disk
        print("Loading existing model pipeline and metrics...")
        model_pipeline = joblib.load(MODEL_PATH)
        with open(METRICS_PATH, "r") as f:
            model_metrics = json.load(f)
        print("Model pipeline and metrics loaded successfully.")

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/stats", methods=["GET"])
def get_stats():
    """
    Returns the accuracy, confusion matrix, and top feature importances of the model.
    """
    global model_metrics
    if model_metrics is None:
        init_model()
    return jsonify(model_metrics)

@app.route("/api/classify", methods=["POST"])
def classify_email():
    """
    Classifies a user-provided email sample.
    """
    global model_pipeline
    if model_pipeline is None:
        init_model()
        
    data = request.json
    if not data:
        return jsonify({"error": "No input data provided"}), 400
        
    sender = data.get("sender", "").strip()
    subject = data.get("subject", "").strip()
    body = data.get("body", "").strip()
    
    # Extract features for explanation / highlights
    heuristics = get_email_features(sender, subject, body)
    
    # Run classification pipeline
    input_df = pd.DataFrame([{
        "sender": sender,
        "subject": subject,
        "body": body
    }])
    
    # Predict probabilities
    try:
        proba = model_pipeline.predict_proba(input_df)[0][1] # Probability of being phishing
        prediction = int(model_pipeline.predict(input_df)[0])
    except Exception as e:
        return jsonify({"error": f"Inference failed: {str(e)}"}), 500
        
    # Generate human-readable explanations based on heuristics
    reasons = []
    if heuristics["has_ip_url"]:
        reasons.append({"type": "danger", "message": "Contains a link with an IP address (e.g. http://192.168.x.x) - highly characteristic of scam servers."})
    if heuristics["is_suspicious_tld"]:
        reasons.append({"type": "danger", "message": "Sender email domain uses a suspicious or uncommon top-level domain (TLD) like .xyz, .cc, or .info."})
    if heuristics["has_suspicious_domain_word"]:
        reasons.append({"type": "warning", "message": "Sender domain contains security/billing terms (e.g. 'paypal-support', 'security-login') but may not be official."})
    if heuristics["urgent_word_count"] > 1:
        reasons.append({"type": "warning", "message": f"Contains multiple urgent or threat-oriented keywords ({heuristics['urgent_word_count']} occurrences)."})
    if heuristics["has_http_instead_of_https"] and heuristics["url_count"] > 0:
        reasons.append({"type": "warning", "message": "Contains unencrypted 'http://' links instead of secure 'https://' links."})
    if heuristics["subject_all_caps"]:
        reasons.append({"type": "info", "message": "The subject line is written in ALL CAPS, which is often used to pressure recipients."})
        
    if not reasons:
        reasons.append({"type": "success", "message": "No obvious phishing flags or suspicious heuristics were triggered."})

    return jsonify({
        "prediction": "Phishing" if prediction == 1 else "Safe",
        "probability": float(proba),
        "heuristics": heuristics,
        "reasons": reasons
    })

@app.route("/api/dataset", methods=["GET", "POST"])
def manage_dataset():
    """
    GET: Returns a paginated list of dataset samples with search capability.
    POST: Appends a new training sample to the dataset CSV.
    """
    if request.method == "GET":
        page = int(request.args.get("page", 1))
        limit = int(request.args.get("limit", 10))
        search = request.args.get("search", "").strip().lower()
        label_filter = request.args.get("label", "all")
        
        if not os.path.exists(DATASET_PATH):
            return jsonify({"emails": [], "total": 0})
            
        df = pd.read_csv(DATASET_PATH)
        df['sender'] = df['sender'].fillna('')
        df['subject'] = df['subject'].fillna('')
        df['body'] = df['body'].fillna('')
        
        # Apply filters
        if label_filter != "all":
            df = df[df['label'] == int(label_filter)]
            
        if search:
            df = df[
                df['sender'].str.lower().str.contains(search) |
                df['subject'].str.lower().str.contains(search) |
                df['body'].str.lower().str.contains(search)
            ]
            
        total = len(df)
        
        # Paginate
        start = (page - 1) * limit
        end = start + limit
        paginated_df = df.iloc[start:end]
        
        emails = []
        for index, row in paginated_df.iterrows():
            emails.append({
                "id": int(index),
                "sender": row['sender'],
                "subject": row['subject'],
                "body": row['body'],
                "label": int(row['label'])
            })
            
        return jsonify({
            "emails": emails,
            "total": total,
            "page": page,
            "limit": limit
        })
        
    elif request.method == "POST":
        data = request.json
        if not data:
            return jsonify({"error": "No input data provided"}), 400
            
        sender = data.get("sender", "").strip()
        subject = data.get("subject", "").strip()
        body = data.get("body", "").strip()
        label = data.get("label")
        
        if label is None or label not in [0, 1]:
            return jsonify({"error": "Valid label (0 or 1) is required"}), 400
        if not sender or not subject or not body:
            return jsonify({"error": "Sender, Subject, and Body are required fields"}), 400
            
        # Append to CSV
        new_row = pd.DataFrame([{
            "sender": sender,
            "subject": subject,
            "body": body,
            "label": int(label)
        }])
        
        new_row.to_csv(DATASET_PATH, mode='a', header=False, index=False, encoding='utf-8')
        
        # Update metrics locally to reflect new count
        global model_metrics
        if model_metrics:
            model_metrics["dataset_size"] += 1
            if label == 1:
                model_metrics["phishing_count"] += 1
            else:
                model_metrics["safe_count"] += 1
            with open(METRICS_PATH, "w") as f:
                json.dump(model_metrics, f, indent=4)
                
        return jsonify({"success": True, "message": "Email sample successfully added to dataset."})

@app.route("/api/train", methods=["POST"])
def retrain_model():
    """
    Triggers model retraining.
    """
    try:
        init_model(force_retrain=True)
        return jsonify({
            "success": True, 
            "message": "Model retrained successfully on the updated dataset.",
            "metrics": model_metrics
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

if __name__ == "__main__":
    # Ensure model is initialized on startup
    init_model()
    # Run server
    app.run(host="127.0.0.1", port=5000, debug=True)
