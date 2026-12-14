import { useEffect, useState } from 'react';
import { Link, Navigate } from 'react-router-dom';
import axios from 'axios';
import { useAuth } from '../context/AuthContext';
import '../cuentas.css';

const API_URL = import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:8000';

const monto = (valor, moneda) => `$${Math.round(valor).toLocaleString('es-CL')} ${moneda}`;
const fecha = (iso) =>
    new Date(iso).toLocaleDateString('es-CL', { day: '2-digit', month: 'short', year: 'numeric' });

const Cuenta = () => {
    const { usuario, cargando, cerrarSesion } = useAuth();
    const [pedidos, setPedidos] = useState(null);
    const [error, setError] = useState(null);

    useEffect(() => {
        if (!usuario) return;
        axios.get(`${API_URL}/api/cuenta/pedidos/`)
            .then(res => setPedidos(res.data))
            .catch(err => {
                if (err.response?.status !== 401) setError('No pudimos cargar tus pedidos. Intenta nuevamente.');
            });
    }, [usuario]);

    if (cargando) {
        return (
            <div className="text-center my-5" role="status">
                <div className="spinner-border" style={{ color: '#5b2c82' }}></div>
            </div>
        );
    }
    if (!usuario) return <Navigate to="/ingresar" state={{ desde: '/cuenta' }} replace />;

    return (
        <div className="container mb-5 mt-4" style={{ maxWidth: '760px' }}>
            <div className="d-flex flex-wrap justify-content-between align-items-center gap-2">
                <div>
                    <h2 className="catalog-title" style={{ margin: '0 0 4px' }}>Hola, {usuario.nombre}</h2>
                    <p className="text-muted mb-0">{usuario.email}</p>
                </div>
                <button type="button" className="btn btn-outline-secondary rounded-pill px-4" onClick={cerrarSesion}>
                    Cerrar sesión
                </button>
            </div>

            <h3 className="fw-bold mt-5 mb-3" style={{ color: '#5b2c82', fontSize: '1.3rem' }}>Mis pedidos</h3>

            {error && <div className="alert alert-danger border-0 small">{error}</div>}

            {!error && pedidos === null && <p className="text-muted small">Cargando pedidos...</p>}

            {pedidos?.length === 0 && (
                <div className="p-4 rounded-3 border text-center" style={{ backgroundColor: '#fcfafc' }}>
                    <p className="mb-3 text-muted small">
                        Aún no tienes pedidos. Los que hagas con tu sesión iniciada aparecerán aquí.
                    </p>
                    <Link to="/" className="btn btn-add" style={{ width: 'auto', padding: '8px 28px' }}>
                        Ir al catálogo
                    </Link>
                </div>
            )}

            {pedidos?.map(p => (
                <div className="pedido-cuenta" key={p.codigo_orden}>
                    <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-2">
                        <strong style={{ color: '#5b2c82' }}>{p.codigo_orden}</strong>
                        <span className={`estado-pedido ${p.estado === 'revision' ? 'revision' : ''}`}>
                            {p.estado === 'revision' ? 'Pagado, revisando stock' : 'Pagado'}
                        </span>
                    </div>
                    <p className="small text-muted mb-2">
                        {fecha(p.creado_en)} · {p.productos.map(x => `${x.cantidad}× ${x.nombre}`).join(', ')}
                    </p>
                    <div className="d-flex flex-wrap justify-content-between align-items-center gap-2">
                        <strong>{monto(p.total, p.moneda)}</strong>
                        <a
                            href={`${API_URL}${p.comprobante_url}`}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="small fw-bold"
                            style={{ color: '#5b2c82' }}
                        >
                            Descargar comprobante PDF
                        </a>
                    </div>
                </div>
            ))}
        </div>
    );
};

export default Cuenta;
