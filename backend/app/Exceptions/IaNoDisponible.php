<?php

namespace App\Exceptions;

use Exception;
use Illuminate\Http\JsonResponse;

class IaNoDisponible extends Exception
{
    public function __construct(string $mensaje, private int $estado = 502)
    {
        parent::__construct($mensaje);
    }

    public function render(): JsonResponse
    {
        return response()->json(['message' => $this->getMessage()], $this->estado);
    }
}
