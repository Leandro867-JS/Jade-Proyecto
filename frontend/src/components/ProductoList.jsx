import { useState, useEffect } from 'react';
import { Link, useParams } from 'react-router-dom';
import axios from 'axios';
import { useCart } from '../context/CartContext';
import { useCurrency } from '../context/CurrencyContext';
import bannerJade from '../assets/image.png';
import Revelar from './revelar';

const API_URL = import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:8000';

const TESTIMONIOS = [
    {
        bandera: 'https://flagcdn.com/w40/co.png',
        pais: 'Colombia',
        autor: 'Melany T.',
        texto: 'Quería mejorar el ambiente en mi casa, compré un difusor y un aceite concentrado de "BUENA VIBRA", además del olor delicioso de la casa, ¡todos hemos estado más tranquilos!'
    },
    {
        bandera: 'https://flagcdn.com/w40/co.png',
        pais: 'Colombia',
        autor: 'Melany T.',
        texto: 'Compré un "Alquimia" para tratar una molestia que no se me quitaba con nada, ¡este aceite es milagroso! ¡Muchas gracias!'
    },
    {
        bandera: 'https://flagcdn.com/w40/cl.png',
        pais: 'Chile',
        autor: 'Carmen C.',
        texto: 'Hola mi doc, quería comentarle que mi sobrina utilizó la esencia "Sueña" ayer en la noche y mi hermana comenta que cayó profunda, durmió toda la noche sin problema. ¡Gracias ♡!'
    }
];

const CATEGORIAS = [
    { link: '/categoria/aromaterapia', icono: 'bi-droplet-half', titulo: 'Mezclas de aceites esenciales', texto: 'Mezclas de aceites esenciales Jade' },
    { link: '/categoria/gemoterapia', icono: 'bi-gem', titulo: 'Piedras Naturales Gemoterapia', texto: 'Piedras Naturales' },
    { link: '/alquimia', icono: 'bi-stars', titulo: 'Alquimia & Asesoría', texto: 'Sesiones personalizadas' },
];

