# A Scalable AI Inference API with Redis Caching and Rate Limiting

<div align="center">

![Python](https://img.shields.io/badge/Python-3.11-blue?logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-0.111-green?logo=fastapi)
![Redis](https://img.shields.io/badge/Redis-Cache-red?logo=redis)
![Docker](https://img.shields.io/badge/Docker-Container-blue?logo=docker)
![Transformers](https://img.shields.io/badge/HuggingFace-Transformers-yellow?logo=huggingface)
![License](https://img.shields.io/badge/License-MIT-success)

Production-ready AI Inference API built with **FastAPI**, **Redis**, **Docker**, and **Hugging Face Transformers**, featuring asynchronous model inference, distributed caching, and robust rate limiting.

</div>

---

## Overview

This project demonstrates how to deploy a Machine Learning model as a scalable backend service.

Instead of running the AI model for every request, the API intelligently caches previous predictions using Redis while protecting itself from abuse through Redis-based rate limiting.

The application is fully asynchronous, Dockerized, configurable through environment variables, and follows production-ready backend architecture principles.

---

##  Objective

The primary objective of this project is to build a highly scalable AI inference service capable of:

- Serving sentiment analysis predictions through REST APIs
- Reducing inference latency using Redis caching
- Preventing API abuse through rate limiting
- Running CPU-intensive inference without blocking FastAPI
- Deploying easily using Docker and Docker Compose
- Following clean architecture and service-layer design

---

##  Features

-  Asynchronous FastAPI Application
-  Hugging Face Sentiment Analysis
-  Non-blocking AI Inference
-  Redis Distributed Cache
-  Redis-based Rate Limiting
-  Docker & Docker Compose Support
-  Environment-based Configuration
-  Unit & Integration Tests
-  Health Monitoring Endpoint
-  Global Exception Handling

---

##  Tech Stack

| Category | Technologies |
|-----------|--------------|
| Backend | FastAPI, Python |
| AI Model | Hugging Face Transformers |
| ML Backend | PyTorch |
| Cache | Redis |
| API Server | Uvicorn |
| Containerization | Docker, Docker Compose |
| Testing | Pytest, HTTPX |
| Configuration | Pydantic Settings |

---

##  Project Structure

```text
ai-inference-api/
│
├── src/
│   ├── api/
│   ├── services/
│   ├── config.py
│   └── main.py
│
├── tests/
│   ├── unit/
│   └── integration/
│
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── .env.example
```

---

## Workflow

```
Client
   │
   ▼
POST /predict
   │
   ▼
FastAPI Router
   │
   ▼
Request Validation
   │
   ▼
Rate Limiter
   │
   ▼
Redis Cache Lookup
   │
 ┌─┴───────────┐
 │             │
Hit           Miss
 │             │
 ▼             ▼
Return     AI Model
Cached      Inference
               │
               ▼
      Store Result in Redis
               │
               ▼
         Return Response

```


## Implementation Steps

- Clone the Repository

```
git clone <repository-url>
cd ai-inference-api
```

- Create Virtual Environment

```
python -m venv venv
```

- Activate

Windows
```
venv\Scripts\activate
```
Linux / Mac
```
source venv/bin/activate
```

- Install Dependencies
```
pip install -r requirements.txt
```

- Configure Environment Variables
```
REDIS_HOST=localhost
REDIS_PORT=6379

RATE_LIMIT_AMOUNT=5
RATE_LIMIT_WINDOW_SECONDS=60

CACHE_TTL_SECONDS=300

MODEL_NAME=distilbert-base-uncased-finetuned-sst-2-english
```

- Start Redis
```
docker run -d -p 6379:6379 redis:7-alpine
```

- Run FastAPI
```
uvicorn src.main:app --reload
```

- Visit
```
http://localhost:8000/docs
```

- Run using Docker Compose
```
docker compose up --build
```

---

## API Endpoints

Method	Endpoint	Description

GET	/health	Application Health Check

POST	/predict	Predict Sentiment

---

## Request Flow

- Client sends a prediction request.
- FastAPI validates the payload.
- Redis checks if the client exceeded the request limit.
- Input text is hashed using SHA-256.
- Redis searches for a cached prediction.
- If cache exists → return cached result.
- Otherwise → run Hugging Face model.
- Store prediction in Redis.
- Return response.

---

## Testing

- Run all tests
```
pytest
```
- Run unit tests
```
pytest tests/unit
```
- Run integration tests
```
pytest tests/integration
```



## Conclusion

This project showcases the deployment of an AI model as a production-ready REST API by combining asynchronous request handling, Redis-powered caching, and distributed rate limiting. It demonstrates how modern backend systems optimize performance, improve scalability, and ensure reliability while serving machine learning predictions efficiently under concurrent workloads.

