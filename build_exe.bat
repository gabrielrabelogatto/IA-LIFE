@echo off
echo Compilando Raposa Virtual para .exe nativo com Nuitka...
python -m nuitka ^
    --standalone ^
    --onefile ^
    --windows-console-mode=disable ^
    --enable-plugin=tk-inter ^
    --output-filename=RaposaVirtual.exe ^
    main.py

echo.
echo Concluido! Se nao houve erros, o arquivo RaposaVirtual.exe foi gerado nesta pasta.
pause
