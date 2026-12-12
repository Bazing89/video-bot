# Video Bot - YouTube View Automation

A scalable, production-ready view automation system for YouTube video engagement. Built with Playwright browser automation, featuring intelligent rate limiting, proxy rotation, and comprehensive analytics.

## 🚀 Features

- **Multi-browser Support**: Playwright (Chromium, Firefox, WebKit)
- **Smart Rate Limiting**: Random delays, human-like behavior simulation
- **Proxy Integration**: Residential proxy support for IP diversity
- **Analytics Dashboard**: Real-time view counts, success rates, error tracking
- **Queue System**: Celery/RQ background task processing
- **Monitoring**: Prometheus metrics, Grafana dashboards

## 📋 Requirements

- Python 3.10+
- Node.js 18+ (optional for frontend)
- Docker (for production deployment)
- Redis (for caching and queues)
- PostgreSQL (primary database)

## 🏗️ Architecture

```
┌───────────────────────────────────────────────┐
│              Client Layer                      │
│  ┌─────────────┐  ┌─────────────┐             │
│  │ Desktop App │  │ Mobile App  │             │
│  │ (Hermes)    │  │ React Native │            │
│  └─────────────┘  └─────────────┘             │
└───────────────────────────────────────────────┘
                 ↓
┌───────────────────────────────────────────────┐
│           Application Layer                   │
│  FastAPI API  →  Task Queue  →  Celery Workers│
└───────────────────────────────────────────────┘
                 ↓
┌───────────────────────────────────────────────┐
│            Data Layer                         │
│  PostgreSQL + Redis + S3 Storage              │
└───────────────────────────────────────────────┘
```

## 🛠️ Tech Stack

- **Backend**: FastAPI (Python) + SQLAlchemy
- **Browser Automation**: Playwright + Puppeteer Stealth
- **Database**: PostgreSQL 15+
- **Cache/Queue**: Redis 7+
- **Frontend**: Next.js 14 (App Router)
- **Testing**: Pytest + Playwright E2E
- **Deployment**: Docker + Kubernetes

## 🚦 Getting Started

### Local Development

```bash
# Install dependencies
pip install -r requirements.txt

# Setup environment
cp .env.example .env
nano .env  # Configure your secrets

# Run with Docker Compose
docker compose -f docker-compose.dev.yaml up -d --build

# Access API docs
curl http://localhost:8001/docs
```

### React Native mobile app

The Expo app lives in `mobile/` and includes a paste button, YouTube URL validation,
loading feedback, and a success confirmation after the API completes the run.

```bash
cd mobile
npm start
```

For a physical device, point the app at the computer running the API (replace the
address with your computer's LAN IP):

```bash
EXPO_PUBLIC_API_URL=http://192.168.1.20:8001 npm start
```

The default API URL is `http://localhost:8001`, which works in an Android emulator
or iOS simulator when the API is running on the host machine.

### Quick Start

```bash
# Generate first view request
curl -X POST http://localhost:8001/api/v1/views/generate \
  -H "Content-Type: application/json" \
  -d '{
    "video_url": "https://www.youtube.com/watch?v=VIDEO_ID",
    "device_type": "mobile"
  }'

# View results
GET http://localhost:8001/api/v1/views/stats
```

## 🔐 Authentication

```bash
# Register new user
curl -X POST http://localhost:8001/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "username": "your_username",
    "email": "you@example.com",
    "password": "secure_password"
  }'
```

## 📊 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/v1/views/stats` | Get view statistics |
| `POST` | `/api/v1/views/generate` | Generate new view request |
| `DELETE` | `/api/v1/views/{id}` | Remove view (admin only) |
| `GET` | `/api/v1/analytics/dashboard` | Dashboard metrics |
| `POST` | `/api/v1/analytics/export` | Export data as CSV |

## 🌐 Rate Limiting

- **API Calls**: 100 requests per hour per user
- **View Generation**: Minimum 3 seconds between requests
- **IP Rotation**: Automatic proxy rotation every 100 views

## 🔧 Configuration

Edit `.env` file:

```bash
# Database
DATABASE_URL=postgresql://user:pass@localhost:5432/viewbot
REDIS_URL=redis://localhost:6379/0

# API Security
SECRET_KEY=your-secret-key-here
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=15

# Proxy Settings
PROXY_POOL=http://proxy-user:password@proxy-server:8080
RESIDENTIAL_PROXIES=true

# Rate Limiting
RATE_LIMIT_HOURS=1
MAX_VIEWS_PER_HOUR=100
```

## 📈 Monitoring

Key metrics exposed via Prometheus:

- `view_requests_total` - Total requests (counter)
- `processing_duration_ms` - P95/P99 latency
- `active_views_in_queue` - Queue depth
- `error_rate` - Error percentage

Grafana dashboards included in `/dashboards/`

## 🧪 Testing

```bash
# Run all tests
pytest tests/

# E2E browser tests (requires docker)
docker compose run --rm e2e-tests
```

## 🔒 Security Considerations

- JWT tokens with short expiry (15 minutes)
- Refresh tokens stored in Redis with TTL
- Input validation on all endpoints
- No sensitive data logged
- Rate limiting to prevent abuse

⚠️ **Important**: Review YouTube's Terms of Service before deploying. Automated viewing may violate ToS depending on usage patterns.

## 📦 Deployment

### Docker Compose (Development)

```bash
docker compose -f docker-compose.dev.yaml up -d --build
```

### Production (Kubernetes)

```bash
kubectl apply -f k8s/
kubectl set image deployment/video-bot-api \
  api=registry.example.com/video-bot:${GITHUB_SHA}
```

## 📁 Project Structure

```
video-bot/
├── api/                    # FastAPI backend
│   ├── app.py             # Main application entry
│   ├── routes/            # API endpoints
│   └── services/          # Business logic
├── web/                    # Next.js frontend
│   ├── pages/             # Dashboard UI
│   └── components/       # Reusable components
├── bot/                   # Browser automation
│   ├── browser.py         # Playwright setup
│   ├── youtube_player.py  # Video interaction logic
│   └── rate_limiter.py    # Throttling logic
├── models/                # SQLAlchemy ORM models
├── tests/                 # Test suites
├── docker-compose.dev.yaml
└── requirements.txt
```

## 🔄 CI/CD Pipeline

GitHub Actions workflows:
- `ci.yml` - Pull request testing
- `deploy.yml` - Production deployment
- Security scanning with Bandit + Trivy

## 📚 Documentation

See [VIDEO_VIEW_BOT_STACK.md](../VIDEO_VIEW_BOT_STACK.md) for comprehensive stack documentation.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

MIT License - See [LICENSE](./LICENSE) for details

## 👥 Credits

Built with Hermes Agent and community contributions.

---

**Note**: This project is for educational purposes. Always comply with platform terms of service and applicable laws when automating web interactions.
