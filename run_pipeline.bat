@echo off
color 0A
title Company Data Processing Pipeline
echo.
echo ================================================================================
echo                   COMPANY DATA PROCESSING PIPELINE
echo ================================================================================
echo.
echo Running Main Bot...
python new.py
if %errorlevel% neq 0 (
    echo ERROR: Main Bot failed!
    pause
    exit /b 1
)
echo.
echo Main Bot completed!
echo.
echo Running Error Handling Bot...
python "error handling bot.py"
if %errorlevel% neq 0 (
    echo ERROR: Error Handling Bot failed!
    pause
    exit /b 1
)
echo.
echo Error Handling Bot completed!
echo.
echo Running Contact Scraping Bot...
cd bot
python main.py
set scraper_error=%errorlevel%
cd ..
if %scraper_error% neq 0 (
    echo ERROR: Contact Scraping Bot failed!
    pause
    exit /b 1
)
echo.
echo ================================================================================
echo          ALL DONE! Check migit_final_cleaned.xlsx + scraped contacts
echo ================================================================================
echo.
pause