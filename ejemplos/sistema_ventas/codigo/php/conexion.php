<?php
/**
 * Conexión a la base de datos MySQL mediante PDO.
 */
class Conexion
{
    private static $pdo = null;

    /**
     * Regresa una única instancia de PDO (patrón singleton).
     */
    public static function obtener()
    {
        if (self::$pdo === null) {
            self::$pdo = new PDO('mysql:host=localhost;dbname=ventas;charset=utf8', 'usuario', 'secreto');
            self::$pdo->setAttribute(PDO::ATTR_ERRMODE, PDO::ERRMODE_EXCEPTION);
        }
        return self::$pdo;
    }
}
