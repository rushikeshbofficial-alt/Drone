@echo off
cd /d "%~dp0"
set CUDA_VISIBLE_DEVICES=0
set PYBULLET_EGL=1
TITLE Autonomous Drone Navigation - PPO, XAI & SHR Shield v2
COLOR 0A
CLS

:: -----------------------------------------------------------------------------
:: Pre-Flight Environment Sanity Check
:: -----------------------------------------------------------------------------
where python >nul 2>&1
if %ERRORLEVEL% neq 0 (
    echo =========================================================================
    echo  [ERROR] Python executable not found in your system PATH!
    echo  Please ensure Python 3.10+ is installed and configured in system PATH.
    echo =========================================================================
    pause
    exit /b 1
)

:MENU
CLS
echo =========================================================================
echo  EXPLAINABLE AUTONOMOUS DRONE NAVIGATION - SHR SHIELD v2 SYSTEM LAUNCHER
echo =========================================================================
echo.
echo   [0] Expert Behavioral Cloning Pretraining (~5 min, writes best_model.pt)
echo   [1] PPO Fine-Tuning + Live Dashboard (500k steps, updates best_model.pt)
echo   [2] Evaluate Baseline + Live XAI Dashboard (Training Seeds, GUI)
echo   [3] Launch TensorBoard Monitor (http://localhost:6006)
echo   [4] Quick Headless Evaluation (500-step smoke test, no GUI)
echo   [5] Overnight Training Launcher - [EXPLICIT SHUTDOWN WARNING]
echo   [6] Exit Launcher
echo   [7] Evaluate with SHR Shield v2 - Oracle Mode, Live GUI
echo   [8] Evaluate Baseline Without Shield - Live GUI (Unshielded Comparison)
echo   [9] SHR Shield v2 Comparative Safety Benchmark (Ref Seeds, OFF vs ON)
echo  [10] Run SHR Shield Unit and Stress Tests (test_shield + stress tests)
echo  [11] Run System Regression Tests (PyBullet, spaces, accessors)
echo  [12] Run SHR Ablation Study (15 timeout layouts, ~5-10 min)
echo  [13] System Performance Profiling (Micro / Full pipeline benchmarks)
echo.
echo =========================================================================
set CHOICE=
set /p CHOICE="Select an option [0-13]: "

if "%CHOICE%"=="" goto MENU
if "%CHOICE%"=="0" goto PRETRAIN
if "%CHOICE%"=="1" goto TRAIN
if "%CHOICE%"=="2" goto EVAL_TRAIN
if "%CHOICE%"=="3" goto TENSORBOARD
if "%CHOICE%"=="4" goto DRYRUN
if "%CHOICE%"=="5" goto OVERNIGHT
if "%CHOICE%"=="6" goto END
if "%CHOICE%"=="7" goto SHIELD_V2_GUI
if "%CHOICE%"=="8" goto BASELINE_GUI
if "%CHOICE%"=="9" goto SHIELD_V2_BENCH
if "%CHOICE%"=="10" goto SHIELD_TESTS
if "%CHOICE%"=="11" goto SYSTEM_TESTS
if "%CHOICE%"=="12" goto ABLATION
if "%CHOICE%"=="13" goto PROFILE

echo.
echo [!] Invalid selection '%CHOICE%'! Please enter a number from 0 to 13.
pause
goto MENU

:: =============================================================================
:: [0] EXPERT BEHAVIORAL CLONING PRETRAINING
:: =============================================================================
:PRETRAIN
CLS
echo =========================================================================
echo  [0] EXPERT BEHAVIORAL CLONING PRETRAINING
echo =========================================================================
echo.
echo  [*] Script: pretrain_bc.py
echo  [*] Target Demo Steps: 80,000 across 300 demo episodes
echo  [*] Training: 60 BC epochs on artificial potential field demonstrations
echo.
echo  [WARNING] Pretraining generates a new model and WILL OVERWRITE 'best_model.pt'!
echo  Existing weights in 'best_model.pt' will be replaced.
echo  (Note: 'best_model_baseline.pt' remains safe as a protected backup).
echo.
set CONFIRM=
set /p CONFIRM="Are you sure you want to run pretraining? (type 'Y' to proceed): "
if /i not "%CONFIRM%"=="Y" (
    echo.
    echo [*] Pretraining cancelled by user. Returning to menu...
    pause
    goto MENU
)

if not exist "pretrain_bc.py" (
    echo.
    echo [ERROR] 'pretrain_bc.py' not found in current directory!
    pause
    goto MENU
)

echo.
echo [*] Starting Expert Behavioral Cloning Pretraining...
python pretrain_bc.py --n-demo-envs 300 --target-demo-steps 80000 --bc-epochs 60
if errorlevel 1 goto PRETRAIN_FAIL
echo.
echo [SUCCESS] Pretraining finished successfully. Model saved to 'best_model.pt'.
goto PRETRAIN_DONE
:PRETRAIN_FAIL
echo.
echo [FAILURE] Pretraining exited with an error.
:PRETRAIN_DONE
pause
goto MENU

:: =============================================================================
:: [1] PPO FINE-TUNING + LIVE DASHBOARD
:: =============================================================================
:TRAIN
CLS
echo =========================================================================
echo  [1] PPO FINE-TUNING + LIVE DASHBOARD
echo =========================================================================
echo.
echo  [*] Script: train.py
echo  [*] Total Timesteps : 500,000 steps (~15-30 mins depending on hardware)
echo  [*] Parallel Workers: 12 environments (SharedMemory IPC)
echo  [*] Batch Size      : 1024, Update Epochs: 10, Mixed Precision: BF16
echo  [*] Live Dashboard  : Enabled (OpenCV GUI window)
echo.
echo  [WARNING] PPO fine-tuning may update or overwrite 'best_model.pt'!
echo.
set CONFIRM=
set /p CONFIRM="Are you sure you want to start PPO training? (type 'Y' to proceed): "
if /i not "%CONFIRM%"=="Y" (
    echo.
    echo [*] Training cancelled by user. Returning to menu...
    pause
    goto MENU
)

if not exist "train.py" (
    echo.
    echo [ERROR] 'train.py' not found in current directory!
    pause
    goto MENU
)

echo.
echo [*] Starting High-Throughput Parallel PPO Training...
python train.py --total-timesteps 500000 --n-envs 12 --n-steps 512 --batch-size 1024 --update-epochs 10 --dashboard
if errorlevel 1 goto TRAIN_FAIL
echo.
echo [SUCCESS] PPO training completed successfully.
goto TRAIN_DONE
:TRAIN_FAIL
echo.
echo [FAILURE] PPO training exited with an error.
:TRAIN_DONE
pause
goto MENU

:: =============================================================================
:: [2] EVALUATE BASELINE + LIVE XAI DASHBOARD (TRAINING SEEDS)
:: =============================================================================
:EVAL_TRAIN
CLS
echo =========================================================================
echo  [2] EVALUATE BASELINE + LIVE XAI DASHBOARD (TRAINING SEEDS)
echo =========================================================================
echo.
echo  [*] Script    : evaluate_and_visualize.py
echo  [*] Checkpoint: best_model.pt
echo  [*] Eval Mode : 'training' seeds (same obstacle layouts seen during training)
echo  [*] Notice    : This tests memorization/fair baseline on known training layouts.
echo                  For unseen test environments, use Option 7 or Option 8.
echo  [*] Visual GUI: 3-Panel XAI Dashboard (FPV, Grad-CAM, Optical Flow + 3D Tactical)
echo.

if not exist "evaluate_and_visualize.py" (
    echo [ERROR] 'evaluate_and_visualize.py' not found in current directory!
    pause
    goto MENU
)

if not exist "best_model.pt" (
    echo [ERROR] Checkpoint 'best_model.pt' not found!
    echo         Run Option 0 (Pretraining) or copy a valid checkpoint first.
    pause
    goto MENU
)

echo [*] Launching Evaluation and Live XAI Dashboard...
python evaluate_and_visualize.py --checkpoint best_model.pt --eval-mode training --gui
if errorlevel 1 goto EVAL_TRAIN_FAIL
echo.
echo [SUCCESS] Evaluation completed successfully.
goto EVAL_TRAIN_DONE
:EVAL_TRAIN_FAIL
echo.
echo [FAILURE] Evaluation exited with an error.
:EVAL_TRAIN_DONE
pause
goto MENU

:: =============================================================================
:: [3] LAUNCH TENSORBOARD MONITOR
:: =============================================================================
:TENSORBOARD
CLS
echo =========================================================================
echo  [3] TENSORBOARD MONITOR
echo =========================================================================
echo.
echo  [*] Monitoring log directory: runs/
echo  [*] Web URL: http://localhost:6006
echo.

netstat -ano | findstr :6006 >nul 2>&1
if %ERRORLEVEL% equ 0 (
    echo [*] TensorBoard server is ALREADY running on port 6006.
    echo [*] Opening Web Browser to http://localhost:6006 ...
    start "" "http://localhost:6006"
    pause
    goto MENU
)

echo [*] Starting TensorBoard background process...
start "TensorBoard Web Monitor" cmd /c "python -m tensorboard.main --logdir runs"
echo [*] Waiting for server to initialize...
ping 127.0.0.1 -n 3 >nul
echo [*] Opening Web Browser to http://localhost:6006 ...
start "" "http://localhost:6006"
echo.
echo [*] TensorBoard running in a separate window. Main menu remains ready.
pause
goto MENU

:: =============================================================================
:: [4] QUICK HEADLESS EVALUATION (SMOKE TEST)
:: =============================================================================
:DRYRUN
CLS
echo =========================================================================
echo  [4] QUICK HEADLESS EVALUATION (SMOKE TEST)
echo =========================================================================
echo.
echo  [*] Script    : evaluate_and_visualize.py
echo  [*] Checkpoint: best_model.pt
echo  [*] Max Steps : 500 timesteps
echo  [*] Mode      : Headless (no GUI, runs fast in console)
echo.

if not exist "evaluate_and_visualize.py" (
    echo [ERROR] 'evaluate_and_visualize.py' not found in current directory!
    pause
    goto MENU
)

if not exist "best_model.pt" (
    echo [ERROR] Checkpoint 'best_model.pt' not found!
    pause
    goto MENU
)

echo [*] Running quick evaluation dry-run...
python evaluate_and_visualize.py --checkpoint best_model.pt --max-steps 500 --headless
if errorlevel 1 goto DRYRUN_FAIL
echo.
echo [SUCCESS] Quick headless test finished successfully.
goto DRYRUN_DONE
:DRYRUN_FAIL
echo.
echo [FAILURE] Quick headless test exited with an error.
:DRYRUN_DONE
pause
goto MENU

:: =============================================================================
:: [5] OVERNIGHT TRAINING LAUNCHER - [CRITICAL SHUTDOWN WARNING]
:: =============================================================================
:OVERNIGHT
CLS
echo =========================================================================
echo  [5] OVERNIGHT TRAINING LAUNCHER - [CRITICAL SHUTDOWN WARNING]
echo =========================================================================
echo.
echo  ============================== WARNING ==================================
echo  This workflow calls 'overnight_train.bat', which runs 4,000,000 steps
echo  (~4 hours) of PPO training and THEN FORCIBLY SHUTS DOWN YOUR COMPUTER:
echo.
echo       shutdown /s /f /t 60
echo.
echo  Any unsaved work in other applications WILL BE LOST upon shutdown!
echo  =========================================================================
echo.
set CONFIRM=
set /p CONFIRM="Type 'SHUTDOWN' (all uppercase) to confirm and launch: "
if not "%CONFIRM%"=="SHUTDOWN" (
    echo.
    echo [*] Confirmation did not match 'SHUTDOWN'.
    echo [*] Overnight training CANCELLED. Returning safely to main menu...
    pause
    goto MENU
)

if not exist "overnight_train.bat" (
    echo.
    echo [ERROR] 'overnight_train.bat' was not found in current directory!
    pause
    goto MENU
)

echo.
echo [*] Launching overnight_train.bat...
call overnight_train.bat
goto MENU

:: =============================================================================
:: [6] EXIT
:: =============================================================================
:END
echo.
echo Exiting Autonomous Drone Navigation System Launcher...
exit /b 0

:: =============================================================================
:: [7] EVALUATE WITH SHR SHIELD v2 (ORACLE MODE, LIVE GUI DASHBOARD)
:: =============================================================================
:SHIELD_V2_GUI
CLS
echo =========================================================================
echo  [7] EVALUATE WITH SHR SHIELD v2 (ORACLE MODE, LIVE GUI DASHBOARD)
echo =========================================================================
echo.
echo  [*] Checkpoint: best_model_baseline.pt
echo  [*] Eval Mode : UNSEEN reference environments (seeds 101, 202, 303, 404, 505)
echo  [*] Shield    : ON (Oracle mode, Shield version 2)
echo  [*] Privileged: Analytical raycasting + A* geometric planner escalation
echo  [*] GUI       : Real-Time 3-Panel XAI Dashboard with live shield state & HUD
echo.

if not exist "evaluate_and_visualize.py" (
    echo [ERROR] 'evaluate_and_visualize.py' not found in current directory!
    pause
    goto MENU
)

if not exist "best_model_baseline.pt" (
    echo [ERROR] Checkpoint 'best_model_baseline.pt' not found in current directory!
    pause
    goto MENU
)

echo [*] Launching Evaluation with SHR Safety Shield v2...
python evaluate_and_visualize.py --checkpoint best_model_baseline.pt --eval-mode unseen --gui --shield --shield-mode oracle --shield-version v2
if errorlevel 1 goto SHIELD_GUI_FAIL
echo.
echo [SUCCESS] Shield v2 GUI evaluation finished successfully.
goto SHIELD_GUI_DONE
:SHIELD_GUI_FAIL
echo.
echo [FAILURE] Shield v2 evaluation exited with an error.
:SHIELD_GUI_DONE
pause
goto MENU

:: =============================================================================
:: [8] EVALUATE BASELINE WITHOUT SHIELD (UNSHIELDED LIVE GUI COMPARISON)
:: =============================================================================
:BASELINE_GUI
CLS
echo =========================================================================
echo  [8] EVALUATE BASELINE WITHOUT SHIELD (UNSHIELDED LIVE GUI COMPARISON)
echo =========================================================================
echo.
echo  [*] Checkpoint: best_model_baseline.pt
echo  [*] Eval Mode : UNSEEN reference environments (seeds 101, 202, 303, 404, 505)
echo  [*] Shield    : OFF (Raw unshielded baseline policy)
echo  [*] Notice    : For direct side-by-side comparison with Option 7.
echo                  The baseline policy collides in ~72-80% of unseen layouts.
echo  [*] GUI       : Real-Time 3-Panel XAI Dashboard
echo.

if not exist "evaluate_and_visualize.py" (
    echo [ERROR] 'evaluate_and_visualize.py' not found in current directory!
    pause
    goto MENU
)

if not exist "best_model_baseline.pt" (
    echo [ERROR] Checkpoint 'best_model_baseline.pt' not found in current directory!
    pause
    goto MENU
)

echo [*] Launching Unshielded Baseline Evaluation...
python evaluate_and_visualize.py --checkpoint best_model_baseline.pt --eval-mode unseen --gui
if errorlevel 1 goto BASELINE_GUI_FAIL
echo.
echo [SUCCESS] Baseline unshielded evaluation finished successfully.
goto BASELINE_GUI_DONE
:BASELINE_GUI_FAIL
echo.
echo [FAILURE] Evaluation exited with an error.
:BASELINE_GUI_DONE
pause
goto MENU

:: =============================================================================
:: [9] SHR SHIELD v2 COMPARATIVE SAFETY BENCHMARK
:: =============================================================================
:SHIELD_V2_BENCH
CLS
echo =========================================================================
echo  [9] SHR SHIELD v2 COMPARATIVE SAFETY BENCHMARK
echo =========================================================================
echo.
echo  [*] Script    : eval_shield.py
echo  [*] Checkpoint: best_model_baseline.pt
echo  [*] Seeds     : Reference set [101, 202, 303, 404, 505]
echo  [*] Comparison: Sequential A/B (Baseline OFF vs Oracle v2 ON vs Camera v2 ON)
echo  [*] Duration  : ~1-2 minutes for all 15 episodes
echo  [*] Reports   : Auto-saved to reports/ (Markdown & JSON summaries)
echo.

if not exist "eval_shield.py" (
    echo [ERROR] 'eval_shield.py' not found in current directory!
    pause
    goto MENU
)

if not exist "best_model_baseline.pt" (
    echo [ERROR] Checkpoint 'best_model_baseline.pt' not found in current directory!
    pause
    goto MENU
)

echo [*] Running SHR Shield v2 Comparative Safety Benchmark...
python eval_shield.py --checkpoint best_model_baseline.pt --seeds reference --compare --shield-version v2
if errorlevel 1 goto BENCH_FAIL
echo.
echo [SUCCESS] Comparative safety benchmark completed successfully.
echo           Inspect generated summaries in reports/ directory.
goto BENCH_DONE
:BENCH_FAIL
echo.
echo [FAILURE] Benchmark exited with an error.
:BENCH_DONE
pause
goto MENU

:: =============================================================================
:: [10] RUN SHR SHIELD UNIT AND STRESS TEST SUITES
:: =============================================================================
:SHIELD_TESTS
CLS
echo =========================================================================
echo  [10] RUN SHR SHIELD UNIT AND STRESS TEST SUITES
echo =========================================================================
echo.
echo  This option runs three test suites sequentially:
echo    1. Unit & Integration Tests (test_shield.py via pytest)
echo    2. Adversarial Shield Fuzzing & Stress Tests (stress_test_shield.py)
echo    3. DAgger Distillation Pipeline Stress Tests (stress_test_dagger.py)
echo.
set CONFIRM=
set /p CONFIRM="Run SHR shield test suites now? (type 'Y' to proceed): "
if /i not "%CONFIRM%"=="Y" (
    echo.
    echo [*] Test run cancelled by user. Returning to menu...
    pause
    goto MENU
)

set SUITE1_STATUS=SKIPPED
set SUITE2_STATUS=SKIPPED
set SUITE3_STATUS=SKIPPED
set TOTAL_FAILS=0

echo.
echo -------------------------------------------------------------------------
echo [1/3] Running Unit & Integration Tests (test_shield.py)...
echo -------------------------------------------------------------------------
if not exist "test_shield.py" goto TEST1_MISSING
python -m pytest test_shield.py
if errorlevel 1 goto TEST1_FAIL
set SUITE1_STATUS=PASSED
goto TEST1_END
:TEST1_FAIL
set SUITE1_STATUS=FAILED
set /a TOTAL_FAILS+=1
goto TEST1_END
:TEST1_MISSING
echo [WARNING] 'test_shield.py' not found!
set SUITE1_STATUS=MISSING
set /a TOTAL_FAILS+=1
:TEST1_END

echo.
echo -------------------------------------------------------------------------
echo [2/3] Running Shield Stress Tests (stress_test_shield.py)...
echo -------------------------------------------------------------------------
if not exist "stress_test_shield.py" goto TEST2_MISSING
python stress_test_shield.py
if errorlevel 1 goto TEST2_FAIL
set SUITE2_STATUS=PASSED
goto TEST2_END
:TEST2_FAIL
set SUITE2_STATUS=FAILED
set /a TOTAL_FAILS+=1
goto TEST2_END
:TEST2_MISSING
echo [WARNING] 'stress_test_shield.py' not found!
set SUITE2_STATUS=MISSING
set /a TOTAL_FAILS+=1
:TEST2_END

echo.
echo -------------------------------------------------------------------------
echo [3/3] Running DAgger Distillation Stress Tests (stress_test_dagger.py)...
echo -------------------------------------------------------------------------
if not exist "stress_test_dagger.py" goto TEST3_MISSING
python stress_test_dagger.py
if errorlevel 1 goto TEST3_FAIL
set SUITE3_STATUS=PASSED
goto TEST3_END
:TEST3_FAIL
set SUITE3_STATUS=FAILED
set /a TOTAL_FAILS+=1
goto TEST3_END
:TEST3_MISSING
echo [WARNING] 'stress_test_dagger.py' not found!
set SUITE3_STATUS=MISSING
set /a TOTAL_FAILS+=1
:TEST3_END

echo.
echo =========================================================================
echo                  SHR SHIELD TEST SUITE SUMMARY
echo =========================================================================
echo  [1] test_shield.py (Unit/Integration)      : %SUITE1_STATUS%
echo  [2] stress_test_shield.py (Shield Fuzzing) : %SUITE2_STATUS%
echo  [3] stress_test_dagger.py (DAgger Fuzzing) : %SUITE3_STATUS%
echo -------------------------------------------------------------------------
if %TOTAL_FAILS% equ 0 (
    echo  OVERALL VERDICT: ALL TEST SUITES PASSED
) else (
    echo  OVERALL VERDICT: %TOTAL_FAILS% SUITE(S) FAILED OR MISSING
)
echo =========================================================================
pause
goto MENU

:: =============================================================================
:: [11] RUN SYSTEM REGRESSION TESTS
:: =============================================================================
:SYSTEM_TESTS
CLS
echo =========================================================================
echo  [11] RUN SYSTEM REGRESSION TESTS
echo =========================================================================
echo.
echo  This option runs system-level regression suites via pytest:
echo    1. Drone System Regression (test_drone_system.py)
echo       - PyBullet/synthetic kinematics, spaces, observation shapes, rewards
echo    2. Property Accessors Immutability (test_accessors.py)
echo       - Read-only defensive accessors and isolation
echo.
set CONFIRM=
set /p CONFIRM="Run system regression tests now? (type 'Y' to proceed): "
if /i not "%CONFIRM%"=="Y" (
    echo.
    echo [*] Test run cancelled by user. Returning to menu...
    pause
    goto MENU
)

set REG1_STATUS=SKIPPED
set REG2_STATUS=SKIPPED
set REG_FAILS=0

echo.
echo -------------------------------------------------------------------------
echo [1/2] Running Drone System Regression Tests (test_drone_system.py)...
echo -------------------------------------------------------------------------
if not exist "test_drone_system.py" goto REG1_MISSING
python -m pytest test_drone_system.py
if errorlevel 1 goto REG1_FAIL
set REG1_STATUS=PASSED
goto REG1_END
:REG1_FAIL
set REG1_STATUS=FAILED
set /a REG_FAILS+=1
goto REG1_END
:REG1_MISSING
echo [WARNING] 'test_drone_system.py' not found!
set REG1_STATUS=MISSING
set /a REG_FAILS+=1
:REG1_END

echo.
echo -------------------------------------------------------------------------
echo [2/2] Running Property Accessor Unit Tests (test_accessors.py)...
echo -------------------------------------------------------------------------
if not exist "test_accessors.py" goto REG2_MISSING
python -m pytest test_accessors.py
if errorlevel 1 goto REG2_FAIL
set REG2_STATUS=PASSED
goto REG2_END
:REG2_FAIL
set REG2_STATUS=FAILED
set /a REG_FAILS+=1
goto REG2_END
:REG2_MISSING
echo [WARNING] 'test_accessors.py' not found!
set REG2_STATUS=MISSING
set /a REG_FAILS+=1
:REG2_END

echo.
echo =========================================================================
echo                   SYSTEM REGRESSION TEST SUMMARY
echo =========================================================================
echo  [1] test_drone_system.py (Physics, IPC, Rewards) : %REG1_STATUS%
echo  [2] test_accessors.py    (Defensive Accessors)   : %REG2_STATUS%
echo -------------------------------------------------------------------------
if %REG_FAILS% equ 0 (
    echo  OVERALL VERDICT: ALL SYSTEM REGRESSION TESTS PASSED
) else (
    echo  OVERALL VERDICT: %REG_FAILS% TEST SUITE(S) FAILED OR MISSING
)
echo =========================================================================
pause
goto MENU

:: =============================================================================
:: [12] RUN SHR SHIELD TIMEOUT ABLATION STUDY
:: =============================================================================
:ABLATION
CLS
echo =========================================================================
echo  [12] RUN SHR SHIELD TIMEOUT ABLATION STUDY
echo =========================================================================
echo.
echo  [*] Script    : run_gate3_ablation.py
echo  [*] Scope     : Evaluates the 15 diagnostic timeout seeds (from 4000-4059)
echo                  across 11 individual and cumulative remediation configurations:
echo                  - Alone: anti_amnesia, forward_creep, guided_bypass,
echo                           goal_proximity, oracle_planner
echo                  - Cumulative: +anti_amnesia -> +forward_creep ->
echo                                +guided_bypass -> +goal_proximity -> Full v2
echo  [*] Checkpoint: best_model_baseline.pt
echo  [*] Reports   : Auto-saved to reports/gate3_ablation_results.json
echo.
echo  [WARNING] This study evaluates ~165 episodes under compute lock.
echo  Estimated runtime is approximately 5 to 10 minutes.
echo.
set CONFIRM=
set /p CONFIRM="Do you want to run the ablation study now? (type 'Y' to proceed): "
if /i not "%CONFIRM%"=="Y" (
    echo.
    echo [*] Ablation study cancelled by user. Returning to menu...
    pause
    goto MENU
)

if not exist "run_gate3_ablation.py" (
    echo.
    echo [ERROR] 'run_gate3_ablation.py' not found in current directory!
    pause
    goto MENU
)

if not exist "best_model_baseline.pt" (
    echo.
    echo [ERROR] Checkpoint 'best_model_baseline.pt' not found in current directory!
    pause
    goto MENU
)

echo.
echo [*] Starting SHR Shield Ablation Study...
python run_gate3_ablation.py
if errorlevel 1 goto ABLATION_FAIL
echo.
echo [SUCCESS] Ablation study completed successfully.
echo           Results saved to reports/gate3_ablation_results.json.
goto ABLATION_DONE
:ABLATION_FAIL
echo.
echo [FAILURE] Ablation study exited with an error.
:ABLATION_DONE
pause
goto MENU

:: =============================================================================
:: [13] SYSTEM PERFORMANCE PROFILING
:: =============================================================================
:PROFILE
CLS
echo =========================================================================
echo  [13] SYSTEM PERFORMANCE PROFILING
echo =========================================================================
echo.
echo  [*] Script: profile_perf.py
echo  [*] Output: perf_benchmark_results.json
echo.
echo  Select profiling mode:
echo    [1] Fast Micro-Benchmark   (--mode micro, ~30 sec, step-time breakdown)
echo    [2] GPU Training Profiling (--mode gpu,   ~1 min, forward/backward passes)
echo    [3] Full Profiling Suite   (--mode all,   ~3-5 min, scaling + IPC + all)
echo    [0] Cancel / Return to Menu
echo.
set PROF_MODE=
set /p PROF_MODE="Select profiling mode [0-3]: "

if "%PROF_MODE%"=="" goto MENU
if "%PROF_MODE%"=="0" goto MENU
if "%PROF_MODE%"=="1" goto PROF_MICRO
if "%PROF_MODE%"=="2" goto PROF_GPU
if "%PROF_MODE%"=="3" goto PROF_ALL

echo.
echo [!] Invalid selection '%PROF_MODE%'. Returning to menu...
pause
goto MENU

:PROF_MICRO
if not exist "profile_perf.py" (
    echo [ERROR] 'profile_perf.py' not found in current directory!
    pause
    goto MENU
)
echo.
echo [*] Running micro-benchmark profiling...
python profile_perf.py --mode micro
if errorlevel 1 goto PROF_FAIL
goto PROF_SUCCESS

:PROF_GPU
if not exist "profile_perf.py" (
    echo [ERROR] 'profile_perf.py' not found in current directory!
    pause
    goto MENU
)
echo.
echo [*] Running GPU passes profiling...
python profile_perf.py --mode gpu
if errorlevel 1 goto PROF_FAIL
goto PROF_SUCCESS

:PROF_ALL
if not exist "profile_perf.py" (
    echo [ERROR] 'profile_perf.py' not found in current directory!
    pause
    goto MENU
)
echo.
echo [WARNING] Full profiling consumes significant CPU, GPU, and RAM resources.
set CONFIRM_ALL=
set /p CONFIRM_ALL="Type 'Y' to confirm running full profiling: "
if /i not "%CONFIRM_ALL%"=="Y" (
    echo [*] Full profiling cancelled. Returning to menu...
    pause
    goto MENU
)
echo [*] Running complete profiling suite...
python profile_perf.py --mode all
if errorlevel 1 goto PROF_FAIL
goto PROF_SUCCESS

:PROF_SUCCESS
echo.
echo [SUCCESS] Performance profiling completed successfully.
echo           Results saved to perf_benchmark_results.json.
pause
goto MENU

:PROF_FAIL
echo.
echo [FAILURE] Profiling exited with an error.
pause
goto MENU
