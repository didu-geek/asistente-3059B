<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('sistemas', function (Blueprint $table) {
            $table->id();
            $table->foreignId('user_id')->constrained()->cascadeOnDelete();
            $table->string('nombre');
            $table->string('identificador')->nullable();
            $table->text('descripcion')->nullable();
            $table->string('version')->nullable();
            $table->string('tecnologia')->nullable();
            $table->string('responsable');
            $table->enum('origen', ['git', 'local']);
            $table->string('ubicacion', 500);
            $table->string('rama')->nullable();
            $table->string('ruta_docs', 500)->nullable();
            $table->string('lenguaje')->nullable();
            $table->string('estado')->default('pendiente');
            $table->unsignedTinyInteger('progreso')->default(0);
            $table->text('mensaje')->nullable();
            $table->json('estadisticas')->nullable();
            $table->timestamp('indexado_en')->nullable();
            $table->timestamps();
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('sistemas');
    }
};
