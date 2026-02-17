# Scraper Platform Documentation

Complete documentation for the web scraping platform.

---

## 📖 Documentation Index

### 🚀 Getting Started

**New to the platform?** Start here:

1. **[Tutorial](Tutorial.md)** - Step-by-step guide for beginners
    - Installation (5 min)
    - Your first scrape (5 min)
    - View results (2 min)
    - Advanced examples
    - Troubleshooting guide

   **Perfect for:** First-time users, learning the basics, hands-on practice

### 📚 Reference Documentation

**Need detailed information?** Check these:

2. **[Overview](Overview.md)** - Complete technical documentation
    - Architecture overview
    - Core components explained
    - Data flow diagrams
    - Configuration reference
    - Data models (Job, Result)
    - Scrapers (HTTP, API)
    - Extractors (CSS, XPath, JSONPath)
    - Pipeline processing
    - Rate limiting
    - Worker system
    - Extension points
    - Testing guide
    - Deployment strategies
    - Performance tuning
    - Security considerations

   **Perfect for:** Understanding internals, customization, production deployment

3. **[README](../README.md)** - Quick reference
    - Project overview
    - Setup instructions
    - Usage examples
    - Configuration options
    - Testing commands

   **Perfect for:** Quick lookup, command reference, configuration

---

## 🗺️ Documentation Roadmap

### Current (Phase 1)

- ✅ Tutorial - Getting started guide
- ✅ Overview - Technical documentation
- ✅ README - Quick reference

### Future (Phase 2+)

- ⏳ API Documentation - Elixir/Phoenix API reference
- ⏳ Dashboard Guide - Domma UI user guide
- ⏳ Deployment Guide - Production deployment strategies
- ⏳ Contributing Guide - How to contribute to the project
- ⏳ Cookbook - Common scraping recipes and patterns

---

## 📝 Quick Links

### Common Tasks

| Task                        | Document                | Section                   |
|-----------------------------|-------------------------|---------------------------|
| **First-time setup**        | [Tutorial](Tutorial.md) | Step 1: Installation      |
| **Scrape a website**        | [Tutorial](Tutorial.md) | Step 2: Your First Scrape |
| **View results**            | [Tutorial](Tutorial.md) | Step 3: View the Results  |
| **Configure settings**      | [Overview](Overview.md) | Configuration             |
| **Understand architecture** | [Overview](Overview.md) | Architecture              |
| **Add custom extractor**    | [Overview](Overview.md) | Extension Points          |
| **Debug issues**            | [Tutorial](Tutorial.md) | Troubleshooting           |
| **Scale workers**           | [Tutorial](Tutorial.md) | Multiple Workers          |
| **Production deployment**   | [Overview](Overview.md) | Deployment                |

### By Role

**Beginners / Operators:**

