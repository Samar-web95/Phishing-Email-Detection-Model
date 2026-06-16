import os
import joblib
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.pipeline import Pipeline, FeatureUnion
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, precision_recall_fscore_support, confusion_matrix

from features import get_feature_vector, FEATURE_KEYS

class TextCombiner(BaseEstimator, TransformerMixin):
    """
    Combines email subject and body into a single text block for TF-IDF vectorization.
    """
    def fit(self, X, y=None):
        return self
        
    def transform(self, X):
        # Handle input formats (DataFrame or dict)
        if isinstance(X, pd.DataFrame):
            return (X['subject'].fillna('') + " " + X['body'].fillna('')).tolist()
        elif isinstance(X, list) or isinstance(X, np.ndarray):
            return [str(row[1]) + " " + str(row[2]) for row in X]
        else:
            # Single dict
            return [str(X.get('subject', '')) + " " + str(X.get('body', ''))]

class EmailFeatureExtractor(BaseEstimator, TransformerMixin):
    """
    Custom Scikit-learn transformer to extract custom heuristic features from email fields.
    """
    def fit(self, X, y=None):
        return self
        
    def transform(self, X):
        features_list = []
        if isinstance(X, pd.DataFrame):
            for _, row in X.iterrows():
                features_list.append(get_feature_vector(row['sender'], row['subject'], row['body']))
        elif isinstance(X, list) or isinstance(X, np.ndarray):
            for row in X:
                features_list.append(get_feature_vector(row[0], row[1], row[2]))
        else:
            # Single item
            features_list.append(get_feature_vector(X.get('sender', ''), X.get('subject', ''), X.get('body', '')))
            
        return np.array(features_list)

def build_and_train_pipeline(data_path, model_path="pipeline.joblib"):
    """
    Builds the FeatureUnion pipeline, trains it, and saves it to disk.
    Returns the trained pipeline, test metrics, and feature importances.
    """
    if not os.path.exists(data_path):
        raise FileNotFoundError(f"Dataset not found at {data_path}. Run generate_dataset.py first.")
        
    df = pd.read_csv(data_path)
    
    # Fill missing values
    df['sender'] = df['sender'].fillna('')
    df['subject'] = df['subject'].fillna('')
    df['body'] = df['body'].fillna('')
    
    X = df[['sender', 'subject', 'body']]
    y = df['label']
    
    # Split train/test
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
    
    # Define features union
    combined_features = FeatureUnion([
        ('text_tfidf', Pipeline([
            ('combiner', TextCombiner()),
            ('tfidf', TfidfVectorizer(max_features=500, stop_words='english', ngram_range=(1, 2)))
        ])),
        ('heuristics', EmailFeatureExtractor())
    ])
    
    # Define model pipeline
    pipeline = Pipeline([
        ('features', combined_features),
        ('classifier', RandomForestClassifier(n_estimators=150, random_state=42, n_jobs=-1))
    ])
    
    # Train
    print("Training the phishing detection model pipeline...")
    pipeline.fit(X_train, y_train)
    
    # Predict & Evaluate
    y_pred = pipeline.predict(X_test)
    y_proba = pipeline.predict_proba(X_test)[:, 1]
    
    accuracy = accuracy_score(y_test, y_pred)
    precision, recall, f1, _ = precision_recall_fscore_support(y_test, y_pred, average='binary')
    cm = confusion_matrix(y_test, y_pred)
    
    print(f"Accuracy: {accuracy:.4f}")
    print(f"Precision: {precision:.4f}")
    print(f"Recall: {recall:.4f}")
    print(f"F1 Score: {f1:.4f}")
    print("Confusion Matrix:")
    print(cm)
    
    # Save pipeline
    joblib.dump(pipeline, model_path)
    print(f"Model pipeline saved to '{model_path}'.")
    
    # Calculate feature importances
    tfidf_step = pipeline.named_steps['features'].transformer_list[0][1].named_steps['tfidf']
    tfidf_feature_names = tfidf_step.get_feature_names_out()
    # Add prefix to TF-IDF features for clarity
    tfidf_names = [f"word: {word}" for word in tfidf_feature_names]
    
    # Complete feature names list
    all_feature_names = list(tfidf_names) + [f"heuristic: {k}" for k in FEATURE_KEYS]
    
    importances = pipeline.named_steps['classifier'].feature_importances_
    
    feature_importances = []
    for name, imp in zip(all_feature_names, importances):
        feature_importances.append({"feature": name, "importance": float(imp)})
        
    # Sort by importance descending
    feature_importances = sorted(feature_importances, key=lambda x: x["importance"], reverse=True)
    
    metrics = {
        "accuracy": float(accuracy),
        "precision": float(precision),
        "recall": float(recall),
        "f1_score": float(f1),
        "confusion_matrix": cm.tolist(),  # [[TN, FP], [FN, TP]]
        "dataset_size": len(df),
        "phishing_count": int(df['label'].sum()),
        "safe_count": int(len(df) - df['label'].sum()),
        "top_features": feature_importances[:15]  # Top 15 features
    }
    
    return pipeline, metrics

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--test", action="store_true", help="Run model training and testing test suite.")
    args = parser.parse_args()
    
    if args.test:
        dataset_csv = "emails_dataset.csv"
        # Generate dataset if it doesn't exist
        if not os.path.exists(dataset_csv):
            print("Dataset not found. Generating...")
            import generate_dataset
            generate_dataset.main()
            
        build_and_train_pipeline(dataset_csv)
