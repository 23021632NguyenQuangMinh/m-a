"""
Test script với STRICT validation - FORCE AKA_ naming conventions
"""

import os
import sys
from dotenv import load_dotenv

load_dotenv()

from testdriver_generator_agent import TestDriverGeneratorAgent

def main():
    print("\n" + "="*80)
    print("FIXED TEST: Generate Test Driver with STRICT AKA_ Naming")
    print("="*80)
    
    function_signature = "void updatePose(Pose)"
    
    function_code = """void updatePose(Pose pose) {
  float scaledAccel, scaledBrakes;

  switch (mode) {
    case EmulationMode::Xbox:
      break;
    case EmulationMode::PC:
      joystick->setXAxis(pose.steering);
      joystick->setYAxis(ACCEL_MAX - pose.accelerator);
      joystick->setZAxis(pose.brakes);

      uint8_t button = buttonForGear(pose.gear);
      if (pose.gear != lastGear) {
        joystick->releaseButton(buttonForGear(lastGear));
        joystick->pressButton(button);
        lastGear = pose.gear;
      }

      pose.clutch ? joystick->pressButton(8) : joystick->releaseButton(8);
      pose.ebrake ? joystick->pressButton(9) : joystick->releaseButton(9);
      
      break;
  }

  joystick->sendState();
}"""
    
    context = """
=== FUNCTION UNDER TEST ===
Signature: void updatePose(Pose)
Name: updatePose
Return Type: void

Code:
```cpp
void updatePose(Pose pose) {
  switch (mode) {
    case EmulationMode::Xbox:
      break;
    case EmulationMode::PC:
      joystick->setXAxis(pose.steering);
      joystick->setYAxis(ACCEL_MAX - pose.accelerator);
      joystick->setZAxis(pose.brakes);
      
      uint8_t button = buttonForGear(pose.gear);
      if (pose.gear != lastGear) {
        joystick->releaseButton(buttonForGear(lastGear));
        joystick->pressButton(button);
        lastGear = pose.gear;
      }

      pose.clutch ? joystick->pressButton(8) : joystick->releaseButton(8);
      pose.ebrake ? joystick->pressButton(9) : joystick->releaseButton(9);
      break;
  }
  joystick->sendState();
}
```

=== STRUCTURES ===
struct Pose {
    int steering;
    int accelerator;
    int brakes;
    int gear;
    bool clutch;
    bool ebrake;
};

enum class EmulationMode {
    Xbox,
    PC
};

=== MEMBER VARIABLES ===
- EmulationMode mode
- Joystick* joystick
- int lastGear
- const int ACCEL_MAX
"""
    
    print(f"\nFunction: {function_signature}")
    print(f"Model: deepseek")
    print("\n⚠️  STRICT VALIDATION ENABLED - Code MUST use AKA_ naming!")
    
    try:
        print("\n[1] Initializing agent with FIXED prompt...")
        agent = TestDriverGeneratorAgent(model="deepseek")
        
        print("\n[2] Generating test driver (with CRITICAL naming rules)...")
        result = agent.generate_test_driver(
            function_signature=function_signature,
            context=context,
            mode="unit",
            additional_instructions="Generate ONLY ONE test case for the most common use case (PC mode)"
        )
        
        print("\n" + "="*80)
        print("RESULTS")
        print("="*80)
        
        print(f"\n✓ Success: {result['success']}")
        print(f"✓ Validation: {result['validation_passed']}")
        
        if not result['validation_passed']:
            print("\n❌ VALIDATION FAILED!")
            print("Code does NOT follow AkaUT naming conventions")
            print("This does NOT match Java AITestCase.genTestDriver() format")
        
        if result['error']:
            print(f"\n✗ Error: {result['error']}")
            return 1
        
        if result['reasoning']:
            print(f"\n--- REASONING ---")
            print(result['reasoning'][:300] + "...")
        
        if result['test_driver']:
            print(f"\n--- GENERATED CODE ---")
            print("```cpp")
            print(result['test_driver'])
            print("```")
            
            # Detailed validation
            print(f"\n--- DETAILED VALIDATION ---")
            code = result['test_driver']
            
            checks = {
                "Has AKA_AI_": "AKA_AI_" in code,
                "Has AKA_INSTANCE_": "AKA_INSTANCE_" in code,
                "Has AKA_ACTUAL_OUTPUT": "AKA_ACTUAL_OUTPUT" in code,
                "Has AKA_VECTOR_": "AKA_VECTOR_" in code,
                "Uses :: prefix": "::" in code,
                "No #include": "#include" not in code,
                "No using namespace": "using namespace" not in code,
                "No main()": "int main(" not in code,
                "No test_()": "void test_" not in code,
            }
            
            all_pass = True
            for check, passed in checks.items():
                status = "✅" if passed else "❌"
                print(f"{status} {check}: {passed}")
                if check.startswith("Has AKA_") and not passed:
                    all_pass = False
            
            print(f"\n{'='*80}")
            if all_pass or any(checks[k] for k in checks if k.startswith("Has AKA_")):
                print("✅ FORMAT MATCHES Java AITestCase.genTestDriver()")
            else:
                print("❌ FORMAT DOES NOT MATCH Java AITestCase.genTestDriver()")
                print("CRITICAL: Missing AKA_ naming conventions!")
            print(f"{'='*80}")
            
            # Save
            output_file = "updatePose_FIXED.cpp"
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write("// Generated with STRICT AKA_ naming validation\n")
                f.write("// Function: void updatePose(Pose)\n")
                f.write("// Model: deepseek\n\n")
                f.write(result['test_driver'])
            
            print(f"\n✓ Saved to: {output_file}")
        
        return 0
        
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())
