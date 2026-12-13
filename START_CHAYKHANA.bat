@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ============================================
echo   Запуск Чайханы "Пиала"
echo ============================================

if not exist ".venv\Scripts\python.exe" (
    echo [1/4] Создаю виртуальное окружение .venv...
    python -m venv .venv
    if errorlevel 1 (
        echo ОШИБКА: Python не найден. Установите Python 3.10+ с python.org
        pause
        exit /b 1
    )
    echo [2/4] Устанавливаю зависимости...
    .venv\Scripts\pip.exe install django djangorestframework django-allauth djangorestframework-simplejwt Pillow requests python-dotenv
) else (
    echo [1/4] Окружение .venv найдено.
)

echo [3/4] Применяю миграции и наполняю меню...
.venv\Scripts\python.exe manage.py makemigrations product users
.venv\Scripts\python.exe manage.py migrate
.venv\Scripts\python.exe manage.py seed_chaykhana

echo [4/4] Запускаю сервер на http://127.0.0.1:8000/
start "" http://127.0.0.1:8000/
.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
pause
