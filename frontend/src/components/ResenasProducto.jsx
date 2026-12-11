import { useState, useEffect } from 'react';
import axios from 'axios';

const API_URL = import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:8000';

const ResenasProducto = ({ productoId }) => {
    const [resenas, setResenas] = useState([]);
    const [cargando, setCargando] = useState(true);
    const [nombreAutor, setNombreAutor] = useState('');
    const [emailComprador, setEmailComprador] = useState('');
    const [codigoOrden, setCodigoOrden] = useState('');
    const [calificacion, setCalificacion] = useState(5);
    const [hoverEstrella, setHoverEstrella] = useState(0);
    const [comentario, setComentario] = useState('');
    const [enviando, setEnviando] = useState(false);
    const [mensaje, setMensaje] = useState(null);
    const [error, setError] = useState(null);

    useEffect(() => {
        if (!productoId) return;
        setCargando(true);
        axios.get(`${API_URL}/api/productos/${productoId}/resenas/`)
            .then(res => setResenas(Array.isArray(res.data) ? res.data : []))
            .catch(() => setResenas([]))
            .finally(() => setCargando(false));
    }, [productoId]);

    const promedio = resenas.length > 0
        ? (resenas.reduce((acc, r) => acc + r.calificacion, 0) / resenas.length).toFixed(1)
        : null;

    const handleSubmit = async (e) => {
        e.preventDefault();
        setError(null);
        setMensaje(null);
        setEnviando(true);

        try {
            const res = await axios.post(`${API_URL}/api/productos/${productoId}/resenas/`, {
                nombre_autor: nombreAutor.trim(),
                email_comprador: emailComprador.trim().toLowerCase(),
                codigo_orden: codigoOrden.trim().toUpperCase(),
                calificacion,
                comentario: comentario.trim(),
            });
            setResenas(prev => [res.data, ...prev]);
            setNombreAutor('');
            setEmailComprador('');
            setCodigoOrden('');
            setCalificacion(5);
            setComentario('');
            setMensaje('¡Gracias! Tu reseña de compra verificada fue publicada.');
        } catch (err) {
            setError(
                err.response?.data?.error ||
                'No se pudo publicar la reseña. Verifica que hayas comprado este producto.'
            );
        } finally {
            setEnviando(false);
        }
    };

    const formatearFecha = (iso) => {
        if (!iso) return '';
        return new Date(iso).toLocaleDateString('es-CL', {
            day: '2-digit',
            month: 'short',
            year: 'numeric',
        });
    };

    return (
        <section className="mt-5 pt-4 border-top">
            <div className="d-flex flex-wrap justify-content-between align-items-center mb-4 gap-2">
                <h3 className="fw-bold m-0" style={{ color: '#5b2c82' }}>
                    Reseñas de clientes
                </h3>

                {promedio && (
                    <div className="d-flex align-items-center gap-2 px-3 py-1 rounded-pill" style={{ backgroundColor: '#f5effb' }}>
                        <span style={{ color: '#9c4dcc', fontSize: '1.1rem', letterSpacing: '2px' }}>
                            {'★'.repeat(Math.round(Number(promedio)))}
                            {'☆'.repeat(5 - Math.round(Number(promedio)))}
                        </span>
                        <strong style={{ color: '#5b2c82' }}>{promedio} / 5</strong>
                        <span className="small text-muted">({resenas.length})</span>
                    </div>
                )}
            </div>

            <div className="row g-4">
                {/* Lista de reseñas */}
                <div className="col-lg-7">
                    {cargando ? (
                        <p className="text-muted small">Cargando reseñas...</p>
                    ) : resenas.length === 0 ? (
                        <div className="p-4 rounded-3 text-center border" style={{ backgroundColor: '#fcfafc' }}>
                            <p className="text-muted mb-0 small">
                                Este producto aún no tiene opiniones. ¡Si ya lo compraste, sé el primero en calificarlo!
                            </p>
                        </div>
                    ) : (
                        <div className="d-flex flex-column gap-3">
                            {resenas.map((r) => (
                                <div key={r.id} className="p-3 rounded-3 border bg-white shadow-sm">
                                    <div className="d-flex justify-content-between align-items-center flex-wrap gap-2 mb-1">
                                        <div className="d-flex align-items-center flex-wrap gap-2">
                                            <strong style={{ color: '#5b2c82' }}>{r.nombre_autor}</strong>
                                            {r.compra_verificada && (
                                                <span
                                                    className="badge rounded-pill"
                                                    style={{
                                                        backgroundColor: '#e8f5e9',
                                                        color: '#2e7d32',
                                                        fontSize: '0.72rem',
                                                        fontWeight: 600,
                                                    }}
                                                >
                                                    ✓ Compra verificada
                                                </span>
                                            )}
                                            <span className="text-muted small">{formatearFecha(r.creado_en)}</span>
                                        </div>
                                        <span style={{ color: '#9c4dcc', fontSize: '1.05rem', letterSpacing: '2px' }}>
                                            {'★'.repeat(r.calificacion)}
                                            {'☆'.repeat(5 - r.calificacion)}
                                        </span>
                                    </div>
                                    <p className="small text-muted mb-0 mt-2">{r.comentario}</p>
                                </div>
                            ))}
                        </div>
                    )}
                </div>

                {/* Formulario para nueva reseña */}
                <div className="col-lg-5">
                    <div className="p-4 rounded-3 border bg-white shadow-sm">
                        <h5 className="fw-bold mb-1" style={{ color: '#5b2c82' }}>
                            Escribe tu reseña
                        </h5>
                        <p className="text-muted small mb-3">
                            Exclusivo para clientes que compraron este producto.
                        </p>

                        {mensaje && <div className="alert alert-success py-2 small">{mensaje}</div>}
                        {error && <div className="alert alert-danger py-2 small">{error}</div>}

                        <form onSubmit={handleSubmit}>
                            <div className="mb-3">
                                <label className="form-label small fw-bold">Tu nombre</label>
                                <input
                                    type="text"
                                    className="form-control form-control-sm"
                                    placeholder="Ej: Camila R."
                                    required
                                    minLength={2}
                                    maxLength={80}
                                    value={nombreAutor}
                                    onChange={(e) => setNombreAutor(e.target.value)}
                                />
                            </div>

                            <div className="mb-3">
                                <label className="form-label small fw-bold">Correo electrónico de tu compra</label>
                                <input
                                    type="email"
                                    className="form-control form-control-sm"
                                    placeholder="ejemplo@correo.com"
                                    required
                                    value={emailComprador}
                                    onChange={(e) => setEmailComprador(e.target.value)}
                                />
                                <div className="form-text" style={{ fontSize: '0.75rem' }}>
                                    Solo se usa para verificar tu pedido; no será visible públicamente.
                                </div>
                            </div>

                            <div className="mb-3">
                                <label className="form-label small fw-bold">Código de orden</label>
                                <input
                                    type="text"
                                    className="form-control form-control-sm"
                                    placeholder="JADE-..."
                                    required
                                    maxLength={40}
                                    value={codigoOrden}
                                    onChange={(e) => setCodigoOrden(e.target.value)}
                                />
                                <div className="form-text" style={{ fontSize: '0.75rem' }}>
                                    Viene en el correo y en el comprobante de tu compra.
                                </div>
                            </div>

                            <div className="mb-3">
                                <label className="form-label small fw-bold d-block">Calificación</label>
                                <div className="d-flex align-items-center gap-1">
                                    {[1, 2, 3, 4, 5].map((estrella) => {
                                        const activa = estrella <= (hoverEstrella || calificacion);
                                        return (
                                            <button
                                                key={estrella}
                                                type="button"
                                                onClick={() => setCalificacion(estrella)}
                                                onMouseEnter={() => setHoverEstrella(estrella)}
                                                onMouseLeave={() => setHoverEstrella(0)}
                                                aria-label={`${estrella} estrellas`}
                                                style={{
                                                    background: 'none',
                                                    border: 'none',
                                                    padding: '0 2px',
                                                    cursor: 'pointer',
                                                    fontSize: '1.6rem',
                                                    lineHeight: 1,
                                                    color: activa ? '#9c4dcc' : '#d8d0e0',
                                                    transition: 'transform 0.15s ease',
                                                }}
                                            >
                                                ★
                                            </button>
                                        );
                                    })}
                                    <span className="small text-muted ms-2">{calificacion} de 5</span>
                                </div>
                            </div>

                            <div className="mb-3">
                                <label className="form-label small fw-bold">Tu opinión</label>
                                <textarea
                                    className="form-control form-control-sm"
                                    rows="3"
                                    placeholder="¿Qué te pareció el aroma, la textura o su efecto?"
                                    required
                                    minLength={5}
                                    maxLength={1000}
                                    value={comentario}
                                    onChange={(e) => setComentario(e.target.value)}
                                ></textarea>
                            </div>

                            <button
                                type="submit"
                                className="btn btn-add w-100"
                                disabled={enviando}
                            >
                                {enviando ? 'Verificando compra...' : 'Publicar reseña'}
                            </button>
                        </form>
                    </div>
                </div>
            </div>
        </section>
    );
};

export default ResenasProducto;
