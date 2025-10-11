"""
SQL Agent for Database Queries
Specialized in querying structured data from the database
"""
from typing import Dict, Any, List, Optional
import logging
import re

from langchain.schema import HumanMessage, AIMessage
from sqlalchemy import create_engine, text, inspect
from sqlalchemy.exc import SQLAlchemyError

from .base_agent import BaseAgent
from app.core.config import settings


logger = logging.getLogger(__name__)


class SQLAgent(BaseAgent):
    """Agent specialized in executing SQL queries safely."""
    
    def __init__(self):
        super().__init__(
            name="SQL Agent",
            description="Specialized in querying vehicle specifications, warranty information, charging details, tire specs, and maintenance schedules from the database. Use for questions about Tesla Model Y specifications, warranty periods, charging times, tire sizes, and maintenance requirements.",
            tools=["sql_query", "schema_inspection", "data_analysis"]
        )
        
        # Create database engine
        self.engine = create_engine(settings.database_url)
        
        # Get allowed tables from settings
        self.allowed_tables = settings.allowed_tables
        
        # Cache for table schemas
        self._schema_cache: Dict[str, List[Dict[str, Any]]] = {}
        
        # Load schemas for allowed tables
        self._load_schemas()
        
    def _load_schemas(self):
        """Load and cache schemas for allowed tables."""
        try:
            inspector = inspect(self.engine)
            
            for table_name in self.allowed_tables:
                if table_name in inspector.get_table_names():
                    columns = inspector.get_columns(table_name)
                    self._schema_cache[table_name] = columns
                    logger.info(f"Loaded schema for table: {table_name}")
                else:
                    logger.warning(f"Table not found in database: {table_name}")
                    
        except Exception as e:
            logger.error(f"Error loading schemas: {e}")
    
    def get_schema_info(self) -> str:
        """Get formatted schema information for all allowed tables."""
        if not self._schema_cache:
            return "No tables available"
        
        schema_info = []
        for table_name, columns in self._schema_cache.items():
            schema_info.append(f"\n**Table: {table_name}**")
            for col in columns:
                col_type = str(col['type'])
                nullable = "NULL" if col['nullable'] else "NOT NULL"
                schema_info.append(f"  - {col['name']}: {col_type} ({nullable})")
        
        return "\n".join(schema_info)
    
    def _validate_query(self, query: str) -> tuple[bool, str]:
        """
        Validate SQL query for safety.
        
        Returns:
            (is_valid, error_message)
        """
        query_upper = query.upper()
        
        # Block DDL commands
        ddl_commands = ['DROP', 'CREATE', 'ALTER', 'TRUNCATE', 'RENAME']
        for cmd in ddl_commands:
            if cmd in query_upper:
                return False, f"DDL command '{cmd}' is not allowed"
        
        # Block DML commands (except SELECT)
        dml_commands = ['INSERT', 'UPDATE', 'DELETE', 'REPLACE']
        for cmd in dml_commands:
            if cmd in query_upper:
                return False, f"DML command '{cmd}' is not allowed (read-only access)"
        
        # Ensure query starts with SELECT
        if not query_upper.strip().startswith('SELECT'):
            return False, "Only SELECT queries are allowed"
        
        # Extract table names from query
        # Simple regex to find FROM and JOIN clauses
        from_pattern = r'FROM\s+(\w+)'
        join_pattern = r'JOIN\s+(\w+)'
        
        tables_in_query = set()
        tables_in_query.update(re.findall(from_pattern, query_upper))
        tables_in_query.update(re.findall(join_pattern, query_upper))
        
        # Check if all tables are allowed
        for table in tables_in_query:
            if table.lower() not in [t.lower() for t in self.allowed_tables]:
                return False, f"Table '{table}' is not in allowed tables list"
        
        # Ensure LIMIT is present (prevent large result sets)
        if 'LIMIT' not in query_upper:
            return False, "Query must include a LIMIT clause"
        
        return True, ""
    
    def _execute_query(self, query: str) -> List[Dict[str, Any]]:
        """
        Execute a validated SQL query.
        
        Returns:
            List of result rows as dictionaries
        """
        try:
            with self.engine.connect() as connection:
                result = connection.execute(text(query))
                
                # Convert to list of dicts
                rows = []
                for row in result:
                    rows.append(dict(row._mapping))
                
                logger.info(f"Query executed successfully, returned {len(rows)} rows")
                return rows
                
        except SQLAlchemyError as e:
            logger.error(f"SQL execution error: {e}")
            raise
    
    async def _generate_sql_from_query(self, user_query: str) -> str:
        """Generate SQL query from natural language using LLM."""
        
        schema_info = self.get_schema_info()
        
        system_prompt = f"""You are an expert SQL query generator.

Available Database Schema:
{schema_info}

Allowed Tables: {', '.join(self.allowed_tables)}

IMPORTANT MODEL MATCHING RULES:
- When searching for Tesla vehicles, use LIKE '%Tesla%' or model LIKE '%Model Y%'
- Model field contains full names like "Tesla Model Y"
- For warranty questions, search warranty_info table
- For specifications, search vehicle_specs table
- For tire questions, search tire_specs table
- For charging questions, search charging_specs table

CRITICAL RULES:
1. Generate ONLY ONE simple SELECT query (read-only)
2. NEVER use UNION, JOIN, semicolons (;) or multiple statements
3. ALWAYS include a LIMIT clause (max 100 rows)
4. Use ONLY the allowed tables listed above
5. Generate valid SQLite syntax
6. Return ONLY the SQL query, no explanations
7. Use LIKE for partial model matching
8. If question asks about multiple topics, focus on the PRIMARY topic
9. NO COMPLEX QUERIES - only simple SELECT * FROM table WHERE condition LIMIT N

Example format:
SELECT * FROM warranty_info WHERE model LIKE '%Tesla%' LIMIT 10
"""
        
        messages = [
            AIMessage(content=system_prompt),
            HumanMessage(content=f"Generate SQL query for: {user_query}")
        ]
        
        sql_query = await self._call_llm(messages)
        
        # Extract SQL from response (remove markdown code blocks if present)
        sql_query = sql_query.strip()
        if sql_query.startswith('```'):
            # Remove markdown code blocks
            sql_query = re.sub(r'```sql\n?', '', sql_query)
            sql_query = re.sub(r'```\n?', '', sql_query)
            sql_query = sql_query.strip()
        
        return sql_query
    
    async def _explain_results(self, user_query: str, sql_query: str, results: List[Dict[str, Any]]) -> str:
        """Generate natural language explanation of SQL results."""
        
        results_summary = f"Found {len(results)} results"
        if results:
            # Show first 3 results as sample
            sample_results = results[:3]
            results_summary += f"\n\nSample results:\n{sample_results}"
        
        messages = [
            AIMessage(content=self.get_system_prompt()),
            HumanMessage(content=f"""
User asked: {user_query}

SQL query executed: {sql_query}

Results: {results_summary}

Please provide a clear, natural language answer to the user's question based on these results.
Be concise but informative.
""")
        ]
        
        explanation = await self._call_llm(messages)
        return explanation
    
    async def process_query(self, query: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Process a SQL query request.
        
        Args:
            query: User query in natural language
            context: Additional context
            
        Returns:
            Response with answer, SQL query, results, and metadata
        """
        try:
            logger.info(f"SQL Agent processing: {query[:100]}...")
            
            # Generate SQL from natural language
            sql_query = await self._generate_sql_from_query(query)
            logger.info(f"Generated SQL: {sql_query}")
            
            # Validate the query
            is_valid, error_msg = self._validate_query(sql_query)
            if not is_valid:
                logger.warning(f"Invalid SQL query: {error_msg}")
                return {
                    'answer': f"Cannot execute query: {error_msg}",
                    'sources': [],
                    'metadata': {
                        'agent': self.name,
                        'error': True,
                        'error_message': error_msg,
                        'sql_query': sql_query
                    }
                }
            
            # Execute the query
            results = self._execute_query(sql_query)
            
            # Generate natural language explanation
            explanation = await self._explain_results(query, sql_query, results)
            
            return {
                'answer': explanation,
                'sources': [
                    {
                        'type': 'sql',
                        'query': sql_query,
                        'result_count': len(results),
                        'sample_results': results[:5]  # First 5 results
                    }
                ],
                'metadata': {
                    'agent': self.name,
                    'query_type': 'sql',
                    'sql_query': sql_query,
                    'result_count': len(results),
                    'tables_used': list(self._schema_cache.keys())
                }
            }
            
        except Exception as e:
            logger.error(f"SQL Agent processing error: {e}")
            raise
    
    def get_available_tables(self) -> List[str]:
        """Get list of available tables."""
        return self.allowed_tables
    
    def get_table_schema(self, table_name: str) -> Optional[List[Dict[str, Any]]]:
        """Get schema for a specific table."""
        return self._schema_cache.get(table_name)
    
    def get_status(self) -> Dict[str, Any]:
        """Get enhanced status information."""
        base_status = super().get_status()
        base_status.update({
            'database_url': settings.database_url.replace(settings.database_url.split('@')[-1] if '@' in settings.database_url else '', '***'),
            'allowed_tables': self.allowed_tables,
            'loaded_schemas': list(self._schema_cache.keys()),
            'schema_count': len(self._schema_cache)
        })
        return base_status

