using System;

namespace SistemaVentas.Modelos
{
    /// <summary>
    /// Representa un producto del catálogo con su precio y existencias.
    /// </summary>
    public class Producto
    {
        public int Id { get; set; }
        public string Nombre { get; set; }
        public decimal Precio { get; set; }
        public int Existencias { get; set; }

        /// <summary>
        /// Indica si hay existencias suficientes para la cantidad solicitada.
        /// </summary>
        public bool TieneExistencias(int cantidad)
        {
            return Existencias >= cantidad;
        }
    }
}
