-- ========================================================
-- Postgres Initialization Script for Text-to-SQL Guardrails
-- Sets up database, roles, and strict read-only permissions
-- ========================================================

-- 1. Create chinook database if needed
-- CREATE DATABASE chinook;
-- \c chinook;

-- 2. Create separate read-only user
DO
$do$
BEGIN
   IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'chinook_readonly') THEN
      CREATE ROLE chinook_readonly WITH LOGIN PASSWORD 'readonly_pass_123';
   END IF;
END
$do$;

-- 3. Revoke dangerous capabilities from public
REVOKE CREATE ON SCHEMA public FROM PUBLIC;

-- 4. Grant read-only access to chinook_readonly
GRANT CONNECT ON DATABASE chinook TO chinook_readonly;
GRANT USAGE ON SCHEMA public TO chinook_readonly;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO chinook_readonly;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO chinook_readonly;

-- 5. Explicitly revoke any modification permissions
REVOKE INSERT, UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER ON ALL TABLES IN SCHEMA public FROM chinook_readonly;
REVOKE CREATE ON SCHEMA public FROM chinook_readonly;

-- 6. Enforce statement timeout and read-only transaction defaults for readonly role
ALTER ROLE chinook_readonly SET default_transaction_read_only = ON;
ALTER ROLE chinook_readonly SET statement_timeout = '5000'; -- 5 seconds
