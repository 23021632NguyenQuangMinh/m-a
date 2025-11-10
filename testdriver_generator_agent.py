"""
Test Driver Generator Agent
============================
This agent is responsible for generating C++ test drivers using LLM.
It takes the enriched context and generates appropriate test code.
"""

import os
import json
from typing import Dict, Optional, List
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from dotenv import load_dotenv

load_dotenv()


class TestDriverGeneratorAgent:
    """
    Agent responsible for generating test drivers using LLM.

    This agent:
    1. Takes enriched context from ContextFetcherAgent
    2. Constructs appropriate prompts for test generation
    3. Calls LLM to generate test driver code
    4. Validates and formats the generated code
    """

    def __init__(self, model: str = None):
        """
        Initialize the Test Driver Generator Agent.

        Args:
            model: LLM model to use ('deepseek', 'gpt4o', 'gpt4o-mini')
                   If None, uses TESTDRIVER_MODEL from .env
        """
        self.model_name = model or os.getenv("TESTDRIVER_MODEL", "deepseek")
        self.llm = self._initialize_llm()
        
        # Default rules matching Java AITestCase.resetRules()
        self.additional_rules = [
            "Ensure that you have to initialize every variables inside the test driver.",
            "Ensure that you don't delete any pointer variables after use."
        ]
        
        print(f"✓ Test Driver Generator Agent initialized with model: {self.model_name}")

    def add_rule(self, rule: str):
        """Add a new rule to additional_rules (like Java's rules.add())"""
        if rule not in self.additional_rules:
            self.additional_rules.append(rule)
            print(f"✓ Added new rule: {rule}")
    
    def remove_rule(self, rule: str):
        """Remove a rule from additional_rules (like Java's rules.remove())"""
        if rule in self.additional_rules:
            self.additional_rules.remove(rule)
            print(f"✓ Removed rule: {rule}")
    
    def reset_rules(self):
        """Reset rules to default (like Java's resetRules())"""
        self.additional_rules = [
            "Ensure that you have to initialize every variables inside the test driver.",
            "Ensure that you don't delete any pointer variables after use."
        ]
        print("✓ Rules reset to default")

    def _initialize_llm(self) -> ChatOpenAI:
        """Initialize the LLM based on selected model"""
        if self.model_name == "deepseek":
            api_key = os.getenv("DEEPSEEK_API_KEY")
            if not api_key:
                raise ValueError("DEEPSEEK_API_KEY must be set in .env file")

            return ChatOpenAI(
                model="deepseek-chat",
                openai_api_key=api_key,
                openai_api_base="https://api.deepseek.com/v1",
                temperature=0.0
            )

        elif self.model_name in ["gpt4o", "gpt4o-mini"]:
            api_key = os.getenv("OPENAI_API_KEY")
            if not api_key:
                raise ValueError("OPENAI_API_KEY must be set in .env file")

            model_id = "gpt-4o" if self.model_name == "gpt4o" else "gpt-4o-mini"
            return ChatOpenAI(
                model=model_id,
                api_key=api_key,
                temperature=0.0
            )

        else:
            raise ValueError(f"Unsupported model: {self.model_name}")

    def generate_test_driver(
        self,
        function_signature: str,
        context: str,
        mode: str = "unit",
        additional_instructions: str = ""
    ) -> Dict[str, any]:
        """
        Generate test driver code for a function.

        Args:
            function_signature: The function signature to test
            context: Enriched context from ContextFetcherAgent
            mode: Generation mode ('unit', 'integration', 'coverage-optimized')
            additional_instructions: Extra instructions for the LLM

        Returns:
            Dictionary with:
                - success: bool
                - test_driver: str (generated code)
                - reasoning: str (LLM's reasoning)
                - mock_strategy: str (recommended mocking approach)
                - validation_passed: bool
                - error: str (if any)
        """
        print(f"\n{'='*60}")
        print(f"TEST DRIVER GENERATOR AGENT - Generating for: {function_signature}")
        print(f"Mode: {mode}")
        print(f"{'='*60}")

        result = {
            "success": False,
            "test_driver": "",
            "reasoning": "",
            "mock_strategy": "",
            "validation_passed": False,
            "error": None
        }

        try:
            # Build the system prompt
            system_prompt = self._build_system_prompt(mode)

            # Build the user prompt with context
            user_prompt = self._build_user_prompt(
                function_signature,
                context,
                mode,
                additional_instructions
            )

            # Call LLM
            print("⏳ Calling LLM...")
            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=user_prompt)
            ]

            response = self.llm.invoke(messages)
            response_content = response.content

            print("✓ LLM response received")

            # Parse the response
            parsed = self._parse_llm_response(response_content)

            result.update({
                "success": True,
                "test_driver": parsed["code"],
                "reasoning": parsed["reasoning"],
                "mock_strategy": parsed["mock_strategy"],
                "validation_passed": self._validate_code(parsed["code"])
            })

            print(f"✓ Test driver generated ({len(parsed['code'])} characters)")
            print(f"✓ Validation: {'PASSED' if result['validation_passed'] else 'FAILED'}")

        except Exception as e:
            result["error"] = str(e)
            print(f"✗ Error generating test driver: {e}")
            import traceback
            traceback.print_exc()

        print(f"{'='*60}\n")
        return result

    def _build_system_prompt(self, mode: str) -> str:
        """Build system prompt - exactly matching InitAITestDriver.java"""
        # Match Java's SystemMessage exactly
        return "You are a C++ unit testing expert specialized in test data generation."

    def _build_user_prompt(
        self,
        function_signature: str,
        context: str,
        mode: str,
        additional_instructions: str
    ) -> str:
        """Build user prompt - exactly matching InitAITestDriver.java UserMessage template"""

        # Extract function code from context
        function_code = "// Function code not available"
        if "Code:" in context and "```cpp" in context:
            start_idx = context.find("```cpp", context.find("Code:"))
            if start_idx != -1:
                end_idx = context.find("```", start_idx + 6)
                if end_idx != -1:
                    function_code = context[start_idx + 6:end_idx].strip()

        # Build instruction for path if mode is coverage-optimized
        instruction_for_path = ""
        if mode == "coverage-optimized":
            instruction_for_path = "7. Before generating the test driver, you have to explain detailedly, step-by-step, how will you choose test data, and what parts of the function will be executed. Focus on this step to ensure maximum coverage."

        # Build additional rules - matching Java's getAdditionalRules()
        additional_rules_text = ""
        for rule in self.additional_rules:
            additional_rules_text += f"- {rule}\n"
        
        # Add any extra instructions
        if additional_instructions:
            additional_rules_text += f"- {additional_instructions}\n"

        # Match Java's UserMessage template exactly
        prompt = f"""Generate C++ test input data and then invoke the method in the snippet for the following method that maximizes statement and branch coverage:
Method signature (may include namespace, class, struct, etc..):
{function_signature}


Focal method:
{function_code}

Context information:
{context}

Follow the detailed instructions step by step to generate (Chain-of-thought) the test driver for the above method.
1. Read and understand the method signature and the method implementation.
2. Identify the parameters of the method and their types.
3. Identify if the method are non-static member function, if yes, find the class/struct/namespace it belongs to.
4. Instantiate the object of the class/struct/namespace. Reason for initialization of object, based on context information. If there is no constructors, find a function in context block that is likely to return an object of that class.
5. Generate test input data for each parameter of the method to maximize statement and branch coverage.
6. Call the method with the generated test input data.
{instruction_for_path}

You have to follow these rules strictly:
- Do not include any custom headers.
- Do not mock any functions inside the code block. Just create objects and call the method.
- No assertions.
- When calling method under test, don't assign the return value to any variable. Just call the method.
- Do not use "using namespace" inside the answer.
- Generate the test driver's body content only.
{additional_rules_text}

CRITICAL NAMING CONVENTION RULES (MUST FOLLOW):
- ALL variable names MUST use AKA_ prefix
- For regular variables: type AKA_AI_variableName = value;
- For member function instances: ClassName* AKA_INSTANCE___ClassName = new ::ClassName(...);
- For constructor parameters: type AKA_INSTANCE___ClassName_paramName = value;
- For vectors: std::vector<Type> AKA_VECTOR_INIT_variableName;
- For return values: ReturnType AKA_ACTUAL_OUTPUT = functionCall(...);
- Use fully qualified names with :: prefix (::ClassName, ::EnumType::Value)
- Example: ::Pose AKA_AI_pose; NOT Pose pose;
- Example: ::EmulationMode AKA_AI_mode = ::EmulationMode::PC; NOT EmulationMode mode = EmulationMode::PC;

- The driver should be output inside an ANSWER block like this:
*Step by step reasoning like in instructed above*
ANSWER:
```cpp
// code here
```
For example, given the function signature add(int a, int b) and the implementation:
int add(int a, int b) {{
    return a + b;
}}
The test driver MUST be (with AKA_ naming):
```cpp
int AKA_AI_a = 5;
int AKA_AI_b = 10;
int AKA_ACTUAL_OUTPUT = add(AKA_AI_a, AKA_AI_b);
```

INCORRECT examples (DO NOT generate like this):
```cpp
// ❌ WRONG - No AKA_ prefix
int a = 5;
int b = 10;
int result = add(a, b);
```

The test driver should not have signature or main function. Example of incorrect output:
```cpp
int main() {{
    int a = 5;...
}}
```
Or
```cpp
void test_add() {{
    int a = 5;...
}}
```
Or
```cpp
#include "myheader.h" // Do not include any custom headers
#include <myheader.h> // Do not include any custom headers
int a = 5;...
```
are all incorrect.
"""
        return prompt

    def _parse_llm_response(self, response: str) -> Dict[str, str]:
        """
        Parse LLM response to extract reasoning, mock strategy, and code.

        Supports two formats:
        1. Template format (user-messages-test-driver-gen.txt):
           Step-by-step reasoning...
           ANSWER:
           ```cpp
           code
           ```

        2. Detailed format:
           REASONING:
           ...
           MOCK_STRATEGY:
           ...
           ANSWER:
           ```cpp
           code
           ```
        """
        result = {
            "reasoning": "",
            "mock_strategy": "",
            "code": ""
        }

        # Try detailed format first (REASONING/MOCK_STRATEGY/ANSWER)
        if "REASONING:" in response and "MOCK_STRATEGY:" in response:
            # Extract reasoning
            reasoning_start = response.index("REASONING:") + len("REASONING:")
            reasoning_end = response.index("MOCK_STRATEGY:")
            result["reasoning"] = response[reasoning_start:reasoning_end].strip()

            # Extract mock strategy
            mock_start = response.index("MOCK_STRATEGY:") + len("MOCK_STRATEGY:")
            mock_end = response.index("ANSWER:")
            result["mock_strategy"] = response[mock_start:mock_end].strip()

        # Template format - everything before ANSWER is reasoning
        elif "ANSWER:" in response:
            answer_idx = response.index("ANSWER:")
            # Everything before ANSWER is reasoning
            result["reasoning"] = response[:answer_idx].strip()
            # Extract key points for mock strategy from reasoning
            if "mock" in result["reasoning"].lower() or "dependency" in result["reasoning"].lower():
                # Try to extract mock-related sentences
                lines = result["reasoning"].split('.')
                mock_lines = [line for line in lines if 'mock' in line.lower() or 'dependency' in line.lower() or 'call' in line.lower()]
                result["mock_strategy"] = '. '.join(mock_lines).strip() if mock_lines else "No specific mocking strategy mentioned"
            else:
                result["mock_strategy"] = "No dependencies identified - direct function call"

        # Extract code from markdown block
        if "```cpp" in response:
            code_start = response.index("```cpp") + len("```cpp")
            code_end = response.index("```", code_start)
            result["code"] = response[code_start:code_end].strip()
        elif "```c++" in response:
            code_start = response.index("```c++") + len("```c++")
            code_end = response.index("```", code_start)
            result["code"] = response[code_start:code_end].strip()
        elif "```" in response and "ANSWER:" in response:
            # Generic code block after ANSWER
            answer_idx = response.index("ANSWER:")
            code_start = response.index("```", answer_idx) + 3
            # Skip language identifier if present
            first_newline = response.index("\n", code_start)
            code_start = first_newline + 1 if first_newline - code_start < 10 else code_start
            code_end = response.index("```", code_start)
            result["code"] = response[code_start:code_end].strip()
        else:
            # Fallback: try to find code after ANSWER:
            if "ANSWER:" in response:
                result["code"] = response[response.index("ANSWER:") + len("ANSWER:"):].strip()

        return result

    def _validate_code(self, code: str) -> bool:
        """
        Validate generated code against AkaUT requirements.

        Checks:
        - Not empty
        - No function signatures (void test_, int main, etc.)
        - No include statements
        - No using namespace
        - Uses AKA_AI_ or AKA_INSTANCE_ prefix for variables
        """
        if not code or len(code) < 10:
            print("  ⚠ Validation failed: Code is empty or too short")
            return False

        # Check for forbidden patterns
        forbidden_patterns = [
            ("int main(", "main function"),
            ("void test_", "test function signature"),
            ("void Test", "test function signature"),
            ("#include", "include directive"),
            ("using namespace", "using namespace directive")
        ]

        for pattern, description in forbidden_patterns:
            if pattern in code:
                print(f"  ⚠ Validation failed: Found forbidden {description}: '{pattern}'")
                return False

        # Check for AkaUT variable naming patterns (MUST exist - this is CRITICAL)
        akaut_patterns = ["AKA_AI_", "AKA_INSTANCE_", "AKA_ACTUAL_OUTPUT", "AKA_EXPECTED_OUTPUT", "AKA_VECTOR_"]
        has_akaut_naming = any(pattern in code for pattern in akaut_patterns)

        if not has_akaut_naming:
            print("  ✗ Validation FAILED: No AkaUT naming conventions found!")
            print("  Required: AKA_AI_, AKA_INSTANCE_, AKA_ACTUAL_OUTPUT, etc.")
            print("  This does NOT match Java AITestCase.genTestDriver() format!")
            return False

        # Check that code doesn't define function signatures
        lines = code.split('\n')
        for line in lines:
            stripped = line.strip()
            # Check for function-like patterns (type name(...) or void name(...))
            if stripped and not stripped.startswith('//') and '(' in stripped and ')' in stripped:
                # Check if it looks like a function definition (has return type and opening brace)
                if '{' in stripped and any(stripped.startswith(t) for t in ['void ', 'int ', 'bool ', 'float ', 'double ', 'char ']):
                    print(f"  ⚠ Validation failed: Found function definition: {stripped[:50]}")
                    return False

        return True


