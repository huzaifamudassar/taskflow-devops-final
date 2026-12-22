# ---------- TaskFlow DATABASE image (PostgreSQL 16 + our schema) ----------
FROM postgres:16-alpine

# Default database name (user and password are given at RUNTIME, never baked into the image)
ENV POSTGRES_DB=taskflow

# Every *.sql file in this folder runs automatically the FIRST time the
# container starts with an empty data directory (creates table + sample row)
COPY init/ /docker-entrypoint-initdb.d/

EXPOSE 5432

# Ready only when PostgreSQL accepts connections
HEALTHCHECK --interval=5s --timeout=3s --start-period=10s --retries=10 \
  CMD pg_isready -U "${POSTGRES_USER:-postgres}" -d "${POSTGRES_DB}" || exit 1
