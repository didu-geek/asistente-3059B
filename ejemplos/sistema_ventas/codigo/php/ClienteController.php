<?php
require_once 'conexion.php';

/**
 * Alta y consulta de clientes desde el portal web.
 */
class ClienteController
{
    /**
     * Registra un cliente nuevo. El correo es obligatorio y debe ser válido.
     */
    public function registrar($nombre, $correo)
    {
        if (!filter_var($correo, FILTER_VALIDATE_EMAIL)) {
            throw new InvalidArgumentException('Correo inválido');
        }
        $pdo = Conexion::obtener();
        $sql = 'INSERT INTO clientes (nombre, correo) VALUES (?, ?)';
        $pdo->prepare($sql)->execute([$nombre, $correo]);
        return $pdo->lastInsertId();
    }

    /**
     * Busca clientes cuyo nombre contenga el texto indicado.
     */
    public function buscar($texto)
    {
        $pdo = Conexion::obtener();
        $stmt = $pdo->prepare('SELECT id, nombre, correo FROM clientes WHERE nombre LIKE ?');
        $stmt->execute(['%' . $texto . '%']);
        return $stmt->fetchAll(PDO::FETCH_ASSOC);
    }
}
