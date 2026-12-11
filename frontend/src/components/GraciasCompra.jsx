import { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import axios from 'axios';
import { useCart } from '../context/CartContext';

const API_URL = import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:8000';

const GraciasCompra = () => {
    const [searchParams] = useSearchParams();
    const { vaciar } = useCart();

    const [pedido, setPedido] = useState(null);
    const [cargando, setCargando] = useState(true);
    const [error, setError] = useState(null);

    const paymentId = searchParams.get('payment_id') || searchParams.get('collection_id');
    const externalReference = searchParams.get('external_reference');

    useEffect(() => {
        if (!paymentId) {
            setError('No se encontró el identificador del pago en la URL.');
            setCargando(false);
            return;
        }

        axios.post(`${API_URL}/api/pagos/mercadopago/confirmar/`, {
            payment_id: paymentId,
            external_reference: externalReference,
        })
            .then(res => {
                setPedido(res.data);
                if (typeof vaciar === 'function') vaciar();
            })
            .catch(err => {
                setError(err.response?.data?.error || 'No pudimos confirmar tu pago con Mercado Pago.');
            })
            .finally(() => setCargando(false));
    }, [paymentId, externalReference]);

    const formatear = (monto, moneda) =>
        `$${Math.round(monto).toLocaleString('es-CL')} ${moneda}`;

    if (cargando) {
        return (
            <div className="container my-5 text-center">
                <div className="spinner-border mb-3" style={{ color: '#5b2c82' }}></div>
                <p className="text-muted">Confirmando tu pago con Mercado Pago...</p>
            </div>
        );
    }

    if (error || !pedido) {
        return (
            <div className="container my-5 text-center">
                <div className="alert alert-danger border-0 mx-auto" style={{ maxWidth: '520px' }}>
                    {error || 'No pudimos cargar tu comprobante.'}
                </div>
                <Link to="/carrito" className="btn btn-add mt-3" style={{ width: 'auto', padding: '10px 28px' }}>
                    Volver al carrito
                </Link>
            </div>
        );
    }

    return (
        <div className="container my-5">
            <div className="cart-summary mx-auto p-4 p-md-5 text-center" style={{ maxWidth: '640px', position: 'static' }}>
                <div className="mb-3" style={{ fontSize: '3rem', color: '#2e7d32' }}>✓</div>
                <h2 className="fw-bold mb-2" style={{ color: '#5b2c82' }}>
                    ¡Gracias por su compra!
                </h2>
                <p className="text-muted small mb-4">
                    Tu pago en Mercado Pago fue aprobado.{' '}
                    {pedido.estado === 'revision' && 'Estamos revisando el stock y te contactaremos. '}
                    Enviamos el comprobante PDF a{' '}
                    <strong>{pedido.email}</strong> y a administración.
                </p>

                <div className="text-start p-3 rounded-3 mb-4" style={{ backgroundColor: '#f8f5fb', border: '1px solid #e6dcf0' }}>
                    <div className="d-flex justify-content-between small mb-1">
                        <span className="text-muted">Orden:</span>
                        <strong>{pedido.codigo_orden}</strong>
                    </div>
                    <div className="d-flex justify-content-between small mb-1">
                        <span className="text-muted">Transacción Mercado Pago:</span>
                        <code>{pedido.transaccion_id}</code>
                    </div>
                    <div className="d-flex justify-content-between small mb-1">
                        <span className="text-muted">Destino de envío:</span>
                        <span>{pedido.ciudad}, {pedido.pais}</span>
                    </div>
                    <hr className="my-2" />
                    <div className="d-flex justify-content-between small mb-1">
                        <span>Subtotal productos:</span>
                        <span>{formatear(pedido.subtotal, pedido.moneda)}</span>
                    </div>
                    <div className="d-flex justify-content-between small mb-2">
                        <span>Costo de envío ({pedido.ciudad}):</span>
                        <span>{formatear(pedido.costo_envio, pedido.moneda)}</span>
                    </div>
                    <div className="d-flex justify-content-between fw-bold" style={{ color: '#5b2c82' }}>
                        <span>Total pagado:</span>
                        <span>{formatear(pedido.total, pedido.moneda)}</span>
                    </div>
                </div>

                <div className="d-flex flex-wrap justify-content-center gap-2">
                    <a
                        href={`${API_URL}${pedido.comprobante_url}`}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="btn btn-add"
                        style={{ width: 'auto', padding: '10px 24px' }}
                    >
                        Descargar comprobante PDF
                    </a>
                    <Link to="/" className="btn btn-outline-secondary rounded-pill px-4 d-flex align-items-center">
                        Seguir comprando
                    </Link>
                </div>
            </div>
        </div>
    );
};

export default GraciasCompra;
