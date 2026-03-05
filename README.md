# Anime Recommendation System

## Overview
ML-powered anime recommendation system using collaborative filtering with TensorFlow.

## Tech Stack
- **Framework**: TensorFlow/Keras
- **Backend**: Flask
- **ML**: Collaborative Filtering (User-Anime Embeddings)
- **Data**: Pandas, NumPy
- **MLOps**: DVC, Comet ML, Google Cloud Storage

## Project Structure
```
├── src/                    # Core ML components
│   ├── data_ingestion.py
│   ├── data_processing.py
│   ├── base_model.py
│   └── model_training.py
├── pipeline/               # Training & prediction pipelines
├── notebook/               # Jupyter notebooks
├── artifacts/              # Data & models
├── templates/              # Flask UI
└── application.py          # Flask app
```

## Setup

### Prerequisites
- Python 3.11

### Installation
```bash
pip install -r requirements.txt
python setup.py install
```

## Usage

### Training
```bash
python pipeline/training_pipeline.py
```

### Run Application
```bash
python application.py
```
Access at: `http://localhost:5000`

### Prediction
Enter user ID to get anime recommendations.

## Model Architecture
- **Type**: Neural Collaborative Filtering
- **Embeddings**: 128-dimensional user & anime vectors
- **Loss**: Binary Crossentropy
- **Metrics**: MAE, MSE

## Data Pipeline
1. **Ingestion**: Load animelist.csv
2. **Processing**: Normalize ratings, encode IDs
3. **Training**: Train/test split (4,999,000/1,000)
4. **Prediction**: Hybrid recommendation system

## Docker
```bash
docker build -t anime-recommender .
docker run -p 5000:5000 anime-recommender
```

## CI/CD
- Jenkins pipeline configured
- Kubernetes deployment ready
- DVC for data versioning

## Files
- `requirements.txt` - Dependencies
- `Dockerfile` - Container setup
- `Jenkinsfile` - CI/CD pipeline
- `deployment.yaml` - K8s deployment
