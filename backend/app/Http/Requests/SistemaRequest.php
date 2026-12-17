<?php

namespace App\Http\Requests;

use Illuminate\Foundation\Http\FormRequest;
use Illuminate\Validation\Rule;

class SistemaRequest extends FormRequest
{
    public function rules(): array
    {
        $parcial = $this->isMethod('PATCH') || $this->isMethod('PUT') ? 'sometimes' : 'required';

        return [
            'nombre' => [$parcial, 'string', 'max:150'],
            'identificador' => ['nullable', 'string', 'max:100'],
            'descripcion' => ['nullable', 'string', 'max:2000'],
            'version' => ['nullable', 'string', 'max:50'],
            'tecnologia' => ['nullable', 'string', 'max:100'],
            'responsable' => [$parcial, 'string', 'max:150'],
            'origen' => [$parcial, Rule::in(['git', 'local'])],
            'ubicacion' => [$parcial, 'string', 'max:500',
                Rule::when($this->input('origen') === 'git', ['regex:#^(https?://|git@|ssh://)\S+$#'])],
            'rama' => ['nullable', 'string', 'max:150', 'regex:#^[\w./-]+$#'],
            'ruta_docs' => ['nullable', 'string', 'max:500'],
            'lenguaje' => ['nullable', 'string', 'max:50'],
        ];
    }

    public function messages(): array
    {
        return [
            'ubicacion.regex' => 'La URL del repositorio debe iniciar con https://, git@ o ssh://',
        ];
    }
}
