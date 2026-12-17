<?php

namespace App\Http\Middleware;

use Closure;
use Illuminate\Http\Request;
use Symfony\Component\HttpFoundation\BinaryFileResponse;
use Symfony\Component\HttpFoundation\StreamedResponse;

/**
 * php artisan serve no manda Content-Length y cierra la conexión para marcar el final.
 * A través del túnel de VS Code (devtunnels) ese cierre no llega al navegador y la
 * petición se queda colgada. Con Content-Length el navegador sabe cuándo termina.
 */
class AgregarContentLength
{
    public function handle(Request $request, Closure $next)
    {
        $respuesta = $next($request);

        if (! $respuesta instanceof StreamedResponse && ! $respuesta instanceof BinaryFileResponse
            && ! $respuesta->headers->has('Content-Length')) {
            $respuesta->headers->set('Content-Length', (string) strlen((string) $respuesta->getContent()));
        }

        return $respuesta;
    }
}
