"""
Multi-Agent Orchestrator
=========================
Coordinates the Context Fetcher Agent and Test Driver Generator Agent
to create intelligent test drivers with Neo4j enriched context.
"""

import os
import json
import time
from typing import Dict, Optional
from dotenv import load_dotenv

from context_fetcher_agent import ContextFetcherAgent
from testdriver_generator_agent import TestDriverGeneratorAgent

load_dotenv()


class MultiAgentOrchestrator:
    """
    Orchestrator that coordinates two specialized agents:
    1. ContextFetcherAgent - Fetches context from Neo4j
    2. TestDriverGeneratorAgent - Generates test drivers with LLM

    Workflow:
    Input: function_signature
    → ContextFetcherAgent checks Neo4j
    → If found: enrich context with callers, callees, similar functions
    → If not found: return error message
    → TestDriverGeneratorAgent uses context to generate test driver
    → Return complete result with metadata
    """

    def __init__(self, model: str = None):
        """
        Initialize the multi-agent system.

        Args:
            model: LLM model for test generation ('deepseek', 'gpt4o', 'gpt4o-mini')
        """
        print("\n" + "="*60)
        print("INITIALIZING MULTI-AGENT TEST DRIVER SYSTEM")
        print("="*60)

        self.context_agent = ContextFetcherAgent()
        self.generator_agent = TestDriverGeneratorAgent(model=model)

        print("✓ Multi-Agent System Ready")
        print("="*60 + "\n")

    def close(self):
        """Cleanup resources"""
        if self.context_agent:
            self.context_agent.close()
        print("✓ Multi-Agent System Shut Down")

    def generate(
        self,
        function_signature: str,
        mode: str = "unit",
        additional_instructions: str = ""
    ) -> Dict:
        """
        Main entry point: Generate test driver for a function.

        Args:
            function_signature: The function signature (e.g., "void updatePose(Pose)")
            mode: Generation mode ('unit', 'integration', 'coverage-optimized')
            additional_instructions: Extra instructions for test generation

        Returns:
            Complete result dictionary with:
                - success: bool
                - function_exists: bool
                - context: dict (from Neo4j)
                - test_driver: str (generated code)
                - reasoning: str
                - mock_strategy: str
                - metadata: dict (timing, complexity, etc.)
                - error: str (if any)
        """
        start_time = time.time()

        print("\n" + "="*70)
        print(f"MULTI-AGENT TEST DRIVER GENERATION")
        print(f"Function: {function_signature}")
        print(f"Mode: {mode}")
        print("="*70)

        result = {
            "success": False,
            "function_exists": False,
            "function_signature": function_signature,
            "context": None,
            "test_driver": "",
            "reasoning": "",
            "mock_strategy": "",
            "validation_passed": False,
            "metadata": {
                "mode": mode,
                "model": self.generator_agent.model_name,
                "generation_time": 0.0,
                "complexity_score": 0.0
            },
            "error": None,
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
        }

        try:
            # ============================================================
            # PHASE 1: CONTEXT FETCHING (ContextFetcherAgent)
            # ============================================================
            print("\n[PHASE 1] Context Fetching...")
            context_data = self.context_agent.fetch_context(function_signature)

            result["function_exists"] = context_data["exists"]
            result["context"] = context_data

            # Check if function was found
            if not context_data["exists"]:
                result["error"] = context_data.get("error", "Function not found in Neo4j")
                result["success"] = False
                print(f"\n✗ FAILED: {result['error']}")
                print("="*70 + "\n")
                return result

            print(f"✓ Context fetched successfully")
            print(f"  - Callers: {len(context_data['callers'])}")
            print(f"  - Callees: {len(context_data['callees'])}")
            print(f"  - Similar: {len(context_data['similar_functions'])}")

            # ============================================================
            # PHASE 2: CONTEXT FORMATTING
            # ============================================================
            print("\n[PHASE 2] Context Formatting...")
            formatted_context = self.context_agent.format_context_for_llm(context_data)
            print(f"✓ Context formatted ({len(formatted_context)} characters)")

            # ============================================================
            # PHASE 3: TEST DRIVER GENERATION (TestDriverGeneratorAgent)
            # ============================================================
            print("\n[PHASE 3] Test Driver Generation...")
            generation_result = self.generator_agent.generate_test_driver(
                function_signature=function_signature,
                context=formatted_context,
                mode=mode,
                additional_instructions=additional_instructions
            )

            # Merge generation results
            result.update({
                "success": generation_result["success"],
                "test_driver": generation_result["test_driver"],
                "reasoning": generation_result["reasoning"],
                "mock_strategy": generation_result["mock_strategy"],
                "validation_passed": generation_result["validation_passed"],
                "error": generation_result.get("error")
            })

            # ============================================================
            # PHASE 4: METADATA & COMPLEXITY ANALYSIS
            # ============================================================
            if result["success"]:
                result["metadata"]["complexity_score"] = self._calculate_complexity(
                    context_data,
                    generation_result["test_driver"]
                )

        except Exception as e:
            result["error"] = f"Orchestrator error: {str(e)}"
            result["success"] = False
            print(f"\n✗ ERROR: {e}")
            import traceback
            traceback.print_exc()

        finally:
            # Calculate total generation time
            result["metadata"]["generation_time"] = time.time() - start_time

        # ============================================================
        # FINAL SUMMARY
        # ============================================================
        print("\n" + "="*70)
        print("GENERATION COMPLETE")
        print("="*70)
        print(f"Status: {'✓ SUCCESS' if result['success'] else '✗ FAILED'}")
        print(f"Function Found: {'Yes' if result['function_exists'] else 'No'}")
        print(f"Test Driver Generated: {'Yes' if result['test_driver'] else 'No'}")
        print(f"Validation: {'PASSED' if result['validation_passed'] else 'FAILED'}")
        print(f"Generation Time: {result['metadata']['generation_time']:.2f}s")
        print(f"Complexity Score: {result['metadata']['complexity_score']:.2f}")
        if result['error']:
            print(f"Error: {result['error']}")
        print("="*70 + "\n")

        return result

    def _calculate_complexity(self, context_data: Dict, test_code: str) -> float:
        """
        Calculate a complexity score for the test based on:
        - Number of dependencies (callees)
        - Code length
        - Number of callers (impact)

        Returns a score from 0.0 to 10.0
        """
        score = 0.0

        # Factor 1: Dependencies (max 4.0 points)
        num_callees = len(context_data.get('callees', []))
        score += min(num_callees * 0.5, 4.0)

        # Factor 2: Code length (max 3.0 points)
        code_length = len(test_code)
        score += min(code_length / 200, 3.0)

        # Factor 3: Impact (callers) (max 3.0 points)
        num_callers = len(context_data.get('callers', []))
        score += min(num_callers * 0.3, 3.0)

        return round(score, 2)

    def batch_generate(
        self,
        function_signatures: list[str],
        mode: str = "unit"
    ) -> list[Dict]:
        """
        Generate test drivers for multiple functions.

        Args:
            function_signatures: List of function signatures
            mode: Generation mode

        Returns:
            List of generation results
        """
        results = []

        print(f"\n{'='*70}")
        print(f"BATCH GENERATION: {len(function_signatures)} functions")
        print(f"{'='*70}\n")

        for i, sig in enumerate(function_signatures, 1):
            print(f"\n[{i}/{len(function_signatures)}] Processing: {sig}")
            result = self.generate(sig, mode=mode)
            results.append(result)

        # Summary
        successful = sum(1 for r in results if r['success'])
        found = sum(1 for r in results if r['function_exists'])

        print(f"\n{'='*70}")
        print("BATCH GENERATION SUMMARY")
        print(f"{'='*70}")
        print(f"Total: {len(function_signatures)}")
        print(f"Found in Neo4j: {found}")
        print(f"Successfully Generated: {successful}")
        print(f"Failed: {len(function_signatures) - successful}")
        print(f"{'='*70}\n")

        return results


