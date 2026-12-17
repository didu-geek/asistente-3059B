using System;

namespace SistemaVentas.Servicios
{
    /// <summary>
    /// Aplica las reglas de negocio de descuentos por monto de compra.
    /// </summary>
    public class CalculadoraDescuentos
    {
        private const decimal MontoMinimoDescuento = 5000m;
        private const decimal PorcentajeDescuento = 0.15m;

        /// <summary>
        /// Regresa el descuento aplicable: 15% si el subtotal supera 5,000.
        /// </summary>
        public decimal CalcularDescuento(decimal subtotal)
        {
            if (subtotal > MontoMinimoDescuento)
            {
                return Math.Round(subtotal * PorcentajeDescuento, 2);
            }
            return 0m;
        }
    }
}
