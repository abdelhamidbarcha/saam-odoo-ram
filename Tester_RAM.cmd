@echo off
setlocal EnableExtensions DisableDelayedExpansion
cd /d "%~dp0" || goto error
if not exist "saam_ram_control\__manifest__.py" goto error
if not exist "compose.test.yaml" goto error
docker info >nul 2>&1
if errorlevel 1 goto error
powershell.exe -NoProfile -NonInteractive -Command "$uri=$env:DOCKER_HOST; if ($env:DOCKER_CONTEXT -or !$uri) { $uri = docker context inspect --format '{{.Endpoints.docker.Host}}'; if ($LASTEXITCODE -ne 0) {exit 1} }; if (([string]$uri).Trim() -notlike 'npipe://*') {exit 1}; exit 0"
if errorlevel 1 goto error
set "SAAM_TEST_PASSWORD="
for /f %%G in ('powershell.exe -NoProfile -Command "[guid]::NewGuid().ToString('N')"') do set "SAAM_TEST_PASSWORD=%%G"
if not defined SAAM_TEST_PASSWORD goto error
set "TEST_ID="
for /f %%G in ('powershell.exe -NoProfile -Command "[guid]::NewGuid().ToString('N')"') do set "TEST_ID=%%G"
if not defined TEST_ID goto error
set "PROJ=saam-ram-test-%TEST_ID%"
echo Test temporaire sur une base vierge. Votre base SAAM_corp reste intacte.
docker compose -f compose.test.yaml -p "%PROJ%" up --abort-on-container-exit --exit-code-from test > "test_ram.log" 2>&1
set "result=%ERRORLEVEL%"
docker compose -f compose.test.yaml -p "%PROJ%" down --volumes
if errorlevel 1 echo Nettoyage a verifier pour le projet temporaire %PROJ%.
powershell.exe -NoProfile -Command "Get-Content -LiteralPath 'test_ram.log' -Tail 24"
if not "%result%"=="0" goto error
powershell.exe -NoProfile -Command "$s=Get-Content -Raw -LiteralPath 'test_ram.log'; if($s -match '0 failed, 0 error\(s\) of ([5-9]|[1-9][0-9]+) tests' -and $s -match 'TestSaamRam'){exit 0};exit 1"
if errorlevel 1 goto inspect
echo TEST RAM REUSSI. Voir README.md pour copier le module dans le projet.
pause
exit /b 0
:inspect
echo Fin sans erreur Docker mais bilan des tests a verifier dans test_ram.log.
pause
exit /b 2
:error
echo Test non confirme. Verifier Docker Desktop, le dossier extrait et test_ram.log si present.
pause
exit /b 1
