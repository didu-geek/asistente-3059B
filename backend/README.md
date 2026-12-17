# Backend: API en Laravel 13 + Sanctum

API del asistente. Maneja usuarios, sistemas registrados, historial de consultas y validación humana,
y se comunica con el servicio de IA en Python.

```bat
composer install
copy .env.example .env
php artisan key:generate
php artisan migrate
php artisan serve --port 8000
php artisan test
```

Variables propias en `.env`: `IA_URL`, `IA_API_KEY` (la misma que en `ia-servicio/.env`), `IA_TIMEOUT`
y `FRONTEND_URL` (para CORS). Consulta el README principal para más detalles.
