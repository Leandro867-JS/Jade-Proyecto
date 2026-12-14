import { useEffect } from 'react';
import { BrowserRouter, Routes, Route, Link, useLocation } from 'react-router-dom';
import Navbar from './components/Navbar';
import ProductoList from './components/ProductoList';
import ProductoDetalle from './components/ProductoDetalle';
import Carrito from './components/Carrito';
import Alquimia from './components/Alquimia';
import Contacto from './components/Contacto';
import GraciasCompra from './components/GraciasCompra';
import Checkout from './components/Checkout';
import Buscar from './components/Buscar';
import Ingresar from './components/Ingresar';
import Cuenta from './components/Cuenta';
import Footer from './components/Footer';

function Paginas() {
  const { pathname } = useLocation();

  // Al cambiar de página, vuelve arriba
  useEffect(() => {
    window.scrollTo(0, 0);
  }, [pathname]);

  return (
    // La "key" hace que cada página entre con una transición
    <main className="pagina" key={pathname}>
      <Routes>
        <Route path="/checkout" element={<Checkout />} />
        <Route path="/gracias" element={<GraciasCompra />} />
        <Route path="/" element={<ProductoList />} />
        <Route path="/categoria/:nombre" element={<ProductoList />} />
        <Route path="/producto/:id" element={<ProductoDetalle />} />
        <Route path="/buscar" element={<Buscar />} />
        <Route path="/ingresar" element={<Ingresar />} />
        <Route path="/cuenta" element={<Cuenta />} />
        <Route path="/alquimia" element={<Alquimia />} />
        <Route path="/contacto" element={<Contacto />} />
        <Route path="/carrito" element={<Carrito />} />
        <Route
          path="*"
          element={
            <div className="container my-5 text-center">
              <h2 className="catalog-title text-center">Página no encontrada</h2>
              <Link to="/" className="btn btn-add" style={{ width: 'auto', padding: '8px 32px' }}>
                Volver al catálogo
              </Link>
            </div>
          }
        />
      </Routes>
    </main>
  );
}

function App() {
  return (
    <BrowserRouter>
      <Navbar />
      <Paginas />
      <Footer />
    </BrowserRouter>
  );
}

export default App;
