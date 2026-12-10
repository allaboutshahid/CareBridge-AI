-- Runs once when the PostgreSQL container is first created (enables vector search for Part 5).
CREATE EXTENSION IF NOT EXISTS vector;
