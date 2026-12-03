@echo off
chcp 65001 >nul
title Instalar destaque de sintaxe LC no VS Code
set DESTINO=%USERPROFILE%\.vscode\extensions\sungo.lc-linguagem-0.1.0
echo A copiar a extensao para:
echo   %DESTINO%
if exist "%DESTINO%" rmdir /s /q "%DESTINO%"
xcopy /e /i /y "%~dp0vscode-lc" "%DESTINO%" >nul
if errorlevel 1 goto erro
if not exist "%~dp0.vscode" mkdir "%~dp0.vscode"
copy /y "%~dp0tasks.json" "%~dp0.vscode\tasks.json" >nul
echo.
echo Feito. Fecha o VS Code por completo e abre-o outra vez.
echo Depois abre a pasta do projeto (File ^> Open Folder) e um ficheiro .lc.
echo.
pause
goto fim
:erro
echo Nao consegui copiar a extensao.
pause
:fim
