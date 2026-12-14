import { Link } from 'react-router-dom';

const Footer = () => (
    <footer className="pie">
        <div className="container">
            <div className="row g-4">
                <div className="col-md-6">
                    <h2>Jade Aromas Que Sanan</h2>
                    <p className="mb-0">Aceites esenciales, piedras naturales, reiki y asesoría personalizada.</p>
                </div>
                <div className="col-6 col-md-3">
                    <Link to="/categoria/aromaterapia">Aromaterapia</Link><br />
                    <Link to="/categoria/gemoterapia">Gemoterapia</Link><br />
                    <Link to="/alquimia">Alquimia</Link><br />
                    <Link to="/contacto">Contacto</Link>
                </div>
                <div className="col-6 col-md-3">
                    <p className="mb-2 text-break">contacto@jadearomas.com</p>
                    <p className="mb-0">Lunes a viernes, 09:00 a 19:00 hrs</p>
                </div>
            </div>
            <p className="small mt-4 mb-0">© {new Date().getFullYear()} Jade Aromas Que Sanan. Atención en Chile y Colombia.</p>
        </div>
    </footer>
);

export default Footer;
