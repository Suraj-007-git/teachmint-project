# Design Decisions

## 1. Database Structure
I chose **MySQL** with **Django's ORM**.
- **Event Table**: Stores the total and available tickets. This is the "source of truth" for inventory.
- **Booking Table**: Stores individual bookings. This allows us to track who booked what and provides an audit trail.
- **Why**: Relational databases are excellent for transactional integrity (ACID). Django's ORM provides a clean abstraction for managing these relationships.

## 2. Handling Race Conditions
I chose **Pessimistic Locking** using `select_for_update()`.
- **Mechanism**: When a user tries to book a ticket, the database locks the specific `Event` row. No other transaction can read or write to this row until the current transaction finishes.
- **Why**: This guarantees correctness. It prevents "double booking" by ensuring that the check `if event.available_tickets < quantity` and the update `event.available_tickets -= quantity` happen atomically and in isolation.
- **Alternatives Considered**:
    - **Optimistic Locking**: Using a version number or checking `available_tickets` in the `UPDATE` clause (e.g., `UPDATE event SET available_tickets = available_tickets - 1 WHERE id = 1 AND available_tickets > 0`).
        - *Rejection Reason*: While faster for low contention, under high contention (like the "last seat" scenario), it leads to many retries and failed requests for users. Pessimistic locking provides a fairer "queue" at the DB level.
    - **Redis/Memcached Atomic Counters**:
        - *Rejection Reason*: Adds architectural complexity. If Redis goes down or gets out of sync with the DB, we have a problem. Keeping state in one place (the DB) is simpler and safer for this scope.

## 3. Scaling to 1 Million Requests/Second
The current design would **bottleneck at the Database**.
- **The Lock**: Pessimistic locking serializes all booking requests for a single event. If 1 million people try to book "Event A" at once, they form a single line. The database cannot process 1 million transactions per second for a single row.
- **Solution for Scale**:
    - **Sharding/Partitioning**: Split the ticket inventory into smaller "buckets" (e.g., 100 buckets of 1 ticket each). Users pick a random bucket. This reduces contention by 100x.
    - **Async Processing**: Accept the booking request, put it in a high-throughput queue (Kafka), and process it asynchronously. The user gets a "Pending" status.
    - **In-Memory Caching**: Use Redis to handle the inventory decrementing (using Lua scripts for atomicity) and asynchronously sync to the DB. This is much faster than disk-based DB locks.

## 4. Failure Analysis (Current Design at Scale)
If we hit 1 million users (especially concurrent ones), the current design will fail in the following ways:

### A. Database Locking Bottleneck (The Primary Failure Point)
- **Issue**: `select_for_update()` locks the specific Event row.
- **Impact**: Transactions become serialized. If a transaction takes 50ms, we can only process 20 bookings/second for that event.
- **Result**: 
    - **Timeouts**: Requests will queue up waiting for the lock until they hit the database connection timeout or web server timeout (504 Gateway Timeout).
    - **Connection Exhaustion**: Each waiting request holds a database connection open. We will quickly hit the `max_connections` limit of MySQL.

### B. Web Server Saturation
- **Issue**: Python (Django) workers are synchronous.
- **Impact**: Each worker thread is blocked waiting for the DB lock.
- **Result**: The web server (Gunicorn/uWSGI) will run out of worker processes. New connections will be rejected immediately.

## 5. Scaling Strategy (1-2 Million Users)

### Phase 1: Caching & Atomicity (Redis)
- **Move Inventory to Redis**: Redis is single-threaded and atomic.
- **Mechanism**: Use `DECR` or a Lua script to decrement ticket count.
- **Speed**: Redis can handle 100k+ ops/second compared to the DB's ~100 ops/second (for locked rows).
- **Sync**: Asynchronously update the MySQL database for persistence.

### Phase 2: Asynchronous Processing (Queueing)
- **Decouple Booking**: The API only accepts the request and pushes it to a queue (Kafka/RabbitMQ).
- **Workers**: Background workers process the queue, handle the logic, and update the DB.
- **Benefit**: The API responds instantly ("Booking Pending"), and the system absorbs traffic spikes without crashing.

### Phase 3: Database Sharding
- **Horizontal Partitioning**: If we have many events, distribute them across multiple DB instances based on `event_id`.
- **Inventory Sharding**: For a single massive event, split the inventory into multiple "buckets" (rows) so multiple locks can be held simultaneously.

## 6. Data Integrity
- **Unique Event Names**:
    - Enforced `unique=True` on `Event.name` at the database level.
    - **Why**: Prevents duplicate events from being created, which could lead to confusion and split inventory tracking.
    - **Handling**: The API now returns a `400 Bad Request` if a user tries to create an event with a name that already exists.
