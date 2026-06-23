-- Runs once, on first Postgres init, as superuser against POSTGRES_DB (wedding).
-- 1) Enable pgvector in the application database.
-- 2) Create a separate database for the self-hosted Langfuse instance.
--
-- Application tables (documents, chunks) are created/ensured by the backend at
-- startup so the vector dimension always matches the configured embed model
-- (EMBED_DIM). See backend/app/ingest/embed.py.

CREATE EXTENSION IF NOT EXISTS vector;

-- Create the Langfuse database if it does not already exist.
SELECT 'CREATE DATABASE langfuse'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'langfuse')\gexec