# Example usage and testing
if __name__ == "__main__":
    orchestrator = None

    try:
        # Initialize orchestrator
        orchestrator = MultiAgentOrchestrator(model="deepseek")

        # Test Case 1: Single function generation
        print("\n" + "="*70)
        print("TEST CASE 1: Single Function Generation")
        print("="*70)

        result = orchestrator.generate(
            function_signature="void updatePose(Pose)",
            mode="unit"
        )

        # Display results
        print("\n" + "="*70)
        print("DETAILED RESULT")
        print("="*70)
        print(json.dumps({
            "success": result["success"],
            "function_exists": result["function_exists"],
            "validation_passed": result["validation_passed"],
            "metadata": result["metadata"],
            "error": result["error"]
        }, indent=2))

        if result["test_driver"]:
            print("\n--- GENERATED TEST DRIVER ---")
            print(result["test_driver"])
            print("\n--- REASONING ---")
            print(result["reasoning"])
            print("\n--- MOCK STRATEGY ---")
            print(result["mock_strategy"])

        # Test Case 2: Function not in Neo4j
        print("\n\n" + "="*70)
        print("TEST CASE 2: Non-existent Function")
        print("="*70)

        result2 = orchestrator.generate(
            function_signature="void nonExistentFunction(int)",
            mode="unit"
        )

        print(json.dumps({
            "success": result2["success"],
            "function_exists": result2["function_exists"],
            "error": result2["error"]
        }, indent=2))

        # Test Case 3: Batch generation
        print("\n\n" + "="*70)
        print("TEST CASE 3: Batch Generation")
        print("="*70)

        batch_functions = [
            "void updatePose(Pose)",
            "void processTelemetry(std::string)",
            "void nonExistent()"
        ]

        batch_results = orchestrator.batch_generate(batch_functions, mode="unit")

        # Save results to file
        output_file = "test_generation_results.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(batch_results, f, indent=2, default=str)

        print(f"\n✓ Results saved to {output_file}")

    except Exception as e:
        print(f"\n✗ Error in main: {e}")
        import traceback
        traceback.print_exc()

    finally:
        if orchestrator:
            orchestrator.close()

