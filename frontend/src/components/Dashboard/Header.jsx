import { useState, useRef, useEffect } from 'react';
import GradientText from '../GradientText';

export default function Header({ user }) {
  const [isDropdownOpen, setIsDropdownOpen] = useState(false);
  const dropdownRef = useRef(null);

  const getUserInitial = () => {
    if (!user) return '?';
    if (user.name) return user.name.charAt(0).toUpperCase();
    if (user.email) return user.email.charAt(0).toUpperCase();
    return '?';
  };

  const handleAvatarClick = () => {
    setIsDropdownOpen(!isDropdownOpen);
  };

  const handleClickOutside = (e) => {
    if (dropdownRef.current && !dropdownRef.current.contains(e.target)) {
      setIsDropdownOpen(false);
    }
  };

  const handleEscapeKey = (e) => {
    if (e.key === 'Escape') {
      setIsDropdownOpen(false);
    }
  };

  useEffect(() => {
    if (isDropdownOpen) {
      document.addEventListener('mousedown', handleClickOutside);
      document.addEventListener('keydown', handleEscapeKey);
    }
    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
      document.removeEventListener('keydown', handleEscapeKey);
    };
  }, [isDropdownOpen]);

  return (
    <header className="h-16 flex items-center justify-between px-8 border-b border-dark-border dark:border-dark-border">
      {/* Logo */}
      <div className="flex items-center">
        <h1 className="text-2xl font-medium tracking-tight">
          <GradientText>PLUTO<span className="text-pluto-purple">.</span></GradientText>
        </h1>
      </div>

      {/* Right Icons */}
      <div className="flex items-center gap-4">
        {/* New Notebook Button */}
        <button className="py-2 px-4 rounded-xl bg-pluto-purple hover:bg-pluto-purple-dark text-white text-sm font-medium transition-all duration-200 flex items-center gap-2 shadow-lg shadow-pluto-purple/20 hover:shadow-pluto-purple/40">
          <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
          </svg>
          New Planet
        </button>

        {/* Search Icon - Hidden for offline mode. Remove 'hidden' class to re-enable for online use */}
        <button 
          className="p-2 rounded-xl hover:bg-dark-surface transition-all duration-200 hidden"
          aria-label="Search"
        >
          <svg className="w-5 h-5 text-dark-text-muted" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
          </svg>
        </button>

        {/* User Avatar with Dropdown - Hidden for offline mode. Remove 'hidden' class to re-enable for online use */}
        <div className="relative hidden" ref={dropdownRef}>
          <button 
            onClick={handleAvatarClick}
            className="w-8 h-8 rounded-full bg-gradient-to-br from-pluto-purple to-pluto-purple-dark flex items-center justify-center text-white text-sm font-medium hover:shadow-lg hover:shadow-pluto-purple/20 transition-all duration-200"
            aria-label="User menu"
            aria-expanded={isDropdownOpen}
          >
            {getUserInitial()}
          </button>

          {/* Dropdown Menu */}
          {isDropdownOpen && (
            <div className="absolute right-0 mt-2 w-64 rounded-xl bg-dark-surface/95 backdrop-blur-glass border border-dark-border shadow-2xl shadow-black/50 overflow-hidden z-50">
              {user ? (
                <>
                  {/* User Info */}
                  <div className="px-4 py-3 border-b border-dark-border">
                    <p className="text-sm font-medium text-white truncate">
                      {user.name || 'User'}
                    </p>
                    {user.email && (
                      <p className="text-xs text-dark-text-muted truncate mt-1">
                        {user.email}
                      </p>
                    )}
                  </div>

                  {/* Menu Items */}
                  <div className="py-1">
                    <button
                      className="w-full px-4 py-2 text-sm text-dark-text hover:bg-dark-surface text-left transition-colors duration-200 cursor-not-allowed opacity-50"
                      disabled
                    >
                      Account settings
                    </button>
                    <button
                      className="w-full px-4 py-2 text-sm text-dark-text hover:bg-dark-surface text-left transition-colors duration-200"
                      onClick={() => {
                        setIsDropdownOpen(false);
                        // Backend will handle logout
                      }}
                    >
                      Logout
                    </button>
                  </div>
                </>
              ) : (
                /* Not Signed In State */
                <div className="px-4 py-3">
                  <p className="text-sm text-dark-text-muted text-center">
                    Not signed in
                  </p>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </header>
  );
}
