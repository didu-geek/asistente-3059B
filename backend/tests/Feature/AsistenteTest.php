<?php

namespace Tests\Feature;

use App\Models\Sistema;
use App\Models\User;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Support\Facades\Http;
use Laravel\Sanctum\Sanctum;
use Tests\TestCase;

class AsistenteTest extends TestCase
{
    use RefreshDatabase;

    private function datosSistema(array $cambios = []): array
    {
        return array_merge([
            'nombre' => 'Sistema de Ventas',
            'responsable' => 'Equipo 3059B',
            'origen' => 'git',
            'ubicacion' => 'https://github.com/ejemplo/ventas.git',
            'rama' => 'main',
        ], $cambios);
    }

    public function test_registro_y_login_regresan_token(): void
    {
        $this->postJson('/api/registro', [
            'name' => 'Dulce', 'email' => 'dulce@ejemplo.com',
            'password' => 'secreto123', 'password_confirmation' => 'secreto123',
        ])->assertCreated()->assertJsonStructure(['token', 'usuario']);

        $this->postJson('/api/login', ['email' => 'dulce@ejemplo.com', 'password' => 'secreto123'])
            ->assertOk()->assertJsonStructure(['token']);

        $this->postJson('/api/login', ['email' => 'dulce@ejemplo.com', 'password' => 'otra'])
            ->assertUnprocessable();
    }

    public function test_rutas_protegidas_sin_token(): void
    {
        $this->getJson('/api/sistemas')->assertUnauthorized();
    }

    public function test_crear_sistema_manda_a_indexar(): void
    {
        Http::fake(['*/sistemas/*/indexar' => Http::response(['estado' => 'pendiente'], 202)]);
        Sanctum::actingAs(User::factory()->create());

        $this->postJson('/api/sistemas', $this->datosSistema())
            ->assertCreated()->assertJsonPath('estado', 'pendiente');

        Http::assertSent(fn ($r) => str_ends_with($r->url(), '/indexar') && $r['origen'] === 'git');
    }

    public function test_valida_url_del_repositorio(): void
    {
        Sanctum::actingAs(User::factory()->create());

        $this->postJson('/api/sistemas', $this->datosSistema(['ubicacion' => 'ftp://algo']))
            ->assertUnprocessable()->assertJsonValidationErrors('ubicacion');
    }

    public function test_show_sincroniza_estado_de_indexacion(): void
    {
        Http::fake([
            '*/indexar' => Http::response([], 202),
            '*/estado' => Http::response([
                'estado' => 'listo', 'progreso' => 100, 'mensaje' => null, 'estadisticas' => ['clases' => 9],
            ]),
        ]);
        Sanctum::actingAs(User::factory()->create());
        $id = $this->postJson('/api/sistemas', $this->datosSistema())->json('id');

        $this->getJson("/api/sistemas/{$id}")
            ->assertOk()->assertJsonPath('estado', 'listo')->assertJsonPath('estadisticas.clases', 9);
        $this->assertNotNull(Sistema::find($id)->indexado_en);
    }

    public function test_pregunta_se_guarda_y_se_puede_valorar(): void
    {
        Http::fake([
            '*/indexar' => Http::response([], 202),
            '*/preguntar' => Http::response(['estado' => 'ok', 'resumen' => 'Se calcula en CalculadoraDescuentos', 'fuentes' => []]),
        ]);
        Sanctum::actingAs(User::factory()->create());
        $id = $this->postJson('/api/sistemas', $this->datosSistema())->json('id');

        $consulta = $this->postJson("/api/sistemas/{$id}/consultas", ['pregunta' => '¿Dónde se calcula el descuento?'])
            ->assertCreated()->assertJsonPath('respuesta.estado', 'ok')->json('id');

        $this->patchJson("/api/consultas/{$consulta}", ['valoracion' => 'corregida'])
            ->assertUnprocessable();
        $this->patchJson("/api/consultas/{$consulta}", ['valoracion' => 'corregida', 'comentario' => 'Es en ServicioVentas'])
            ->assertOk()->assertJsonPath('valoracion', 'corregida');

        $this->getJson("/api/sistemas/{$id}/consultas")->assertOk()->assertJsonPath('total', 1);
    }

    public function test_pregunta_vacia_no_llega_al_servicio(): void
    {
        Http::fake(['*' => Http::response([], 202)]);
        Sanctum::actingAs(User::factory()->create());
        $id = $this->postJson('/api/sistemas', $this->datosSistema())->json('id');

        $this->postJson("/api/sistemas/{$id}/consultas", ['pregunta' => ''])
            ->assertUnprocessable()->assertJsonValidationErrors('pregunta');
        Http::assertNotSent(fn ($r) => str_ends_with($r->url(), '/preguntar'));
    }

    public function test_no_se_ve_el_sistema_de_otro_usuario(): void
    {
        Http::fake(['*' => Http::response([], 202)]);
        Sanctum::actingAs(User::factory()->create());
        $id = $this->postJson('/api/sistemas', $this->datosSistema())->json('id');

        Sanctum::actingAs(User::factory()->create());
        $this->getJson("/api/sistemas/{$id}")->assertNotFound();
    }

    public function test_servicio_de_ia_caido_regresa_502(): void
    {
        Http::fake(fn () => throw new \Illuminate\Http\Client\ConnectionException('sin conexión'));
        Sanctum::actingAs(User::factory()->create());

        $this->postJson('/api/sistemas', $this->datosSistema())
            ->assertStatus(502)->assertJsonPath('message', fn ($m) => str_contains($m, 'servicio de IA'));
    }
}
