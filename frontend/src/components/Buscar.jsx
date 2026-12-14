import { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import axios from 'axios';
import { useCart } from '../context/CartContext';
import { useCurrency } from '../context/CurrencyContext';

const API_URL = import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:8000';

const Buscar = () => {
    const [params] = useSearchParams();
    const consulta = (params.get('q') || '').trim().slice(0, 60);

    const [productos, setProductos] = useState([]);
    const [cargando, setCargando] = useState(true);
    const [error, setError] = useState(null);
    const [agregadoId, setAgregadoId] = useState(null);

    const { agregar } = useCart();
    const { precioDe, formatear } = useCurrency();

    useEffect(() => {
        if (consulta.length < 2) {
            setProductos([]);
            setCargando(false);
            return;
        }
        const controller = new AbortController();
        setCargando(true);
        setError(null);

        axios.get(`${API_URL}/api/buscar/`, {
            params: { q: consulta, limite: 48 },
            signal: controller.signal,
        })
            .then(res => setProductos(Array.isArray(res.data) ? res.data : []))
            .catch(err => {
                if (axios.isCancel(err)) return;
                setError('No pudimos buscar en este momento. Intenta nuevamente en unos minutos.');
            })
            .finally(() => {
                if (!controller.signal.aborted) setCargando(false);
            });

        return () => controller.abort();
    }, [consulta]);

    const handleAgregar = (producto) => {
        agregar(producto);
        setAgregadoId(producto.id);
        setTimeout(() => setAgregadoId(null), 1200);
    };

    return (
        <div className="container mb-5 mt-4">
            <h2 className="catalog-title">
                {consulta.length >= 2 ? `Resultados para “${consulta}”` : 'Buscar productos'}
            </h2>

            {consulta.length < 2 && (
                <p className="text-muted">Usa la lupa del menú y escribe al menos 2 letras.</p>
            )}

            {cargando && consulta.length >= 2 && (
                <div className="text-center my-5" role="status">
                    <div className="spinner-border" style={{ color: '#5b2c82' }}></div>
                </div>
            )}

            {!cargando && error && <div className="alert alert-danger border-0">{error}</div>}

            {!cargando && !error && consulta.length >= 2 && productos.length === 0 && (
                <div className="alert border-0 mt-4" style={{ backgroundColor: '#E3EBE6', color: '#2C3E50' }}>
                    No encontramos productos para “{consulta}”. Prueba con otra palabra o explora las categorías:{' '}
                    <Link to="/categoria/aromaterapia">Aromaterapia</Link> ·{' '}
                    <Link to="/categoria/gemoterapia">Gemoterapia</Link>
                </div>
            )}

            {!cargando && !error && productos.length > 0 && (
                <>
                    <p className="text-muted small">
                        {productos.length} {productos.length === 1 ? 'producto encontrado' : 'productos encontrados'}
                    </p>
                    <div className="row row-cols-1 row-cols-sm-2 row-cols-lg-4 g-4">
                        {productos.map(producto => (
                            <div className="col" key={producto.id}>
                                <div className="card product-card p-3 h-100 d-flex flex-column">
                                    <Link to={`/producto/${producto.id}`} className="product-link">
                                        <div className="product-img">
                                            <span className="badge-offer">{producto.categoria_nombre}</span>
                                            {producto.imagen
                                                ? <img src={producto.imagen} alt={producto.nombre} loading="lazy" />
                                                : <span className="text-muted">Sin imagen</span>}
                                        </div>
                                        <h5 className="product-title" title={producto.nombre}>{producto.nombre}</h5>
                                    </Link>
                                    <p className="product-format text-truncate" title={producto.descripcion}>
                                        {producto.descripcion}
                                    </p>
                                    <div className="mt-auto">
                                        <div className="product-price-container">
                                            <span className="price-new">{formatear(precioDe(producto))}</span>
                                        </div>
                                        <button
                                            type="button"
                                            className="btn btn-add"
                                            disabled={producto.stock === 0}
                                            onClick={() => handleAgregar(producto)}
                                        >
                                            {producto.stock === 0
                                                ? 'Agotado'
                                                : agregadoId === producto.id ? '¡Añadido!' : 'Añadir al carrito'}
                                        </button>
                                    </div>
                                </div>
                            </div>
                        ))}
                    </div>
                </>
            )}
        </div>
    );
};

export default Buscar;
