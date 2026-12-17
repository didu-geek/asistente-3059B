<?php
require_once 'conexion.php';

/**
 * Genera reportes de ventas para la gerencia.
 */
class ReporteVentas
{
    /**
     * Total vendido por día dentro de un rango de fechas.
     */
    public function ventasPorDia($desde, $hasta)
    {
        $pdo = Conexion::obtener();
        $sql = 'SELECT DATE(fecha) AS dia, SUM(total) AS total
                FROM ventas WHERE fecha BETWEEN ? AND ? GROUP BY DATE(fecha)';
        $stmt = $pdo->prepare($sql);
        $stmt->execute([$desde, $hasta]);
        return $stmt->fetchAll(PDO::FETCH_ASSOC);
    }

    /**
     * Los productos más vendidos, ordenados por cantidad.
     */
    public function productosMasVendidos($limite = 10)
    {
        $pdo = Conexion::obtener();
        $sql = 'SELECT p.nombre, SUM(d.cantidad) AS unidades
                FROM detalle_venta d JOIN productos p ON p.id = d.producto_id
                GROUP BY p.nombre ORDER BY unidades DESC LIMIT ' . intval($limite);
        return $pdo->query($sql)->fetchAll(PDO::FETCH_ASSOC);
    }

    /**
     * Exporta el reporte diario a un archivo CSV.
     */
    public function exportarCsv($filas, $ruta)
    {
        $f = fopen($ruta, 'w');
        foreach ($filas as $fila) {
            fputcsv($f, $fila);
        }
        fclose($f);
        return $ruta;
    }
}
