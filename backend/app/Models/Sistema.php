<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Attributes\Fillable;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;
use Illuminate\Database\Eloquent\Relations\HasMany;

#[Fillable([
    'nombre', 'identificador', 'descripcion', 'version', 'tecnologia', 'responsable',
    'origen', 'ubicacion', 'rama', 'ruta_docs', 'lenguaje',
    'estado', 'progreso', 'mensaje', 'estadisticas', 'indexado_en',
])]
class Sistema extends Model
{
    protected $table = 'sistemas';

    protected function casts(): array
    {
        return [
            'estadisticas' => 'array',
            'progreso' => 'integer',
            'indexado_en' => 'datetime',
        ];
    }

    public function usuario(): BelongsTo
    {
        return $this->belongsTo(User::class, 'user_id');
    }

    public function consultas(): HasMany
    {
        return $this->hasMany(Consulta::class);
    }

    public function estaIndexando(): bool
    {
        return in_array($this->estado, ['pendiente', 'indexando'], true);
    }
}
