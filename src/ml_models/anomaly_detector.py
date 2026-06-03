"""
ML-Based Anomaly Detection Engine

Implements multiple unsupervised learning algorithms:
- Isolation Forest (PyOD)
- DBSCAN clustering
- Local Outlier Factor (LOF)
- Autoencoder (TensorFlow)
"""

import logging
import pickle
import numpy as np
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
import joblib

from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import IsolationForest
from sklearn.cluster import DBSCAN
from sklearn.neighbors import LocalOutlierFactor
from pyod.models.iforest import IForest
from pyod.models.knn import KNN as PyODKNN
from pyod.models.lof import LOF

try:
    import tensorflow as tf
    from tensorflow import keras
    from tensorflow.keras import layers
    TENSORFLOW_AVAILABLE = True
except ImportError:
    TENSORFLOW_AVAILABLE = False


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class AnomalyScore:
    """Anomaly detection result."""
    metric_name: str
    value: float
    anomaly_score: float  # 0-1, where 1 is highly anomalous
    is_anomaly: bool
    detection_algorithm: str
    timestamp: datetime
    service: str
    instance: str


class AnomalyDetector:
    """Base anomaly detection class."""
    
    def __init__(self, threshold: float = 0.85, contamination: float = 0.1):
        self.threshold = threshold
        self.contamination = contamination
        self.scaler = StandardScaler()
        self.is_fitted = False
    
    def fit(self, X: np.ndarray):
        """Fit the model. Must be implemented by subclasses."""
        raise NotImplementedError
    
    def predict(self, X: np.ndarray) -> np.ndarray:
        """Predict anomalies. Must be implemented by subclasses."""
        raise NotImplementedError
    
    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        """Predict anomaly scores. Must be implemented by subclasses."""
        raise NotImplementedError


class IsolationForestDetector(AnomalyDetector):
    """Isolation Forest anomaly detector from PyOD."""
    
    def __init__(self, threshold: float = 0.85, contamination: float = 0.1):
        super().__init__(threshold, contamination)
        self.model = IForest(contamination=contamination, random_state=42)
    
    def fit(self, X: np.ndarray):
        """Fit the Isolation Forest model."""
        X_scaled = self.scaler.fit_transform(X)
        self.model.fit(X_scaled)
        self.is_fitted = True
        logger.info("Isolation Forest model fitted")
    
    def predict(self, X: np.ndarray) -> np.ndarray:
        """Predict anomalies: 1 = outlier, 0 = inlier."""
        if not self.is_fitted:
            logger.warning("Model not fitted, returning zeros")
            return np.zeros(len(X))
        
        X_scaled = self.scaler.transform(X)
        return self.model.predict(X_scaled)
    
    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        """Get anomaly scores (decision function values)."""
        if not self.is_fitted:
            logger.warning("Model not fitted, returning zeros")
            return np.zeros(len(X))
        
        X_scaled = self.scaler.transform(X)
        # Normalize decision function to 0-1 range
        scores = self.model.decision_function(X_scaled)
        # PyOD returns negative scores for outliers, normalize them
        normalized_scores = 1 / (1 + np.exp(scores))
        return normalized_scores


class DBSCANDetector(AnomalyDetector):
    """DBSCAN clustering-based anomaly detector."""
    
    def __init__(self, threshold: float = 0.85, eps: float = 0.5, min_samples: int = 5):
        super().__init__(threshold)
        self.eps = eps
        self.min_samples = min_samples
        self.model = DBSCAN(eps=eps, min_samples=min_samples)
    
    def fit(self, X: np.ndarray):
        """Fit is not needed for DBSCAN, but we'll scale the data."""
        X_scaled = self.scaler.fit_transform(X)
        self.model.fit(X_scaled)
        self.is_fitted = True
        logger.info("DBSCAN model prepared")
    
    def predict(self, X: np.ndarray) -> np.ndarray:
        """Predict: 1 = noise (anomaly), 0 = cluster member."""
        if not self.is_fitted:
            return np.zeros(len(X))
        
        X_scaled = self.scaler.transform(X)
        labels = self.model.fit_predict(X_scaled)
        # -1 indicates noise/outliers
        return (labels == -1).astype(int)
    
    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        """Get anomaly scores."""
        return self.predict(X).astype(float)


