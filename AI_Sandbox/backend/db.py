"""
Database Module - AWS RDS PostgreSQL Integration
Handles job metadata storage and retrieval
"""

import os
import logging
from typing import Optional, Dict, List, Any
from datetime import datetime, timezone
import uuid
import psycopg2
from psycopg2.extras import RealDictCursor, Json
import psycopg2.pool

logger = logging.getLogger(__name__)


class MockDatabase:
    """Mock database client for development when Supabase is unavailable"""

    def __init__(self):
        self.jobs = {}
        self.events = {}
        logger.info("Mock database client initialized")

    def table(self, table_name: str):
        """Mock table method"""
        return MockTable(self.jobs)

    def execute_sql(self, sql: str):
        """Mock SQL execution"""
        logger.info(f"Mock SQL execution: {sql}")
        return {"data": [], "error": None}


class MockTable:
    """Mock table for database operations"""

    def __init__(self, jobs_dict):
        self.jobs = jobs_dict

    def insert(self, data: Dict[str, Any]):
        """Mock insert operation"""
        job_id = str(uuid.uuid4())
        self.jobs[job_id] = data
        logger.info(f"Mock inserted job: {job_id}")
        return MockInsertResult(job_id, data)

    def select(self, columns: str = "*"):
        """Mock select operation"""
        return MockQuery(self.jobs)

    def update(self, data: Dict[str, Any]):
        """Mock update operation"""
        return MockUpdate(self.jobs, data)

    def delete(self):
        """Mock delete operation"""
        return MockDelete(self.jobs)


class MockDelete:
    """Mock delete builder"""

    def __init__(self, jobs_dict):
        self.jobs = jobs_dict

    def eq(self, column: str, value: Any):
        """Mock equality filter for delete"""
        return MockDelete(self.jobs)

    def neq(self, column: str, value: Any):
        """Mock not equality filter for delete"""
        return MockDelete(self.jobs)

    def execute(self):
        """Mock delete execution"""
        deleted_count = len(self.jobs)
        self.jobs.clear()
        logger.info(f"Mock deleted {deleted_count} jobs")
        return MockResult([])


class MockQuery:
    """Mock query builder"""

    def __init__(self, jobs_dict):
        self.jobs = jobs_dict

    def eq(self, column: str, value: Any):
        """Mock equality filter"""
        return MockQuery(self.jobs)

    def order(self, column: str, desc: bool = False):
        """Mock ordering"""
        return MockQuery(self.jobs)

    def range(self, start: int, end: int):
        """Mock range pagination"""
        return MockQuery(self.jobs)

    def execute(self):
        """Mock query execution"""
        return MockResult(list(self.jobs.values()))


class MockUpdate:
    """Mock update builder"""

    def __init__(self, jobs_dict, data):
        self.jobs = jobs_dict
        self.data = data

    def eq(self, column: str, value: Any):
        """Mock equality filter"""
        return MockUpdate(self.jobs, self.data)

    def execute(self):
        """Mock update execution"""
        return {"data": [], "error": None}


class MockInsertResult:
    """Mock insert result"""

    def __init__(self, job_id: str, data: Dict[str, Any]):
        self.job_id = job_id
        self.data = data

    def execute(self):
        """Mock execute method"""
        return MockResult([{"id": self.job_id, **self.data}])


class MockResult:
    """Mock query result"""

    def __init__(self, data: List[Dict[str, Any]]):
        self.data = data
        self.error = None


# AWS RDS PostgreSQL configuration
DATABASE_URL = os.getenv("DATABASE_URL")
RDS_ENDPOINT = os.getenv("RDS_ENDPOINT")
DB_NAME = os.getenv("DB_NAME", "ai_sandbox")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_PORT = os.getenv("DB_PORT", "5432")


