using System;
using System.Collections.Generic;
using System.Linq;

namespace SistemaVentas.Modelos
{
    /// <summary>
    /// Una línea de detalle de la venta: producto, cantidad y precio unitario.
    /// </summary>
    public class DetalleVenta
    {
        public Producto Producto { get; set; }
        public int Cantidad { get; set; }
        public decimal PrecioUnitario { get; set; }

        public decimal Subtotal()
        {
            return Cantidad * PrecioUnitario;
        }
    }

    /// <summary>
    /// Venta registrada a un cliente con sus líneas de detalle.
    /// </summary>
    public class Venta
    {
        public int Id { get; set; }
        public DateTime Fecha { get; set; }
        public string Cliente { get; set; }
        public List<DetalleVenta> Detalles { get; set; } = new List<DetalleVenta>();

        /// <summary>
        /// Suma los subtotales de todas las líneas antes de impuestos y descuentos.
        /// </summary>
        public decimal CalcularSubtotal()
        {
            return Detalles.Sum(d => d.Subtotal());
        }
    }
}
