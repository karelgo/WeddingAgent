"""Ingestion: load the couple's documents, chunk + embed into pgvector.

Everything is flagged PII by default (fail-safe). Retrieval propagates the PII
flag so any context drawn from personal data forces the local route downstream.
"""
