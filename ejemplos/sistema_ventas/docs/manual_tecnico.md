# Manual técnico del Sistema de Ventas

## Arquitectura general

El sistema tiene dos partes. El núcleo de ventas está escrito en C# y se organiza en
modelos (`Producto`, `Venta`, `DetalleVenta`) y servicios (`ServicioVentas`,
`CalculadoraDescuentos`, `RepositorioVentas`). El portal web está escrito en PHP y
permite registrar clientes (`ClienteController`) y consultar reportes (`ReporteVentas`).
Ambas partes usan una base de datos MySQL a través de la clase `Conexion`.

## Proceso de registro de una venta

1. Se valida que cada producto tenga existencias suficientes.
2. Se calcula el subtotal sumando las líneas de detalle.
3. Se aplica el descuento correspondiente.
4. Se agrega el IVA del 16%.
5. Se guarda la venta y se descuentan las existencias del inventario.

## Regla de descuentos

Las compras con un subtotal mayor a 3,000 pesos reciben un descuento del 10%.
El cálculo lo realiza la clase `CalculadoraDescuentos`.

## Facturación

Al registrar la venta se genera la factura electrónica mediante la clase `GeneradorFactura`.

## Clientes

El registro de clientes exige nombre y correo electrónico válido.
