import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import Home from './pages/Home';
import Query from './pages/Query';
import Ingest from './pages/Ingest';
import Results from './pages/Results';
import NotFound from './pages/NotFound';
import Login from './pages/login';

function App() {
  return (
    <Router>
      <div className="min-h-screen bg-gray-50">
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/login" element={<Login />} />
          <Route path="/query" element={<Query />} />
          <Route path="/ingest" element={<Ingest />} />
          <Route path="/results" element={<Results />} />
          <Route path="*" element={<NotFound />} />
        </Routes>
      </div>
    </Router>
  );
}

export default App;
