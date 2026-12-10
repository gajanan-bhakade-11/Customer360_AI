from pathlib import Path
from scripts.generate_demo_data import generate
from scripts.train_models import train

def test_train_models(tmp_path):
    csv = tmp_path / "customers.csv"
    generate(250).to_csv(csv, index=False)
    metrics = train(csv, tmp_path / "models")
    assert 0 <= metrics["accuracy"] <= 1
    assert (tmp_path / "models" / "churn_model.joblib").exists()
    assert len(metrics["segment_profiles"]) == 4
    assert len({profile["segment_label"] for profile in metrics["segment_profiles"]}) == 4
