import { Routes, Route } from "react-router";

import Navbar from "./components/Navbar";
import Dashboard from "./pages/Dashboard";
import FilingDetails from "./pages/FillingDetails";

function App() {

  return (
    <>
       <Navbar />

      <Routes>
        <Route path="/" element={<Dashboard />} />
        <Route path="/filing/:id" element={<FilingDetails />} />
      </Routes>
    </>
  )
}

export default App
