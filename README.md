# CartPilot

CartPilot is an AI shopping assistant for a retail and e-commerce store. A customer chats with the agent to find products, compare prices, add items to a cart, place orders and track past orders. Product, cart and order data live in AWS DynamoDB, the app runs in Docker on AWS EC2, and every push to GitHub is built, tested and deployed automatically by Jenkins.

**Live app:** http://3.107.45.178 (hosted on AWS EC2, Sydney region; may be stopped after the project review to save cost)

## What the agent can do

| Tool | What it does |
|---|---|
| `list_categories` | Shows the product categories in the catalog |
| `search_products` | Finds products by name or category |
| `compare_products` | Compares price, rating and specs of products and gives a recommendation |
| `add_to_cart` | Adds a product to the cart |
| `place_order` | Places an order for the items in the cart |
| `list_my_orders` | Shows past orders with their status (for order tracking) |

Example prompts: "show me laptops", "compare the Lenovo IdeaPad Slim 3 and the HP 15s", "add the Lenovo IdeaPad Slim 3 to my cart", "track my order".

## Architecture

```mermaid
flowchart LR
    U[User browser] -->|HTTP port 80| EC2

    subgraph EC2[AWS EC2 - ap-southeast-2]
      C[Docker container: cartpilot-app<br/>Web UI + API + AI agent]
    end

    C -->|agent calls| G[Google Gemini API]
    C -->|read / write carts and orders| D[(AWS DynamoDB)]

    Dev[Developer] -->|git push| GH[GitHub repo]
    GH -->|Poll SCM every 2 min| J[Jenkins]
    J -->|build and test image| J
    J -->|push image| E[AWS ECR]
    J -->|deploy container| C
    S[Jenkins credential: gemini-api-key] -.->|injected at deploy| C
```

**How a request flows:** the user types in the chat page, the backend passes the message to the Gemini-powered agent, the agent calls one of the tools above, the tool reads or writes DynamoDB, and the reply is shown in the chat together with the tool chips that were used.

## Tech stack

- **Agent:** Gemini model (`gemini-3.5-flash-lite`) with tool calling (`app/agent.py`, `app/agent_tools.py`)
- **Backend:** Python web API with routers for products, cart, chat and orders (`app/routers/`)
- **Frontend:** single page chat UI (`app/static/index.html`), works on desktop and phone screens
- **Storage:** AWS DynamoDB (`app/store.py`, tables created by `scripts/setup_dynamodb.py`)
- **Container:** Docker (`Dockerfile`)
- **CI/CD:** Jenkins pipeline (`Jenkinsfile`) with AWS ECR as the image registry
- **Cloud:** AWS EC2, DynamoDB, ECR, IAM

## Project structure

```
app/
  agent.py, agent_tools.py   AI agent and its tools
  store.py, services.py      storage layer and business logic
  routers/                   API routes (products, cart, chat, orders)
  static/index.html          frontend
  data/products.json         product catalog
scripts/setup_dynamodb.py    creates the DynamoDB tables
tests/                       pytest test suite
Dockerfile, Jenkinsfile      container and pipeline
.env.example                 list of environment variables (no real secrets)
```

## Configuration

Copy `.env.example` to `.env` for local use and fill in your own values. Never commit `.env`.

| Variable | Purpose |
|---|---|
| `GOOGLE_API_KEY` | Gemini API key (secret) |
| `GEMINI_MODEL` | Gemini model name |
| `STORAGE_BACKEND` | `dynamodb` in production |
| `AWS_REGION` | AWS region of the DynamoDB tables (`ap-southeast-2`) |
| `APP_ENV` | `prod` in production |

In production the Gemini key is stored as the Jenkins credential `gemini-api-key` and injected only at deploy time. It is not in the repo or in the Git history.

## Run locally with Docker

```bash
git clone <this repo url>
cd cartpilot
cp .env.example .env        # then edit .env with your own values
docker build -t cartpilot .
docker run --rm -p 8080:8080 --env-file .env cartpilot
```

Open http://localhost:8080 in the browser.

## Run the tests

```bash
docker run --rm \
  -v "$PWD/tests:/srv/tests:ro" -v "$PWD/pytest.ini:/srv/pytest.ini:ro" \
  cartpilot python -m pytest -q
```

## CI/CD pipeline

Jenkins polls GitHub every 2 minutes (`H/2 * * * *`). Each new commit runs these stages from the `Jenkinsfile`:

1. **Checkout** the code from GitHub
2. **Build image** with Docker
3. **Test** by running pytest inside the image
4. **Push to ECR** (tagged with the build number and `latest`)
5. **Deploy** by replacing the running `cartpilot-app` container on EC2, then calling `/health` until it responds; the build fails if the health check never passes

## AWS setup summary

- **EC2** (Ubuntu) runs Docker, Jenkins and the app container. The container listens on port 8080 and is published on port 80.
- **Security group:** port 80 is open to everyone; port 22 (SSH) and 8080 (Jenkins) are restricted to the developer's IP.
- **DynamoDB** stores carts and orders, so data survives container restarts and redeploys.
- **ECR** stores the Docker images.
- **IAM:** the EC2 instance has a role that allows it to use ECR and DynamoDB, so no AWS keys are stored in the app.

## Security notes

- No API keys or passwords are committed to the repo; `.env` is in `.gitignore`.
- The Gemini key lives only in Jenkins credentials and in the running container's environment.
- SSH and Jenkins are not open to the public internet.
- Demo run.