class DatabaseClient:
    """Wrapper for AWS RDS PostgreSQL operations"""

    def __init__(self):
        self.connection_pool = None

        # Try to parse DATABASE_URL first
        if DATABASE_URL:
            try:
                self.connection_pool = psycopg2.pool.ThreadedConnectionPool(
                    minconn=1,
                    maxconn=10,
                    dsn=DATABASE_URL
                )
                logger.info(
                    "AWS RDS PostgreSQL client initialized from DATABASE_URL")
            except Exception as e:
                logger.warning(f"Failed to connect using DATABASE_URL: {e}")

        # Fallback to individual parameters
        elif RDS_ENDPOINT and DB_USER and DB_PASSWORD:
            try:
                conn_str = (f"dbname={DB_NAME} user={DB_USER} "
                            f"password={DB_PASSWORD} host={RDS_ENDPOINT} "
                            f"port={DB_PORT}")
                self.connection_pool = psycopg2.pool.ThreadedConnectionPool(
                    minconn=1,
                    maxconn=10,
                    dsn=conn_str
                )
                logger.info(
                    f"AWS RDS PostgreSQL client initialized with endpoint: "
                    f"{RDS_ENDPOINT}")
            except Exception as e:
                logger.warning(f"Failed to connect to RDS: {e}")
                logger.warning(
                    "Falling back to mock database client for development")
                self.connection_pool = None

        if not self.connection_pool:
            logger.warning(
                "DATABASE_URL or RDS credentials not set - using mock "
                "database")
            self.client = MockDatabase()
            return

    def _get_connection(self):
        """Get a connection from the pool"""
        if not self.connection_pool:
            return None
        return self.connection_pool.getconn()

    def _return_connection(self, conn):
        """Return a connection to the pool"""
        if self.connection_pool and conn:
            self.connection_pool.putconn(conn)

    def init_schema(self):
        """
        Initialize database schema
        """
        if not self.connection_pool:
            logger.warning("Cannot initialize schema - no database "
                           "connection")
            return

        schema_sql = """
        CREATE TABLE IF NOT EXISTS jobs (
            id TEXT PRIMARY KEY,
            prompt TEXT NOT NULL,
            action TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending',
            plan JSONB,
            script TEXT,
            created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
            started_at TIMESTAMP WITH TIME ZONE,
            completed_at TIMESTAMP WITH TIME ZONE,
            error TEXT,
            log_path TEXT,
            artifacts JSONB DEFAULT '[]'::jsonb,
            metadata JSONB DEFAULT '{}'::jsonb
        );

        CREATE INDEX IF NOT EXISTS idx_jobs_status ON jobs(status);
        CREATE INDEX IF NOT EXISTS idx_jobs_created_at ON
        jobs(created_at DESC);
        """

        conn = self._get_connection()
        if conn:
            try:
                with conn.cursor() as cur:
                    cur.execute(schema_sql)
                    conn.commit()
                    logger.info("Database schema initialized successfully")
            except Exception as e:
                logger.error(f"Failed to initialize schema: {e}")
                conn.rollback()
            finally:
                self._return_connection(conn)

    def create_job(self, job_data: Dict) -> str:
        """
        Create a new job record

        Args:
            job_data: Job information dict

        Returns:
            Job ID
        """
        if not self.connection_pool:
            if hasattr(self.client, 'table'):
                # Store directly using the provided ID to match update_job
                # expectations
                job_id = job_data.get('id')
                self.client.jobs[job_id] = job_data
                return job_id
            return job_data.get(
                'id',
                f"job-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}")

        try:
            # Generate job ID if not provided
            if 'id' not in job_data:
                job_data['id'] = f"job-{
                    datetime.now(
                        timezone.utc).strftime('%Y%m%d%H%M%S')}"

            # Set default status
            if 'status' not in job_data:
                job_data['status'] = 'pending'

            conn = self._get_connection()
            if conn:
                try:
                    with conn.cursor() as cur:
                        cur.execute(
                            """
                            INSERT INTO jobs (id, prompt, action, status,
                            plan, script, created_at, metadata)
                            VALUES (%s, %s, %s, %s, %s, %s, NOW(), %s)
                        """, (job_data['id'], job_data.get(
                                'prompt', ''), job_data.get(
                                'action', ''), job_data['status'], Json(
                                job_data.get('plan')
                                ) if job_data.get('plan') else None,
                                job_data.get('script'), Json(
                                job_data.get(
                                    'metadata', {}))))
                        conn.commit()
                        logger.info(f"Created job: {job_data['id']}")
                        return job_data['id']
                finally:
                    self._return_connection(conn)
        except Exception as e:
            logger.error(f"Failed to create job: {e}")
            return job_data.get(
                'id',
                f"job-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}")

    def get_job(self, job_id: str) -> Optional[Dict]:
        """
        Get job by ID

        Args:
            job_id: Job identifier

        Returns:
            Job data dict or None
        """
        if not self.connection_pool:
            if hasattr(self.client, 'table'):
                # Simple linear search for mock
                jobs = self.client.jobs
                return jobs.get(job_id)
            return None

        try:
            conn = self._get_connection()
            if conn:
                try:
                    with conn.cursor(cursor_factory=RealDictCursor) as cur:
                        cur.execute(
                            "SELECT * FROM jobs WHERE id = %s", (job_id,))
                        result = cur.fetchone()
                        return dict(result) if result else None
                finally:
                    self._return_connection(conn)
        except Exception as e:
            logger.error(f"Failed to get job {job_id}: {e}")
            return None

    def update_job(self, job_id: str, updates: Dict) -> bool:
        """
        Update job fields

        Args:
            job_id: Job identifier
            updates: Dict of fields to update

        Returns:
            Success status
        """
        if not self.connection_pool:
            if hasattr(self.client, 'table'):
                job = self.client.jobs.get(job_id)
                if job:
                    job.update(updates)
                    return True
                return False
            return False

        try:
            conn = self._get_connection()
            if conn:
                try:
                    with conn.cursor() as cur:
                        set_clause = ", ".join(
                            [f"{k} = %s" for k in updates.keys()])
                        values = []
                        for k, v in updates.items():
                            if k in ['plan', 'metadata', 'artifacts']:
                                values.append(Json(v) if v else None)
                            else:
                                values.append(v)
                        values.append(job_id)
                        cur.execute(
                            f"UPDATE jobs SET {set_clause} WHERE id = %s",
                            values)
                        conn.commit()
                        logger.info(f"Updated job {job_id}")
                        return True
                finally:
                    self._return_connection(conn)
        except Exception as e:
            logger.error(f"Failed to update job {job_id}: {e}")
            return False

    def update_job_status(
            self,
            job_id: str,
            status: str,
            error: Optional[str] = None) -> bool:
        """
        Update job status

        Args:
            job_id: Job identifier
            status: New status (pending, running, completed, failed)
            error: Error message if failed

        Returns:
            Success status
        """
        updates = {'status': status}

        if status == 'running':
            updates['started_at'] = datetime.now(timezone.utc).isoformat()

        if status in ['completed', 'failed']:
            updates['completed_at'] = datetime.now(timezone.utc).isoformat()

        if error:
            updates['error'] = error

        return self.update_job(job_id, updates)

    def list_jobs(
            self,
            status: Optional[str] = None,
            limit: int = 50,
            offset: int = 0) -> List[Dict]:
        """
        List jobs with optional filtering

        Args:
            status: Filter by status
            limit: Maximum number of results
            offset: Pagination offset

        Returns:
            List of job dicts
        """
        if not self.connection_pool:
            if hasattr(self.client, 'table'):
                # Mock listing with sorting/limiting
                jobs_list = list(self.client.jobs.values())
                # Sort by created_at desc (mock)
                jobs_list.sort(
                    key=lambda x: x.get(
                        'created_at', ''), reverse=True)

                # Filter by status
                if status:
                    jobs_list = [
                        j for j in jobs_list if j.get('status') == status]

                # Pagination
                start = offset
                end = offset + limit
                return jobs_list[start:end]
            return []

        try:
            conn = self._get_connection()
            if conn:
                try:
                    with conn.cursor(cursor_factory=RealDictCursor) as cur:
                        query = "SELECT * FROM jobs"
                        params = []

                        if status:
                            query += " WHERE status = %s"
                            params.append(status)

                        query += (" ORDER BY created_at DESC LIMIT %s "
                                  "OFFSET %s")
                        params.extend([limit, offset])

                        cur.execute(query, params)
                        results = cur.fetchall()
                        return [dict(row) for row in results]
                finally:
                    self._return_connection(conn)
        except Exception as e:
            logger.error(f"Failed to list jobs: {e}")
            return []

    def delete_job(self, job_id: str) -> bool:
        """
        Delete a job from the database

        Args:
            job_id: Job identifier

        Returns:
            Success status
        """
        if not self.connection_pool:
            return False

        try:
            conn = self._get_connection()
            if conn:
                try:
                    with conn.cursor() as cur:
                        cur.execute(
                            "DELETE FROM jobs WHERE id = %s", (job_id,))
                        conn.commit()
                        logger.info(f"Deleted job: {job_id}")
                        return True
                finally:
                    self._return_connection(conn)
        except Exception as e:
            logger.error(f"Failed to delete job {job_id}: {e}")
            return False

    def get_job_stats(self) -> Dict:
        """
        Get statistics about jobs

        Returns:
            Stats dict
        """
        if not self.connection_pool:
            return {'total': 0, 'by_status': {}}

        try:
            conn = self._get_connection()
            if conn:
                try:
                    with conn.cursor() as cur:
                        cur.execute(
                            "SELECT status, COUNT(*) FROM jobs GROUP BY "
                            "status")
                        results = cur.fetchall()

                        stats = {'total': 0, 'by_status': {}}
                        for status, count in results:
                            stats['by_status'][status] = count
                            stats['total'] += count

                        return stats
                finally:
                    self._return_connection(conn)
        except Exception as e:
            logger.error(f"Failed to get job stats: {e}")
            return {'total': 0, 'by_status': {}}

    def clear_all_jobs(self) -> int:
        """Clear all jobs from the database"""
        if not self.connection_pool:
            return 0

        try:
            conn = self._get_connection()
            if conn:
                try:
                    with conn.cursor() as cur:
                        cur.execute("DELETE FROM jobs")
                        conn.commit()
                        logger.info("Cleared all jobs from database")
                        return cur.rowcount
                finally:
                    self._return_connection(conn)
        except Exception as e:
            logger.error(f"Failed to clear all jobs: {e}")
            return 0

    def create_telemetry_event(self, event_data: Dict) -> str:
        """
        Record a telemetry event
        """
        if not self.connection_pool:
            # Mock behavior
            if hasattr(self.client, 'events'):
                event_id = event_data.get('id', str(uuid.uuid4()))
                self.client.events[event_id] = event_data
                return event_id
            return str(uuid.uuid4())

        try:
            if 'id' not in event_data:
                event_data['id'] = str(uuid.uuid4())

            conn = self._get_connection()
            if conn:
                try:
                    with conn.cursor() as cur:
                        cur.execute("""
                            INSERT INTO telemetry_events
                            (id, run_id, timestamp, actor, type, source, dest,
                             summary, marker, sensitive, meta)
                            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                            %s)
                        """, (
                            event_data['id'],
                            event_data['run_id'],
                            event_data.get('timestamp') or
                            datetime.now(timezone.utc),
                            event_data['actor'],
                            event_data['type'],
                            Json(event_data.get('source')),
                            Json(event_data.get('dest')),
                            event_data.get('summary'),
                            event_data.get('marker'),
                            event_data.get('sensitive', False),
                            Json(event_data.get('meta', {}))
                        ))
                        conn.commit()
                        return event_data['id']
                finally:
                    self._return_connection(conn)
        except Exception as e:
            logger.error(f"Failed to create telemetry event: {e}")
            return str(uuid.uuid4())

    def get_run_events(self, run_id: str) -> List[Dict]:
        """
        Get all events for a specific run/job
        """
        if not self.connection_pool:
            if hasattr(self.client, 'events'):
                # Filter mock events
                return [
                    e for e in self.client.events.values()
                    if e.get('run_id') == run_id]
            return []

        try:
            conn = self._get_connection()
            if conn:
                try:
                    with conn.cursor(cursor_factory=RealDictCursor) as cur:
                        cur.execute("""
                            SELECT * FROM telemetry_events
                            WHERE run_id = %s
                            ORDER BY timestamp ASC
                        """, (run_id,))
                        return [dict(row) for row in cur.fetchall()]
                finally:
                    self._return_connection(conn)
        except Exception as e:
            logger.error(f"Failed to get run events: {e}")
            return []


