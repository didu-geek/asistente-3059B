<?php

namespace App\Services;

use App\Exceptions\IaNoDisponible;
use App\Models\Sistema;
use Illuminate\Http\Client\ConnectionException;
use Illuminate\Http\Client\PendingRequest;
use Illuminate\Support\Facades\Http;

/**
 * Cliente del servicio de IA en Python.
 */
class IaServicio
{
    private function http(): PendingRequest
    {
        return Http::baseUrl(config('services.ia.url'))
            ->withHeaders(['X-Api-Key' => (string) config('services.ia.key')])
            ->timeout((int) config('services.ia.timeout'))
            ->acceptJson();
    }

    private function enviar(string $metodo, string $ruta, array $datos = []): array
    {
        try {
            $respuesta = $this->http()->send($metodo, $ruta, $metodo === 'GET' ? ['query' => $datos] : ['json' => $datos]);
        } catch (ConnectionException) {
            throw new IaNoDisponible('No se pudo conectar con el servicio de IA. Revisa que esté en ejecución.');
        }

        if ($respuesta->failed()) {
            $detalle = $respuesta->json('detail');
            $mensaje = is_string($detalle) ? $detalle : 'El servicio de IA respondió con un error.';
            $estado = $respuesta->status();

            // Un 401 o 403 del servicio de IA es por la clave compartida, no por la sesión del usuario.
            // Si se reenvía tal cual, el frontend lo toma como sesión vencida y manda al login.
            if (in_array($estado, [401, 403])) {
                $mensaje = 'El servicio de IA rechazó la clave. Revisa que IA_API_KEY sea igual en backend/.env y en ia-servicio/.env.';
                $estado = 502;
            }

            throw new IaNoDisponible($mensaje, $estado >= 500 ? 502 : $estado);
        }

        return $respuesta->json() ?? [];
    }

    public function indexar(Sistema $sistema): array
    {
        return $this->enviar('POST', "/sistemas/{$sistema->id}/indexar", [
            'origen' => $sistema->origen,
            'ubicacion' => $sistema->ubicacion,
            'rama' => $sistema->rama,
            'ruta_docs' => $sistema->ruta_docs,
        ]);
    }

    public function estado(Sistema $sistema): array
    {
        return $this->enviar('GET', "/sistemas/{$sistema->id}/estado");
    }

    public function eliminar(Sistema $sistema): void
    {
        $this->enviar('DELETE', "/sistemas/{$sistema->id}");
    }

    public function preguntar(Sistema $sistema, string $pregunta): array
    {
        return $this->enviar('POST', "/sistemas/{$sistema->id}/preguntar", ['pregunta' => $pregunta]);
    }

    public function consultar(Sistema $sistema, string $recurso, array $parametros = []): array
    {
        return $this->enviar('GET', "/sistemas/{$sistema->id}/{$recurso}", $parametros);
    }

    /**
     * Copia el estado de indexación del servicio de IA al registro del sistema.
     */
    public function sincronizar(Sistema $sistema): Sistema
    {
        $datos = $this->estado($sistema);
        $sistema->fill([
            'estado' => $datos['estado'],
            'progreso' => $datos['progreso'],
            'mensaje' => $datos['mensaje'],
            'estadisticas' => $datos['estadisticas'] ?: $sistema->estadisticas,
        ]);
        if ($datos['estado'] === 'listo' && $sistema->isDirty('estado')) {
            $sistema->indexado_en = now();
        }
        $sistema->save();

        return $sistema;
    }
}
