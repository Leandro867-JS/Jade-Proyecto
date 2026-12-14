import { useState } from 'react';
import { Navigate, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import '../cuentas.css';

const Ingresar = () => {
    const { usuario, cargando, iniciarSesion, registrarse } = useAuth();
    const location = useLocation();

    const [modo, setModo] = useState('ingresar'); // 'ingresar' | 'registro'
    const [form, setForm] = useState({ nombre: '', email: '', password: '' });
    const [verClave, setVerClave] = useState(false);
    const [enviando, setEnviando] = useState(false);
    const [error, setError] = useState(null);

    const desde = location.state?.desde;
    const destino = typeof desde === 'string' && desde.startsWith('/') && !desde.startsWith('//') ? desde : '/cuenta';

    if (cargando) {
        return (
            <div className="text-center my-5" role="status">
                <div className="spinner-border" style={{ color: '#5b2c82' }}></div>
            </div>
        );
    }
    if (usuario) return <Navigate to={destino} replace />;

    const registro = modo === 'registro';

    const handleChange = (e) => setForm({ ...form, [e.target.name]: e.target.value });

    const cambiarModo = (nuevo) => {
        setModo(nuevo);
        setError(null);
    };

    const handleSubmit = async (e) => {
        e.preventDefault();
        setError(null);
        setEnviando(true);
        try {
            const email = form.email.trim().toLowerCase();
            if (registro) await registrarse(form.nombre.trim(), email, form.password);
            else await iniciarSesion(email, form.password);
        } catch (err) {
            setError(err.message);
            setEnviando(false);
        }
    };

    return (
        <div className="container my-5">
            <div className="acceso">
                <h2 className="catalog-title text-center mt-0 mb-3" style={{ fontSize: '1.8rem', margin: 0 }}>
                    {registro ? 'Crea tu cuenta' : 'Bienvenida de vuelta'}
                </h2>

                <div className="acceso-pestanas" role="tablist">
                    <button type="button" role="tab" aria-selected={!registro} onClick={() => cambiarModo('ingresar')}>
                        Iniciar sesión
                    </button>
                    <button type="button" role="tab" aria-selected={registro} onClick={() => cambiarModo('registro')}>
                        Crear cuenta
                    </button>
                </div>

                <form onSubmit={handleSubmit}>
                    {error && (
                        <div className="alert alert-danger small py-2" role="alert">
                            <i className="bi bi-exclamation-circle me-2"></i>
                            {error}
                        </div>
                    )}

                    {registro && (
                        <div className="mb-3">
                            <label className="form-label small fw-bold" htmlFor="acc-nombre">Nombre</label>
                            <input
                                id="acc-nombre"
                                type="text"
                                name="nombre"
                                className="form-control"
                                autoComplete="given-name"
                                required
                                minLength={2}
                                maxLength={80}
                                value={form.nombre}
                                onChange={handleChange}
                            />
                        </div>
                    )}

                    <div className="mb-3">
                        <label className="form-label small fw-bold" htmlFor="acc-email">Correo electrónico</label>
                        <input
                            id="acc-email"
                            type="email"
                            name="email"
                            className="form-control"
                            autoComplete="email"
                            required
                            maxLength={150}
                            value={form.email}
                            onChange={handleChange}
                        />
                    </div>

                    <div className="mb-3">
                        <label className="form-label small fw-bold" htmlFor="acc-clave">Contraseña</label>
                        <div className="clave-campo">
                            <input
                                id="acc-clave"
                                type={verClave ? 'text' : 'password'}
                                name="password"
                                className="form-control"
                                autoComplete={registro ? 'new-password' : 'current-password'}
                                required
                                minLength={registro ? 10 : undefined}
                                maxLength={128}
                                value={form.password}
                                onChange={handleChange}
                            />
                            <button type="button" onClick={() => setVerClave(v => !v)} aria-pressed={verClave}>
                                {verClave ? 'Ocultar' : 'Mostrar'}
                            </button>
                        </div>
                        {registro && (
                            <div className="form-text" style={{ fontSize: '0.78rem' }}>
                                Mínimo 10 caracteres. No uses solo números ni una contraseña muy común.
                            </div>
                        )}
                    </div>

                    <button type="submit" className="btn btn-add w-100 mt-2" disabled={enviando}>
                        {enviando
                            ? (registro ? 'Creando cuenta...' : 'Ingresando...')
                            : (registro ? 'Crear cuenta' : 'Iniciar sesión')}
                    </button>
                </form>
            </div>
        </div>
    );
};

export default Ingresar;
