import argparse, json
from pathlib import Path
import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.cluster import KMeans
from sklearn.model_selection import train_test_split
from sklearn.metrics import (accuracy_score, precision_score, recall_score, f1_score,
                             roc_auc_score, average_precision_score, confusion_matrix)
from xgboost import XGBClassifier
from app.ml.features import NUMERIC_FEATURES, CATEGORICAL_FEATURES, FEATURES

def preprocessor():
    numeric = Pipeline([("imputer", SimpleImputer(strategy="median")),
                        ("scale", StandardScaler())])
    categorical = Pipeline([("imputer", SimpleImputer(strategy="most_frequent")),
                            ("onehot", OneHotEncoder(handle_unknown="ignore"))])
    return ColumnTransformer([("num", numeric, NUMERIC_FEATURES),
                              ("cat", categorical, CATEGORICAL_FEATURES)])

def train(data_path, model_dir):
    df = pd.read_csv(data_path)
    required = FEATURES + ["churn"]
    missing = sorted(set(required) - set(df.columns))
    if missing:
        raise ValueError(f"CSV is missing required columns: {missing}")
    X = df[FEATURES].copy()
    y = df["churn"].astype(int)
    if y.nunique() != 2:
        raise ValueError("The churn target must contain both 0 and 1.")
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    negatives = int((y_train == 0).sum())
    positives = int((y_train == 1).sum())
    clf = Pipeline([
        ("preprocess", preprocessor()),
        ("model", XGBClassifier(
            n_estimators=350, max_depth=4, learning_rate=0.04,
            subsample=0.85, colsample_bytree=0.85,
            scale_pos_weight=negatives / positives,
            objective="binary:logistic", eval_metric="logloss",
            random_state=42, n_jobs=-1
        ))
    ])
    clf.fit(X_train, y_train)
    probs = clf.predict_proba(X_test)[:, 1]
    preds = (probs >= 0.5).astype(int)
    metrics = {
        "evaluation_note": "XGBoost evaluated on a random stratified holdout; validate on a time-based, deployment-representative dataset before operational decisions.",
        "test_rows": int(len(y_test)),
        "accuracy": round(float(accuracy_score(y_test, preds)), 4),
        "precision": round(float(precision_score(y_test, preds, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, preds, zero_division=0)), 4),
        "f1": round(float(f1_score(y_test, preds, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_test, probs)), 4),
        "pr_auc": round(float(average_precision_score(y_test, probs)), 4),
        "confusion_matrix": confusion_matrix(y_test, preds).tolist(),
        "feature_medians": {k: (float(X_train[k].median()) if k in NUMERIC_FEATURES else str(X_train[k].mode().iloc[0])) for k in FEATURES}
    }
    segment_features = ["tenure_months", "monthly_charges", "total_charges"]
    segmenter = Pipeline([("scale", StandardScaler()),
                          ("kmeans", KMeans(n_clusters=4, random_state=42, n_init=10))])
    segmenter.fit(df[segment_features])
    cluster_ids = segmenter.named_steps["kmeans"].labels_
    segment_profiles = []
    for cluster_id in range(segmenter.named_steps["kmeans"].n_clusters):
        cluster_rows = df.loc[cluster_ids == cluster_id]
        segment_profiles.append({
            "segment_id": int(cluster_id),
            "customer_count": int(len(cluster_rows)),
            "average_tenure_months": round(float(cluster_rows["tenure_months"].mean()), 1),
            "average_monthly_charges": round(float(cluster_rows["monthly_charges"].mean()), 2),
            "average_historical_charges": round(float(cluster_rows["total_charges"].mean()), 2),
            "observed_churn_rate": round(float(cluster_rows["churn"].mean()), 4),
        })
    spend_labels = [
        "Highest historical spend",
        "Higher historical spend",
        "Lower historical spend",
        "Lowest historical spend",
    ]
    for rank, profile in enumerate(
        sorted(segment_profiles, key=lambda item: item["average_historical_charges"], reverse=True)
    ):
        profile["segment_label"] = spend_labels[rank]
    metrics["segment_profiles"] = segment_profiles
    metrics["value_estimate_note"] = (
        "Value outputs are risk-adjusted 12-month gross-billings proxies, not validated CLV or profit."
    )
    model_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(clf, model_dir / "churn_model.joblib")
    joblib.dump(segmenter, model_dir / "segment_model.joblib")
    joblib.dump(metrics, model_dir / "metrics.joblib")
    (model_dir / "metrics.json").write_text(json.dumps(metrics, indent=2))
    print(json.dumps(metrics, indent=2))
    return metrics

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default="../data/customers.csv")
    parser.add_argument("--model-dir", default="artifacts")
    args = parser.parse_args()
    data = Path(args.data)
    if not data.is_absolute():
        data = (Path.cwd() / data).resolve()
    model_dir = Path(args.model_dir)
    if not model_dir.is_absolute():
        model_dir = (Path.cwd() / model_dir).resolve()
    train(data, model_dir)
