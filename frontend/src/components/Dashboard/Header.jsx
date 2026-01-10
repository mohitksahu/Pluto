import GradientText from '../GradientText';

export default function Header() {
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

        {/* Search Icon */}
        <button 
          className="p-2 rounded-xl hover:bg-dark-surface transition-all duration-200"
          aria-label="Search"
        >
          <svg className="w-5 h-5 text-dark-text-muted" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
          </svg>
        </button>

        {/* Notifications Icon */}
        <button 
          className="p-2 rounded-xl hover:bg-dark-surface transition-all duration-200 relative"
          aria-label="Notifications"
        >
          <svg className="w-5 h-5 text-dark-text-muted" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 17h5l-1.405-1.405A2.032 2.032 0 0118 14.158V11a6.002 6.002 0 00-4-5.659V5a2 2 0 10-4 0v.341C7.67 6.165 6 8.388 6 11v3.159c0 .538-.214 1.055-.595 1.436L4 17h5m6 0v1a3 3 0 11-6 0v-1m6 0H9" />
          </svg>
          <span className="absolute top-1.5 right-1.5 w-2 h-2 bg-pluto-purple rounded-full"></span>
        </button>

        {/* User Avatar */}
        <button 
          className="w-8 h-8 rounded-full bg-gradient-to-br from-pluto-purple to-pluto-purple-dark flex items-center justify-center text-white text-sm font-medium hover:shadow-lg hover:shadow-pluto-purple/20 transition-all duration-200"
          aria-label="User menu"
        >
          U
        </button>
      </div>
    </header>
  );
}