const ProductoList = () => {
    const [productos, setProductos] = useState([]);
    const [cargando, setCargando] = useState(true);
    const [error, setError] = useState(null);
    const [agregadoId, setAgregadoId] = useState(null);
    const [paginaCarrusel, setPaginaCarrusel] = useState(0);
    const [direccion, setDireccion] = useState(1);
    const [pausado, setPausado] = useState(false);

    const { nombre } = useParams();
    const { agregar } = useCart();
    const { precioDe, formatear } = useCurrency();

    const ITEMS_POR_VISTA = 4;

    useEffect(() => {
        const controller = new AbortController();
        setCargando(true);
        setError(null);
        setPaginaCarrusel(0);

        axios.get(`${API_URL}/api/productos/`, {
            params: nombre ? { categoria: nombre } : {},
            signal: controller.signal,
        })
            .then(res => setProductos(Array.isArray(res.data) ? res.data : res.data.results ?? []))
            .catch(err => {
                if (axios.isCancel(err)) return;
                console.error('Error consultando la API:', err);
                setError('No pudimos cargar los productos. Intenta nuevamente en unos minutos.');
            })
            .finally(() => setCargando(false));

        return () => controller.abort();
    }, [nombre]);

    const handleAgregar = (producto) => {
        agregar(producto);
        setAgregadoId(producto.id);
        setTimeout(() => setAgregadoId(null), 1200);
    };

    const totalPaginas = Math.ceil(productos.length / ITEMS_POR_VISTA);
    const moverCarrusel = (paso) => {
        setDireccion(paso);
        setPaginaCarrusel(prev => (prev + paso + totalPaginas) % totalPaginas);
    };
    const avanzarCarrusel = () => moverCarrusel(1);
    const retrocederCarrusel = () => moverCarrusel(-1);

    // Avanza solo cada 7 s; se detiene con el cursor encima o si el sistema pide menos movimiento
    useEffect(() => {
        const sinMovimiento = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
        if (nombre || pausado || sinMovimiento || totalPaginas < 2) return;
        const reloj = setTimeout(() => moverCarrusel(1), 7000);
        return () => clearTimeout(reloj);
    }, [nombre, pausado, totalPaginas, paginaCarrusel]);

    const productosVisibles = nombre
        ? productos
        : productos.slice(
            paginaCarrusel * ITEMS_POR_VISTA,
            paginaCarrusel * ITEMS_POR_VISTA + ITEMS_POR_VISTA
        );

    const renderTarjetaProducto = (producto, indice) => (
        <div
            className="col diapositiva"
            key={producto.id}
            style={{ animationDelay: `${(indice % 4) * 80}ms`, '--desde': `${direccion * 30}px` }}
        >
            <div className="card product-card p-3 h-100 d-flex flex-column">
                <Link to={`/producto/${producto.id}`} className="product-link">
                    <div className="product-img">
                        <span className="badge-offer">{producto.categoria_nombre}</span>
                        {producto.imagen ? (
                            <img src={producto.imagen} alt={producto.nombre} loading="lazy" />
                        ) : (
                            <span className="text-muted">Sin imagen</span>
                        )}
                    </div>
                    <h5 className="product-title" title={producto.nombre}>
                        {producto.nombre}
                    </h5>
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
                        className={`btn btn-add ${agregadoId === producto.id ? 'hecho' : ''}`}
                        disabled={producto.stock === 0}
                        onClick={() => handleAgregar(producto)}
                    >
                        {producto.stock === 0
                            ? 'Agotado'
                            : agregadoId === producto.id
                                ? '¡Añadido!'
                                : 'Añadir al carrito'}
                    </button>
                </div>
            </div>
        </div>
    );

    return (
        <>
            {!nombre && (
                <section className="hero">
                    <span className="bruma b1" aria-hidden="true"></span>
                    <span className="bruma b2" aria-hidden="true"></span>
                    <span className="bruma b3" aria-hidden="true"></span>
                    <div className="container">
                        <div className="contenido hero-centro">
                            <h1>Jade Aromas Que Sanan</h1>
                            <p className="hero-texto">
                                Mezclas de aceites esenciales, piedras naturales y sesiones personalizadas
                                para acompañar cómo te sientes.
                            </p>
                            <div>
                                <Link to="/categoria/aromaterapia" className="boton-jade me-3">Ver mezclas</Link>
                                <Link to="/alquimia" className="enlace-jade">Agendar una sesión</Link>
                            </div>
                        </div>
                    </div>
                </section>
            )}

            <div
                className="container mb-5 mt-4"
                onMouseEnter={() => setPausado(true)}
                onMouseLeave={() => setPausado(false)}
                onFocus={() => setPausado(true)}
                onBlur={() => setPausado(false)}
            >
                <div className="d-flex justify-content-between align-items-center">
                    <h2 className="catalog-title text-capitalize mb-4">
                        {nombre ?? 'Mezclas y Cristales Destacados'}
                    </h2>

                    {/* Controles del carrusel solo en Inicio cuando hay más de 4 productos */}
                    {!nombre && productos.length > ITEMS_POR_VISTA && (
                        <div className="d-flex align-items-center gap-2">
                            <button
                                type="button"
                                className="carousel-nav-btn"
                                onClick={retrocederCarrusel}
                                aria-label="Anterior"
                            >
                                <i className="bi bi-chevron-left"></i>
                            </button>
                            <span className="small text-muted fw-bold px-2">
                                {paginaCarrusel + 1} / {totalPaginas}
                            </span>
                            <button
                                type="button"
                                className="carousel-nav-btn"
                                onClick={avanzarCarrusel}
                                aria-label="Siguiente"
                            >
                                <i className="bi bi-chevron-right"></i>
                            </button>
                        </div>
                    )}
                </div>

                {cargando && (
                    <div className="row row-cols-1 row-cols-sm-2 row-cols-lg-4 g-4" role="status">
                        <span className="visually-hidden">Cargando productos...</span>
                        {[0, 1, 2, 3].map(i => <div className="col" key={i}><div className="esqueleto"></div></div>)}
                    </div>
                )}

                {!cargando && error && (
                    <div className="alert alert-danger text-center border-0">
                        <i className="bi bi-exclamation-triangle me-2"></i>
                        {error}
                    </div>
                )}

                {!cargando && !error && productos.length === 0 && (
                    <div className="alert alert-info text-center mt-4 border-0" style={{ backgroundColor: '#E3EBE6', color: '#2C3E50' }}>
                        <i className="bi bi-info-circle me-2"></i>
                        Aún no tenemos productos en esta categoría, ¡vuelve pronto!
                    </div>
                )}

                {!cargando && !error && productos.length > 0 && (
                    <div className="row row-cols-1 row-cols-sm-2 row-cols-lg-4 g-4">
                        {productosVisibles.map(renderTarjetaProducto)}
                    </div>
                )}
            </div>

            {/* Secciones exclusivas de la portada de Inicio */}
            {!nombre && (
                <>
                    {/* Banner inspiracional */}
                    <section
                        className="jade-hero-banner my-5 d-flex align-items-center justify-content-center"
                        style={{ backgroundImage: `url(${bannerJade})` }}
                    >
                        <div className="container text-center text-white py-5">
                        
                        </div>
                    </section>

                    {/* Sección: Nuestros Productos (Categorías principales) */}
                    <section className="container my-5">
                        <h2 className="catalog-title mb-4">Nuestros Productos</h2>
                        <div className="row g-4">
                            {CATEGORIAS.map((c, i) => (
                                <Revelar className="col-md-4" retraso={i * 120} key={c.link}>
                                    <Link to={c.link} className="category-tile text-decoration-none">
                                        <div className="mosaico">
                                            <i className={`bi ${c.icono} display-3`}></i>
                                            <h4 className="mt-3 mb-1 fw-bold">{c.titulo}</h4>
                                            <p className="mb-0 small">{c.texto}</p>
                                        </div>
                                    </Link>
                                </Revelar>
                            ))}
                        </div>
                    </section>

                    {/* Sección: Nuestros usuarios (Testimonios) */}
                    <section className="jade-reviews-section py-5 mt-5">
                        <div className="container py-3">
                            <h2 className="text-white fw-light mb-4">Nuestros usuarios</h2>
                            <div className="row g-4">
                                {TESTIMONIOS.map((t, index) => (
                                    <Revelar className="col-md-4" retraso={index * 120} key={index}>
                                        <div className="review-card p-4 rounded-3 h-100 d-flex flex-column justify-content-between">
                                            <div className="position-relative d-flex justify-content-center align-items-center mb-3">
                                                <div style={{ color: '#9c4dcc', letterSpacing: '3px', fontSize: '1.1rem' }}>
                                                    ★★★★★
                                                </div>
                                                <img
                                                    src={t.bandera}
                                                    alt={t.pais}
                                                    className="review-flag position-absolute end-0"
                                                />
                                            </div>
                                            <p className="small text-center text-muted mb-4 px-2">{t.texto}</p>
                                            <div
                                                className="text-end fst-italic fw-semibold"
                                                style={{ fontFamily: "'Brush Script MT', cursive", fontSize: '1.35rem', color: '#444' }}
                                            >
                                                {t.autor}
                                            </div>
                                        </div>
                                    </Revelar>
                                ))}
                            </div>
                        </div>
                    </section>
                </>
            )}
        </>
    );
};

export default ProductoList;