"""
TypeDB toolkit for Agno agents.

Gives an agent four capabilities:
  - store_task_output   — insert a named task output as an entity
  - fetch_task_output   — retrieve a stored output by task name
  - list_task_outputs   — list all stored task names
  - run_typeql_query    — run an arbitrary read-only TypeQL query

Dependencies: uv pip install typedb-driver

TypeDB defaults to localhost:1729 with no authentication (Cloud requires
credentials — set TYPEDB_ADDRESS / TYPEDB_USERNAME / TYPEDB_PASSWORD env vars).

Schema bootstrapped automatically when a database is first used.
"""

import json
import os
from typing import Any, List

from agno.tools import Toolkit
from agno.utils.log import logger

TASK_OUTPUT_SCHEMA = """
define
  attribute task_name, value string;
  attribute output_content, value string;
  entity task_output,
    owns task_name,
    owns output_content;
"""

# Schema additions for PoC 1 — appended to any existing database via define (additive).
POC1_SCHEMA = """
define
  attribute run_id, value string;
  attribute problem_id, value string;
  attribute problem_text, value string;
  attribute caste, value string;
  attribute agent_type, value string;
  attribute pass_number, value integer;
  attribute token_count, value integer;
  attribute latency_ms, value integer;
  attribute run_timestamp, value string;
  attribute output_content, value string;
  entity problem_run,
    owns run_id,
    owns problem_id,
    owns problem_text,
    owns run_timestamp;
  entity agent_output,
    owns run_id,
    owns caste,
    owns agent_type,
    owns pass_number,
    owns output_content,
    owns token_count,
    owns latency_ms;
"""


def _get_driver():
    """Create a TypeDB driver from environment or defaults."""
    from typedb.driver import Credentials, DriverOptions, TypeDB

    address = os.getenv("TYPEDB_ADDRESS", TypeDB.DEFAULT_ADDRESS)
    username = os.getenv("TYPEDB_USERNAME", "admin")
    password = os.getenv("TYPEDB_PASSWORD", "password")
    credentials = Credentials(username, password)
    options = DriverOptions(is_tls_enabled=False)
    return TypeDB.driver(address, credentials, options)


def _ensure_db_and_schema(
    driver, db_name: str, schema: str = TASK_OUTPUT_SCHEMA
) -> None:
    """Create the database and define the full schema if it doesn't exist yet."""
    from typedb.driver import TransactionType

    if not driver.databases.contains(db_name):
        driver.databases.create(db_name)
        logger.info(f"TypeDB: created database '{db_name}'")
        try:
            with driver.transaction(db_name, TransactionType.SCHEMA) as tx:
                tx.query(schema).resolve()
                tx.commit()
        except Exception:
            # Schema failed — drop the DB so the next call can retry cleanly
            if driver.databases.contains(db_name):
                driver.databases.get(db_name).delete()
                logger.error(
                    f"TypeDB: schema failed, dropped '{db_name}' for clean retry"
                )
            raise
        logger.info(f"TypeDB: schema initialised in '{db_name}'")


