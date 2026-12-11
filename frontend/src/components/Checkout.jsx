import { useState, useEffect } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import axios from 'axios';
import { useCart } from '../context/CartContext';
import { useCurrency } from '../context/CurrencyContext';

const API_URL = import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:8000';

const METODOS_POR_PAIS = {
    Chile: [
        { id: 'calama', titulo: 'Calama', subtitulo: 'Se envía al día siguiente', costo: 2000, moneda: 'CLP' },
        { id: 'santiago', titulo: 'Santiago', subtitulo: 'Se envía al día siguiente', costo: 5000, moneda: 'CLP' },
        { id: 'standard', titulo: 'Standard', subtitulo: 'Envío a otras regiones (2-5 días hábiles)', costo: 12000, moneda: 'CLP' },
    ],
    Colombia: [
        { id: 'bogota', titulo: 'Bogotá', subtitulo: '2-3 días hábiles', costo: 18000, moneda: 'COP' },
        { id: 'medellin', titulo: 'Medellín', subtitulo: '3-5 días hábiles', costo: 22000, moneda: 'COP' },
        { id: 'otras_co', titulo: 'Otras ciudades Colombia', subtitulo: '3-6 días hábiles', costo: 25000, moneda: 'COP' },
    ],
};

const Checkout = () => {
    const { items, totalPrecio } = useCart();
    const { moneda, setMoneda: sincronizarMoneda, precioDe, formatear, tasas } = useCurrency();
    // Se puede mirar en USD, pero el pedido solo se registra en CLP o COP
    const monedaPedido = moneda === 'COP' ? 'COP' : 'CLP';
    const [searchParams] = useSearchParams();

    const [tipoEntrega, setTipoEntrega] = useState('envio'); // 'envio' | 'retiro'
    const [pais, setPais] = useState('Chile');
    const [metodoEnvio, setMetodoEnvio] = useState('calama');
    const [tarifaBackend, setTarifaBackend] = useState(null);

    const [ubicando, setUbicando] = useState(false);
    const [mensajeUbicacion, setMensajeUbicacion] = useState(null);

    const [form, setForm] = useState({
        email: '',
        novedades: false, // el consentimiento no debe venir premarcado
        nombre: '',
        apellidos: '',
        direccion: '',
        depto: '',
        ciudad: 'Calama',
        region: 'Antofagasta',
        telefono: '',
    });

    const [procesando, setProcesando] = useState(false);
    const [errorPago, setErrorPago] = useState(
        searchParams.get('pago') === 'rechazado'
            ? 'El pago en Mercado Pago fue rechazado o cancelado. Puedes intentarlo nuevamente.'
            : null
    );

    // Consulta tarifa oficial en Django al cambiar entrega, país o método
    useEffect(() => {
        if (items.length === 0) return;
        let activo = true;
        const ciudadConsulta = tipoEntrega === 'retiro' ? 'retiro' : metodoEnvio;

        axios
            .get(`${API_URL}/api/envios/tarifa/`, {
                params: { ciudad: ciudadConsulta, pais, tipo_entrega: tipoEntrega },
            })
            .then((res) => {
                if (activo) setTarifaBackend(res.data);
            })
            .catch(() => {
                if (activo) setTarifaBackend(null);
            });

        return () => {
            activo = false;
        };
    }, [tipoEntrega, pais, metodoEnvio, items.length]);

    const handlePaisChange = (nuevoPais) => {
    setPais(nuevoPais);
    setMensajeUbicacion(null);

    if (nuevoPais === 'Colombia') {
        setMetodoEnvio('bogota');
        setForm((prev) => ({ ...prev, ciudad: 'Bogotá', region: 'Cundinamarca' }));
        if (sincronizarMoneda) sincronizarMoneda('COP');
    } else {
        setMetodoEnvio('calama');
        setForm((prev) => ({ ...prev, ciudad: 'Calama', region: 'Antofagasta' }));
        if (sincronizarMoneda) sincronizarMoneda('CLP');
    }
};

    const detectarUbicacion = () => {
        if (!navigator.geolocation) {
            setMensajeUbicacion('Tu navegador no soporta geolocalización.');
            return;
        }
        setUbicando(true);
        setMensajeUbicacion(null);

        navigator.geolocation.getCurrentPosition(
            async ({ coords }) => {
                try {
                    const res = await fetch(
                        `https://nominatim.openstreetmap.org/reverse?format=json&lat=${coords.latitude}&lon=${coords.longitude}&accept-language=es`
                    );
                    const data = await res.json();
                    const addr = data.address || {};
                    const ciudadDet = addr.city || addr.town || addr.village || addr.municipality || '';
                    const regionDet = addr.state || '';
                    const paisDet = (addr.country || '').toLowerCase().includes('colombia') ? 'Colombia' : 'Chile';

                    setPais(paisDet);
                    const cNorm = ciudadDet.toLowerCase();
                    if (paisDet === 'Colombia') {
                        setMetodoEnvio(cNorm.includes('medell') ? 'medellin' : 'bogota');
                        if (sincronizarMoneda) sincronizarMoneda('COP');
                    } else {
                        setMetodoEnvio(cNorm.includes('calama') ? 'calama' : cNorm.includes('santiago') ? 'santiago' : 'standard');
                        if (sincronizarMoneda) sincronizarMoneda('CLP');
                    }

                    setForm((prev) => ({
                        ...prev,
                        ciudad: ciudadDet || prev.ciudad,
                        region: regionDet || prev.region,
                    }));
                    setMensajeUbicacion(`Ubicación detectada: ${ciudadDet || regionDet}, ${paisDet}`);
                } catch {
                    setMensajeUbicacion('No pudimos detectar tu ciudad. Selecciónala manualmente.');
                } finally {
                    setUbicando(false);
                }
            },
            () => {
                setMensajeUbicacion('Permiso de ubicación denegado. Selecciona tu destino manualmente.');
                setUbicando(false);
            },
            { timeout: 8000 }
        );
    };

    const handleChange = (e) => {
        const { name, value, type, checked } = e.target;
        setForm((prev) => ({ ...prev, [name]: type === 'checkbox' ? checked : value }));
    };

    const convertirAMonedaActiva = (monto, monedaOrigen) => {
        if (monedaOrigen === moneda) return monto;
        const enClp = monedaOrigen === 'COP' ? Math.round(monto / tasas.COP) : monto;
        if (moneda === 'CLP') return enClp;
        if (moneda === 'COP') return Math.round(enClp * tasas.COP);
        return Number((enClp * tasas.USD).toFixed(2));
    };

    const metodosDisponibles = METODOS_POR_PAIS[pais] || METODOS_POR_PAIS.Chile;
    const costoEnvio =
        tipoEntrega === 'retiro'
            ? 0
            : tarifaBackend
                ? convertirAMonedaActiva(tarifaBackend.costo, tarifaBackend.moneda)
                : 0;

    const totalFinal = totalPrecio + costoEnvio;
    const ivaIncluido = moneda === 'CLP' ? Math.round(totalPrecio - totalPrecio / 1.19) : null;

    const handlePagar = async (e) => {
        e.preventDefault();
        setErrorPago(null);
        setProcesando(true);

        const direccionCompleta =
            tipoEntrega === 'retiro'
                ? `Retiro en tienda (Calama) (Tel: ${form.telefono})`
                : `${form.direccion}${form.depto ? `, ${form.depto}` : ''} - ${form.ciudad}, ${form.region} (Tel: ${form.telefono})`;

        try {
            const res = await axios.post(`${API_URL}/api/pagos/mercadopago/crear/`, {
                nombre_cliente: `${form.nombre} ${form.apellidos}`.trim(),
                email: form.email.trim().toLowerCase(),
                direccion: direccionCompleta,
                ciudad: tipoEntrega === 'retiro' ? 'retiro' : metodoEnvio,
                pais,
                tipo_entrega: tipoEntrega,
                moneda: monedaPedido,
                items: items.map((i) => ({ id: i.id, cantidad: i.cantidad })),
            });

            if (res.data?.init_point) {
                window.location.href = res.data.init_point;
            } else {
                setErrorPago('Mercado Pago no devolvió la URL de pago.');
                setProcesando(false);
            }
        } catch (err) {
            setErrorPago(
                err.response?.data?.error ||
                    'No pudimos conectar con Mercado Pago. Verifica tu Access Token y el servidor Django.'
            );
            setProcesando(false);
        }
    };

    if (items.length === 0) {
        return (
            <div className="container my-5 text-center">
                <h2 className="catalog-title">No hay productos para pagar</h2>
                <Link to="/" className="btn btn-add mt-3" style={{ width: 'auto', padding: '10px 28px' }}>
                    Volver al catálogo
                </Link>
            </div>
        );
    }

    return (
        <div className="container my-4 pb-5">
            <div className="mb-3">
                <Link to="/carrito" className="small text-decoration-none" style={{ color: '#5b2c82' }}>
                    ← Volver al carrito
                </Link>
            </div>

            {errorPago && (
                <div className="alert alert-danger border-0 small mb-4">
                    <i className="bi bi-exclamation-triangle me-2"></i>
                    {errorPago}
                </div>
            )}

            <div className="row g-5">
                {/* Columna izquierda: Formulario estilo tienda oficial */}
                <div className="col-lg-7">
                    <form onSubmit={handlePagar}>
                        {/* Contacto */}
                        <h5 className="fw-bold mb-3" style={{ color: '#5b2c82' }}>Contacto</h5>
                        <div className="mb-2">
                            <input
                                type="email"
                                name="email"
                                maxLength={254}
                                className="form-control"
                                placeholder="Correo electrónico (recibirás tu comprobante PDF)"
                                required
                                value={form.email}
                                onChange={handleChange}
                            />
                        </div>
                        <div className="form-check mb-4">
                            <input
                                type="checkbox"
                                className="form-check-input"
                                id="chkNovedades"
                                name="novedades"
                                checked={form.novedades}
                                onChange={handleChange}
                            />
                            <label className="form-check-label small text-muted" htmlFor="chkNovedades">
                                Enviarme novedades y ofertas por correo electrónico
                            </label>
                        </div>

                        {/* Entrega: Envío vs Retiro */}
                        <div className="d-flex justify-content-between align-items-center mb-3">
                            <h5 className="fw-bold m-0" style={{ color: '#5b2c82' }}>Entrega</h5>
                            {tipoEntrega === 'envio' && (
                                <button
                                    type="button"
                                    className="btn btn-sm rounded-pill px-3"
                                    style={{ border: '1px solid #5b2c82', color: '#5b2c82', fontSize: '0.78rem' }}
                                    onClick={detectarUbicacion}
                                    disabled={ubicando}
                                >
                                    <i className="bi bi-geo-alt me-1"></i>
                                    {ubicando ? 'Detectando...' : 'Detectar mi ubicación'}
                                </button>
                            )}
                        </div>

                        <div className="btn-group w-100 mb-3" role="group">
                            <button
                                type="button"
                                className={`btn py-2 ${tipoEntrega === 'envio' ? 'text-white fw-bold' : 'btn-outline-secondary'}`}
                                style={tipoEntrega === 'envio' ? { backgroundColor: '#5b2c82', borderColor: '#5b2c82' } : {}}
                                onClick={() => setTipoEntrega('envio')}
                            >
                                <i className="bi bi-truck me-2"></i>Envío
                            </button>
                            <button
                                type="button"
                                className={`btn py-2 ${tipoEntrega === 'retiro' ? 'text-white fw-bold' : 'btn-outline-secondary'}`}
                                style={tipoEntrega === 'retiro' ? { backgroundColor: '#5b2c82', borderColor: '#5b2c82' } : {}}
                                onClick={() => setTipoEntrega('retiro')}
                            >
                                <i className="bi bi-shop me-2"></i>Retiro
                            </button>
                        </div>

                        {mensajeUbicacion && (
                            <p className="small text-muted mb-3">
                                <i className="bi bi-pin-map me-1"></i>
                                {mensajeUbicacion}
                            </p>
                        )}

                        {tipoEntrega === 'envio' ? (
                            <>
                                <div className="mb-3">
                                    <label className="form-label small text-muted mb-1">País / Región</label>
                                    <select
                                        className="form-select"
                                        value={pais}
                                        onChange={(e) => handlePaisChange(e.target.value)}
                                    >
                                        <option value="Chile">Chile</option>
                                        <option value="Colombia">Colombia</option>
                                    </select>
                                </div>

                                <div className="row g-2 mb-3">
                                    <div className="col-md-6">
                                        <input
                                            type="text"
                                            name="nombre"
                                            maxLength={60}
                                            className="form-control"
                                            placeholder="Nombre"
                                            required
                                            value={form.nombre}
                                            onChange={handleChange}
                                        />
                                    </div>
                                    <div className="col-md-6">
                                        <input
                                            type="text"
                                            name="apellidos"
                                            maxLength={59}
                                            className="form-control"
                                            placeholder="Apellidos"
                                            required
                                            value={form.apellidos}
                                            onChange={handleChange}
                                        />
                                    </div>
                                </div>

                                <div className="mb-3">
                                    <input
                                        type="text"
                                        name="direccion"
                                        maxLength={75}
                                        className="form-control"
                                        placeholder="Dirección"
                                        required
                                        value={form.direccion}
                                        onChange={handleChange}
                                    />
                                </div>

                                <div className="mb-3">
                                    <input
                                        type="text"
                                        name="depto"
                                        maxLength={30}
                                        className="form-control"
                                        placeholder="Casa, apartamento, etc. (opcional)"
                                        value={form.depto}
                                        onChange={handleChange}
                                    />
                                </div>

                                <div className="row g-2 mb-3">
                                    <div className="col-md-6">
                                        <input
                                            type="text"
                                            name="ciudad"
                                            maxLength={30}
                                            className="form-control"
                                            placeholder="Ciudad"
                                            required
                                            value={form.ciudad}
                                            onChange={handleChange}
                                        />
                                    </div>
                                    <div className="col-md-6">
                                        <input
                                            type="text"
                                            name="region"
                                            maxLength={30}
                                            className="form-control"
                                            placeholder={pais === 'Chile' ? 'Región' : 'Departamento'}
                                            required
                                            value={form.region}
                                            onChange={handleChange}
                                        />
                                    </div>
                                </div>

                                <div className="mb-4">
                                    <input
                                        type="tel"
                                        name="telefono"
                                        maxLength={20}
                                        className="form-control"
                                        placeholder="Teléfono"
                                        required
                                        value={form.telefono}
                                        onChange={handleChange}
                                    />
                                </div>

                                {/* Métodos de envío */}
                                <h5 className="fw-bold mb-3" style={{ color: '#5b2c82' }}>Métodos de envío</h5>
                                <div className="d-flex flex-column gap-2 mb-4">
                                    {metodosDisponibles.map((m) => {
                                        const seleccionado = metodoEnvio === m.id;
                                        return (
                                            <label
                                                key={m.id}
                                                className="d-flex justify-content-between align-items-center p-3 rounded-3"
                                                style={{
                                                    cursor: 'pointer',
                                                    border: seleccionado ? '2px solid #5b2c82' : '1px solid #dee2e6',
                                                    backgroundColor: seleccionado ? '#f8f5fb' : '#fff',
                                                }}
                                            >
                                                <div className="d-flex align-items-start gap-2">
                                                    <input
                                                        type="radio"
                                                        name="metodoEnvio"
                                                        checked={seleccionado}
                                                        onChange={() => {
                                                            setMetodoEnvio(m.id);
                                                            if (m.id === 'calama') setForm((p) => ({ ...p, ciudad: 'Calama', region: 'Antofagasta' }));
                                                            if (m.id === 'santiago') setForm((p) => ({ ...p, ciudad: 'Santiago', region: 'Metropolitana' }));
                                                            if (m.id === 'bogota') setForm((p) => ({ ...p, ciudad: 'Bogotá', region: 'Cundinamarca' }));
                                                            if (m.id === 'medellin') setForm((p) => ({ ...p, ciudad: 'Medellín', region: 'Antioquia' }));
                                                        }}
                                                        className="mt-1"
                                                    />
                                                    <div>
                                                        <div className="fw-semibold">{m.titulo}</div>
                                                        <div className="small text-muted">{m.subtitulo}</div>
                                                    </div>
                                                </div>
                                                <strong>{formatear(convertirAMonedaActiva(m.costo, m.moneda))}</strong>
                                            </label>
                                        );
                                    })}
                                </div>
                            </>
                        ) : (
                            <div className="p-3 rounded-3 mb-4" style={{ backgroundColor: '#f8f5fb', border: '1px solid #e6dcf0' }}>
                                <div className="fw-bold mb-1" style={{ color: '#5b2c82' }}>Retiro en punto Jade Aromas (Calama)</div>
                                <p className="small text-muted mb-3">
                                    Costo: <strong>Gratis</strong>. Te avisaremos por correo cuando tu pedido esté listo.
                                </p>
                                <div className="row g-2">
                                    <div className="col-md-6">
                                        <input
                                            type="text"
                                            name="nombre"
                                            maxLength={60}
                                            className="form-control form-control-sm"
                                            placeholder="Nombre"
                                            required
                                            value={form.nombre}
                                            onChange={handleChange}
                                        />
                                    </div>
                                    <div className="col-md-6">
                                        <input
                                            type="text"
                                            name="apellidos"
                                            maxLength={59}
                                            className="form-control form-control-sm"
                                            placeholder="Apellidos"
                                            required
                                            value={form.apellidos}
                                            onChange={handleChange}
                                        />
                                    </div>
                                    <div className="col-12 mt-2">
                                        <input
                                            type="tel"
                                            name="telefono"
                                            maxLength={20}
                                            className="form-control form-control-sm"
                                            placeholder="Teléfono de contacto"
                                            required
                                            value={form.telefono}
                                            onChange={handleChange}
                                        />
                                    </div>
                                </div>
                            </div>
                        )}

                        {/* Pago */}
                        <h5 className="fw-bold mb-1" style={{ color: '#5b2c82' }}>Pago</h5>
                        <p className="small text-muted mb-3">
                            Todas las transacciones son seguras y están encriptadas. No almacenamos datos de tarjeta.
                        </p>

                        <div className="rounded-3 overflow-hidden mb-4" style={{ border: '2px solid #5b2c82' }}>
                            <div
                                className="d-flex justify-content-between align-items-center p-3"
                                style={{ backgroundColor: '#f8f5fb' }}
                            >
                                <div className="d-flex align-items-center gap-2">
                                    <input type="radio" checked readOnly />
                                    <span className="fw-semibold">Mercado Pago | Tarjetas de crédito y débito</span>
                                </div>
                                <span className="badge text-bg-light border">VISA · Mastercard</span>
                            </div>
                            <div className="p-3 text-center bg-white small text-muted border-top">
                                Se te redirigirá a <strong>Mercado Pago</strong> para completar tu compra de forma segura.
                                El cobro se realiza en pesos chilenos (CLP).
                            </div>
                        </div>

                        <button
                            type="submit"
                            className="btn btn-add w-100 py-3 fs-6 fw-bold"
                            disabled={procesando}
                        >
                            {procesando ? 'Redirigiendo a Mercado Pago...' : 'Pagar ahora'}
                        </button>
                    </form>
                </div>

                {/* Columna derecha: Resumen fijo del pedido */}
                <div className="col-lg-5">
                    <div className="cart-summary p-4" style={{ position: 'sticky', top: '24px' }}>
                        <h5 className="fw-bold mb-4" style={{ color: '#5b2c82' }}>Resumen del pedido</h5>

                        <div className="d-flex flex-column gap-3 mb-4">
                            {items.map((item) => (
                                <div key={item.id} className="d-flex align-items-center justify-content-between gap-3">
                                    <div className="d-flex align-items-center gap-3">
                                        <div className="position-relative" style={{ width: '58px', height: '58px' }}>
                                            {item.imagen ? (
                                                <img
                                                    src={item.imagen}
                                                    alt={item.nombre}
                                                    className="w-100 h-100 rounded border object-fit-cover"
                                                />
                                            ) : (
                                                <div className="w-100 h-100 rounded border bg-light d-flex align-items-center justify-content-center small text-muted">
                                                    Img
                                                </div>
                                            )}
                                            <span
                                                className="position-absolute top-0 start-100 translate-middle badge rounded-pill bg-dark"
                                                style={{ fontSize: '0.7rem' }}
                                            >
                                                {item.cantidad}
                                            </span>
                                        </div>
                                        <span className="small fw-semibold">{item.nombre}</span>
                                    </div>
                                    <span className="small fw-semibold">
                                        {formatear(precioDe(item) * item.cantidad)}
                                    </span>
                                </div>
                            ))}
                        </div>

                        <hr />

                        <div className="d-flex justify-content-between small mb-2">
                            <span className="text-muted">Subtotal</span>
                            <span>{formatear(totalPrecio)}</span>
                        </div>
                        <div className="d-flex justify-content-between small mb-3">
                            <span className="text-muted">Envío</span>
                            <span>{tipoEntrega === 'retiro' ? 'Gratis' : formatear(costoEnvio)}</span>
                        </div>

                        <hr />

                        <div className="d-flex justify-content-between align-items-baseline">
                            <span className="fs-5 fw-bold">Total</span>
                            <div className="text-end">
                                <span className="small text-muted me-2">{moneda}</span>
                                <span className="fs-4 fw-bold" style={{ color: '#5b2c82' }}>
                                    {formatear(totalFinal)}
                                </span>
                            </div>
                        </div>

                        {ivaIncluido !== null && (
                            <p className="small text-muted mb-0 mt-1">
                                Incluye {formatear(ivaIncluido)} de impuestos
                            </p>
                        )}
                    </div>
                </div>
            </div>
        </div>
    );
};

export default Checkout;
