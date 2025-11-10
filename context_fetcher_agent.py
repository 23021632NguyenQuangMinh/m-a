"""
Context Fetcher Agent
=====================
This agent is responsible for fetching context from Neo4j database.
It checks if a function exists and enriches the context with:
- Function code and metadata
- Caller functions
- Callee functions
- Similar functions (based on embeddings)
- Related structures/classes
"""

import os
import json
from typing import Dict, List, Optional, TypedDict
from neo4j import GraphDatabase
from dotenv import load_dotenv

load_dotenv()


class FunctionContext(TypedDict):
    """Structure for function context data"""
    exists: bool
    function_signature: str
    function_code: Optional[str]
    metadata: Optional[Dict]
    callers: List[Dict]
    callees: List[Dict]
    similar_functions: List[Dict]
    error: Optional[str]


class ContextFetcherAgent:
    """
    Agent responsible for fetching function context from Neo4j knowledge graph.

    This agent:
    1. Checks if function exists in Neo4j
    2. Retrieves function code and metadata
    3. Fetches caller functions (for regression testing)
    4. Fetches callee functions (for mocking strategy)
    5. Finds similar functions (for test pattern reuse)
    """

    def __init__(self):
        """Initialize Neo4j connection"""
        self.uri = os.getenv("NEO4J_URI", "neo4j://localhost:7687")
        self.user = os.getenv("NEO4J_USER", "neo4j")
        self.password = os.getenv("NEO4J_PASSWORD")

        if not self.password:
            raise ValueError("NEO4J_PASSWORD must be set in .env file")

        try:
            self.driver = GraphDatabase.driver(
                self.uri,
                auth=(self.user, self.password),
                max_connection_lifetime=3600,
                max_connection_pool_size=50,
                connection_acquisition_timeout=120
            )
            # Test connection
            with self.driver.session() as session:
                session.run("RETURN 1")
            print(f"✓ Context Fetcher Agent connected to Neo4j at {self.uri}")
        except Exception as e:
            print(f"✗ Failed to connect to Neo4j: {e}")
            raise

    def close(self):
        """Close Neo4j connection"""
        if self.driver:
            self.driver.close()
            print("✓ Context Fetcher Agent disconnected from Neo4j")

    def fetch_context(self, function_signature: str) -> FunctionContext:
        """
        Main entry point: Fetch complete context for a function.

        Args:
            function_signature: The function signature to search for

        Returns:
            FunctionContext with all gathered information
        """
        print(f"\n{'='*60}")
        print(f"CONTEXT FETCHER AGENT - Processing: {function_signature}")
        print(f"{'='*60}")

        context = FunctionContext(
            exists=False,
            function_signature=function_signature,
            function_code=None,
            metadata=None,
            callers=[],
            callees=[],
            similar_functions=[],
            error=None
        )

        try:
            # Step 1: Check if function exists and get its details
            function_data = self._get_function_details(function_signature)

            if not function_data:
                context['error'] = f"Function '{function_signature}' not found in Neo4j database"
                print(f"✗ {context['error']}")
                return context

            # Function exists
            context['exists'] = True
            context['function_code'] = function_data.get('content')
            context['metadata'] = {
                'name': function_data.get('name'),
                'return_type': function_data.get('return_type'),
                'file_path': function_data.get('file_path'),
                'signature': function_data.get('signature'),
                'type': function_data.get('type')
            }
            print(f"✓ Function found: {context['metadata']['name']}")

            # Step 2: Fetch callers (functions that call this function)
            context['callers'] = self._get_callers(function_signature)
            print(f"✓ Found {len(context['callers'])} caller(s)")

            # Step 3: Fetch callees (functions called by this function)
            context['callees'] = self._get_callees(function_signature)
            print(f"✓ Found {len(context['callees'])} callee(s)")

            # Step 4: Find similar functions (for test pattern reuse)
            context['similar_functions'] = self._get_similar_functions(function_signature, top_k=5)
            print(f"✓ Found {len(context['similar_functions'])} similar function(s)")

            print(f"{'='*60}\n")
            return context

        except Exception as e:
            context['error'] = f"Error fetching context: {str(e)}"
            print(f"✗ {context['error']}")
            import traceback
            traceback.print_exc()
            return context

    def _get_function_details(self, function_signature: str) -> Optional[Dict]:
        """Retrieve function code and metadata from Neo4j"""
        query = """
        MATCH (f:Function {signature: $sig})
        RETURN f.id as id,
               f.signature as signature,
               f.name as name,
               f.content as content,
               f.return_type as return_type,
               f.file_path as file_path,
               f.type as type
        LIMIT 1
        """

        with self.driver.session() as session:
            result = session.run(query, sig=function_signature)
            record = result.single()

            if record:
                return dict(record)
            return None

    def _get_callers(self, function_signature: str) -> List[Dict]:
        """Find all functions that call this function"""
        query = """
        MATCH (caller:Function)-[:CALLS]->(callee:Function {signature: $sig})
        RETURN caller.id as id,
               caller.signature as signature,
               caller.name as name,
               caller.content as content
        ORDER BY caller.signature
        LIMIT 20
        """

        with self.driver.session() as session:
            result = session.run(query, sig=function_signature)
            return [dict(record) for record in result]

    def _get_callees(self, function_signature: str) -> List[Dict]:
        """Find all functions called by this function"""
        query = """
        MATCH (caller:Function {signature: $sig})-[:CALLS]->(callee:Function)
        RETURN callee.id as id,
               callee.signature as signature,
               callee.name as name,
               callee.content as content
        ORDER BY callee.signature
        LIMIT 20
        """

        with self.driver.session() as session:
            result = session.run(query, sig=function_signature)
            return [dict(record) for record in result]

    def _get_similar_functions(self, function_signature: str, top_k: int = 5) -> List[Dict]:
        """
        Find similar functions using vector similarity search.
        Requires functions to have embeddings generated.
        """
        query = """
        MATCH (f:Function {signature: $sig})
        WHERE f.embedding IS NOT NULL
        CALL db.index.vector.queryNodes('functionCodeIndex', $top_k, f.embedding)
        YIELD node AS neighbor, score
        WHERE f <> neighbor
        RETURN neighbor.id as id,
               neighbor.signature as signature,
               neighbor.name as name,
               neighbor.content as content,
               score
        ORDER BY score DESC
        """

        try:
            with self.driver.session() as session:
                result = session.run(query, sig=function_signature, top_k=top_k + 1)
                return [dict(record) for record in result]
        except Exception as e:
            # Vector index might not exist or function has no embedding
            print(f"  ⚠ Could not fetch similar functions: {e}")
            return []

    def format_context_for_llm(self, context: FunctionContext) -> str:
        """
        Format the fetched context into a readable string for LLM consumption.

        Args:
            context: The FunctionContext object

        Returns:
            Formatted string with all context information
        """
        if not context['exists']:
            return f"ERROR: {context['error']}"

        parts = []

        # Function details
        parts.append("=== FUNCTION UNDER TEST ===")
        parts.append(f"Signature: {context['function_signature']}")
        parts.append(f"Name: {context['metadata']['name']}")
        parts.append(f"Return Type: {context['metadata'].get('return_type', 'N/A')}")
        parts.append(f"File Path: {context['metadata'].get('file_path', 'N/A')}")
        parts.append(f"\nCode:\n```cpp\n{context['function_code']}\n```\n")

        # Callees (functions to mock)
        if context['callees']:
            parts.append("\n=== CALLED FUNCTIONS (Candidates for Mocking) ===")
            for i, callee in enumerate(context['callees'][:10], 1):
                parts.append(f"{i}. {callee['signature']}")
                if callee.get('content'):
                    parts.append(f"   Code: {callee['content'][:100]}...")
        else:
            parts.append("\n=== CALLED FUNCTIONS ===")
            parts.append("No functions called (no mocking needed)")

        # Callers (for regression testing context)
        if context['callers']:
            parts.append("\n=== CALLER FUNCTIONS (Regression Testing Context) ===")
            for i, caller in enumerate(context['callers'][:5], 1):
                parts.append(f"{i}. {caller['signature']}")
        else:
            parts.append("\n=== CALLER FUNCTIONS ===")
            parts.append("No callers found (potential entry point or unused function)")

        # Similar functions (for test pattern reuse)
        if context['similar_functions']:
            parts.append("\n=== SIMILAR FUNCTIONS (Test Pattern Reference) ===")
            for i, similar in enumerate(context['similar_functions'][:3], 1):
                parts.append(f"{i}. {similar['signature']} (similarity: {similar.get('score', 0):.2f})")

        return "\n".join(parts)


# Example usage and testing
if __name__ == "__main__":
    agent = None
    try:
        agent = ContextFetcherAgent()

        # Test with a sample function
        test_signature = "void updatePose(Pose)"
        context = agent.fetch_context(test_signature)

        print("\n" + "="*60)
        print("FETCHED CONTEXT")
        print("="*60)
        print(json.dumps(context, indent=2, default=str))

        print("\n" + "="*60)
        print("FORMATTED CONTEXT FOR LLM")
        print("="*60)
        print(agent.format_context_for_llm(context))

    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        if agent:
            agent.close()

