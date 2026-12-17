<?php

namespace App\Http\Controllers\Api;

use App\Http\Controllers\Controller;
use App\Http\Requests\SistemaRequest;
use App\Models\Sistema;
use App\Services\IaServicio;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\DB;

class SistemaController extends Controller
{
    public function __construct(private IaServicio $ia) {}

    private function autorizar(Request $request, Sistema $sistema): void
    {
        abort_unless($sistema->user_id === $request->user()->id, 404);
    }

    public function index(Request $request): JsonResponse
    {
        return response()->json($request->user()->sistemas()->latest()->get());
    }

    public function store(SistemaRequest $request): JsonResponse
    {
        // Si el servicio de IA falla no se queda guardado el sistema
        $sistema = DB::transaction(function () use ($request) {
            $sistema = $request->user()->sistemas()->create($request->validated() + ['estado' => 'pendiente']);
            $this->ia->indexar($sistema);

            return $sistema;
        });

        return response()->json($sistema->refresh(), 201);
    }

    public function show(Request $request, Sistema $sistema): JsonResponse
    {
        $this->autorizar($request, $sistema);
        if ($sistema->estaIndexando()) {
            $this->ia->sincronizar($sistema);
        }

        return response()->json($sistema);
    }

    public function update(SistemaRequest $request, Sistema $sistema): JsonResponse
    {
        $this->autorizar($request, $sistema);
        $sistema->update($request->validated());

        return response()->json($sistema);
    }

    public function destroy(Request $request, Sistema $sistema): JsonResponse
    {
        $this->autorizar($request, $sistema);
        $this->ia->eliminar($sistema);
        $sistema->delete();

        return response()->json(['message' => 'Sistema eliminado']);
    }

    public function reindexar(Request $request, Sistema $sistema): JsonResponse
    {
        $this->autorizar($request, $sistema);
        $this->ia->indexar($sistema);
        $sistema->update(['estado' => 'pendiente', 'progreso' => 0, 'mensaje' => null]);

        return response()->json($sistema);
    }

    // documentos, codigo, arquitectura, discrepancias y sugerencias se piden tal cual al servicio de IA
    public function recurso(Request $request, Sistema $sistema, string $recurso): JsonResponse
    {
        $this->autorizar($request, $sistema);

        return response()->json($this->ia->consultar($sistema, $recurso));
    }

    public function archivo(Request $request, Sistema $sistema): JsonResponse
    {
        $this->autorizar($request, $sistema);
        $request->validate(['ruta' => ['required', 'string', 'max:500']]);

        return response()->json($this->ia->consultar($sistema, 'archivo', ['ruta' => $request->ruta]));
    }
}
