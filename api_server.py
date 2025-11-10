"""
Flask API Server for Multi-Agent Test Driver Generation
========================================================
This server provides REST API endpoints for the Java client to interact
with the multi-agent test driver generation system.
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import os
import json
import traceback
from dotenv import load_dotenv

from multi_agent_orchestrator import MultiAgentOrchestrator

load_dotenv()

app = Flask(__name__)
CORS(app)  # Enable CORS for Java client

# Global orchestrator instance
orchestrator = None


def get_orchestrator():
    """Get or create the orchestrator instance"""
    global orchestrator
    if orchestrator is None:
        model = os.getenv("TESTDRIVER_MODEL", "deepseek")
        orchestrator = MultiAgentOrchestrator(model=model)
    return orchestrator


@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    try:
        # Check if Neo4j is accessible
        orch = get_orchestrator()
        return jsonify({
            "status": "healthy",
            "model": orch.generator_agent.model_name,
            "neo4j_connected": True,
            "timestamp": orch.context_agent.driver is not None
        }), 200
    except Exception as e:
        return jsonify({
            "status": "unhealthy",
            "error": str(e)
        }), 503


@app.route('/generate', methods=['POST'])
def generate_test_driver():
    """
    Generate test driver for a function.

    Request JSON:
    {
        "function_signature": "void updatePose(Pose)",
        "function_code": "void updatePose(Pose p) { ... }",  // Optional
        "context": "...",  // Optional, will be enriched from Neo4j
        "mode": "unit"  // Optional: unit, integration, coverage-optimized
    }

    Response JSON:
    {
        "success": true/false,
        "function_exists": true/false,
        "test_driver": "generated code",
        "reasoning": "LLM reasoning",
        "mock_strategy": "mocking approach",
        "complexity_score": 5.2,
        "validation_passed": true/false,
        "generation_time": 3.45,
        "error": null,
        "timestamp": "2025-11-03 10:30:00"
    }
    """
    try:
        # Parse request
        data = request.get_json()

        if not data:
            return jsonify({
                "success": False,
                "error": "No JSON data provided"
            }), 400

        function_signature = data.get('function_signature')
        if not function_signature:
            return jsonify({
                "success": False,
                "error": "function_signature is required"
            }), 400

        mode = data.get('mode', 'unit')
        if mode not in ['unit', 'integration', 'coverage-optimized']:
            return jsonify({
                "success": False,
                "error": f"Invalid mode: {mode}. Must be unit, integration, or coverage-optimized"
            }), 400

        additional_instructions = data.get('additional_instructions', '')

        # Generate test driver
        orch = get_orchestrator()
        result = orch.generate(
            function_signature=function_signature,
            mode=mode,
            additional_instructions=additional_instructions
        )

        # Return result
        return jsonify(result), 200 if result['success'] else 500

    except Exception as e:
        print(f"Error in /generate endpoint: {e}")
        traceback.print_exc()
        return jsonify({
            "success": False,
            "error": str(e),
            "traceback": traceback.format_exc()
        }), 500


@app.route('/batch_generate', methods=['POST'])
def batch_generate_test_drivers():
    """
    Generate test drivers for multiple functions.

    Request JSON:
    {
        "function_signatures": ["void func1()", "int func2(int)"],
        "mode": "unit"
    }

    Response JSON:
    {
        "results": [...],
        "summary": {
            "total": 2,
            "successful": 1,
            "failed": 1
        }
    }
    """
    try:
        data = request.get_json()

        if not data:
            return jsonify({
                "success": False,
                "error": "No JSON data provided"
            }), 400

        function_signatures = data.get('function_signatures', [])
        if not function_signatures or not isinstance(function_signatures, list):
            return jsonify({
                "success": False,
                "error": "function_signatures must be a non-empty array"
            }), 400

        mode = data.get('mode', 'unit')

        # Generate test drivers
        orch = get_orchestrator()
        results = orch.batch_generate(function_signatures, mode=mode)

        # Calculate summary
        summary = {
            "total": len(results),
            "successful": sum(1 for r in results if r['success']),
            "failed": sum(1 for r in results if not r['success']),
            "found_in_neo4j": sum(1 for r in results if r['function_exists'])
        }

        return jsonify({
            "results": results,
            "summary": summary
        }), 200

    except Exception as e:
        print(f"Error in /batch_generate endpoint: {e}")
        traceback.print_exc()
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/check_function', methods=['POST'])
def check_function_exists():
    """
    Check if a function exists in Neo4j without generating test driver.

    Request JSON:
    {
        "function_signature": "void updatePose(Pose)"
    }

    Response JSON:
    {
        "exists": true/false,
        "context": {...},
        "error": null
    }
    """
    try:
        data = request.get_json()

        if not data:
            return jsonify({
                "exists": False,
                "error": "No JSON data provided"
            }), 400

        function_signature = data.get('function_signature')
        if not function_signature:
            return jsonify({
                "exists": False,
                "error": "function_signature is required"
            }), 400

        # Check function
        orch = get_orchestrator()
        context = orch.context_agent.fetch_context(function_signature)

        return jsonify({
            "exists": context["exists"],
            "context": context,
            "error": context.get("error")
        }), 200

    except Exception as e:
        print(f"Error in /check_function endpoint: {e}")
        traceback.print_exc()
        return jsonify({
            "exists": False,
            "error": str(e)
        }), 500


@app.route('/stats', methods=['GET'])
def get_stats():
    """
    Get statistics about the Neo4j database.

    Response JSON:
    {
        "total_functions": 123,
        "functions_with_embeddings": 100,
        "total_relationships": 456
    }
    """
    try:
        orch = get_orchestrator()

        with orch.context_agent.driver.session() as session:
            # Count total functions
            result = session.run("MATCH (f:Function) RETURN count(f) as count")
            total_functions = result.single()["count"]

            # Count functions with embeddings
            result = session.run("MATCH (f:Function) WHERE f.embedding IS NOT NULL RETURN count(f) as count")
            with_embeddings = result.single()["count"]

            # Count relationships
            result = session.run("MATCH ()-[r:CALLS]->() RETURN count(r) as count")
            total_calls = result.single()["count"]

        return jsonify({
            "total_functions": total_functions,
            "functions_with_embeddings": with_embeddings,
            "total_call_relationships": total_calls,
            "embedding_coverage": f"{(with_embeddings/total_functions*100):.1f}%" if total_functions > 0 else "0%"
        }), 200

    except Exception as e:
        print(f"Error in /stats endpoint: {e}")
        traceback.print_exc()
        return jsonify({
            "error": str(e)
        }), 500


@app.teardown_appcontext
def shutdown_orchestrator(exception=None):
    """Cleanup on shutdown"""
    global orchestrator
    if orchestrator is not None:
        orchestrator.close()
        orchestrator = None


if __name__ == '__main__':
    port = int(os.getenv('FLASK_PORT', 5000))
    debug = os.getenv('FLASK_DEBUG', 'false').lower() == 'true'

    print("\n" + "="*70)
    print("MULTI-AGENT TEST DRIVER GENERATION SERVER")
    print("="*70)
    print(f"Port: {port}")
    print(f"Debug: {debug}")
    print(f"Model: {os.getenv('TESTDRIVER_MODEL', 'deepseek')}")
    print(f"Neo4j: {os.getenv('NEO4J_URI', 'neo4j://localhost:7687')}")
    print("="*70)
    print("\nEndpoints:")
    print("  GET  /health           - Health check")
    print("  POST /generate         - Generate single test driver")
    print("  POST /batch_generate   - Generate multiple test drivers")
    print("  POST /check_function   - Check if function exists")
    print("  GET  /stats            - Get database statistics")
    print("="*70 + "\n")

    app.run(host='0.0.0.0', port=port, debug=debug)

