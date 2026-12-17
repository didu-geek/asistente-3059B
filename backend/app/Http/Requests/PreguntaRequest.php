<?php

namespace App\Http\Requests;

use Illuminate\Foundation\Http\FormRequest;

class PreguntaRequest extends FormRequest
{
    public function rules(): array
    {
        return ['pregunta' => ['required', 'string', 'max:1000']];
    }

    public function messages(): array
    {
        return ['pregunta.required' => 'Escribe una pregunta o elige una de las sugeridas.'];
    }
}
