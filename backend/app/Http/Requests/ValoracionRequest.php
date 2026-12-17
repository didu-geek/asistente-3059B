<?php

namespace App\Http\Requests;

use Illuminate\Foundation\Http\FormRequest;
use Illuminate\Validation\Rule;

class ValoracionRequest extends FormRequest
{
    public function rules(): array
    {
        return [
            'valoracion' => ['required', Rule::in(['aceptada', 'corregida', 'marcada'])],
            'comentario' => ['nullable', 'string', 'max:2000', 'required_if:valoracion,corregida'],
        ];
    }

    public function messages(): array
    {
        return ['comentario.required_if' => 'Escribe la corrección de la respuesta.'];
    }
}
