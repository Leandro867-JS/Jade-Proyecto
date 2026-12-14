import { useEffect, useRef, useState } from 'react';

// Hace aparecer su contenido (una sola vez) cuando entra en la pantalla
const Revelar = ({ children, className = '', retraso = 0 }) => {
    const ref = useRef(null);
    const [visible, setVisible] = useState(false);

    useEffect(() => {
        if (!('IntersectionObserver' in window)) {
            setVisible(true);
            return;
        }
        const observador = new IntersectionObserver(([entrada]) => {
            if (entrada.isIntersecting) {
                setVisible(true);
                observador.disconnect();
            }
        }, { threshold: 0.15 });
        observador.observe(ref.current);
        return () => observador.disconnect();
    }, []);

    return (
        <div
            ref={ref}
            className={`${className} revelar ${visible ? 'visible' : ''}`}
            style={{ transitionDelay: `${retraso}ms` }}
        >
            {children}
        </div>
    );
};

export default Revelar;
