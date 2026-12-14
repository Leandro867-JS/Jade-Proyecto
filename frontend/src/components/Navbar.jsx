import { useEffect, useRef, useState } from 'react';
import { Link, NavLink, useLocation, useNavigate } from 'react-router-dom';
import axios from 'axios';
import logoJade from '../assets/logo.avif';
import { useCart } from '../context/CartContext';
import { useCurrency, MONEDAS } from '../context/CurrencyContext';
import { useAuth } from '../context/AuthContext';
import '../cuentas.css';

const API_URL = import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:8000';

const MENSAJES = [
    { largo: 'Aceites esenciales, piedras naturales, reiki, asesoría personalizada', corto: 'Aceites, piedras y reiki' },
    { largo: 'Envíos en Chile y Colombia', corto: 'Envíos en Chile y Colombia' },
];

const Navbar = () => {
    const { totalItems } = useCart();
    const { moneda, setMoneda, precioDe, formatear } = useCurrency();
    const { usuario } = useAuth();
    const navegar = useNavigate();
    const { pathname } = useLocation();

    const [menuMoneda, setMenuMoneda] = useState(false);
    const monedaRef = useRef(null);

    // Buscador
    const [buscando, setBuscando] = useState(false);
    const [texto, setTexto] = useState('');
    const [sugerencias, setSugerencias] = useState([]);
    const [respondidoPara, setRespondidoPara] = useState('');
    const inputRef = useRef(null);
    const lupaRef = useRef(null);

    // Mensaje de la barra superior (cambia cada 6 s o con las flechas)
    const [mensaje, setMensaje] = useState(0);
    const pasarMensaje = (paso) => setMensaje(m => (m + paso + MENSAJES.length) % MENSAJES.length);
    useEffect(() => {
        const reloj = setTimeout(() => pasarMensaje(1), 6000);
        return () => clearTimeout(reloj);
    }, [mensaje]);

    // El menú se compacta al bajar (dos umbrales distintos para que no parpadee)
    const [compacta, setCompacta] = useState(false);
    useEffect(() => {
        const alDesplazar = () => setCompacta(c => (c ? window.scrollY > 10 : window.scrollY > 90));
        window.addEventListener('scroll', alDesplazar, { passive: true });
        return () => window.removeEventListener('scroll', alDesplazar);
    }, []);

    useEffect(() => {
        const cerrarFuera = (e) => {
            if (monedaRef.current && !monedaRef.current.contains(e.target)) {
                setMenuMoneda(false);
            }
        };
        document.addEventListener('mousedown', cerrarFuera);
        return () => document.removeEventListener('mousedown', cerrarFuera);
    }, []);

    // Al cambiar de página se cierra el buscador
    useEffect(() => {
        setBuscando(false);
        setTexto('');
    }, [pathname]);

    useEffect(() => {
        if (buscando) inputRef.current?.focus();
    }, [buscando]);

    // Sugerencias mientras se escribe (espera 300 ms y cancela la consulta anterior)
    useEffect(() => {
        const consulta = texto.trim();
        if (!buscando || consulta.length < 2) {
            setSugerencias([]);
            setRespondidoPara('');
            return;
        }
        const controller = new AbortController();
        const espera = setTimeout(() => {
            axios.get(`${API_URL}/api/buscar/`, {
                params: { q: consulta, limite: 5 },
                signal: controller.signal,
            })
                .then(res => {
                    setSugerencias(Array.isArray(res.data) ? res.data : []);
                    setRespondidoPara(consulta);
                })
                .catch(err => {
                    if (axios.isCancel(err)) return;
                    setSugerencias([]);
                    setRespondidoPara(consulta);
                });
        }, 300);
        return () => {
            clearTimeout(espera);
            controller.abort();
        };
    }, [texto, buscando]);

    const cerrarBuscador = () => {
        setBuscando(false);
        lupaRef.current?.focus();
    };

    const enviarBusqueda = (e) => {
        e.preventDefault();
        const consulta = texto.trim();
        if (consulta.length < 2) return;
        navegar(`/buscar?q=${encodeURIComponent(consulta)}`);
    };

    const consulta = texto.trim();
    const sinResultados = respondidoPara === consulta && consulta.length >= 2 && sugerencias.length === 0;

    return (
        <>
            <div className="top-bar">
                <button type="button" aria-label="Mensaje anterior" onClick={() => pasarMensaje(-1)}>
                    <i className="bi bi-chevron-left"></i>
                </button>
                <span key={mensaje} aria-live="polite">
                    <span className="d-none d-sm-inline">{MENSAJES[mensaje].largo}</span>
                    <span className="d-inline d-sm-none">{MENSAJES[mensaje].corto}</span>
                </span>
                <button type="button" aria-label="Mensaje siguiente" onClick={() => pasarMensaje(1)}>
                    <i className="bi bi-chevron-right"></i>
                </button>
            </div>

            <div className={`barra ${compacta ? 'compacta' : ''}`}>
            <nav className="navbar navbar-expand-lg navbar-custom">
                <div className="container-fluid align-items-center flex-wrap flex-lg-nowrap">
                    <button
                        className="navbar-toggler border-0 shadow-none d-lg-none"
                        type="button"
                        data-bs-toggle="offcanvas"
                        data-bs-target="#menuMovil"
                        aria-label="Abrir menú"
                    >
                        <i className="bi bi-list text-white" style={{ fontSize: '2rem' }}></i>
                    </button>

                    <Link className="navbar-brand mx-auto mx-lg-0 me-lg-4" to="/">
                        <div className="logo-placeholder">
                            <img src={logoJade} alt="Jade Aromas Logo" />
                        </div>
                    </Link>

                    <div className="collapse navbar-collapse justify-content-start d-none d-lg-flex">
                        <ul className="navbar-nav mb-2 mb-lg-0">
                            <li className="nav-item"><NavLink className="nav-link" to="/" end>Inicio</NavLink></li>
                            <li className="nav-item"><NavLink className="nav-link" to="/categoria/aromaterapia">Aromaterapia</NavLink></li>
                            <li className="nav-item"><NavLink className="nav-link" to="/categoria/gemoterapia">Gemoterapia</NavLink></li>
                            <li className="nav-item"><NavLink className="nav-link" to="/alquimia">Alquimia</NavLink></li>
                            <li className="nav-item"><NavLink className="nav-link" to="/contacto">Contacto</NavLink></li>
                        </ul>
                    </div>

                    <div className="header-icons mx-auto ms-lg-auto me-lg-0 mt-3 mt-lg-0">
                        <button
                            type="button"
                            className="icon-btn"
                            ref={lupaRef}
                            aria-label="Buscar productos"
                            aria-expanded={buscando}
                            aria-controls="panelBusqueda"
                            onClick={() => setBuscando(abierto => !abierto)}
                        >
                            <i className={`bi ${buscando ? 'bi-x-lg' : 'bi-search'}`}></i>
                        </button>

                        <Link
                            to={usuario ? '/cuenta' : '/ingresar'}
                            className={`icon-btn cart-link ${usuario ? 'con-sesion' : ''}`}
                            aria-label={usuario ? `Mi cuenta (${usuario.nombre})` : 'Iniciar sesión'}
                        >
                            <i className="bi bi-person"></i>
                        </Link>

                        <div className="currency-wrapper" ref={monedaRef}>
                            <button
                                type="button"
                                className="icon-btn currency-selector"
                                aria-haspopup="listbox"
                                aria-expanded={menuMoneda}
                                onClick={() => setMenuMoneda(abierto => !abierto)}
                            >
                                {moneda} <i className="bi bi-caret-down-fill" style={{ fontSize: '0.7rem' }}></i>
                            </button>

                            {menuMoneda && (
                                <ul className="currency-menu" role="listbox">
                                    {Object.entries(MONEDAS).map(([codigo, { nombre }]) => (
                                        <li key={codigo}>
                                            <button
                                                type="button"
                                                role="option"
                                                aria-selected={codigo === moneda}
                                                className={codigo === moneda ? 'activa' : ''}
                                                onClick={() => {
                                                    setMoneda(codigo);
                                                    setMenuMoneda(false);
                                                }}
                                            >
                                                <strong>{codigo}</strong>
                                                <span>{nombre}</span>
                                            </button>
                                        </li>
                                    ))}
                                </ul>
                            )}
                        </div>

                        <Link to="/carrito" className="icon-btn cart-link" aria-label={`Carrito: ${totalItems} productos`}>
                            <i className="bi bi-cart3"></i>
                            {totalItems > 0 && <span className="cart-badge" key={totalItems}>{totalItems}</span>}
                        </Link>
                    </div>
                </div>
            </nav>

            {buscando && (
                <div
                    className="buscador"
                    id="panelBusqueda"
                    onKeyDown={(e) => { if (e.key === 'Escape') cerrarBuscador(); }}
                >
                    <div className="container">
                        <form className="buscador-form" role="search" onSubmit={enviarBusqueda}>
                            <i className="bi bi-search" aria-hidden="true"></i>
                            <input
                                ref={inputRef}
                                type="search"
                                className="buscador-input"
                                placeholder="Busca un aceite, una piedra o una emoción"
                                aria-label="Buscar productos"
                                maxLength={60}
                                autoComplete="off"
                                value={texto}
                                onChange={(e) => setTexto(e.target.value)}
                            />
                            <button type="button" className="buscador-cerrar" aria-label="Cerrar buscador" onClick={cerrarBuscador}>
                                <i className="bi bi-x-lg"></i>
                            </button>
                        </form>

                        <div aria-live="polite">
                            {consulta.length > 0 && consulta.length < 2 && (
                                <p className="buscador-estado">Escribe al menos 2 letras.</p>
                            )}
                            {sinResultados && (
                                <p className="buscador-estado">No encontramos productos para “{consulta}”.</p>
                            )}
                            {sugerencias.length > 0 && (
                                <>
                                    <ul className="sugerencias">
                                        {sugerencias.map(p => (
                                            <li key={p.id}>
                                                <Link to={`/producto/${p.id}`} className="sugerencia">
                                                    <span className="sugerencia-img">
                                                        {p.imagen && <img src={p.imagen} alt="" />}
                                                    </span>
                                                    <span className="sugerencia-nombre">{p.nombre}</span>
                                                    <span className="sugerencia-precio">{formatear(precioDe(p))}</span>
                                                </Link>
                                            </li>
                                        ))}
                                    </ul>
                                    <Link to={`/buscar?q=${encodeURIComponent(consulta)}`} className="buscador-todos">
                                        Ver todos los resultados
                                    </Link>
                                </>
                            )}
                        </div>
                    </div>
                </div>
            )}
            </div>

            <div className="offcanvas offcanvas-start offcanvas-custom" tabIndex="-1" id="menuMovil">
                <div className="offcanvas-header border-bottom border-secondary-subtle">
                    <h5 className="offcanvas-title" style={{ color: '#5b2c82', fontWeight: 'bold' }}>Categorías</h5>
                    <button type="button" className="btn-close" data-bs-dismiss="offcanvas" aria-label="Cerrar"></button>
                </div>
                <div className="offcanvas-body">
                    <ul className="list-unstyled">
                        <li><Link className="nav-mobile-link" to="/">Inicio</Link></li>
                        <li><Link className="nav-mobile-link" to="/categoria/aromaterapia">Aromaterapia</Link></li>
                        <li><Link className="nav-mobile-link" to="/categoria/gemoterapia">Gemoterapia</Link></li>
                        <li><Link className="nav-mobile-link" to="/alquimia">Servicio de Alquimia</Link></li>
                        <li><Link className="nav-mobile-link" to="/contacto">Contacto</Link></li>
                        <li><Link className="nav-mobile-link" to={usuario ? '/cuenta' : '/ingresar'}>{usuario ? 'Mi cuenta' : 'Iniciar sesión'}</Link></li>
                    </ul>
                </div>
            </div>
        </>
    );
};

export default Navbar;
