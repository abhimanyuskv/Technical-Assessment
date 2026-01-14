# Legacy Ledger Audit

## Overview

The legacy_ledger service was reviewed and refactored to address critical issues in security, performance, and data integrity while maintaining backward compatibility with existing API signatures and using SQLite as required.

---

## 1. Security Vulnerabilities

### Issue: SQL Injection in /search Endpoint

The original implementation constructed SQL queries using string interpolation with user input:

    SELECT id, username, role FROM users WHERE username = '{query}'

This made the application vulnerable to SQL injection and unauthorized data access.

### Fix: Parameterized Queries

All SQL queries were refactored to use parameterized queries with placeholders:

    SELECT id, username, role FROM users WHERE username = ?

This ensures user input is safely escaped and prevents malicious query manipulation.

---

## 2. Performance Optimization

### Issue: Blocking I/O in /transaction Endpoint

The /transaction endpoint used time.sleep(3) to simulate a slow banking API call. This blocked the Flask worker thread, causing the application to freeze when multiple transactions were processed concurrently.

### Fix: Non-Blocking Transaction Processing

The transaction processing logic was moved into a background worker using Python’s threading module. The API now immediately returns a response while the slow operation runs asynchronously.

This ensures:

- The API remains responsive under load
- Multiple transactions can be processed concurrently
- No change to existing API inputs/outputs

---

## 3. Data Integrity

### Issue: Non-Atomic Database Updates

Database updates were executed without explicit transaction handling. If an error occurred mid-operation, partial or inconsistent data states could occur.

### Fix 3

Explicit transactions were added using BEGIN, COMMIT, and ROLLBACK. All balance updates are now atomic and safe, ensuring either the full operation succeeds or no changes are applied.

Parameterized queries were also used in all update operations to further protect against injection attacks.

---

## 4. Additional Improvements

- Removed debug logging that exposed raw SQL queries.
- Added basic input validation for transaction amounts.
- Ensured all database connections are properly closed using try/finally blocks.
