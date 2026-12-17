<?php

namespace App\Http\Controllers\Api;

use App\Http\Controllers\Controller;
use App\Http\Requests\PreguntaRequest;
use App\Http\Requests\ValoracionRequest;
use App\Models\Consulta;
use App\Models\Sistema;
use App\Services\IaServicio;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;

class ConsultaController extends Controller
{
    public function __construct(private IaServicio $ia) {}

    public function index(Request $request, Sistema $sistema): JsonResponse
    {
        abort_unless($sistema->user_id === $request->user()->id, 404);

        return response()->json(
            $sistema->consultas()->latest()->paginate($request->integer('por_pagina', 15))
        );
    }

    public function store(PreguntaRequest $request, Sistema $sistema): JsonResponse
    {
        abort_unless($sistema->user_id === $request->user()->id, 404);

        $respuesta = $this->ia->preguntar($sistema, $request->pregunta);
        $consulta = $sistema->consultas()->create([
            'user_id' => $request->user()->id,
            'pregunta' => $request->pregunta,
            'estado' => $respuesta['estado'] ?? 'ok',
            'respuesta' => $respuesta,
        ]);

        return response()->json($consulta, 201);
    }

    public function valorar(ValoracionRequest $request, Consulta $consulta): JsonResponse
    {
        abort_unless($consulta->sistema->user_id === $request->user()->id, 404);
        $consulta->update($request->validated());

        return response()->json($consulta);
    }
}
