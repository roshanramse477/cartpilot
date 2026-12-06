# 🛒 CartPilot – AI Shopping Assistant

**Domain:** Retail & E-commerce · **Capstone Project 2 (TEP Cloud Batch)**
**Author:** Roshan Ramse

CartPilot is an AI agent that recommends products, compares prices, places orders and tracks them. The agent calls real tools (not just chat), a responsive web app sits on top, and all data lives in AWS DynamoDB.

**Live app:** http://3.107.45.178  ·  **Repo:** https://github.com/roshanramse477/cartpilot

## What it does
| Feature | How |
|---|---|
| Recommend products | Agent calls `search_products` with budget and category |
| Compare prices | Agent calls `compare_products`, picks cheapest and best rated |
| Order | `add_to_cart`, then `place_order` (the agent must get a clear "yes" first) |
| Track | `track_order` and `list_my_orders` show a 5 stage timeline |
| Web app | Assistant chat, Shop with filters and compare, Cart, Orders (mobile friendly) |



## Architecture
```mermaid
flowchart LR
  U["User (browser / phone)"] -->|"HTTP port 80"| APP
  subgraph AWS["AWS Sydney (ap-southeast-2)"]
    subgraph EC2["EC2 Ubuntu"]
      J["Jenkins"]
      APP["CartPilot container: FastAPI + Google ADK agent"]
    end
    ECR[("ECR image registry")]
    DDB[("DynamoDB: products, carts, orders")]
  end
  APP -->|"read / write"| DDB
  APP -->|"agent tool calls"| G["Gemini API"]
  GH["GitHub repo"] -->|"Poll SCM"| J
  J -->|"build, test, push"| ECR
  J -->|"docker run"| APP
```

## CI/CD pipeline (Jenkinsfile)
`Checkout → Build Docker image → Test (24 pytest tests inside the image) → Push to ECR → Deploy (run container on EC2, health check)`

A push to `main` triggers a build automatically. The Gemini key is stored in Jenkins credentials (`gemini-api-key`) and the EC2 IAM role gives access to ECR and DynamoDB, so there are no keys in Git or in the image.

## Tech stack
Python 3.12, FastAPI, Google ADK + Gemini, DynamoDB (boto3), vanilla JS frontend, Docker, Jenkins, GitHub, AWS (EC2, ECR, DynamoDB, IAM).

## Run locally
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # add GOOGLE_API_KEY (never commit .env)
pytest -q                   # 24 tests
uvicorn app.main:app --port 8081   # open http://127.0.0.1:8081
```
Local mode stores data in `local_db.json`. To use DynamoDB: `python -m scripts.setup_dynamodb` once, then run with `STORAGE_BACKEND=dynamodb`.

## Run with Docker
```bash
docker build -t cartpilot .
docker run -p 8082:8080 --env-file .env cartpilot
```

## AWS setup (summary)
1. DynamoDB tables `cartpilot-products`, `cartpilot-carts`, `cartpilot-orders` (created by `scripts/setup_dynamodb.py`).
2. ECR repository `cartpilot`.
3. EC2 (Ubuntu 24.04) with Java, Docker, Jenkins and AWS CLI; IAM role `cartpilot-jenkins-role` (ECR push + DynamoDB).
4. Security group: SSH and 8080 from my IP only, HTTP 80 open for the app.
5. Jenkins pipeline job from this repo (`Pipeline script from SCM`, Poll SCM `H/2 * * * *`).

App Runner was the first choice for hosting, but the AWS organisation policy blocks it, so the container runs directly on EC2.

## API
`GET /api/products` · `GET /api/products/{id}` · `GET/POST /api/cart` · `DELETE /api/cart/{user}/{product}` · `POST /api/orders` · `GET /api/orders/{id}` · `GET /api/orders?user_id=` · `POST /api/chat` · `GET /health`

## Project layout
```
app/            FastAPI app, agent (agent.py, agent_tools.py), services, storage, static frontend
scripts/        DynamoDB table setup and seed
tests/          24 pytest tests (API, tools, ADK tool declarations, frontend)
Dockerfile  Jenkinsfile  requirements.txt
```

## Security notes
No secrets in Git (`.env` is ignored). Container runs as non-root. Agent never places an order without explicit confirmation. Jenkins and SSH are limited to one IP.
