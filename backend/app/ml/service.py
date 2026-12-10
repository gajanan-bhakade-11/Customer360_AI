from pathlib import Path
import joblib
import numpy as np
from app.core.config import get_settings
from app.ml.features import input_to_frame, FEATURES

class ModelService:
    def __init__(self):
        self.model_dir = Path(get_settings().model_dir)
        self.churn = None
        self.segmenter = None
        self.metrics = {}

    def load(self):
        churn_path = self.model_dir / "churn_model.joblib"
        segment_path = self.model_dir / "segment_model.joblib"
        metrics_path = self.model_dir / "metrics.joblib"
        if churn_path.exists():
            self.churn = joblib.load(churn_path)
        if segment_path.exists():
            self.segmenter = joblib.load(segment_path)
        if metrics_path.exists():
            self.metrics = joblib.load(metrics_path)

    def predict_churn(self, payload: dict):
        if self.churn is None:
            raise RuntimeError("Model is not trained. Run backend/scripts/train_models.py.")
        frame = input_to_frame(payload)
        probability = float(self.churn.predict_proba(frame)[0, 1])
        label = int(probability >= 0.5)
        # A transparent local explanation: compare prediction after replacing one
        # feature with a typical training value. This is an approximation, not SHAP.
        baseline = {}
        try:
            baseline = self.metrics.get("feature_medians", {})
        except Exception:
            pass
        effects = []
        for feature in FEATURES:
            changed = frame.copy()
            if feature in baseline:
                changed.loc[0, feature] = baseline[feature]
                p2 = float(self.churn.predict_proba(changed)[0, 1])
                effects.append({"feature": feature, "probability_change": round(probability - p2, 4)})
        effects.sort(key=lambda x: abs(x["probability_change"]), reverse=True)
        if probability < 0.30:
            band = "low"
        elif probability < 0.65:
            band = "medium"
        else:
            band = "high"
        return {
            "churn_probability": round(probability, 4),
            "risk_band": band,
            "predicted_churn": label,
            "threshold": 0.5,
            "explanation": effects[:5],
            "notice": "Model output is an estimate and should be reviewed by a person."
        }

    def predict_segment(self, payload: dict):
        if self.segmenter is None:
            raise RuntimeError("Segmentation model is not trained.")
        import pandas as pd
        cols = ["tenure_months", "monthly_charges", "total_charges"]
        frame = pd.DataFrame([{k: payload[k] for k in cols}])
        cluster = int(self.segmenter.predict(frame)[0])
        profiles = self.metrics.get("segment_profiles", [])
        profile = next((item for item in profiles if item["segment_id"] == cluster), {})
        return {
            "segment_id": cluster,
            "segment_label": profile.get("segment_label", f"Spend segment {cluster + 1}"),
            "average_historical_charges": profile.get("average_historical_charges"),
            "notice": "Segment labels rank historical billed charges; they are not future CLV."
        }

    def predict_value(self, payload: dict):
        if self.churn is None:
            raise RuntimeError("Churn model is not trained.")
        frame = input_to_frame(payload)
        churn_probability = float(self.churn.predict_proba(frame)[0, 1])
        monthly_charges = max(0.0, float(payload["monthly_charges"]))
        estimate = monthly_charges * 12 * (1 - churn_probability)
        return {
            "estimated_12_month_billings": round(estimate, 2),
            "annualized_billings": round(monthly_charges * 12, 2),
            "churn_probability": round(churn_probability, 4),
            "currency": "USD",
            "definition": (
                "Risk-adjusted 12-month gross-billings proxy: monthly charges × 12 × "
                "(1 − churn probability). Not a validated lifetime-value or profit estimate."
            ),
        }

model_service = ModelService()