class TypeDBTools(Toolkit):
    """
    Agno toolkit for storing and retrieving agent task outputs in TypeDB.

    Args:
        db_name: TypeDB database to use. Created automatically if absent.
    """

    def __init__(
        self, db_name: str = "agent_outputs", schema: str = TASK_OUTPUT_SCHEMA, **kwargs
    ):
        self.db_name = db_name
        self._schema = schema
        super().__init__(
            name="typedb",
            tools=[
                self.store_task_output,
                self.fetch_task_output,
                self.list_task_outputs,
                self.run_typeql_query,
            ],
            **kwargs,
        )

    # ------------------------------------------------------------------
    # Tool methods — docstrings are shown to the LLM as tool descriptions
    # ------------------------------------------------------------------

    def store_task_output(self, task_name: str, output: str) -> str:
        """Store the output of a completed task in TypeDB for later retrieval.

        Args:
            task_name: A short, unique identifier for this task (e.g. "market_research_2024").
            output: The full text output or result to persist.

        Returns:
            Confirmation message.
        """
        from typedb.driver import TransactionType

        try:
            with _get_driver() as driver:
                _ensure_db_and_schema(driver, self.db_name, self._schema)
                escaped_name = task_name.replace('"', '\\"')
                escaped_output = output.replace('"', '\\"')
                query = (
                    f"insert $o isa task_output, "
                    f'has task_name "{escaped_name}", '
                    f'has output_content "{escaped_output}";'
                )
                with driver.transaction(self.db_name, TransactionType.WRITE) as tx:
                    tx.query(query).resolve()
                    tx.commit()
            return f"Stored task output for '{task_name}' in TypeDB database '{self.db_name}'."
        except Exception as e:
            logger.exception(e)
            return f"Error storing task output: {e}"

    def fetch_task_output(self, task_name: str) -> str:
        """Retrieve a previously stored task output from TypeDB by task name.

        Args:
            task_name: The identifier used when the output was stored.

        Returns:
            The stored output content, or a not-found message.
        """
        from typedb.driver import TransactionType

        try:
            with _get_driver() as driver:
                _ensure_db_and_schema(driver, self.db_name, self._schema)
                escaped_name = task_name.replace('"', '\\"')
                query = (
                    f"match $o isa task_output, "
                    f'has task_name "{escaped_name}", '
                    f"has output_content $c; "
                    f'fetch {{ "content": $c }};'
                )
                with driver.transaction(self.db_name, TransactionType.READ) as tx:
                    answer = tx.query(query).resolve()
                    results: List[Any] = []
                    if answer.is_concept_documents():
                        for doc in answer.as_concept_documents():
                            results.append(doc)

            if not results:
                return f"No stored output found for task '{task_name}'."
            # Return the most recent entry's content
            last = results[-1]
            content = last.get("content", {})
            if isinstance(content, dict):
                return content.get("value", str(content))
            return str(content)
        except Exception as e:
            logger.exception(e)
            return f"Error fetching task output: {e}"

    def list_task_outputs(self) -> str:
        """List all task names that have stored outputs in TypeDB.

        Returns:
            JSON array of task name strings.
        """
        from typedb.driver import TransactionType

        try:
            with _get_driver() as driver:
                _ensure_db_and_schema(driver, self.db_name, self._schema)
                query = (
                    "match $o isa task_output, has task_name $n; "
                    'fetch { "name": $n };'
                )
                with driver.transaction(self.db_name, TransactionType.READ) as tx:
                    answer = tx.query(query).resolve()
                    names: List[str] = []
                    if answer.is_concept_documents():
                        for doc in answer.as_concept_documents():
                            name_val = doc.get("name", {})
                            if isinstance(name_val, dict):
                                names.append(name_val.get("value", str(name_val)))
                            else:
                                names.append(str(name_val))

            return json.dumps(sorted(set(names)))
        except Exception as e:
            logger.exception(e)
            return f"Error listing task outputs: {e}"

    # ------------------------------------------------------------------
    # PoC1 orchestrator methods — called directly by caste_panel.py,
    # not registered as LLM tools
    # ------------------------------------------------------------------

    def store_problem_run(
        self, run_id: str, problem_id: str, problem_text: str, timestamp: str
    ) -> str:
        """Insert a problem_run entity into TypeDB."""
        from typedb.driver import TransactionType

        try:
            with _get_driver() as driver:
                _ensure_db_and_schema(driver, self.db_name, self._schema)
                eid = run_id.replace('"', '\\"')
                pid = problem_id.replace('"', '\\"')
                ptxt = problem_text.replace('"', '\\"')
                ts = timestamp.replace('"', '\\"')
                query = (
                    f"insert $r isa problem_run, "
                    f'has run_id "{eid}", '
                    f'has problem_id "{pid}", '
                    f'has problem_text "{ptxt}", '
                    f'has run_timestamp "{ts}";'
                )
                with driver.transaction(self.db_name, TransactionType.WRITE) as tx:
                    tx.query(query).resolve()
                    tx.commit()
            return f"Stored problem_run '{run_id}'"
        except Exception as e:
            logger.exception(e)
            return f"Error storing problem_run: {e}"

    def store_agent_output(
        self,
        run_id: str,
        caste: str,
        agent_type: str,
        pass_number: int,
        output: str,
        token_count: int = 0,
        latency_ms: int = 0,
    ) -> str:
        """Insert an agent_output entity into TypeDB."""
        from typedb.driver import TransactionType

        try:
            with _get_driver() as driver:
                _ensure_db_and_schema(driver, self.db_name, self._schema)
                eid = run_id.replace('"', '\\"')
                ec = caste.replace('"', '\\"')
                eat = agent_type.replace('"', '\\"')
                eout = output.replace('"', '\\"')
                query = (
                    f"insert $a isa agent_output, "
                    f'has run_id "{eid}", '
                    f'has caste "{ec}", '
                    f'has agent_type "{eat}", '
                    f"has pass_number {pass_number}, "
                    f'has output_content "{eout}", '
                    f"has token_count {token_count}, "
                    f"has latency_ms {latency_ms};"
                )
                with driver.transaction(self.db_name, TransactionType.WRITE) as tx:
                    tx.query(query).resolve()
                    tx.commit()
            return f"Stored agent_output for caste='{caste}' pass={pass_number}"
        except Exception as e:
            logger.exception(e)
            return f"Error storing agent_output: {e}"

    def fetch_run_outputs(self, run_id: str) -> str:
        """Retrieve all agent_output entities for a given run_id as a JSON array."""
        from typedb.driver import TransactionType

        try:
            with _get_driver() as driver:
                _ensure_db_and_schema(driver, self.db_name, self._schema)
                eid = run_id.replace('"', '\\"')
                query = (
                    f"match $a isa agent_output, "
                    f'has run_id "{eid}", '
                    f"has caste $caste, "
                    f"has agent_type $atype, "
                    f"has pass_number $pass, "
                    f"has output_content $output; "
                    f'fetch {{ "caste": $caste, "agent_type": $atype, "pass": $pass, "output": $output }};'
                )
                with driver.transaction(self.db_name, TransactionType.READ) as tx:
                    answer = tx.query(query).resolve()
                    results: List[Any] = []
                    if answer.is_concept_documents():
                        for doc in answer.as_concept_documents():
                            results.append(doc)
            return json.dumps(results, default=str)
        except Exception as e:
            logger.exception(e)
            return f"Error fetching run outputs: {e}"

    def list_runs(self) -> str:
        """Return a JSON array of all distinct run_ids stored in problem_run."""
        from typedb.driver import TransactionType

        try:
            with _get_driver() as driver:
                _ensure_db_and_schema(driver, self.db_name, self._schema)
                query = (
                    "match $r isa problem_run, has run_id $rid, has problem_id $pid; "
                    'fetch { "run_id": $rid, "problem_id": $pid };'
                )
                with driver.transaction(self.db_name, TransactionType.READ) as tx:
                    answer = tx.query(query).resolve()
                    results: List[Any] = []
                    if answer.is_concept_documents():
                        for doc in answer.as_concept_documents():
                            results.append(doc)
            return json.dumps(results, default=str)
        except Exception as e:
            logger.exception(e)
            return f"Error listing runs: {e}"

    def run_typeql_query(self, query: str) -> str:
        """Run a read-only (match/fetch) TypeQL query directly against TypeDB.

        Use this for advanced retrieval that goes beyond stored task outputs.
        Do NOT use for write queries — use store_task_output for writes.

        Args:
            query: A valid TypeQL match/fetch query string.

        Returns:
            JSON string of results, or an error message.
        """
        from typedb.driver import TransactionType

        if any(
            kw in query.lower()
            for kw in ("insert", "delete", "update", "define", "undefine")
        ):
            return "Error: run_typeql_query only accepts read queries (match/fetch). Use store_task_output for writes."

        try:
            with _get_driver() as driver:
                _ensure_db_and_schema(driver, self.db_name, self._schema)
                with driver.transaction(self.db_name, TransactionType.READ) as tx:
                    answer = tx.query(query).resolve()
                    results: List[Any] = []
                    if answer.is_concept_rows():
                        for row in answer.as_concept_rows():
                            results.append(str(row))
                    elif answer.is_concept_documents():
                        for doc in answer.as_concept_documents():
                            results.append(doc)
                    else:
                        results.append("ok")

            return json.dumps(results, default=str)
        except Exception as e:
            logger.exception(e)
            return f"Error running TypeQL query: {e}"
