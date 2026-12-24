"""Train and save a baseline property-price regression model."""
import json
import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from backend.config import CLEAN_DATA_PATH, MODEL_PATH, METRICS_PATH

FEATURES = ["bedrooms", "location", "area_sqft", "property_type"]
TARGET = "price_lakhs"


def main():
    if not CLEAN_DATA_PATH.exists():
        raise FileNotFoundError("Run python data\\download_dataset.py first.")

    df = pd.read_csv(CLEAN_DATA_PATH)
    X = df[FEATURES]
    y = df[TARGET]
    if len(df) < 30:
        raise ValueError("Not enough rows to train a useful baseline model.")

    numeric_features = ["bedrooms", "area_sqft"]
    categorical_features = ["location", "property_type"]
    preprocessor = ColumnTransformer(
        transformers=[
            ("numeric", Pipeline([
                ("imputer", SimpleImputer(strategy="median")),
                ("scaler", StandardScaler()),
            ]), numeric_features),
            ("categorical", Pipeline([
                ("imputer", SimpleImputer(strategy="most_frequent")),
                ("onehot", OneHotEncoder(handle_unknown="ignore")),
            ]), categorical_features),
        ]
    )
    model = Pipeline([
        ("preprocessor", preprocessor),
        ("regressor", RandomForestRegressor(
            n_estimators=250, random_state=42, min_samples_leaf=2, n_jobs=-1
        )),
    ])

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )
    model.fit(X_train, y_train)
    predictions = model.predict(X_test)
    metrics = {
        "rows_used": int(len(df)),
        "test_rows": int(len(X_test)),
        "mae_lakhs": round(float(mean_absolute_error(y_test, predictions)), 3),
        "rmse_lakhs": round(float(mean_squared_error(y_test, predictions) ** 0.5), 3),
        "r2": round(float(r2_score(y_test, predictions)), 4),
        "target_unit": "dataset price unit (displayed as lakhs; verify source convention)",
    }
    joblib.dump(model, MODEL_PATH)
    METRICS_PATH.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print("Model saved:", MODEL_PATH)
    print(json.dumps(metrics, indent=2))
    print("Reminder: R2 can be negative. Evaluate the model; do not claim a guaranteed accuracy.")


if __name__ == "__main__":
    main()