1. Start with [Tutorial](Tutorial.md)
2. Reference [README](../README.md) for commands
3. Check [Overview - Troubleshooting](Overview.md#troubleshooting) when stuck

**Developers / Integrators:**

1. Read [Overview - Architecture](Overview.md#architecture)
2. Study [Overview - Extension Points](Overview.md#extension-points)
3. Review [Overview - Testing](Overview.md#testing)
4. Check source code in `scraper/` directory

**DevOps / Platform Engineers:**

1. Read [Overview - Deployment](Overview.md#deployment)
2. Check [Overview - Performance Tuning](Overview.md#performance-tuning)
3. Review [Overview - Security](Overview.md#security-considerations)
4. Study `docker-compose.yml` and Kubernetes examples

---

## 🎯 Learning Paths

### Path 1: Beginner → Intermediate

1. **[Tutorial - Step 1](Tutorial.md#step-1-installation-5-minutes)** - Install and verify setup
2. **[Tutorial - Step 2](Tutorial.md#step-2-your-first-scrape-5-minutes)** - First scrape
3. **[Tutorial - Step 3](Tutorial.md#step-3-view-the-results-2-minutes)** - View results
4. **[Tutorial - Step 5](Tutorial.md#step-5-scrape-another-website-3-minutes)** - Practice with different sites
5. **[Tutorial - Step 6](Tutorial.md#step-6-scrape-a-json-api-2-minutes)** - API scraping
6. **[Overview - Extractors](Overview.md#extractors)** - Learn all extraction methods
7. **[Tutorial - Multiple Workers](Tutorial.md#multiple-workers-scaling)** - Scale up

### Path 2: Intermediate → Advanced

1. **[Overview - Architecture](Overview.md#architecture)** - Understand the system
2. **[Overview - Data Flow](Overview.md#data-flow)** - Follow job lifecycle
3. **[Overview - Pipeline](Overview.md#pipeline-processing)** - Data transformations
4. **[Overview - Extension Points](Overview.md#extension-points)** - Customize system
5. **[Overview - Testing](Overview.md#testing)** - Write tests
6. **[Tutorial - Advanced XPath](Tutorial.md#advanced-tutorial-xpath-selectors)** - Complex queries
7. **[Overview - Deployment](Overview.md#deployment)** - Production setup

### Path 3: Contributing Developer

1. **[Overview - Architecture](Overview.md#architecture)** - System design
2. **[Overview - Core Components](Overview.md#core-components)** - Component responsibilities
3. **Source Code** - `scraper/` directory structure
4. **[Overview - Data Models](Overview.md#data-models)** - Job and Result schemas
5. **[Overview - Extension Points](Overview.md#extension-points)** - Where to add features
6. **[Overview - Testing](Overview.md#testing)** - Test suite structure
7. **GitHub Issues** - Check open issues and contribute

---

## 💡 Tips for Using This Documentation

### Quick Lookups

Use your browser's search (Ctrl+F / Cmd+F):

- **Configuration variable**: Search for the variable name (e.g., `MONGO_URI`)
- **Error message**: Search for the error text
- **Component**: Search for component name (e.g., `HttpScraper`)
- **Concept**: Search for the concept (e.g., "rate limiting")

### Reading Sequentially

If you're new to the platform:

1. **[Tutorial](Tutorial.md)** - Read top to bottom, follow along with commands
2. **[Overview - Architecture](Overview.md#architecture)** - Understand the big picture
3. **[Overview - Components](Overview.md#core-components)** - Learn each piece
4. Return to specific sections as needed

### Reference Material

Keep these open in browser tabs:

- **[Tutorial - Quick Reference](Tutorial.md#quick-reference)** - Common commands
- **[Overview - Configuration](Overview.md#configuration)** - Settings reference
- **[Overview - Troubleshooting](Overview.md#troubleshooting)** - Debug guide

---

## 📊 Documentation Stats

| Document    | Lines  | Topics | Difficulty   | Reading Time |
|-------------|--------|--------|--------------|--------------|
| Tutorial.md | ~800   | 15     | Beginner     | 30 min       |
| Overview.md | ~2,400 | 45     | Intermediate | 90 min       |
| README.md   | ~250   | 12     | Beginner     | 15 min       |

**Total documentation:** ~3,450 lines covering 72 topics

---

## 🔍 Search Tips

Each document is structured for easy searching:

### Tutorial.md

- Search by step number: "Step 1", "Step 2", etc.
- Search by task: "enqueue", "worker", "results"
- Search by problem: "failed", "timeout", "connection"

### Overview.md

- Search by component: "HttpScraper", "Pipeline", "RateLimiter"
- Search by concept: "rate limiting", "retry logic", "TTL"
- Search by heading: Use exact heading text (e.g., "## Architecture")

### README.md

- Search by command: "pytest", "docker compose", "enqueue_job.py"
- Search by configuration: "MONGO_URI", "REDIS_URL", etc.

---

## 📞 Getting Help

### Self-Service

1. **Search this documentation** - Use browser search (Ctrl+F / Cmd+F)
2. **Check [Tutorial - Troubleshooting](Tutorial.md#troubleshooting)** - Common issues
3. **Review [Overview - Troubleshooting](Overview.md#troubleshooting)** - Detailed solutions
4. **Run verification script** - `python scripts/verify_setup.py`

### Community

1. **GitHub Issues** - https://github.com/yourusername/scraper/issues
2. **Discussions** - https://github.com/yourusername/scraper/discussions

### Contributing

Found an error in the docs? See something missing?

1. **Edit directly** - Documentation is in `docs/` directory
2. **Submit PR** - Improve the docs for everyone
3. **Open issue** - Let us know what's unclear

---

## 🎨 Documentation Conventions

### Code Blocks

```bash
# Shell commands
python scripts/run_worker.py
```

```python
# Python code
from scraper.models import Job
```

```json
// JSON configuration
{
  "selector": "h1.title",
  "type": "css"
}
```

### Callouts

**Important:** Critical information
**Note:** Additional context
**Warning:** Potential issues
**Tip:** Best practices

### Links

- Internal: [Tutorial](Tutorial.md)
- Section: [Overview - Architecture](Overview.md#architecture)
- External: [httpx docs](https://www.python-httpx.org/)

---

## 📅 Last Updated

- **Tutorial.md**: 2026-02-17 (Phase 1)
- **Overview.md**: 2026-02-17 (Phase 1)
- **README.md**: 2026-02-17 (Phase 1)

---

**Happy reading!** 📚

Start with the [Tutorial](Tutorial.md) if you're new, or jump to the [Overview](Overview.md) for technical details.
