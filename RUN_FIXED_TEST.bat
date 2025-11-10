@echo off
REM Quick script to run FIXED test with strict AKA_ naming validation

echo ================================================================================
echo FIXED TEST - Strict AKA_ Naming Validation
echo ================================================================================
echo.

cd /d "%~dp0"

echo Running test with CRITICAL naming convention enforcement...
echo.

python test_updatePose_fixed.py

echo.
echo ================================================================================
echo.
echo Check the output above:
echo - Should have AKA_AI_ or AKA_INSTANCE_ prefix
echo - Should use :: for fully qualified names
echo - Validation should PASS
echo.
echo If validation FAILED, the code does NOT match Java format!
echo ================================================================================
echo.

pause
