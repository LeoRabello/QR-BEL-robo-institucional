# src/trainer.py

import os
import joblib
import numpy as np
import pandas as pd
from typing import Tuple

# -------------------------
# SKLEARN MODELS
# -------------------------
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    confusion_matrix, classification_report
)

# -------------------------
# XGBOOST
# -------------------------
from xgboost import XGBClassifier

# =====================================================================
# ======================= 1. DATA PREPARATION ==========================
# =====================================================================

def temporal_split(X: np.ndarray, y: np.ndarray, train_ratio=0.7, val_ratio=0.15) -> Tuple:
    """Temporal split sem embaralhar (como exige séries temporais)."""
    n = len(X)
    train_end = int(n * train_ratio)
    val_end = train_end + int(n * val_ratio)

    return (
        X[:train_end],
        X[train_end:val_end],
        X[val_end:],
        y[:train_end],
        y[train_end:val_end],
        y[val_end:]
    )

def flatten_for_tree(X: np.ndarray) -> np.ndarray:
    """Transforma janela 3D para 2D usado por modelos tipo árvore."""
    n, lb, f = X.shape
    return X.reshape(n, lb * f)

# =====================================================================
# ======================= 2. MODELS ===================================
# =====================================================================

# -------------------------
# RANDOM FOREST
# -------------------------
def fit_random_forest(
    X_train,
    y_train,
    X_val=None,
    y_val=None,
    n_estimators=400,
    max_depth=None,
    class_weight="balanced",
    random_state=42
):
    """Treina RandomForest com validação opcional e correções para desbalanceamento."""
    model = RandomForestClassifier(
        n_estimators=n_estimators,
        max_depth=max_depth,
        class_weight=class_weight,
        n_jobs=-1,
        random_state=random_state
    )
    model.fit(X_train, y_train)

    if X_val is not None and y_val is not None:
        val_acc = model.score(X_val, y_val)
        print(f"RandomForest Val Acc = {val_acc:.4f}")
        y_pred = model.predict(X_val)
        print("\nClassification Report (Val):")
        print(classification_report(y_val, y_pred))
        print("Confusion Matrix (Val):")
        print(confusion_matrix(y_val, y_pred))

    return model

# -------------------------
# XGBOOST
# -------------------------
def fit_xgboost(
    X_train, 
    y_train, 
    X_val=None, 
    y_val=None,
    n_estimators=300,
    max_depth=5,
    learning_rate=0.05,
    subsample=0.8,
    colsample_bytree=0.8,
    scale_pos_weight=1,
    random_state=42
):
    """Treina XGBoost Classifier."""
    model = XGBClassifier(
        n_estimators=n_estimators,
        max_depth=max_depth,
        learning_rate=learning_rate,
        subsample=subsample,
        colsample_bytree=colsample_bytree,
        scale_pos_weight=scale_pos_weight,
        use_label_encoder=False,
        eval_metric="mlogloss",
        random_state=random_state,
        n_jobs=-1
    )
    model.fit(X_train, y_train)

    if X_val is not None and y_val is not None:
        y_pred_val = model.predict(X_val)
        val_acc = (y_pred_val == y_val).mean()
        print(f"XGBoost Val Acc = {val_acc:.4f}")
        print("\nClassification Report (Val):")
        print(classification_report(y_val, y_pred_val))
        print("Confusion Matrix (Val):")
        print(confusion_matrix(y_val, y_pred_val))

    return model

# =====================================================================
# ======================= 7. LSTM / GRU MODELS =========================
# =====================================================================

from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, GRU, Dense, Dropout
from tensorflow.keras.callbacks import EarlyStopping

def fit_lstm(
    X_train,
    y_train,
    X_val=None,
    y_val=None,
    units=64,
    dropout=0.2,
    batch_size=64,
    epochs=30
):
    """Treina LSTM básico para classificação binária."""
    
    n_timesteps = X_train.shape[1]
    n_features = X_train.shape[2]

    model = Sequential()
    model.add(LSTM(units, return_sequences=False, input_shape=(n_timesteps, n_features)))
    model.add(Dropout(dropout))
    model.add(Dense(1, activation="sigmoid"))

    model.compile(
        loss="binary_crossentropy",
        optimizer="adam",
        metrics=["accuracy"]
    )

    callbacks = [
        EarlyStopping(monitor="val_loss", patience=5, restore_best_weights=True)
    ]

    model.fit(
        X_train, y_train,
        validation_data=(X_val, y_val) if X_val is not None else None,
        epochs=epochs,
        batch_size=batch_size,
        callbacks=callbacks,
        verbose=1
    )

    return model


def fit_gru(
    X_train,
    y_train,
    X_val=None,
    y_val=None,
    units=64,
    dropout=0.2,
    batch_size=64,
    epochs=30
):
    """Treina GRU básico para classificação binária."""

    n_timesteps = X_train.shape[1]
    n_features = X_train.shape[2]

    model = Sequential()
    model.add(GRU(units, return_sequences=False, input_shape=(n_timesteps, n_features)))
    model.add(Dropout(dropout))
    model.add(Dense(1, activation="sigmoid"))

    model.compile(
        loss="binary_crossentropy",
        optimizer="adam",
        metrics=["accuracy"]
    )

    callbacks = [
        EarlyStopping(monitor="val_loss", patience=5, restore_best_weights=True)
    ]

    model.fit(
        X_train, y_train,
        validation_data=(X_val, y_val) if X_val is not None else None,
        epochs=epochs,
        batch_size=batch_size,
        callbacks=callbacks,
        verbose=1
    )

    return model


# =====================================================================
# ======================= 3. EVALUATION ================================
# =====================================================================

def evaluate_classifier(model, X, y):
    """Avaliação robusta para Sklearn e XGBoost."""
    if isinstance(model, XGBClassifier):
        y_pred = model.predict(X)
    else:
        y_pred = model.predict(X)

    return {
        "accuracy": accuracy_score(y, y_pred),
        "precision": precision_score(y, y_pred, average="macro", zero_division=0),
        "recall": recall_score(y, y_pred, average="macro", zero_division=0),
        "f1": f1_score(y, y_pred, average="macro", zero_division=0),
        "confusion_matrix": confusion_matrix(y, y_pred),
        "report": classification_report(y, y_pred, zero_division=0),
        "y_pred": y_pred
    }

# =====================================================================
# ======================= 5. SAVE / LOAD ===============================
# =====================================================================

def save_model(model, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    joblib.dump(model, path)

def load_model(path):
    return joblib.load(path)
