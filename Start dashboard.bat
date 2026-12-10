@echo off
rem Opens the Polestar 4 Digital Twin dashboard in the web browser.
rem Needs Python 3.10 or newer. The first start installs the packages, later starts are fast.
cd /d "%~dp0"
python -c "import streamlit, plotly, pandas" 2>nul || python -m pip install -r requirements.txt
echo Starting the dashboard. Close this window to stop it.
python -m streamlit run dashboard/dashboard.py
pause
