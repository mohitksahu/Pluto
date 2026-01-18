import React, { useEffect, useRef, useState } from "react";
import "../styles/NewPlanet.css";
import { useNavigate } from "react-router-dom";

const searchResults = [
  {
    id: 1,
    title: "Reserve Bank of India Five Hundred Rupee Note Analysis",
    date: "7 Jan 2026",
    sources: 1,
    initials: "IN",
    relevance: "High",
  },
  {
    id: 2,
    title: "Economic Impact of Currency Design Changes",
    date: "10 Jan 2026",
    sources: 3,
    relevance: "Medium",
  },
  {
    id: 3,
    title: "Security Features in Modern Banknotes",
    date: "7 Jan 2026",
    sources: 2,
    relevance: "High",
  },
];

const additionalResults = [
  {
    id: 4,
    title: "Cryptocurrency vs Traditional Banking Systems",
    date: "5 Jan 2026",
    sources: 4,
    relevance: "Medium",
  },
  {
    id: 5,
    title: "Global Financial Crisis Recovery Strategies",
    date: "3 Jan 2026",
    sources: 5,
    relevance: "High",
  },
  {
    id: 6,
    title: "Digital Payment Solutions Market Trends",
    date: "1 Jan 2026",
    sources: 2,
    relevance: "Low",
  },
];

