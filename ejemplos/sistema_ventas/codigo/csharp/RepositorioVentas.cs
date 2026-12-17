using System.Collections.Generic;
using System.Linq;
using SistemaVentas.Modelos;

namespace SistemaVentas.Servicios
{
    /// <summary>
    /// Almacena las ventas en memoria (en producción sería SQL Server).
    /// </summary>
    public class RepositorioVentas
    {
        private readonly List<Venta> _ventas = new List<Venta>();

        public void Guardar(Venta venta)
        {
            _ventas.Add(venta);
        }

        public Venta ObtenerPorId(int id)
        {
            return _ventas.FirstOrDefault(v => v.Id == id);
        }

        public void Eliminar(int id)
        {
            _ventas.RemoveAll(v => v.Id == id);
        }
    }
}