# Example usage and testing
if __name__ == "__main__":
    # Test the generator with sample context
    generator = TestDriverGeneratorAgent(model="deepseek")

    sample_context = """
=== FUNCTION UNDER TEST ===
Signature: void updatePose(Pose)
Name: updatePose
Return Type: void

Code:
```cpp
void updatePose(Pose pose) {
    joystick.setXAxis(pose.x);
    joystick.setYAxis(pose.y);
}
```

=== CALLED FUNCTIONS (Candidates for Mocking) ===
1. void Joystick::setXAxis(int)
   Code: void setXAxis(int value) { _xAxis = value; }
2. void Joystick::setYAxis(int)
   Code: void setYAxis(int value) { _yAxis = value; }

=== CALLER FUNCTIONS ===
No callers found
"""

    result = generator.generate_test_driver(
        function_signature="void updatePose(Pose)",
        context=sample_context,
        mode="unit"
    )

    print("\n" + "="*60)
    print("GENERATION RESULT")
    print("="*60)
    print(f"Success: {result['success']}")
    print(f"Validation: {result['validation_passed']}")
    print(f"\nReasoning:\n{result['reasoning']}")
    print(f"\nMock Strategy:\n{result['mock_strategy']}")
    print(f"\nGenerated Code:\n{result['test_driver']}")

    if result['error']:
        print(f"\nError: {result['error']}")