const NewPlanet = () => {
  const navigate = useNavigate();
  const sectionsRef = useRef([]);
  const [showAll, setShowAll] = useState(false);
  const [planetHistory, setPlanetHistory] = useState([]);
  const [openMenuId, setOpenMenuId] = useState(null);
  const [renamingPlanet, setRenamingPlanet] = useState(null);
  const [newName, setNewName] = useState("");
  const menuRef = useRef(null);

  useEffect(() => {
    // Load planet history from localStorage
    const history = JSON.parse(localStorage.getItem('planetHistory') || '[]');
    setPlanetHistory(history);

    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add("visible");
          }
        });
      },
      { threshold: 0.1 }
    );

    sectionsRef.current.forEach((section) => {
      if (section) observer.observe(section);
    });

    // Handle clicks outside menu to close it
    const handleClickOutside = (event) => {
      if (menuRef.current && !menuRef.current.contains(event.target)) {
        setOpenMenuId(null);
      }
    };

    document.addEventListener('mousedown', handleClickOutside);

    return () => {
      observer.disconnect();
      document.removeEventListener('mousedown', handleClickOutside);
    };
  }, []);

  const addToRefs = (el) => {
    if (el && !sectionsRef.current.includes(el)) {
      sectionsRef.current.push(el);
    }
  };

  const handlePlanetClick = (planet) => {
    // Navigate to dashboard with planet data
    navigate("/dashboard", { state: { loadPlanet: planet } });
  };

  const handleMenuClick = (e, planetId) => {
    e.stopPropagation();
    setOpenMenuId(openMenuId === planetId ? null : planetId);
  };

  const handleDeletePlanet = (planetId) => {
    const updatedHistory = planetHistory.filter(planet => planet.id !== planetId);
    setPlanetHistory(updatedHistory);
    localStorage.setItem('planetHistory', JSON.stringify(updatedHistory));
    setOpenMenuId(null);
  };

  const handleRenamePlanet = (planet) => {
    setRenamingPlanet(planet);
    setNewName(planet.name);
    setOpenMenuId(null);
  };

  const handleRenameSubmit = () => {
    if (newName.trim() && newName.trim() !== 'Untitled Planet') {
      const updatedHistory = planetHistory.map(planet =>
        planet.id === renamingPlanet.id
          ? { ...planet, name: newName.trim() }
          : planet
      );
      setPlanetHistory(updatedHistory);
      localStorage.setItem('planetHistory', JSON.stringify(updatedHistory));
    }
    setRenamingPlanet(null);
    setNewName("");
  };

  const handleRenameCancel = () => {
    setRenamingPlanet(null);
    setNewName("");
  };

  const formatDate = (dateString) => {
    const date = new Date(dateString);
    return date.toLocaleDateString('en-US', { 
      month: 'short', 
      day: 'numeric', 
      year: 'numeric' 
    });
  };

  return (
    <div className="new-planet">
      {/* Header */}
      <div className="new-planet-header fade-in" ref={addToRefs}>
        <h2>Search Results & Planet History</h2>
        <button className="see-all-btn" onClick={() => setShowAll(!showAll)}>
          {showAll ? 'Show less' : 'See all'} →
        </button>
      </div>

      {/* Cards */}
      <div className="planet-grid fade-in" ref={addToRefs}>
        {/* Create New Workspace */}
        <div
          className="planet-card create-planet"
          onClick={() => navigate("/dashboard")}
        >
          <div className="plus-circle">+</div>
          <p>New Workspace</p>
        </div>

        {/* Planet History */}
        {planetHistory.map((planet) => (
          <div
            className="planet-card planet-history-card"
            key={planet.id}
            onClick={() => handlePlanetClick(planet)}
          >
            <div className="card-top">
              <div className="initials">🌍</div>
              <div className="menu-container" ref={openMenuId === planet.id ? menuRef : null}>
                <button
                  className="menu-button"
                  onClick={(e) => handleMenuClick(e, planet.id)}
                >
                  ⋮
                </button>
                {openMenuId === planet.id && (
                  <div className="dropdown-menu">
                    <button
                      className="dropdown-item"
                      onClick={(e) => {
                        e.stopPropagation();
                        handleRenamePlanet(planet);
                      }}
                    >
                      ✏️ Rename
                    </button>
                    <button
                      className="dropdown-item delete"
                      onClick={(e) => {
                        e.stopPropagation();
                        handleDeletePlanet(planet.id);
                      }}
                    >
                      🗑️ Delete
                    </button>
                  </div>
                )}
              </div>
            </div>
            {renamingPlanet?.id === planet.id ? (
              <div className="rename-input-container">
                <input
                  type="text"
                  value={newName}
                  onChange={(e) => setNewName(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter') handleRenameSubmit();
                    if (e.key === 'Escape') handleRenameCancel();
                  }}
                  onClick={(e) => e.stopPropagation()}
                  className="rename-input"
                  autoFocus
                />
                <div className="rename-actions">
                  <button
                    className="rename-btn save"
                    onClick={(e) => {
                      e.stopPropagation();
                      handleRenameSubmit();
                    }}
                    disabled={!newName.trim() || newName.trim() === 'Untitled Planet'}
                  >
                    ✓
                  </button>
                  <button
                    className="rename-btn cancel"
                    onClick={(e) => {
                      e.stopPropagation();
                      handleRenameCancel();
                    }}
                  >
                    ✕
                  </button>
                </div>
              </div>
            ) : (
              <h3>{planet.name}</h3>
            )}
            <span className="meta">
              {formatDate(planet.timestamp)} · {planet.sources} source{planet.sources !== 1 ? 's' : ''} · {planet.messages.length} message{planet.messages.length !== 1 ? 's' : ''}
            </span>
          </div>
        ))}

        {/* Existing Search Results */}
        {(showAll ? [...searchResults, ...additionalResults] : searchResults).map((result) => (
          <div className="planet-card" key={result.id}>
            <div className="card-top">
              {result.initials ? (
                <div className="initials">{result.initials}</div>
              ) : (
                <div className="notebook-icon">🔍</div>
              )}
              <div className="menu">⋮</div>
            </div>

            <h3>{result.title}</h3>
            <span className="meta">
              {result.date} · {result.sources} source{result.sources !== 1 ? 's' : ''} · {result.relevance} relevance
            </span>
          </div>
        ))}
      </div>
    </div>
  );
};

export default NewPlanet;
