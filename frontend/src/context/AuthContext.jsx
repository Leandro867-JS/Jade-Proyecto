import { createContext, useContext, useEffect, useState } from 'react';
import axios from 'axios';

const API_URL = import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:8000';
const STORAGE_KEY = 'jade_sesion';

const AuthContext = createContext(null);

const leerToken = () => {
    try {
        return localStorage.getItem(STORAGE_KEY) || null;
    } catch {
        return null;
    }
};

// Todas las peticiones de axios llevan el token mientras haya sesión
const aplicarToken = (token) => {
    if (token) axios.defaults.headers.common.Authorization = `Bearer ${token}`;
    else delete axios.defaults.headers.common.Authorization;
};

const guardarToken = (token) => {
    try {
        if (token) localStorage.setItem(STORAGE_KEY, token);
        else localStorage.removeItem(STORAGE_KEY);
    } catch {
        // Sin almacenamiento: la sesión dura hasta cerrar la pestaña
    }
};

const mensajeDe = (err) =>
    err.response?.data?.error ||
    'No pudimos conectar con el servidor. Verifica que Django esté encendido.';

export const AuthProvider = ({ children }) => {
    const [usuario, setUsuario] = useState(null);
    const [cargando, setCargando] = useState(() => Boolean(leerToken()));

    const cerrarLocal = () => {
        aplicarToken(null);
        guardarToken(null);
        setUsuario(null);
    };

    // Al abrir el sitio: si hay un token guardado, el servidor confirma que sigue vigente
    useEffect(() => {
        const token = leerToken();
        if (!token) return;
        aplicarToken(token);
        axios.get(`${API_URL}/api/cuenta/yo/`)
            .then(res => setUsuario(res.data))
            .catch(() => {
                // 401: el interceptor ya cerró la sesión. Otro error (servidor apagado): se conserva el token.
            })
            .finally(() => setCargando(false));
    }, []);

    // Un 401 con sesión iniciada significa token vencido o cambiado
    useEffect(() => {
        const id = axios.interceptors.response.use(
            (res) => res,
            (err) => {
                if (err.response?.status === 401 && axios.defaults.headers.common.Authorization) {
                    cerrarLocal();
                }
                return Promise.reject(err);
            }
        );
        return () => axios.interceptors.response.eject(id);
    }, []);

    const abrirSesion = (datos) => {
        aplicarToken(datos.token);
        guardarToken(datos.token);
        setUsuario(datos.usuario);
    };

    const iniciarSesion = async (email, password) => {
        try {
            const res = await axios.post(`${API_URL}/api/cuenta/login/`, { email, password });
            abrirSesion(res.data);
        } catch (err) {
            throw new Error(mensajeDe(err));
        }
    };

    const registrarse = async (nombre, email, password) => {
        try {
            const res = await axios.post(`${API_URL}/api/cuenta/registro/`, { nombre, email, password });
            abrirSesion(res.data);
        } catch (err) {
            throw new Error(mensajeDe(err));
        }
    };

    return (
        <AuthContext.Provider value={{ usuario, cargando, iniciarSesion, registrarse, cerrarSesion: cerrarLocal }}>
            {children}
        </AuthContext.Provider>
    );
};

export const useAuth = () => {
    const ctx = useContext(AuthContext);
    if (!ctx) throw new Error('useAuth debe usarse dentro de <AuthProvider>');
    return ctx;
};
