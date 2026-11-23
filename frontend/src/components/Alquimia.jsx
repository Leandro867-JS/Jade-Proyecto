import { useState } from 'react';
import axios from 'axios';
import { useCurrency } from '../context/CurrencyContext';

const API_URL = import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:8000';
// Reemplaza esta URL por tu enlace real cuando crees tu evento gratuito en calendly.com
const CALENDLY_URL = 'https://calendly.com/jhermain006/sesion-alquimia';

const SESIONES = [
    {
        id: 'alquimia-integral',
        nombre: 'Sesión de Alquimia & Aromaterapia',
        duracion: '60 minutos (Zoom / Meet)',
        descripcion: 'Diagnóstico energético y creación de una sinergia personalizada de aceites esenciales y gemas según tu propósito.',
        precio_clp: 25000,
        precio_cop: 110000,
    },
    {
        id: 'reiki-armonizacion',
        nombre: 'Armonización con Gemoterapia y Reiki',
        duracion: '45 minutos (Zoom / Meet)',
        descripcion: 'Alineación de chakras a distancia acompañada de una guía práctica de cristales para tu espacio diario.',
        precio_clp: 20000,
        precio_cop: 88000,
    }
];

const Alquimia = () => {
    const { precioDe, formatear } = useCurrency();
    const [sesionSeleccionada, setSesionSeleccionada] = useState(SESIONES[0].id);
    const [formulario, setFormulario] = useState({
        nombre: '',
        email: '',
        fecha: '',
        hora: '',
        intencion: ''
    });
    const [aceptaPrivacidad, setAceptaPrivacidad] = useState(false);
    const [enviando, setEnviando] = useState(false);
    const [error, setError] = useState(null);
    const [reservaConfirmada, setReservaConfirmada] = useState(null);

    const hoy = new Date().toISOString().split('T')[0];

    const handleChange = (e) => {
        setFormulario({ ...formulario, [e.target.name]: e.target.value });
    };

    const abrirCalendly = (nombreParam = '', emailParam = '') => {
        const nombre = nombreParam || formulario.nombre;
        const email = emailParam || formulario.email;
        const params = new URLSearchParams();

        if (nombre) params.append('name', nombre);
        if (email) params.append('email', email);

        const urlFinal = params.toString() ? `${CALENDLY_URL}?${params.toString()}` : CALENDLY_URL;

        if (window.Calendly) {
            window.Calendly.initPopupWidget({ url: urlFinal });
        } else {
            window.open(urlFinal, '_blank', 'noopener,noreferrer');
        }
    };

    const handleSubmit = async (e) => {
        e.preventDefault();
        setError(null);

        if (!aceptaPrivacidad) {
            setError('Debes aceptar la política de privacidad conforme a la Ley 19.628 para continuar.');
            return;
        }

        const sesion = SESIONES.find(s => s.id === sesionSeleccionada);
        const payload = {
            sesion: sesion.nombre,
            ...formulario,
            acepta_privacidad: aceptaPrivacidad
        };

        setEnviando(true);

        try {
            // Envío al backend Django (persiste en BD con SHA-256 y despacha correo RF09)
            const res = await axios.post(`${API_URL}/api/alquimia/reservar/`, payload);

            const nuevaReserva = {
                id: res.data.id || `ALQ-${Date.now()}`,
                hash_sha256: res.data.hash_sha256 || null,
                sesion: sesion.nombre,
                ...formulario,
                acepta_privacidad: true,
                fechaCreacion: new Date().toISOString()
            };

            // Persistencia híbrida en localStorage
            try {
                const guardadas = JSON.parse(localStorage.getItem('jade_reservas_alquimia') || '[]');
                localStorage.setItem('jade_reservas_alquimia', JSON.stringify([...guardadas, nuevaReserva]));
            } catch {
                // Continúa en memoria si localStorage no está disponible
            }

            setReservaConfirmada(nuevaReserva);
            setFormulario({ nombre: '', email: '', fecha: '', hora: '', intencion: '' });
            setAceptaPrivacidad(false);
        } catch (err) {
            setError(
                err.response?.data?.error ||
                'No pudimos conectar con el servidor para registrar tu solicitud. Verifica que Django esté encendido.'
            );
        } finally {
            setEnviando(false);
        }
    };

    return (
        <div className="container mb-5 mt-4">
            <h2 className="catalog-title">Servicio de Alquimia Personalizada</h2>
            <p className="text-muted mb-4">
                Conecta con nuestras especialistas a través de sesiones online por Zoom o Google Meet y co-crea fórmulas únicas para tu bienestar espiritual y emocional.
            </p>

            <div className="row g-4 mb-5">
                {SESIONES.map(sesion => (
                    <div className="col-md-6" key={sesion.id}>
                        <div
                            className="card product-card p-4"
                            style={{
                                border: sesionSeleccionada === sesion.id ? '2px solid #5b2c82' : '1px solid #eee',
                                cursor: 'pointer'
                            }}
                            onClick={() => setSesionSeleccionada(sesion.id)}
                        >
                            <div className="d-flex justify-content-between align-items-start mb-2">
                                <h5 className="product-title mt-0">{sesion.nombre}</h5>
                                <span className="badge rounded-pill" style={{ backgroundColor: '#f3edf8', color: '#5b2c82' }}>
                                    {sesion.duracion}
                                </span>
                            </div>
                            <p className="text-muted small mb-3">{sesion.descripcion}</p>
                            <div className="mt-auto d-flex justify-content-between align-items-center">
                                <span className="price-new">{formatear(precioDe(sesion))}</span>
                                <span className="small fw-bold" style={{ color: '#5b2c82' }}>
                                    {sesionSeleccionada === sesion.id ? '✓ Seleccionada' : 'Elegir modalidad'}
                                </span>
                            </div>
                        </div>
                    </div>
                ))}
            </div>

            <div className="row justify-content-center">
                <div className="col-lg-8">
                    <div className="cart-summary" style={{ position: 'static' }}>
                        <h4 className="product-title mt-0 mb-3">Agendar mi sesión online</h4>

                        {reservaConfirmada ? (
                            <div className="alert border-0 p-4 text-center" style={{ backgroundColor: '#E3EBE6', color: '#2C3E50' }}>
                                <h5 className="fw-bold mb-2">¡Solicitud de reserva registrada!</h5>
                                <p className="mb-1">Código de reserva: <strong>{reservaConfirmada.id}</strong></p>
                                {reservaConfirmada.hash_sha256 && (
                                    <p className="mb-2 text-muted" style={{ fontSize: '0.75rem', wordBreak: 'break-all' }}>
                                        Sello SHA-256: <code>{reservaConfirmada.hash_sha256}</code>
                                    </p>
                                )}
                                <p className="mb-3 small">
                                    Hemos enviado tu solicitud completa al equipo de administración y registrado tu preferencia para el{' '}
                                    <strong>{reservaConfirmada.fecha}</strong> a las <strong>{reservaConfirmada.hora} hrs</strong>.
                                    Confirma tu bloque en Calendly para generar tu enlace de <strong>Zoom / Google Meet</strong> al instante:
                                </p>

                                <div className="d-flex flex-wrap justify-content-center gap-2">
                                    <button
                                        type="button"
                                        className="btn btn-add"
                                        style={{ width: 'auto', padding: '8px 24px' }}
                                        onClick={() => abrirCalendly(reservaConfirmada.nombre, reservaConfirmada.email)}
                                    >
                                        <i className="bi bi-camera-video me-2"></i>
                                        Reserva tu sesión (Calendly)
                                    </button>
                                    <button
                                        type="button"
                                        className="btn btn-outline-secondary rounded-pill px-4"
                                        onClick={() => setReservaConfirmada(null)}
                                    >
                                        Agendar otra sesión
                                    </button>
                                </div>
                            </div>
                        ) : (
                            <form onSubmit={handleSubmit}>
                                {error && (
                                    <div className="alert alert-danger small py-2 mb-3">
                                        <i className="bi bi-exclamation-circle me-2"></i>
                                        {error}
                                    </div>
                                )}

                                <div className="row g-3">
                                    <div className="col-md-6">
                                        <label className="form-label small fw-bold">Nombre completo</label>
                                        <input
                                            type="text"
                                            name="nombre"
                                            className="form-control"
                                            required
                                            minLength={3}
                                            value={formulario.nombre}
                                            onChange={handleChange}
                                            placeholder="Tu nombre"
                                        />
                                    </div>
                                    <div className="col-md-6">
                                        <label className="form-label small fw-bold">Correo electrónico (para link Zoom/Meet)</label>
                                        <input
                                            type="email"
                                            name="email"
                                            className="form-control"
                                            required
                                            value={formulario.email}
                                            onChange={handleChange}
                                            placeholder="ejemplo@correo.com"
                                        />
                                    </div>
                                    <div className="col-md-6">
                                        <label className="form-label small fw-bold">Fecha preferida</label>
                                        <input
                                            type="date"
                                            name="fecha"
                                            className="form-control"
                                            required
                                            min={hoy}
                                            value={formulario.fecha}
                                            onChange={handleChange}
                                        />
                                    </div>
                                    <div className="col-md-6">
                                        <label className="form-label small fw-bold">Horario preferido</label>
                                        <select
                                            name="hora"
                                            className="form-select"
                                            required
                                            value={formulario.hora}
                                            onChange={handleChange}
                                        >
                                            <option value="">Selecciona una hora...</option>
                                            <option value="10:00">10:00 hrs</option>
                                            <option value="12:00">12:00 hrs</option>
                                            <option value="16:00">16:00 hrs</option>
                                            <option value="18:30">18:30 hrs</option>
                                        </select>
                                    </div>
                                    <div className="col-12">
                                        <label className="form-label small fw-bold">¿Cuál es tu propósito o intención para la sesión?</label>
                                        <textarea
                                            name="intencion"
                                            className="form-control"
                                            rows="3"
                                            required
                                            minLength={10}
                                            value={formulario.intencion}
                                            onChange={handleChange}
                                            placeholder="Cuéntanos qué te gustaría trabajar (descanso, energía, calma emocional, etc.)"
                                        ></textarea>
                                    </div>

                                    {/* Casilla obligatoria de privacidad — Ley 19.628 */}
                                    <div className="col-12">
                                        <div className="form-check mt-1">
                                            <input
                                                className="form-check-input"
                                                type="checkbox"
                                                id="privacidadLey19628"
                                                required
                                                checked={aceptaPrivacidad}
                                                onChange={(e) => setAceptaPrivacidad(e.target.checked)}
                                            />
                                            <label className="form-check-label small text-muted" htmlFor="privacidadLey19628">
                                                Autorizo el tratamiento de mis datos personales conforme a la{' '}
                                                <strong>Ley 19.628 sobre Protección de la Vida Privada</strong>, exclusivamente para coordinar y gestionar mi sesión de Alquimia.
                                            </label>
                                        </div>
                                    </div>
                                </div>

                                <button type="submit" className="btn btn-add mt-4" disabled={enviando}>
                                    {enviando ? 'Enviando solicitud...' : 'Confirmar reserva de Alquimia'}
                                </button>

                                {/* Acceso directo al agendamiento en Calendly */}
                                <div className="text-center mt-4 pt-3 border-top">
                                    <p className="small text-muted mb-2">
                                        ¿Quieres agendar directamente tu videollamada en línea?
                                    </p>
                                    <button
                                        type="button"
                                        onClick={() => abrirCalendly()}
                                        className="btn btn-outline-secondary rounded-pill px-4 fw-semibold"
                                        style={{ borderColor: '#5b2c82', color: '#5b2c82' }}
                                    >
                                        <i className="bi bi-calendar-check me-2"></i>
                                        Reserva tu sesión
                                    </button>
                                </div>
                            </form>
                        )}
                    </div>
                </div>
            </div>
        </div>
    );
};

export default Alquimia;