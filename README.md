# URL Shortening Service with Real-Time Analytics

A high-performance URL shortener built with FastAPI, PostgreSQL, Redis, and Kafka.

## Architecture

![Architecture](https://via.placeholder.com/800x400?text=FastAPI+->+Redis+->+PostgreSQL+|+Kafka+->+Consumer)
- **FastAPI**: Main REST API serving endpoints for auth, URLs, analytics, and redirects.
- **PostgreSQL**: Persistent storage for users, URLs, and click events.
- **Redis**: Caching layer storing the top 1000 most active short codes.
- **Kafka**: Event streaming topic capturing every redirect hit.
- **Consumer**: Python worker reading Kafka topic and aggressively batching click data to PostgreSQL.
- **Prometheus/Grafana**: Full observability tracking cache hits, redirect metrics, and latencies.

## Setup in 5 Commands

```bash
git clone <your-repo-url>
cd url-shortener
mkdir -p data/postgres data/redis
docker-compose build
docker-compose up -d
```

## Example API Calls

**1. Register a User**
```bash
curl -X POST http://localhost:8000/auth/register \
     -H "Content-Type: application/json" \
     -d '{"username": "testuser", "password": "password"}'
```

**2. Login**
```bash
curl -X POST http://localhost:8000/auth/login \
     -d "username=testuser&password=password"
```

**3. Create Short URL**
```bash
curl -X POST http://localhost:8000/urls \
     -H "Authorization: Bearer <access_token>" \
     -H "Content-Type: application/json" \
     -d '{"original_url": "https://www.google.com"}'
```

**4. Hit Redirect**
```bash
curl -L http://localhost:8000/<short_code>
```

**5. View Analytics**
```bash
curl -X GET http://localhost:8000/analytics/<short_code> \
     -H "Authorization: Bearer <access_token>"
```
