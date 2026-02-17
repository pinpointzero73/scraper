# Web Scraping Platform - Complete Overview

## Table of Contents

1. [Architecture](#architecture)
2. [Core Components](#core-components)
3. [Data Flow](#data-flow)
4. [Configuration](#configuration)
5. [Data Models](#data-models)
6. [Scrapers](#scrapers)
7. [Extractors](#extractors)
8. [Pipeline Processing](#pipeline-processing)
9. [Rate Limiting](#rate-limiting)
10. [Worker System](#worker-system)
11. [Usage Guide](#usage-guide)
12. [Extension Points](#extension-points)
13. [Testing](#testing)
14. [Deployment](#deployment)
15. [Troubleshooting](#troubleshooting)

---

## Architecture

### High-Level Overview

```
┌──────────────────┐     ┌──────────────────┐
│      Redis       │────▶│  Python Workers  │
│  (Job Queue)     │◀────│  (Scraper Pool)  │
└────────┬─────────┘     └────────┬─────────┘
         │                         │
         │                         ▼
         │                 ┌──────────────┐
         └────────────────▶│   MongoDB    │
                           │   (Storage)  │
                           └──────────────┘
```

### Technology Stack

- **Python 3.12+**: Core worker implementation
- **MongoDB 7+**: Job and result storage with TTL indexes
- **Redis 7+**: Job queue, rate limiting, pub/sub messaging
- **httpx**: Async HTTP client with retry support
- **BeautifulSoup + lxml**: HTML parsing and extraction
- **motor**: Async MongoDB driver
- **pydantic**: Data validation and settings management

### Design Principles

1. **Async-First**: All I/O operations are async for maximum concurrency
2. **Fail-Safe**: Graceful error handling with retry logic and dead letter queues
3. **Observable**: Comprehensive logging and status publishing
4. **Composable**: Pipeline steps and extractors are pluggable
5. **Scalable**: Stateless workers can be horizontally scaled

---

## Core Components

### Directory Structure

```
scraper/
├── models/              # Data schemas (Job, Result)
├── scrapers/            # Scraper implementations
│   ├── base.py          # Abstract scraper with retry logic
│   ├── http_scraper.py  # HTML scraping
│   └── api_scraper.py   # JSON API scraping
├── extractors/          # Data extraction
│   ├── base.py          # Abstract extractor
│   ├── css.py           # CSS selector extraction
│   ├── xpath.py         # XPath extraction
│   └── json_path.py     # JSONPath extraction
├── config.py            # Configuration management
├── db.py                # MongoDB connection
├── worker.py            # Job consumer
├── pipeline.py          # Post-scrape processing
└── rate_limiter.py      # Redis-based rate limiting
```

### Component Responsibilities

| Component        | Responsibility                  | Key Features                                       |
|------------------|---------------------------------|----------------------------------------------------|
| **Models**       | Data schemas and validation     | Pydantic models, MongoDB serialization             |
| **Scrapers**     | Fetch and extract from URLs     | Retry logic, timeout handling, user-agent rotation |
| **Extractors**   | Extract specific data fields    | CSS, XPath, JSONPath support                       |
| **Pipeline**     | Clean, transform, validate data | Composable steps, change detection                 |
| **Rate Limiter** | Prevent overwhelming targets    | Per-domain sliding window                          |
| **Worker**       | Orchestrate scraping jobs       | Queue consumption, status updates                  |
| **Database**     | Persist jobs and results        | Async operations, automatic indexes                |

---

## Data Flow

### Job Lifecycle

```
1. Job Creation
   ├─ Job enqueued to Redis (LPUSH)
   └─ Job stored in MongoDB

2. Worker Processing
   ├─ Worker pops job from queue (BRPOP)
   ├─ Check rate limit (Redis ZSET)
   ├─ Update job status: PENDING → RUNNING
   ├─ Select scraper (HTTP or API)
   └─ Execute scrape

3. Scraping
   ├─ Fetch URL (httpx with retry)
   ├─ Extract data (CSS/XPath/JSONPath)
   └─ Build Result object

4. Pipeline Processing
   ├─ Clean data (strip whitespace, remove nulls)
   ├─ Transform data (type conversion, normalization)
   ├─ Validate data (required fields, business rules)
   ├─ Detect changes (compare with previous result)
   └─ Store result in MongoDB

5. Completion
   ├─ Update job status: RUNNING → COMPLETED
   ├─ Publish status via Redis pub/sub
   └─ Log metrics (response time, data size)

6. Error Handling
   ├─ On failure: Check retry count
   ├─ If retries remain: Re-enqueue with backoff
   ├─ If retries exhausted: Mark as FAILED
   └─ Send to dead letter queue
```

### Data Flow Diagram

```
┌─────────────┐
│ enqueue_job │
└──────┬──────┘
       │ LPUSH
       ▼
┌─────────────┐
│ Redis Queue │ ◀───────────────┐
└──────┬──────┘                 │
       │ BRPOP                  │ Re-enqueue
       ▼                        │ (on retry)
┌─────────────┐                 │
│   Worker    │                 │
└──────┬──────┘                 │
       │                        │
       ├─ Rate Limit Check ─────┤
       │  (Redis ZSET)          │
       │                        │
       ├─ Fetch URL             │
       │  (httpx)               │
       │                        │
       ├─ Extract Data          │
       │  (BS4/lxml)            │
       │                        │
       ├─ Pipeline              │
       │  (clean/transform)     │
       │                        │
       ├─ Store Result ─────────┤
       │  (MongoDB)             │
       │                        │
       └─ Publish Status        │
          (Redis pub/sub)       │
                                │
       On Error ────────────────┘
```

---

## Configuration

### Environment Variables

Configuration is loaded from `.env` file and validated by pydantic-settings.

#### MongoDB Configuration

```bash
MONGO_URI=mongodb://localhost:27017
MONGO_DB_NAME=scraper
```

- **MONGO_URI**: MongoDB connection string
- **MONGO_DB_NAME**: Database name for jobs and results

#### Redis Configuration

```bash
REDIS_URL=redis://localhost:6379/0
REDIS_JOB_QUEUE=scraper:jobs
REDIS_DEAD_LETTER_QUEUE=scraper:jobs:dead
```

- **REDIS_URL**: Redis connection string
- **REDIS_JOB_QUEUE**: Queue name for pending jobs
- **REDIS_DEAD_LETTER_QUEUE**: Queue for permanently failed jobs

#### Worker Configuration

```bash
WORKER_CONCURRENCY=5
WORKER_MAX_RETRIES=3
WORKER_RETRY_DELAY_MS=1000
```

- **WORKER_CONCURRENCY**: Number of concurrent scrapes per worker
- **WORKER_MAX_RETRIES**: Maximum retry attempts per job
- **WORKER_RETRY_DELAY_MS**: Base delay for exponential backoff (ms)

#### Rate Limiting

```bash
RATE_LIMIT_DEFAULT_REQUESTS=10
RATE_LIMIT_DEFAULT_WINDOW_SECONDS=60
```

- **RATE_LIMIT_DEFAULT_REQUESTS**: Max requests per domain per window
- **RATE_LIMIT_DEFAULT_WINDOW_SECONDS**: Time window in seconds

#### HTTP Client

```bash
HTTP_TIMEOUT_SECONDS=30
HTTP_MAX_REDIRECTS=5
HTTP_USER_AGENT=Mozilla/5.0 (compatible; ScraperBot/1.0)
```

- **HTTP_TIMEOUT_SECONDS**: Request timeout
- **HTTP_MAX_REDIRECTS**: Maximum redirect follows
- **HTTP_USER_AGENT**: User-Agent header value

#### Logging

```bash
LOG_LEVEL=INFO
LOG_FORMAT=json
```

- **LOG_LEVEL**: DEBUG | INFO | WARNING | ERROR | CRITICAL
- **LOG_FORMAT**: json | text

#### Result Storage

```bash
RESULT_TTL_DAYS=30
STORE_RAW_HTML=false
```

- **RESULT_TTL_DAYS**: Auto-delete results older than N days (0 = never)
- **STORE_RAW_HTML**: Store raw HTML response in results (increases storage)

### Configuration Validation

The `Settings` class in `scraper/config.py` validates all configuration at startup:

- Log levels must be valid Python logging levels
- Numeric fields have minimum/maximum constraints
- Required fields must be present
- Invalid configuration causes immediate startup failure

---

## Data Models

### Job Model

Defines what to scrape and how to extract data.

```python
{
    "id": "abc123",
    "target_url": "https://example.com/page",
    "scraper_type": "http",  # or "api"
    "extractor_config": {
        "fields": {
            "title": {"selector": "h1.title", "type": "css"},
            "price": {"selector": "//span[@class='price']", "type": "xpath"}
        }
    },
    "headers": {"Authorization": "Bearer token"},
    "method": "GET",
    "payload": null,
    "schedule": null,  # Cron expression (future feature)
    "status": "pending",  # pending|running|completed|failed|retrying
    "retry_count": 0,
    "max_retries": 3,
    "created_at": "2026-02-17T10:00:00Z",
    "updated_at": "2026-02-17T10:00:00Z",
    "metadata": {}
}
```

**Key Fields:**

- **target_url**: URL to scrape (validated as HttpUrl)
- **scraper_type**: `http` for HTML pages, `api` for JSON endpoints
- **extractor_config**: Extraction rules (see [Extractors](#extractors))
- **headers**: Custom HTTP headers (auth, cookies, etc.)
- **status**: Job execution state
- **retry_count**: Current retry attempt (0-indexed)

### Result Model

Stores extracted data and metadata.

```python
{
    "id": "xyz789",
    "job_id": "abc123",
    "data": {
        "title": "Example Page",
        "price": "£19.99"
    },
    "raw_html": null,  # Only if STORE_RAW_HTML=true
    "status": "success",  # success|partial|failed
    "status_code": 200,
    "response_time_ms": 450,
    "error_message": null,
    "scraped_at": "2026-02-17T10:00:05Z",
    "metadata": {
        "content_type": "text/html",
        "content_length": 12543,
        "changed": false,
        "previous_scrape": "2026-02-16T10:00:00Z"
    }
}
```

**Key Fields:**

- **data**: Extracted fields as key-value pairs
- **status**: `success` (all fields extracted), `partial` (some fields failed), `failed` (scrape failed)
- **response_time_ms**: Time from request start to data extraction end
- **metadata.changed**: Boolean indicating if data changed since last scrape (for scheduled jobs)

### MongoDB Indexes

#### Jobs Collection

```javascript
db.jobs.createIndex({ status: 1 })           // Query by status
db.jobs.createIndex({ created_at: 1 })       // Query by creation time
db.jobs.createIndex({ target_url: 1 })       // Query by URL
db.jobs.createIndex({ schedule: 1 })         // Partial index for scheduled jobs
```

#### Results Collection

```javascript
db.results.createIndex({ job_id: 1 })        // Query results for a job
db.results.createIndex({ scraped_at: 1 })    // Query by scrape time
db.results.createIndex({ status: 1 })        // Query by status
db.results.createIndex(                      // TTL index (if enabled)
    { scraped_at: 1 },
    { expireAfterSeconds: 2592000 }  // 30 days
)
```

---

## Scrapers

### BaseScraper

Abstract base class providing common functionality:

```python
class BaseScraper(ABC):
    - HTTP client with timeout and redirect limits
    - Retry logic with exponential backoff (2s, 4s, 8s, 10s)
    - User-agent rotation
    - Response time tracking
    - Error handling (timeouts, network errors, HTTP errors)
```

**Retry Strategy:**

- Retries: Network errors, timeouts, remote protocol errors
- No retry: HTTP 4xx errors (client errors unlikely to succeed)
- Backoff: Exponential with jitter (min 2s, max 10s)

### HttpScraper

Scrapes HTML pages using BeautifulSoup.

**Features:**

- Parses HTML with lxml (fast) or html.parser (pure Python)
- Delegates extraction to CSS/XPath extractors
- Optionally stores raw HTML (if `STORE_RAW_HTML=true`)
- Handles malformed HTML gracefully

**Example Job:**

```json
{
    "target_url": "https://quotes.toscrape.com",
    "scraper_type": "http",
    "extractor_config": {
        "fields": {
            "quotes": {
                "selector": "span.text",
                "type": "css",
                "multiple": true
            },
            "authors": {
                "selector": "small.author",
                "type": "css",
                "multiple": true
            }
        }
    }
}
```

### ApiScraper

Scrapes JSON APIs using httpx.

**Features:**

- Parses JSON responses automatically
- Delegates extraction to JSONPath extractor
- Supports authentication via headers (API keys, Bearer tokens)
- Handles API-specific errors (rate limits, auth failures)

**Example Job:**

```json
{
    "target_url": "https://api.github.com/repos/python/cpython",
    "scraper_type": "api",
    "headers": {
        "Authorization": "Bearer ghp_token",
        "Accept": "application/vnd.github.v3+json"
    },
    "extractor_config": {
        "fields": {
            "name": {"selector": "name", "type": "jsonpath"},
            "stars": {"selector": "stargazers_count", "type": "jsonpath"},
            "topics": {"selector": "topics[*]", "type": "jsonpath"}
        }
    }
}
```

---

## Extractors

Extractors parse content and extract specific data fields based on configuration.

### CssExtractor

Extract data using CSS selectors (BeautifulSoup).

**Configuration:**

```json
{
    "selector": "h1.title",      // CSS selector
    "type": "css",
    "attribute": "text",         // "text" or attribute name (href, src, etc.)
    "multiple": false            // true to get all matches
}
```

**Examples:**

```python
# Extract text
{"selector": "h1.title", "type": "css", "attribute": "text"}
# Result: "Hello World"

# Extract attribute
{"selector": "a.link", "type": "css", "attribute": "href"}
# Result: "https://example.com"

# Extract multiple elements
{"selector": "li.item", "type": "css", "attribute": "text", "multiple": true}
# Result: ["Item 1", "Item 2", "Item 3"]
```

**Features:**

- Automatic text normalization (strip whitespace, collapse spaces)
- Handles missing elements (returns `null`)
- Supports all CSS3 selectors

### XPathExtractor

Extract data using XPath expressions (lxml).

**Configuration:**

```json
{
    "selector": "//div[@class='content']//p[1]",
    "type": "xpath",
    "attribute": "text",
    "multiple": false
}
```

**Examples:**

```python
# Extract by class
{"selector": "//h1[@class='title']", "type": "xpath", "attribute": "text"}

# Extract nth element
{"selector": "//p[2]", "type": "xpath", "attribute": "text"}

# Extract attribute
{"selector": "//a[@class='link']/@href", "type": "xpath"}

# Complex query
{"selector": "//div[contains(@class, 'product')]//span[@class='price']", "type": "xpath"}
```

**Use Cases:**

- Complex queries (nth element, conditions)
- Positional selection (first/last sibling)
- Attribute-based filtering

### JsonPathExtractor

Extract data from JSON using path expressions.

**Configuration:**

```json
{
    "selector": "data.items[0].name",
    "type": "jsonpath"
}
```

**Supported Syntax:**

```python
# Simple key access
"name"                  # data["name"]

# Nested access
"address.city"          # data["address"]["city"]

# Array indexing
"items[0]"              # data["items"][0]
"items[2].name"         # data["items"][2]["name"]

# Wildcard (all elements)
"items[*]"              # data["items"] (all items)
"users[*]"              # list(data["users"].values())
```

**Examples:**

```json
// JSON response
{
    "data": {
        "items": [
            {"id": 1, "name": "Item 1", "price": 10},
            {"id": 2, "name": "Item 2", "price": 20}
        ],
        "total": 2
    },
    "meta": {
        "page": 1,
        "next": "/api/items?page=2"
    }
}

// Extraction config
{
    "fields": {
        "items": {"selector": "data.items[*]", "type": "jsonpath"},
        "total": {"selector": "data.total", "type": "jsonpath"},
        "first_item_name": {"selector": "data.items[0].name", "type": "jsonpath"},
        "next_page": {"selector": "meta.next", "type": "jsonpath"}
    }
}
```

**Extension Point:**

The current implementation supports basic dot notation and array indexing. You can extend it to support:

- **Recursive descent**: `..author` (find "author" at any level)
- **Filtering**: `items[?(@.price > 10)]` (filter by condition)
- **Slicing**: `items[0:5]` (first 5 elements)
- **Multiple indexes**: `items[0,2,4]` (specific indexes)

Alternatively, integrate `jsonpath-ng` library for full JSONPath spec support.

---

## Pipeline Processing

The pipeline applies a series of transformations to scraped data before storage.

### Pipeline Architecture

```python
Pipeline: Result → Step1 → Step2 → Step3 → Result
```

Each step is a pure function: `(Result) → Result`

### Built-in Steps

#### 1. Clean Step

Removes noise from extracted data.

**Operations:**

- Strip leading/trailing whitespace
- Collapse multiple spaces into one
- Remove `null` values
- Remove empty strings
- Recursively clean nested structures (lists, dicts)

**Example:**

```python
# Before
{
    "title": "  Hello World  ",
    "description": None,
    "items": ["Item 1", None, "  Item 2  ", ""]
}

# After
{
    "title": "Hello World",
    "items": ["Item 1", "Item 2"]
}
```

#### 2. Transform Step

Convert data types and normalize values.

**Current Implementation:**

- Placeholder for custom transformations

**Extension Points:**

- Parse prices ("£19.99" → 19.99)
- Parse dates ("2024-01-15" → datetime)
- Normalize URLs (relative → absolute)
- Convert units ("5kg" → 5000)

#### 3. Validate Step

Ensure data meets requirements.

**Current Validations:**

- Data must be non-empty
- (Extensible for field-level validation)

**Extension Points:**

- Required field validation
- Type checking
- Range validation (price > 0)
- Pattern matching (email, phone)

### Change Detection

For scheduled jobs, the pipeline compares the current result with the previous result.

**Process:**

1. Query most recent result for the same job
2. Compare `data` fields
3. If different: Set `metadata.changed = true`
4. Store timestamp of previous scrape

**Use Cases:**

- Price monitoring (alert when price drops)
- Content change detection (notify when article updates)
- Availability tracking (alert when in stock)

### Custom Pipeline

Create a custom pipeline by composing steps:

```python
from scraper.pipeline import Pipeline, clean_step, validate_step

def my_custom_step(result: Result) -> Result:
    # Custom transformation
    result.data['processed'] = True
    return result

custom_pipeline = Pipeline(steps=[
    clean_step,
    my_custom_step,
    validate_step
])

await custom_pipeline.process(result, job)
```

---

## Rate Limiting

Prevents overwhelming target servers and reduces risk of being blocked.

### Algorithm: Sliding Window

Uses Redis sorted sets (ZSET) with timestamps as scores.

**Advantages over Fixed Window:**

- No burst allowance at window boundaries
- More accurate rate limiting
- Fair distribution of requests

**How it Works:**

```
1. Remove timestamps older than window (ZREMRANGEBYSCORE)
2. Count requests in current window (ZCARD)
3. If under limit:
   - Add current timestamp (ZADD)
   - Allow request
4. If over limit:
   - Calculate wait time from oldest request
   - Block request
```

### Per-Domain Limiting

Rate limits are applied per domain, not globally.

**Example:**

```
example.com: 10 req/60s
api.github.com: 5 req/60s
quotes.toscrape.com: 20 req/60s
```

This prevents one slow target from rate-limiting all scrapes.

### Configuration

```python
# Global defaults
RATE_LIMIT_DEFAULT_REQUESTS=10
RATE_LIMIT_DEFAULT_WINDOW_SECONDS=60

# Per-job override (future enhancement)
{
    "target_url": "https://api.example.com",
    "rate_limit": {
        "max_requests": 100,
        "window_seconds": 60
    }
}
```

### Redis Data Structure

```
Key: rate_limit:example.com
Type: ZSET
Members: "1708164000.123" (timestamp)
Scores: 1708164000.123 (same as member)

Example:
ZRANGE rate_limit:example.com 0 -1 WITHSCORES
1) "1708164000.123"
2) "1708164000.123"
3) "1708164005.456"
4) "1708164005.456"
...
```

### Monitoring

Get rate limit stats for a domain:

```python
stats = await rate_limiter.get_stats("https://example.com/page")
# {
#     "domain": "example.com",
#     "current_requests": 8,
#     "max_requests": 10,
#     "window_seconds": 60
# }
```

---

## Worker System

The worker consumes jobs from Redis and orchestrates the scraping process.

### Worker Lifecycle

```
1. Startup
   ├─ Connect to MongoDB
   ├─ Connect to Redis
   ├─ Initialize scrapers
   ├─ Set up signal handlers (SIGTERM, SIGINT)
   └─ Enter processing loop

2. Processing Loop
   ├─ BRPOP job from queue (blocking, 5s timeout)
   ├─ Parse job JSON
   ├─ Process job (see Job Processing)
   └─ Repeat

3. Shutdown
   ├─ Stop accepting new jobs
   ├─ Close HTTP clients
   ├─ Close Redis connection
   ├─ Close MongoDB connection
   └─ Exit
```

### Job Processing

```
1. Update job status: PENDING → RUNNING

2. Check rate limit
   ├─ If allowed: Proceed
   └─ If over limit: Wait (blocks worker)

3. Select scraper (HTTP or API)

4. Execute scrape
   ├─ Fetch URL
   ├─ Extract data
   └─ Build Result object

5. Run pipeline
   ├─ Clean data
   ├─ Transform data
   ├─ Validate data
   ├─ Detect changes
   └─ Store in MongoDB

6. Update job status: RUNNING → COMPLETED

7. Publish status via Redis pub/sub

8. Error Handling
   ├─ On error: Check retry_count
   ├─ If retry_count < max_retries:
   │   ├─ Increment retry_count
   │   ├─ Calculate backoff delay (exponential)
   │   ├─ Re-enqueue job
   │   └─ Publish "retrying" status
   └─ If retry_count >= max_retries:
       ├─ Mark job as FAILED
       ├─ Send to dead letter queue
       └─ Publish "failed" status
```

### Retry Strategy

**Exponential Backoff:**

```python
delay = min(
    WORKER_RETRY_DELAY_MS * (2 ** retry_count) / 1000,
    60  # Max 60 seconds
)

# Example (WORKER_RETRY_DELAY_MS=1000):
# Retry 1: 2s
# Retry 2: 4s
# Retry 3: 8s
# Retry 4: 16s (capped at 60s for higher retries)
```

**Retry Conditions:**

- Network errors (timeout, connection refused)
- HTTP 5xx errors (server errors)
- Parse errors (malformed HTML/JSON)

**No Retry:**

- HTTP 4xx errors (client errors - won't succeed on retry)
- Invalid job configuration

### Dead Letter Queue

Failed jobs (after exhausting retries) are sent to the dead letter queue for manual inspection.

**Queue:** `scraper:jobs:dead`

**Format:**

```json
{
    "job": "{...original job JSON...}",
    "error": "HTTP 500: Internal Server Error",
    "timestamp": 1708164000.123
}
```

**Inspection:**

```bash
# View dead letter queue
redis-cli LRANGE scraper:jobs:dead 0 -1

# Manually retry a job
redis-cli LPOP scraper:jobs:dead
redis-cli LPUSH scraper:jobs "{...job JSON...}"
```

### Status Publishing

Workers publish status updates via Redis pub/sub for real-time monitoring.

**Channel:** `scraper:status:{job_id}`

**Messages:**

```json
// Running
{"job_id": "abc123", "status": "running", "timestamp": 1708164000.123}

// Completed
{"job_id": "abc123", "status": "completed", "timestamp": 1708164005.456, "result_id": "xyz789"}

// Retrying
{"job_id": "abc123", "status": "retrying", "timestamp": 1708164003.789, "retry_count": 1, "max_retries": 3}

// Failed
{"job_id": "abc123", "status": "failed", "timestamp": 1708164010.123, "error": "Timeout after 30s"}
```

**Subscribing:**

```python
import redis
r = redis.from_url("redis://localhost:6379")
pubsub = r.pubsub()
pubsub.subscribe("scraper:status:abc123")

for message in pubsub.listen():
    print(message)
```

### Scaling Workers

Workers are stateless and can be horizontally scaled.

**Single Machine:**

```bash
# Terminal 1
python scripts/run_worker.py

# Terminal 2
python scripts/run_worker.py

# Terminal 3
python scripts/run_worker.py
```

**Multiple Machines:**

```bash
# Machine 1
python scripts/run_worker.py

# Machine 2
python scripts/run_worker.py

# Both workers share the same Redis queue and MongoDB
```

**Kubernetes/Docker:**

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: scraper-workers
spec:
  replicas: 5
  template:
    spec:
      containers:
      - name: worker
        image: scraper-worker:latest
        command: ["python", "scripts/run_worker.py"]
        env:
        - name: REDIS_URL
          value: "redis://redis-service:6379"
        - name: MONGO_URI
          value: "mongodb://mongo-service:27017"
```

---

## Usage Guide

### Quick Start

1. **Install dependencies:**

```bash
uv pip install -e ".[dev]"
```

2. **Start services:**

```bash
docker compose up -d mongodb redis
```

3. **Verify setup:**

```bash
python scripts/verify_setup.py
```

4. **Enqueue a job:**

```bash
python scripts/enqueue_job.py \
  --url "https://quotes.toscrape.com" \
  --type http \
  --selectors '{
    "quotes": {"selector": "span.text", "type": "css", "multiple": true},
    "authors": {"selector": "small.author", "type": "css", "multiple": true}
  }'
```

5. **Start worker:**

```bash
python scripts/run_worker.py
```

6. **Check results:**

```bash
# Mongo Express UI
open http://localhost:8082

# Or MongoDB shell
docker exec -it scraper-mongodb mongosh scraper --eval "db.results.find().pretty()"
```

### Example: Scraping HTML

**Target:** Product pages with title, price, and description

```bash
python scripts/enqueue_job.py \
  --url "https://example.com/product/123" \
  --type http \
  --selectors '{
    "title": {"selector": "h1.product-title", "type": "css"},
    "price": {"selector": "//span[@class=\"price\"]/text()", "type": "xpath"},
    "description": {"selector": "div.description", "type": "css"},
    "images": {"selector": "img.product-image", "type": "css", "attribute": "src", "multiple": true}
  }'
```

### Example: Scraping API

**Target:** GitHub repository information

```bash
python scripts/enqueue_job.py \
  --url "https://api.github.com/repos/python/cpython" \
  --type api \
  --headers '{"Accept": "application/vnd.github.v3+json"}' \
  --selectors '{
    "name": {"selector": "name", "type": "jsonpath"},
    "description": {"selector": "description", "type": "jsonpath"},
    "stars": {"selector": "stargazers_count", "type": "jsonpath"},
    "language": {"selector": "language", "type": "jsonpath"}
  }'
```

### Example: Authenticated API

**Target:** API requiring Bearer token

```bash
python scripts/enqueue_job.py \
  --url "https://api.example.com/data" \
  --type api \
  --headers '{
    "Authorization": "Bearer YOUR_API_TOKEN",
    "Content-Type": "application/json"
  }' \
  --method POST \
  --payload '{"query": "test", "limit": 100}' \
  --selectors '{
    "results": {"selector": "data.results[*]", "type": "jsonpath"},
    "total": {"selector": "meta.total", "type": "jsonpath"}
  }'
```

### Programmatic Usage

```python
import asyncio
import json
import redis.asyncio as redis
from scraper.models import Job, ScraperType
from scraper.config import settings

async def enqueue_job():
    # Create job
    job = Job(
        id="custom-job-123",
        target_url="https://example.com",
        scraper_type=ScraperType.HTTP,
        extractor_config={
            "fields": {
                "title": {"selector": "h1", "type": "css"}
            }
        }
    )

    # Connect to Redis
    redis_client = redis.from_url(settings.redis_url, decode_responses=True)

    # Enqueue
    await redis_client.lpush(settings.redis_job_queue, job.model_dump_json())
    await redis_client.close()

asyncio.run(enqueue_job())
```

---

## Extension Points

### 1. Custom Scraper

Create a new scraper type (e.g., for GraphQL APIs):

```python
# scraper/scrapers/graphql_scraper.py
from scraper.scrapers.base import BaseScraper
import httpx

class GraphQLScraper(BaseScraper):
    async def extract(self, response: httpx.Response, config: dict) -> dict:
        data = response.json()
        # Extract from GraphQL response structure
        return data.get("data", {})
```

Register in `scraper/scrapers/__init__.py` and update `ScraperType` enum.

### 2. Custom Extractor

Create a new extractor (e.g., for regex extraction):

```python
# scraper/extractors/regex.py
from scraper.extractors.base import BaseExtractor
import re

class RegexExtractor(BaseExtractor):
    def extract(self, content: str, config: dict) -> str:
        pattern = config.get("pattern")
        match = re.search(pattern, content)
        return match.group(1) if match else None
```

### 3. Custom Pipeline Step

Add custom data transformations:

```python
# scraper/pipeline.py
def parse_price_step(result: Result) -> Result:
    """Convert price strings to floats."""
    if "price" in result.data:
        price_str = result.data["price"]
        # Remove currency symbols and parse
        price_float = float(price_str.replace("£", "").replace(",", ""))
        result.data["price"] = price_float
    return result

# Use in pipeline
custom_pipeline = Pipeline(steps=[
    clean_step,
    parse_price_step,
    validate_step
])
```

### 4. Proxy Rotation

Add proxy support to the HTTP client:

```python
# scraper/scrapers/base.py
def __init__(self, proxy_pool: list[str] = None):
    proxies = {"http://": random.choice(proxy_pool)} if proxy_pool else None
    self.client = httpx.AsyncClient(
        timeout=settings.http_timeout_seconds,
        proxies=proxies
    )
```

### 5. Headless Browser Support

For JavaScript-heavy sites, integrate Playwright:

```python
# scraper/scrapers/browser_scraper.py
from playwright.async_api import async_playwright

class BrowserScraper(BaseScraper):
    async def fetch(self, url: str, **kwargs):
        async with async_playwright() as p:
            browser = await p.chromium.launch()
            page = await browser.new_page()
            await page.goto(url)
            content = await page.content()
            await browser.close()
            return content
```

---

## Testing

### Running Tests

```bash
# All tests
pytest

# Specific test file
pytest tests/test_http_scraper.py

# With coverage
pytest --cov=scraper --cov-report=html

# Verbose output
pytest -v

# Stop on first failure
pytest -x
```

### Test Structure

```
tests/
├── test_http_scraper.py     # HTTP scraper tests
├── test_extractors.py       # Extractor tests
└── test_pipeline.py         # Pipeline tests
```

### Writing Tests

**HTTP Scraper Test:**

```python
import pytest
from respx import MockRouter
import httpx
from scraper.models import Job, ScraperType
from scraper.scrapers import HttpScraper

@pytest.mark.asyncio
async def test_scraper(scraper: HttpScraper, respx_mock: MockRouter):
    html = "<html><h1>Test</h1></html>"
    respx_mock.get("https://test.com").mock(
        return_value=httpx.Response(200, text=html)
    )

    job = Job(
        id="test",
        target_url="https://test.com",
        scraper_type=ScraperType.HTTP,
        extractor_config={"fields": {"title": {"selector": "h1", "type": "css"}}}
    )

    result = await scraper.execute(job)
    assert result.data["title"] == "Test"
```

### Integration Testing

**Prerequisites:**

- MongoDB running on localhost:27017
- Redis running on localhost:6379

**Test Script:**

```bash
#!/bin/bash
# tests/integration_test.sh

# Start services
docker compose up -d mongodb redis

# Wait for services
sleep 5

# Enqueue job
python scripts/enqueue_job.py \
  --url "https://httpbin.org/html" \
  --type http \
  --selectors '{"title": {"selector": "h1", "type": "css"}}'

# Start worker (in background)
python scripts/run_worker.py &
WORKER_PID=$!

# Wait for processing
sleep 10

# Check results
RESULT_COUNT=$(docker exec scraper-mongodb mongosh scraper --quiet --eval "db.results.countDocuments({})")

if [ "$RESULT_COUNT" -gt 0 ]; then
    echo "✅ Integration test passed"
    exit 0
else
    echo "❌ Integration test failed"
    exit 1
fi

# Cleanup
kill $WORKER_PID
docker compose down
```

---

## Deployment

### Docker Deployment

**Dockerfile:**

```dockerfile
FROM python:3.12-slim

WORKDIR /app

COPY pyproject.toml .
RUN pip install -e .

COPY scraper/ scraper/
COPY scripts/ scripts/

CMD ["python", "scripts/run_worker.py"]
```

**Build and Run:**

```bash
docker build -t scraper-worker .
docker run --env-file .env scraper-worker
```

### Docker Compose (Production)

```yaml
version: '3.8'

services:
  worker:
    build: .
    environment:
      - MONGO_URI=mongodb://mongodb:27017
      - REDIS_URL=redis://redis:6379
    depends_on:
      - mongodb
      - redis
    deploy:
      replicas: 3
    restart: unless-stopped

  mongodb:
    image: mongo:7
    volumes:
      - mongodb_data:/data/db
    restart: unless-stopped

  redis:
    image: redis:7-alpine
    volumes:
      - redis_data:/data
    restart: unless-stopped

volumes:
  mongodb_data:
  redis_data:
```

### Kubernetes Deployment

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: scraper-workers
spec:
  replicas: 5
  selector:
    matchLabels:
      app: scraper-worker
  template:
    metadata:
      labels:
        app: scraper-worker
    spec:
      containers:
      - name: worker
        image: scraper-worker:latest
        env:
        - name: MONGO_URI
          valueFrom:
            secretKeyRef:
              name: scraper-secrets
              key: mongo-uri
        - name: REDIS_URL
          valueFrom:
            secretKeyRef:
              name: scraper-secrets
              key: redis-url
        resources:
          requests:
            memory: "256Mi"
            cpu: "250m"
          limits:
            memory: "512Mi"
            cpu: "500m"
```

### Monitoring

**Prometheus Metrics (Future Enhancement):**

```python
from prometheus_client import Counter, Histogram

jobs_processed = Counter('scraper_jobs_processed_total', 'Total jobs processed')
scrape_duration = Histogram('scraper_duration_seconds', 'Scrape duration')

# In worker
jobs_processed.inc()
with scrape_duration.time():
    result = await scraper.execute(job)
```

---

## Troubleshooting

### Common Issues

#### 1. Worker Not Processing Jobs

**Symptoms:**

- Worker starts but doesn't process jobs
- Jobs remain in Redis queue

**Diagnosis:**

```bash
# Check Redis queue length
redis-cli LLEN scraper:jobs

# Check worker logs
python scripts/run_worker.py --log-level DEBUG

# Verify Redis connection
redis-cli PING
```

**Solutions:**

- Ensure Redis URL is correct in `.env`
- Check queue name matches between enqueue script and worker
- Verify worker has network access to Redis

#### 2. MongoDB Connection Failed

**Symptoms:**

- Worker crashes on startup
- "MongoDB connection failed" in logs

**Diagnosis:**

```bash
# Check MongoDB is running
docker compose ps mongodb

# Test connection
mongosh mongodb://localhost:27017/scraper --eval "db.runCommand('ping')"

# Check worker logs
python scripts/run_worker.py --log-level DEBUG
```

**Solutions:**

- Ensure MongoDB is running: `docker compose up -d mongodb`
- Verify MONGO_URI in `.env`
- Check MongoDB logs: `docker compose logs mongodb`

#### 3. Rate Limit Too Strict

**Symptoms:**

- Workers waiting frequently
- "Rate limit exceeded" warnings in logs

**Diagnosis:**

```bash
# Check rate limit stats
redis-cli ZRANGE rate_limit:example.com 0 -1 WITHSCORES
```

**Solutions:**

- Increase `RATE_LIMIT_DEFAULT_REQUESTS` in `.env`
- Increase `RATE_LIMIT_DEFAULT_WINDOW_SECONDS` in `.env`
- Implement per-job rate limit overrides

#### 4. Scrape Timeouts

**Symptoms:**

- Jobs failing with timeout errors
- Response time > HTTP_TIMEOUT_SECONDS

**Diagnosis:**

```bash
# Check timeout setting
grep HTTP_TIMEOUT .env

# Monitor response times
db.results.aggregate([
  {$group: {_id: null, avgTime: {$avg: "$response_time_ms"}}}
])
```

**Solutions:**

- Increase `HTTP_TIMEOUT_SECONDS` in `.env`
- Check target website performance
- Consider using headless browser for slow JS-heavy sites

#### 5. Extraction Failing

**Symptoms:**

- Results have empty `data` fields
- "No data extracted" errors

**Diagnosis:**

```bash
# Check raw HTML is being stored
# Set STORE_RAW_HTML=true in .env, restart worker

# Inspect result
db.results.findOne({}, {raw_html: 1})

# Test selector in browser console
document.querySelector("h1.title")
```

**Solutions:**

- Verify CSS/XPath selectors are correct
- Check if site requires JavaScript rendering (use browser scraper)
- Enable `STORE_RAW_HTML` to inspect actual HTML received

#### 6. Dead Letter Queue Filling Up

**Symptoms:**

- Many jobs in dead letter queue
- Same errors repeating

**Diagnosis:**

```bash
# Check dead letter queue
redis-cli LLEN scraper:jobs:dead

# Inspect failed jobs
redis-cli LRANGE scraper:jobs:dead 0 10
```

**Solutions:**

- Analyze error patterns (authentication, rate limits, malformed URLs)
- Fix job configuration
- Increase `WORKER_MAX_RETRIES` if errors are transient
- Clear dead letter queue after fixing: `redis-cli DEL scraper:jobs:dead`

---

## Performance Tuning

### Worker Concurrency

Increase concurrent scrapes per worker:

```bash
# .env
WORKER_CONCURRENCY=10  # Default: 5
```

**Trade-offs:**

- Higher = more throughput, more memory/CPU usage
- Lower = less resource usage, lower throughput

### MongoDB Optimization

**Indexes:**

- Ensure indexes exist (automatic on startup)
- Add compound indexes for common queries

```javascript
// Compound index for querying results by job and time
db.results.createIndex({ job_id: 1, scraped_at: -1 })
```

**Connection Pooling:**

```bash
# .env
MONGO_URI=mongodb://localhost:27017/?maxPoolSize=50
```

### Redis Optimization

**Connection Pooling:**

```python
# scraper/worker.py
redis_client = redis.from_url(
    settings.redis_url,
    max_connections=50
)
```

**Persistence:**

```yaml
# docker-compose.yml
redis:
  command: redis-server --appendonly yes --save 60 1000
```

---

## Security Considerations

### 1. Secrets Management

Never commit `.env` files. Use environment variables or secret managers.

**Docker:**

```bash
docker run --env MONGO_URI=$MONGO_URI scraper-worker
```

**Kubernetes:**

```yaml
env:
- name: MONGO_URI
  valueFrom:
    secretKeyRef:
      name: scraper-secrets
      key: mongo-uri
```

### 2. Input Validation

Job URLs are validated as `HttpUrl` by pydantic. Reject malicious inputs:

```python
# Reject file:// URLs, localhost, internal IPs
if url.scheme == "file" or url.host == "localhost":
    raise ValueError("Invalid URL")
```

### 3. Rate Limiting

Respect `robots.txt` and rate limits to avoid being blocked or causing harm.

### 4. User-Agent

Use a descriptive User-Agent that identifies your scraper:

```bash
HTTP_USER_AGENT=MyCompany ScraperBot/1.0 (+https://mycompany.com/scraper)
```

### 5. Data Privacy

If scraping personal data, ensure GDPR compliance:

- Store minimal data
- Implement data retention policies (TTL indexes)
- Provide data deletion mechanisms

---

## Future Enhancements (Phase 2+)

### Phase 2: Elixir Orchestrator

- Phoenix REST API for job management
- WebSocket for real-time updates
- Cron-like job scheduler
- Worker health monitoring

### Phase 3: Domma Dashboard

- Visual job builder
- Live results viewer with search/filter
- Monitoring dashboard with charts
- Alert system for changes

### Phase 4: Advanced Features

- Proxy rotation pool
- Headless browser support (Playwright)
- Distributed tracing (OpenTelemetry)
- Auto-scaling based on queue depth

---

## Appendix

### Technology Decisions

| Decision          | Rationale                                                |
|-------------------|----------------------------------------------------------|
| **Python 3.12**   | Async/await support, type hints, modern features         |
| **httpx**         | Async HTTP client, modern alternative to requests        |
| **motor**         | Async MongoDB driver for true concurrency                |
| **pydantic**      | Runtime validation, type safety, settings management     |
| **Redis**         | Fast, simple, battle-tested for queues and rate limiting |
| **MongoDB**       | Flexible schema, TTL indexes, async driver               |
| **BeautifulSoup** | Forgiving HTML parser, easy CSS selectors                |
| **lxml**          | Fast XML/HTML parsing, XPath support                     |

### Glossary

- **Job**: Definition of what to scrape and how to extract data
- **Result**: Extracted data with metadata from a single scrape
- **Scraper**: Component that fetches and extracts data from URLs
- **Extractor**: Component that parses content and extracts specific fields
- **Pipeline**: Series of transformations applied to scraped data
- **Worker**: Process that consumes jobs and executes scrapes
- **Rate Limiter**: Component that prevents overwhelming target servers
- **Dead Letter Queue**: Storage for jobs that failed after all retries

### References

- [httpx Documentation](https://www.python-httpx.org/)
- [Beautiful Soup Documentation](https://www.crummy.com/software/BeautifulSoup/bs4/doc/)
- [lxml Documentation](https://lxml.de/)
- [MongoDB Documentation](https://www.mongodb.com/docs/)
- [Redis Documentation](https://redis.io/docs/)
- [Pydantic Documentation](https://docs.pydantic.dev/)

---

**Last Updated:** 2026-02-17
**Version:** 1.0.0 (Phase 1)
