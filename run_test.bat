@echo off
REM Script to run updatePose test
REM Windows batch file

echo ================================================================================
echo AKAUTAUTO - Test Driver Generation for updatePose
echo ================================================================================
echo.

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found. Please install Python 3.11+
    exit /b 1
)

echo [OK] Python found
echo.

REM Change to test directory
cd /d "%~dp0"

REM Show menu
echo Select test option:
echo.
echo 1. Test with Neo4j (requires Neo4j running)
echo 2. Test DIRECT (no Neo4j needed) - RECOMMENDED
echo 3. Check environment
echo 4. Exit
echo.

set /p choice="Enter your choice (1-4): "

if "%choice%"=="1" goto test_neo4j
if "%choice%"=="2" goto test_direct
if "%choice%"=="3" goto check_env
if "%choice%"=="4" goto end

echo Invalid choice
goto end

:test_neo4j
echo.
echo ================================================================================
echo Running test with Neo4j...
echo ================================================================================
echo.
python test_updatePose.py
goto end

:test_direct
echo.
echo ================================================================================
echo Running DIRECT test (no Neo4j)...
echo ================================================================================
echo.
python test_updatePose_direct.py
goto end

:check_env
echo.
echo ================================================================================
echo Checking environment...
echo ================================================================================
echo.

echo [1] Python version:
python --version
echo.

echo [2] Checking .env file:
if exist .env (
    echo [OK] .env file found
    findstr /C:"DEEPSEEK_API_KEY" .env >nul 2>&1
    if errorlevel 1 (
        echo [WARNING] DEEPSEEK_API_KEY not found in .env
    ) else (
        echo [OK] DEEPSEEK_API_KEY found
    )
    
    findstr /C:"TESTDRIVER_MODEL" .env >nul 2>&1
    if errorlevel 1 (
        echo [WARNING] TESTDRIVER_MODEL not set
    ) else (
        echo [OK] TESTDRIVER_MODEL found
    )
) else (
    echo [ERROR] .env file not found
)
echo.

echo [3] Checking Python packages:
pip show langchain-openai >nul 2>&1
if errorlevel 1 (
    echo [WARNING] langchain-openai not installed
    echo Run: pip install -r requirements-working.txt
) else (
    echo [OK] langchain-openai installed
)

pip show python-dotenv >nul 2>&1
if errorlevel 1 (
    echo [WARNING] python-dotenv not installed
    echo Run: pip install -r requirements-working.txt
) else (
    echo [OK] python-dotenv installed
)
echo.

echo [4] Checking Neo4j (for option 1):
docker ps | findstr neo4j >nul 2>&1
if errorlevel 1 (
    echo [WARNING] Neo4j container not running
    echo Run: docker-compose up -d
) else (
    echo [OK] Neo4j container running
)
echo.

goto end

:end
echo.
echo ================================================================================
echo Done
echo ================================================================================
pause