class LOFDetector(AnomalyDetector):
    """Local Outlier Factor anomaly detector."""
    
    def __init__(self, threshold: float = 0.85, n_neighbors: int = 20, contamination: float = 0.1):
        super().__init__(threshold, contamination)
        self.n_neighbors = n_neighbors
        self.model = None
        self.training_data = None
    
    def fit(self, X: np.ndarray):
        """Fit the LOF model."""
        self.training_data = self.scaler.fit_transform(X)
        self.model = LocalOutlierFactor(
            n_neighbors=self.n_neighbors,
            contamination=self.contamination,
            novelty=True
        )
        self.model.fit(self.training_data)
        self.is_fitted = True
        logger.info("LOF model fitted")
    
    def predict(self, X: np.ndarray) -> np.ndarray:
        """Predict anomalies."""
        if not self.is_fitted:
            return np.zeros(len(X))
        
        X_scaled = self.scaler.transform(X)
        predictions = self.model.predict(X_scaled)
        # Convert -1 (outlier) to 1, and 1 (inlier) to 0
        return ((predictions == -1).astype(int))
    
    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        """Get anomaly scores using LOF score_samples on new data."""
        if not self.is_fitted:
            return np.zeros(len(X))
        
        X_scaled = self.scaler.transform(X)
        # Use score_samples for novelty detection on new data points
        scores = self.model.score_samples(X_scaled)
        # score_samples returns negative scores; more negative = more anomalous
        # Normalize to 0-1 where 1 = highly anomalous
        # Use sigmoid to map the scores
        normalized = 1 / (1 + np.exp(scores))
        return normalized


