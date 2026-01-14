# Firehose Collector – Architecture & Design

## High-Level Architecture

    Clients (5,000+ rps)
            |
            v
    FastAPI Layer (validate and enqueue)
            |
            v
    In-Memory Buffer (deque)
            |
            v
    Background Worker Thread (batch)
            |
            v
    SQL Database (SQLite)

---

## Architecture Description

The system is designed around **asynchronous ingestion with eventual consistency** to support high throughput without blocking on database operations. The API layer is fully decoupled from the database layer using an in-memory buffer and a background worker.

---

## API Layer (FastAPI)

- Exposes a single endpoint: `POST /event`
- Performs only:
  - Payload validation
  - Enqueueing into an in-memory buffer
- Returns **HTTP 202 (Accepted)** immediately
- Never waits for database writes, ensuring **non-blocking behavior under load**

The API layer is intentionally kept lightweight to maximize throughput and minimize latency.

---

## In-Memory Buffer (deque)

- Implemented using Python’s `collections.deque`
- Acts as a **shock absorber** between incoming traffic and the database
- Protects the system from traffic spikes and database slowdowns
- Ensures events are safely held in memory until persisted

This buffer enables the system to continue accepting events even when the database is slow or temporarily unavailable.

---

## Background Worker Thread

- Runs continuously in a separate thread
- Pulls events from the queue in **batches of 100**
- Flushes batches to the database at fixed intervals
- Handles all persistence logic

This cleanly separates ingestion from storage and allows batching to be applied efficiently.

---

## Batching Strategy

- Events are grouped into batches before insertion
- This approach:
  - Reduces write amplification
  - Improves overall throughput
  - Avoids per-request database writes (which are forbidden by the requirements)

Batching is critical to achieving high performance under heavy load.

---

## Resilience & Fault Tolerance

When the database is unavailable or slow:

- The worker catches the failure
- The batch is **re-queued into memory**
- The API **continues accepting requests without interruption**
- No data is dropped

Once the database recovers:

- The worker resumes normal operation
- All buffered events are flushed
- **Eventual consistency is achieved**

This ensures the system is resilient to outages and transient failures.

---

## Data Safety & Security

- The `metadata` field is stored as JSON using **parameterized SQL queries**
- This prevents SQL injection attacks
- Safely supports arbitrary nested JSON data

All database interactions are done using prepared statements to ensure security.
