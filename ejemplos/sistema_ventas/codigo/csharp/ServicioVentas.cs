using System;
using SistemaVentas.Modelos;

namespace SistemaVentas.Servicios
{
    /// <summary>
    /// Orquesta el registro de una venta: valida existencias, calcula
    /// descuento e IVA, guarda la venta y actualiza el inventario.
    /// </summary>
    public class ServicioVentas
    {
        private const decimal TasaIva = 0.16m;
        private readonly RepositorioVentas _repositorio;
        private readonly CalculadoraDescuentos _descuentos;

        public ServicioVentas(RepositorioVentas repositorio, CalculadoraDescuentos descuentos)
        {
            _repositorio = repositorio;
            _descuentos = descuentos;
        }

        /// <summary>
        /// Registra la venta y regresa el total a cobrar.
        /// </summary>
        public decimal RegistrarVenta(Venta venta)
        {
            foreach (var detalle in venta.Detalles)
            {
                if (!detalle.Producto.TieneExistencias(detalle.Cantidad))
                {
                    throw new InvalidOperationException("Sin existencias para " + detalle.Producto.Nombre);
                }
            }

            decimal subtotal = venta.CalcularSubtotal();
            decimal descuento = _descuentos.CalcularDescuento(subtotal);
            decimal total = CalcularTotalConIva(subtotal - descuento);

            _repositorio.Guardar(venta);
            foreach (var detalle in venta.Detalles)
            {
                detalle.Producto.Existencias -= detalle.Cantidad;
            }
            return total;
        }

        /// <summary>
        /// Agrega el IVA del 16% al monto recibido.
        /// </summary>
        public decimal CalcularTotalConIva(decimal monto)
        {
            return Math.Round(monto * (1 + TasaIva), 2);
        }

        public void CancelarVenta(int idVenta)
        {
            var venta = _repositorio.ObtenerPorId(idVenta);
            if (venta == null)
            {
                throw new ArgumentException("La venta no existe");
            }
            foreach (var detalle in venta.Detalles)
            {
                detalle.Producto.Existencias += detalle.Cantidad;
            }
            _repositorio.Eliminar(idVenta);
        }
    }
}
