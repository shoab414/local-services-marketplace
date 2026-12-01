import { BrowserRouter, Route, Routes } from "react-router-dom";
import { AuthProvider, LangProvider, LocationProvider } from "./context.jsx";
import Header from "./components/Header.jsx";
import Footer from "./components/Footer.jsx";
import BottomNav from "./components/BottomNav.jsx";
import Home from "./pages/Home.jsx";
import Services from "./pages/Services.jsx";
import VendorDetail from "./pages/VendorDetail.jsx";
import Login from "./pages/Login.jsx";
import Register from "./pages/Register.jsx";
import VendorRegister from "./pages/VendorRegister.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import Admin from "./pages/Admin.jsx";

export default function App() {
  return (
    <LangProvider>
      <AuthProvider>
        <LocationProvider>
          <BrowserRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
            <Header />
            <main id="main">
              <Routes>
                <Route path="/" element={<Home />} />
                <Route path="/services" element={<Services />} />
                <Route path="/vendor" element={<VendorDetail />} />
                <Route path="/login" element={<Login />} />
                <Route path="/register" element={<Register />} />
                <Route path="/vendor-register" element={<VendorRegister />} />
                <Route path="/dashboard" element={<Dashboard />} />
                <Route path="/admin" element={<Admin />} />
                <Route path="*" element={<div className="container-wide" style={{ paddingTop: 40 }}><h2>Page not found</h2></div>} />
              </Routes>
            </main>
            <Footer />
            <BottomNav />
          </BrowserRouter>
        </LocationProvider>
      </AuthProvider>
    </LangProvider>
  );
}
