@echo off
chcp 65001 >nul
title Demonstracao LC - Parte 2 - Engenharia Gramatical
cd /d "C:\Users\Vicente\Downloads\gramatical\projeto"
if errorlevel 1 goto sem_pasta
if not exist lc.py goto sem_pasta

:menu
cls
echo ============================================================
echo   LC - Parte 2: CFG, analises, transformacao, ferramenta
echo   Engenharia Gramatical - Sungo Vicente
echo ============================================================
echo.
echo   [1] Correr tudo no exemplo (verificar, custos, CFG, otimizar)
echo   [2] Erro semantico com linha (erro_semantico.lc)
echo   [3] Categoria que passa o limite (erro_limite.lc)
echo   [4] Otimizador: antes e depois (exemplo_otimizar.lc)
echo   [5] Codigo que nunca corre (CFG de exemplo_otimizar.lc)
echo   [6] Correr todos os 78 testes
echo   [7] Experiencia com 500 programas aleatorios
echo   [8] Abrir o exemplo no Bloco de Notas
echo   [S] Sair
echo.
choice /c 12345678S /n /m "Escolha uma opcao: "
if errorlevel 9 goto fim
if errorlevel 8 goto abrir
if errorlevel 7 goto experiencia
if errorlevel 6 goto testes
if errorlevel 5 goto morto
if errorlevel 4 goto otimizar
if errorlevel 3 goto limite
if errorlevel 2 goto semantico
if errorlevel 1 goto tudo
goto menu

:tudo
cls
echo --- python lc.py tudo exemplo.lc ---
echo.
python lc.py tudo exemplo.lc
goto volta

:semantico
cls
echo --- Programa com um erro: erro_semantico.lc ---
echo.
type erro_semantico.lc
echo.
echo --- python lc.py verificar erro_semantico.lc ---
python lc.py verificar erro_semantico.lc
echo.
echo O erro aponta para a linha 7 (o "se total > 3"), mesmo dentro da categoria.
goto volta

:limite
cls
echo --- Programa valido, mas a categoria passa o limite: erro_limite.lc ---
echo.
type erro_limite.lc
echo.
echo --- python lc.py diagnosticos erro_limite.lc ---
python lc.py diagnosticos erro_limite.lc
goto volta

:otimizar
cls
echo --- ANTES: exemplo_otimizar.lc ---
echo.
type exemplo_otimizar.lc
echo.
echo --- python lc.py otimizar exemplo_otimizar.lc ---
python lc.py otimizar exemplo_otimizar.lc
echo.
echo --- DEPOIS: exemplo_otimizar_otimizado.lc ---
echo.
type exemplo_otimizar_otimizado.lc
goto volta

:morto
cls
echo --- python lc.py cfg exemplo_otimizar.lc ---
echo.
python lc.py cfg exemplo_otimizar.lc
echo.
echo O desenho esta em exemplo_otimizar_cfg.md (diagrama Mermaid).
goto volta

:testes
cls
echo --- python lc.py testes ---
echo.
python lc.py testes
goto volta

:experiencia
cls
echo --- python experiencia.py 500 ---
echo.
python experiencia.py 500
goto volta

:abrir
start notepad exemplo.lc
goto menu

:volta
echo.
pause
goto menu

:sem_pasta
cls
echo Nao encontrei a pasta do projeto ou o ficheiro lc.py.
echo Confirma que a pasta e: C:\Users\Vicente\Downloads\gramatical\projeto
pause
goto fim

:fim