# Global database client instance
_db_client: Optional[DatabaseClient] = None


def get_db_client() -> DatabaseClient:
    """Get or create the global database client instance"""
    global _db_client

    if _db_client is None:
        _db_client = DatabaseClient()

    return _db_client


# SQL Schema for manual creation in Supabase SQL Editor
SCHEMA_SQL = """
-- Jobs table
CREATE TABLE IF NOT EXISTS jobs (
    id TEXT PRIMARY KEY,
    prompt TEXT NOT NULL,
    action TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    plan JSONB,
    script TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    started_at TIMESTAMP WITH TIME ZONE,
    completed_at TIMESTAMP WITH TIME ZONE,
    error TEXT,
    log_path TEXT,
    artifacts JSONB DEFAULT '[]'::jsonb,
    metadata JSONB DEFAULT '{}'::jsonb
);

-- Indexes
CREATE INDEX IF NOT EXISTS idx_jobs_status ON jobs(status);
CREATE INDEX IF NOT EXISTS idx_jobs_created_at ON jobs(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_jobs_action ON jobs(action);

-- Comments
COMMENT ON TABLE jobs IS 'AI Sandbox job execution records';
COMMENT ON COLUMN jobs.id IS 'Unique job identifier';
COMMENT ON COLUMN jobs.prompt IS 'Original user prompt';
COMMENT ON COLUMN jobs.action IS 'Action type from allowed whitelist';
COMMENT ON COLUMN jobs.status IS 'Job status: pending, running, completed,
failed, deleted';
COMMENT ON COLUMN jobs.plan IS 'AI-generated execution plan (JSON)';
COMMENT ON COLUMN jobs.script IS 'Generated script for execution';
COMMENT ON COLUMN jobs.log_path IS 'Path to log file in Supabase Storage';
COMMENT ON COLUMN jobs.artifacts IS 'List of output artifacts (JSON array)';
COMMENT ON COLUMN jobs.metadata IS 'Additional metadata (JSON object)';

-- Telemetry Events table
CREATE TABLE IF NOT EXISTS telemetry_events (
    id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL,
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    actor TEXT NOT NULL,
    type TEXT NOT NULL,
    source JSONB,
    dest JSONB,
    summary TEXT,
    marker TEXT,
    sensitive BOOLEAN DEFAULT FALSE,
    meta JSONB DEFAULT '{}'::jsonb
);

CREATE INDEX IF NOT EXISTS idx_telemetry_run_id ON telemetry_events(run_id);
CREATE INDEX IF NOT EXISTS idx_telemetry_timestamp ON telemetry_events(
    timestamp ASC);
"""
