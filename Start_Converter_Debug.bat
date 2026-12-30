@echo off
setlocal
cd /d "%~dp0"
echo Approximately Up Converter 1.7.1 - diagnostic launcher
echo.
where py >nul 2>nul
if not errorlevel 1 (
    py -3 "%~dp0converter_STL_to_Blueprint.pyw"
) else (
    where python >nul 2>nul
    if errorlevel 1 (
        echo Python 3 was not found. Install Python 3.11 or newer (64-bit), including Tcl/Tk.
        pause
        exit /b 1
    )
    python "%~dp0converter_STL_to_Blueprint.pyw"
)
set APP_EXIT=%ERRORLEVEL%
if not "%APP_EXIT%"=="0" (
    echo.
    echo The converter exited with code %APP_EXIT%.
    echo Check converter_data\logs\launch_error.log and startup.log.
    pause
)
exit /b %APP_EXIT%
