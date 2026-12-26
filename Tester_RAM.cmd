@echo off
setlocal EnableExtensions DisableDelayedExpansion
cd /d "%~dp0" || goto error
if not exist "saam_ram_control\__manifest__.py" goto error
if not exist "compose.test.yaml" goto error
if not exist "saam_ram_control\security\ir.access.csv" goto error
if exist "saam_ram_control\security\ir.model.access.csv" goto mixed
echo SAAM RAM v4 - Odoo 20 - Test sur base temporaire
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
docker compose --ansi never -f compose.test.yaml -p "%PROJ%" up --abort-on-container-exit --exit-code-from test > "test_ram.log" 2>&1
set "result=%ERRORLEVEL%"
docker compose --ansi never -f compose.test.yaml -p "%PROJ%" down --volumes
if errorlevel 1 echo Nettoyage a verifier pour le projet temporaire %PROJ%.
if not "%result%"=="0" goto failed
powershell.exe -NoProfile -Command "$s=Get-Content -Raw -Encoding UTF8 -LiteralPath 'test_ram.log'; if($s -match '\b0 failed,\s+0 error\(s\) of ([7-9]|[1-9][0-9]+) tests\b' -and $s -match 'TestSaamRam.test_certificate_html' -and $s -match 'TestSaamRam.test_shortage_then_excess'){exit 0};exit 1"
if errorlevel 1 goto inspect
powershell.exe -NoProfile -Command "Select-String -Path 'test_ram.log' -Pattern 'TestSaamRam|0 failed,' -Encoding UTF8 | Select-Object -Last 7 | ForEach-Object { $_.Line }"
echo TEST RAM REUSSI. Voir README.md pour la suite.
pause
exit /b 0
:failed
echo ECHEC DU TEST - code %result%. Ne pas installer dans SAAM_corp.
goto diagnostic
:inspect
echo BILAN A VERIFIER. Le format ou le nombre de tests est inattendu.
:diagnostic
echo ===== DIAGNOSTIC RAM v4 =====
powershell.exe -NoProfile -NonInteractive -Command "$lines=@(Get-Content -LiteralPath 'test_ram.log' -Encoding UTF8); $pattern='Traceback|[a-zA-Z]+(?:Error|Exception):|\b(?:ERROR|CRITICAL|FATAL|FAIL)\b|while parsing|Error while validating|Invalid field|[0-9]+ failed,|unable to|cannot |failed to'; $hits=@($lines | Select-String -Pattern $pattern); $out=@(); if($hits.Count -gt 0){ $out+=@($hits | Select-Object -First 3 | ForEach-Object { $_.Line }); $out+=@($hits | Select-Object -Last 7 | ForEach-Object { $_.Line }); $pos=$hits[-1].LineNumber-1; $out+=$lines[([Math]::Max(0,$pos-2))..([Math]::Min($lines.Count-1,$pos+6))] } else { $out+=@($lines | Where-Object { $_ -notmatch 'db-1\s+\||Stopping|Stopped|exited with code|shutting down|shutdown|Closed [0-9]+ connections' } | Select-Object -Last 18) }; $out | Select-Object -Unique | ForEach-Object { $_.Replace($env:SAAM_TEST_PASSWORD,'[masque]') -replace '(?i)(password|passwd|token|secret)\s*[:=]\s*\S+','[masque]' }"
echo ===== FIN DU DIAGNOSTIC =====
echo Journal complet dans test_ram.log a cote du lanceur.
pause
exit /b 2
:mixed
echo Deux versions detectees. Extraire le nouveau ZIP dans un dossier vide.
pause
exit /b 1
:error
echo Verifier Docker Desktop local et le dossier extrait. Test non lance.
pause
exit /b 1
