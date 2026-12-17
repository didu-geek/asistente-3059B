@echo off
cd /d %~dp0backend
if not exist vendor call composer install
if not exist .env (
  copy .env.example .env
  php artisan key:generate
)
php artisan migrate
php artisan serve --port 8000