class AutoencoderDetector(AnomalyDetector):
    """Deep Autoencoder-based anomaly detector using TensorFlow."""
    
    def __init__(self, threshold: float = 0.85, input_dim: int = 1, 
                 encoding_dim: int = None, epochs: int = 50):
        if not TENSORFLOW_AVAILABLE:
            raise ImportError("TensorFlow not available for Autoencoder detector")
        
        super().__init__(threshold)
        self.input_dim = input_dim
        self.encoding_dim = encoding_dim or max(1, input_dim // 2)
        self.epochs = epochs
        self.model = None
        self.reconstruction_threshold = None
    
    def _build_model(self):
        """Build the autoencoder model."""
        model = keras.Sequential([
            layers.Input(shape=(self.input_dim,)),
            layers.Dense(32, activation='relu'),
            layers.Dense(16, activation='relu'),
            layers.Dense(self.encoding_dim, activation='relu'),
            layers.Dense(16, activation='relu'),
            layers.Dense(32, activation='relu'),
            layers.Dense(self.input_dim, activation='linear')
        ])
        
        model.compile(optimizer='adam', loss='mse')
        return model
    
    def fit(self, X: np.ndarray):
        """Fit the autoencoder model."""
        X_scaled = self.scaler.fit_transform(X)
        
        self.model = self._build_model()
        self.model.fit(
            X_scaled, X_scaled,
            epochs=self.epochs,
            batch_size=32,
            validation_split=0.1,
            verbose=0
        )
        
        # Calculate reconstruction error threshold from training data
        train_predictions = self.model.predict(X_scaled, verbose=0)
        train_mse = np.mean(np.power(X_scaled - train_predictions, 2), axis=1)
        self.reconstruction_threshold = np.percentile(train_mse, 95)
        
        self.is_fitted = True
        logger.info(f"Autoencoder model fitted. Threshold: {self.reconstruction_threshold:.4f}")
    
    def predict(self, X: np.ndarray) -> np.ndarray:
        """Predict anomalies based on reconstruction error."""
        if not self.is_fitted or self.model is None:
            return np.zeros(len(X))
        
        X_scaled = self.scaler.transform(X)
        predictions = self.model.predict(X_scaled, verbose=0)
        mse = np.mean(np.power(X_scaled - predictions, 2), axis=1)
        
        return (mse > self.reconstruction_threshold).astype(int)
    
    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        """Get anomaly scores based on reconstruction error."""
        if not self.is_fitted or self.model is None:
            return np.zeros(len(X))
        
        X_scaled = self.scaler.transform(X)
        predictions = self.model.predict(X_scaled, verbose=0)
        mse = np.mean(np.power(X_scaled - predictions, 2), axis=1)
        
        # Normalize MSE to 0-1 range
        normalized = np.clip(mse / self.reconstruction_threshold, 0, 1)
        return normalized


class MLAnomalyDetectionEngine:
    """Multi-model anomaly detection engine using ensemble methods."""
    
    def __init__(self, threshold: float = 0.85, contamination: float = 0.1):
        self.threshold = threshold
        self.contamination = contamination
        
        # Per-metric detector sets: metric_name -> {detector_name: detector}
        self.metric_detectors: Dict[str, Dict] = {}
        
        self.metric_history = {}  # metric_name -> deque of values
        self.is_trained = False
    
    def _create_detectors(self) -> Dict:
        """Create a fresh set of detectors for a metric."""
        detectors = {
            'isolation_forest': IsolationForestDetector(self.threshold, self.contamination),
            'lof': LOFDetector(self.threshold, n_neighbors=20, contamination=self.contamination),
            'dbscan': DBSCANDetector(self.threshold)
        }
        if TENSORFLOW_AVAILABLE:
            detectors['autoencoder'] = AutoencoderDetector(self.threshold)
        return detectors
    
    @property
    def detectors(self):
        """Return list of detector names (for API compatibility)."""
        sample = self._create_detectors()
        return sample
    
    def train(self, historical_data: Dict[str, List[float]]):
        """Train separate detector sets per metric."""
        logger.info(f"Training anomaly detection models on {len(historical_data)} metrics")
        
        for metric_name, values in historical_data.items():
            if len(values) < 10:
                logger.warning(f"Insufficient data for metric {metric_name}, skipping")
                continue
            
            X = np.array(values).reshape(-1, 1)
            
            # Create a fresh set of detectors for this metric
            metric_dets = self._create_detectors()
            
            for detector_name, detector in metric_dets.items():
                try:
                    detector.fit(X)
                except Exception as e:
                    logger.error(f"Error training {detector_name} for {metric_name}: {e}")
            
            self.metric_detectors[metric_name] = metric_dets
            logger.info(f"Trained {len(metric_dets)} models for metric '{metric_name}'")
        
        self.is_trained = True
        logger.info(f"Anomaly detection models trained for {len(self.metric_detectors)} metrics")
    
    def detect(self, metric_name: str, value: float, 
               service: str, instance: str) -> AnomalyScore:
        """Detect anomalies using ensemble voting."""
        if not self.is_trained:
            return AnomalyScore(
                metric_name=metric_name,
                value=value,
                anomaly_score=0.0,
                is_anomaly=False,
                detection_algorithm="untrained",
                timestamp=datetime.utcnow(),
                service=service,
                instance=instance
            )
        
        # Maintain history
        if metric_name not in self.metric_history:
            self.metric_history[metric_name] = []
        
        self.metric_history[metric_name].append(value)
        
        # Keep last 1000 values
        if len(self.metric_history[metric_name]) > 1000:
            self.metric_history[metric_name] = self.metric_history[metric_name][-1000:]
        
        X = np.array([[value]])
        scores = []
        
        # Get the detector set for this specific metric
        metric_dets = self.metric_detectors.get(metric_name, {})
        if not metric_dets:
            return AnomalyScore(
                metric_name=metric_name,
                value=value,
                anomaly_score=0.0,
                is_anomaly=False,
                detection_algorithm="no_model_for_metric",
                timestamp=datetime.utcnow(),
                service=service,
                instance=instance
            )
        
        # Get scores from all detectors trained for this metric
        for detector_name, detector in metric_dets.items():
            try:
                score = detector.predict_proba(X)[0]
                scores.append(float(score))
            except Exception as e:
                logger.warning(f"Error in {detector_name} for {metric_name}: {e}")
        
        if not scores:
            anomaly_score = 0.0
            algorithm = "failed"
        else:
            # Ensemble: average of all detector scores
            anomaly_score = np.mean(scores)
            algorithm = "ensemble"
        
        is_anomaly = anomaly_score >= self.threshold
        
        return AnomalyScore(
            metric_name=metric_name,
            value=value,
            anomaly_score=anomaly_score,
            is_anomaly=is_anomaly,
            detection_algorithm=algorithm,
            timestamp=datetime.utcnow(),
            service=service,
            instance=instance
        )
    
    def save_models(self, path: str):
        """Save trained models to disk."""
        try:
            joblib.dump(self.metric_detectors, f"{path}/ml_models.pkl")
            logger.info(f"Models saved to {path}")
        except Exception as e:
            logger.error(f"Error saving models: {e}")
    
    def load_models(self, path: str):
        """Load trained models from disk."""
        try:
            self.metric_detectors = joblib.load(f"{path}/ml_models.pkl")
            self.is_trained = True
            logger.info(f"Models loaded from {path}")
        except Exception as e:
            logger.error(f"Error loading models: {e}")
