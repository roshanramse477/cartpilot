# CartPilot
AI shopping assistant: recommends products, compares prices, places and tracks orders.

## Run locally
    pip install -r requirements.txt
    uvicorn app.main:app --reload --port 8080

## Run with Docker
    docker build -t cartpilot .
    docker run -p 8080:8080 cartpilot
