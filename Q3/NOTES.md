# High-Concurrency Inventory System

This implementation guarantees strict consistency under high concurrency by relying entirely on database-level locking and transactional guarantees provided by PostgreSQL. All critical operations (checking stock, decrementing stock, and recording the purchase) are performed inside a single database transaction to ensure atomicity and correctness.

---

## Database Locking and Concurrency Control

The system uses PostgreSQL row-level locking with:

```sql
SELECT stock FROM inventory WHERE item_id = 'A' FOR UPDATE
```

This statement locks the specific inventory row for **Item A**. While one transaction holds this lock, no other transaction can read or modify that row. This guarantees that stock checks and updates are **serialized**, even when thousands of requests arrive concurrently.

Because the lock is enforced by the **database**, this solution works correctly across:

- multiple threads  
- multiple processes  
- multiple workers (e.g., Gunicorn)  
- multiple machines  

This avoids the use of **in-memory Python locks**, which are unsafe in multi-process or distributed environments.

---

## Atomic Stock Update and Purchase Recording

The stock decrement and purchase record insertion occur within the **same database transaction**. Either both operations succeed, or both are rolled back. This guarantees:

- **Zero overselling**: stock can never go negative  
- **Zero underselling**: if stock exists, a request will eventually succeed  

---

## Atomicity Guarantee

The transaction follows this sequence:

1. Begin transaction  
2. Lock row using `SELECT ... FOR UPDATE`  
3. Check available stock  
4. Decrement stock  
5. Insert purchase record  
6. Commit transaction  

This makes the entire operation **atomic** and **race-condition free**.

---

## Error Handling and Database Contention

Under high concurrency, PostgreSQL may raise the following exceptions:

- `SerializationFailure`  
- `DeadlockDetected`  
- `OperationalError`  

These errors are **expected** under heavy contention.

The implementation explicitly handles them by:

- Rolling back the transaction  
- Sleeping briefly with incremental backoff  
- Retrying the operation  

This retry loop ensures that:

- transient conflicts do not cause permanent failures  
- valid buyers are not incorrectly rejected  
- the system remains stable under extreme load  

---

## Failure Semantics

- If stock is truly exhausted, the endpoint correctly returns **`410 GONE`**
- If a deadlock or serialization conflict occurs, the request is **retried** instead of failing

This approach guarantees correctness, fairness, and robustness under high concurrency.
