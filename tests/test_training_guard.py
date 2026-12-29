import pandas as pd
import pytest

from backend.config import FEATURE_COLUMNS
from ml.train import train_and_evaluate


def test_training_refuses_a_single_class_dataset(tmp_path):
    row = {column: 1.0 for column in FEATURE_COLUMNS}
    row["label"] = "EDGE"
    path = tmp_path / "one_class.csv"
    pd.DataFrame([row, row, row]).to_csv(path, index=False)
    with pytest.raises(RuntimeError, match="Training refused"):
        train_and_evaluate(path)
