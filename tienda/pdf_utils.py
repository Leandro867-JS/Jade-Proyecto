from io import BytesIO
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.pdfgen import canvas


def formatear_monto(monto, moneda):
    valor = f"{int(round(float(monto))):,}".replace(",", ".")
    return f"${valor} {moneda}"


def generar_comprobante_pdf(pedido):
    buffer = BytesIO()
    p = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter

    # Encabezado morado corporativo
    p.setFillColor(colors.HexColor("#5b2c82"))
    p.rect(0, height - 95, width, 95, fill=1, stroke=0)

    p.setFillColor(colors.white)
    p.setFont("Helvetica-Bold", 20)
    p.drawString(50, height - 48, "Jade Aromas Que Sanan")
    p.setFont("Helvetica", 11)
    p.drawString(50, height - 70, "Comprobante de Compra (Modo Prueba)")

    p.setFont("Helvetica-Bold", 11)
    p.drawRightString(width - 50, height - 48, f"Orden: {pedido.codigo_orden}")
    p.setFont("Helvetica", 10)
    p.drawRightString(width - 50, height - 66, f"Fecha: {pedido.creado_en.strftime('%d/%m/%Y %H:%M')}")

    # Datos del cliente y despacho
    y = height - 130
    p.setFillColor(colors.HexColor("#2c3e50"))
    p.setFont("Helvetica-Bold", 12)
    p.drawString(50, y, "Datos del cliente y envío")
    y -= 20

    p.setFont("Helvetica", 10)
    p.drawString(50, y, f"Cliente: {pedido.nombre_cliente}")
    p.drawString(320, y, f"Correo: {pedido.email}")
    y -= 16
    p.drawString(50, y, f"Destino: {pedido.ciudad}, {pedido.pais}")
    p.drawString(320, y, f"Transacción: {pedido.transaccion_id}")
    y -= 16
    p.drawString(50, y, f"Moneda: {pedido.moneda}")
    p.drawString(320, y, f"Método: {pedido.metodo_pago}")
    y -= 16
    # Fila dedicada para la dirección completa sin solapamientos
    direccion_texto = f"Dirección: {pedido.direccion or 'Retiro en tienda'}"[:85]
    p.drawString(50, y, direccion_texto)
    # Tabla de productos
    y -= 35
    p.setFillColor(colors.HexColor("#f3edf8"))
    p.rect(50, y - 6, width - 100, 22, fill=1, stroke=0)
    p.setFillColor(colors.HexColor("#5b2c82"))
    p.setFont("Helvetica-Bold", 10)
    p.drawString(58, y, "Producto")
    p.drawRightString(370, y, "Cant.")
    p.drawRightString(460, y, "P. Unitario")
    p.drawRightString(width - 58, y, "Subtotal")

    y -= 24
    p.setFillColor(colors.HexColor("#2c3e50"))
    p.setFont("Helvetica", 10)

    for det in pedido.detalles.select_related('producto').all():
        linea_total = float(det.precio_unitario) * det.cantidad
        nombre = det.producto.nombre[:42]
        p.drawString(58, y, nombre)
        p.drawRightString(370, y, str(det.cantidad))
        p.drawRightString(460, y, formatear_monto(det.precio_unitario, pedido.moneda))
        p.drawRightString(width - 58, y, formatear_monto(linea_total, pedido.moneda))
        y -= 18

    # Totales
    y -= 14
    p.setStrokeColor(colors.HexColor("#dddddd"))
    p.line(330, y + 10, width - 50, y + 10)

    p.setFont("Helvetica", 10)
    p.drawString(340, y - 6, "Subtotal productos:")
    p.drawRightString(width - 58, y - 6, formatear_monto(pedido.subtotal, pedido.moneda))

    y -= 20
    p.drawString(340, y - 6, f"Envío ({pedido.ciudad}):")
    p.drawRightString(width - 58, y - 6, formatear_monto(pedido.costo_envio, pedido.moneda))

    y -= 24
    p.setFont("Helvetica-Bold", 12)
    p.setFillColor(colors.HexColor("#5b2c82"))
    p.drawString(340, y - 6, "TOTAL PAGADO:")
    p.drawRightString(width - 58, y - 6, formatear_monto(pedido.total, pedido.moneda))

    # Pie de página
    p.setFont("Helvetica-Oblique", 8.5)
    p.setFillColor(colors.gray)
    p.drawString(
        50,
        55,
        "Pago procesado en modo prueba. Jade Aromas no almacena datos de tarjetas bancarias (estándar PCI-DSS)."
    )
    p.drawString(50, 42, "Gracias por tu compra. Puedes calificar tus productos en la ficha de cada artículo.")

    p.showPage()
    p.save()
    buffer.seek(0)
    return buffer.getvalue()