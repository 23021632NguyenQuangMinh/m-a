from multi_agent_orchestrator import MultiAgentOrchestrator

# Initialize
orchestrator = MultiAgentOrchestrator(model="deepseek")

# Generate test driver
result = orchestrator.generate(
    function_signature="void updatePose(Pose)",
    mode="unit"
)

print(result["test_driver"])
print(result["reasoning"])
print(result["mock_strategy"])

# Cleanup
orchestrator.close()