"""
Test script để sinh test driver cho updatePose TRỰC TIẾP
(Không cần Neo4j - cung cấp context thủ công)
"""

import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Import agent
from testdriver_generator_agent import TestDriverGeneratorAgent

def main():
    print("\n" + "="*80)
    print("DIRECT TEST: Generate Test Driver for updatePose")
    print("(Without Neo4j - Manual Context)")
    print("="*80)
    
    # Function signature
    function_signature = "void updatePose(Pose)"
    
    # Function code
    function_code = """void updatePose(Pose pose) {
  float scaledAccel, scaledBrakes;

  switch (mode) {
    case EmulationMode::Xbox:
      break;
    case EmulationMode::PC:
      // steering, accelerator, and brakes
      joystick->setXAxis(pose.steering);
      joystick->setYAxis(ACCEL_MAX - pose.accelerator);
      joystick->setZAxis(pose.brakes);

      // gear
      uint8_t button = buttonForGear(pose.gear);
      if (pose.gear != lastGear) {
        joystick->releaseButton(buttonForGear(lastGear));
        // press and store new gear
        joystick->pressButton(button);
        lastGear = pose.gear;
      }

      // clutch
      pose.clutch ? joystick->pressButton(8) : joystick->releaseButton(8);

      // e-brake
      pose.ebrake ? joystick->pressButton(9) : joystick->releaseButton(9);
      
      break;
  }

  // update joystick state
  joystick->sendState();
}"""
    
    # Manual context (giả lập context từ Neo4j)
    context = """
=== FUNCTION UNDER TEST ===
Signature: void updatePose(Pose)
Name: updatePose
Return Type: void

Code:
```cpp
void updatePose(Pose pose) {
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
    bool upshift;
    bool downshift;
};

enum class EmulationMode {
    Xbox,
    PC
};

=== CALLED FUNCTIONS (Dependencies) ===
1. void Joystick::setXAxis(int value)
   - Sets the X-axis value for joystick

2. void Joystick::setYAxis(int value)
   - Sets the Y-axis value for joystick

3. void Joystick::setZAxis(int value)
   - Sets the Z-axis value for joystick

4. uint8_t buttonForGear(int gear)
   - Returns button number for given gear

5. void Joystick::releaseButton(uint8_t button)
   - Releases a joystick button

6. void Joystick::pressButton(uint8_t button)
   - Presses a joystick button

7. void Joystick::sendState()
   - Sends the current joystick state

=== MEMBER VARIABLES ===
- EmulationMode mode
- Joystick* joystick
- int lastGear
- const int ACCEL_MAX
"""
    
    print(f"\nFunction: {function_signature}")
    print(f"Model: {os.getenv('TESTDRIVER_MODEL', 'deepseek')}")
    
    try:
        # Initialize agent
        print("\n[1] Initializing Test Driver Generator Agent...")
        agent = TestDriverGeneratorAgent(model="deepseek")
        
        # Generate test driver
        print("\n[2] Generating test driver...")
        result = agent.generate_test_driver(
            function_signature=function_signature,
            context=context,
            mode="unit",
            additional_instructions=""
        )
        
        # Display results
        print("\n" + "="*80)
        print("GENERATION RESULTS")
        print("="*80)
        
        print(f"\n✓ Success: {result['success']}")
        print(f"✓ Validation passed: {result['validation_passed']}")
        
        if result['error']:
            print(f"\n✗ Error: {result['error']}")
            return 1
        
        # Display reasoning
        if result['reasoning']:
            print(f"\n--- STEP-BY-STEP REASONING ---")
            print(result['reasoning'])
        
        # Display mock strategy
        if result['mock_strategy']:
            print(f"\n--- MOCK STRATEGY ---")
            print(result['mock_strategy'])
        
        # Display generated test driver
        if result['test_driver']:
            print(f"\n--- GENERATED TEST DRIVER (Format giống Java AITestCase) ---")
            print("```cpp")
            print(result['test_driver'])
            print("```")
            
            # Check naming conventions
            print(f"\n--- VALIDATION CHECK ---")
            has_aka_instance = "AKA_INSTANCE_" in result['test_driver']
            has_aka_ai = "AKA_AI_" in result['test_driver']
            has_aka_actual = "AKA_ACTUAL_OUTPUT" in result['test_driver']
            
            print(f"✓ Uses AKA_INSTANCE_: {has_aka_instance}")
            print(f"✓ Uses AKA_AI_: {has_aka_ai}")
            print(f"✓ Uses AKA_ACTUAL_OUTPUT: {has_aka_actual}")
            print(f"✓ No #include: {'#include' not in result['test_driver']}")
            print(f"✓ No using namespace: {'using namespace' not in result['test_driver']}")
            print(f"✓ No main function: {'int main(' not in result['test_driver']}")
            
            # Save to file
            output_file = "updatePose_test_driver_direct.cpp"
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write("// Generated by Python Test Driver Generator Agent\n")
                f.write("// Function: void updatePose(Pose)\n")
                f.write("// Model: deepseek\n")
                f.write("// Format: Matching Java AITestCase.genTestDriver()\n\n")
                f.write(result['test_driver'])
            
            print(f"\n✓ Test driver saved to: {output_file}")
        
        print("\n" + "="*80)
        print("TEST COMPLETED SUCCESSFULLY")
        print("="*80)
        
        return 0
        
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())
