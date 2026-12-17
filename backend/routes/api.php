<?php

use App\Http\Controllers\Api\AuthController;
use App\Http\Controllers\Api\ConsultaController;
use App\Http\Controllers\Api\SistemaController;
use Illuminate\Support\Facades\Route;

Route::post('/registro', [AuthController::class, 'registro'])->middleware('throttle:10,1');
Route::post('/login', [AuthController::class, 'login'])->middleware('throttle:10,1');

Route::middleware('auth:sanctum')->group(function () {
    Route::get('/yo', [AuthController::class, 'yo']);
    Route::post('/logout', [AuthController::class, 'logout']);

    Route::apiResource('sistemas', SistemaController::class)->parameters(['sistemas' => 'sistema']);
    Route::post('/sistemas/{sistema}/reindexar', [SistemaController::class, 'reindexar']);
    Route::get('/sistemas/{sistema}/archivo', [SistemaController::class, 'archivo']);
    Route::get('/sistemas/{sistema}/{recurso}', [SistemaController::class, 'recurso'])
        ->whereIn('recurso', ['documentos', 'codigo', 'arquitectura', 'discrepancias', 'sugerencias']);

    Route::get('/sistemas/{sistema}/consultas', [ConsultaController::class, 'index']);
    Route::post('/sistemas/{sistema}/consultas', [ConsultaController::class, 'store'])->middleware('throttle:30,1');
    Route::patch('/consultas/{consulta}', [ConsultaController::class, 'valorar']);
});
