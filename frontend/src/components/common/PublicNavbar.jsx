import { useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { Menu, X } from 'lucide-react';
import { useAuth } from '../../contexts/useAuth';

export default function PublicNavbar() {
  const location = useLocation();
  const { isAuthenticated } = useAuth();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const isActive = (path) => location.pathname === path;

  return (
    <header className="sticky top-0 z-50 w-full border-b border-slate-800/80 bg-[#070b14]/90 backdrop-blur-md">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
        {/* Brand Logo */}
        <Link to="/" className="flex items-center group no-underline">
          <span className="font-display text-2xl font-bold tracking-tight text-white group-hover:text-slate-200 transition-colors">
            Pivot
          </span>
          <span className="text-amber-400 font-mono text-2xl font-bold leading-none">
            _
          </span>
        </Link>

        {/* Desktop Public Navigation: Home, Login, Sign Up */}
        <nav aria-label="Public navigation" className="hidden md:flex items-center gap-2">
          <Link
            to="/"
            className={`px-3.5 py-2 rounded-lg text-sm font-medium transition-colors no-underline ${
              isActive('/')
                ? 'text-white bg-slate-800/80'
                : 'text-slate-300 hover:text-white hover:bg-slate-900/60'
            }`}
          >
            Home
          </Link>

          {isAuthenticated ? (
            <Link
              to="/dashboard"
              className="ml-2 px-4 py-2 rounded-lg text-sm font-semibold bg-amber-500 hover:bg-amber-400 text-slate-950 transition-colors no-underline"
            >
              Open Workspace
            </Link>
          ) : (
            <>
              <Link
                to="/login"
                className={`px-3.5 py-2 rounded-lg text-sm font-medium transition-colors no-underline ${
                  isActive('/login')
                    ? 'text-white bg-slate-800/80'
                    : 'text-slate-300 hover:text-white hover:bg-slate-900/60'
                }`}
              >
                Login
              </Link>
              <Link
                to="/signup"
                className="ml-1 px-4 py-2 rounded-lg text-sm font-semibold bg-amber-500 hover:bg-amber-400 text-slate-950 transition-colors no-underline shadow-sm"
              >
                Sign Up
              </Link>
            </>
          )}
        </nav>

        {/* Mobile Menu Button */}
        <button
          type="button"
          aria-label={mobileMenuOpen ? 'Close navigation menu' : 'Open navigation menu'}
          onClick={() => setMobileMenuOpen((prev) => !prev)}
          className="md:hidden p-2 rounded-lg text-slate-300 hover:text-white hover:bg-slate-800 border border-slate-800"
        >
          {mobileMenuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
        </button>
      </div>

      {/* Mobile Public Drawer */}
      {mobileMenuOpen && (
        <div className="md:hidden border-t border-slate-800/80 bg-[#070b14] px-4 py-4 space-y-2">
          <Link
            to="/"
            onClick={() => setMobileMenuOpen(false)}
            className={`block px-3 py-2.5 rounded-lg text-sm font-medium no-underline ${
              isActive('/')
                ? 'text-white bg-slate-800'
                : 'text-slate-300 hover:text-white hover:bg-slate-900'
            }`}
          >
            Home
          </Link>
          {isAuthenticated ? (
            <Link
              to="/dashboard"
              onClick={() => setMobileMenuOpen(false)}
              className="block px-3 py-2.5 rounded-lg text-sm font-semibold text-center bg-amber-500 text-slate-950 no-underline"
            >
              Open Workspace
            </Link>
          ) : (
            <>
              <Link
                to="/login"
                onClick={() => setMobileMenuOpen(false)}
                className={`block px-3 py-2.5 rounded-lg text-sm font-medium no-underline ${
                  isActive('/login')
                    ? 'text-white bg-slate-800'
                    : 'text-slate-300 hover:text-white hover:bg-slate-900'
                }`}
              >
                Login
              </Link>
              <Link
                to="/signup"
                onClick={() => setMobileMenuOpen(false)}
                className="block px-3 py-2.5 rounded-lg text-sm font-semibold text-center bg-amber-500 hover:bg-amber-400 text-slate-950 no-underline"
              >
                Sign Up
              </Link>
            </>
          )}
        </div>
      )}
    </header>
  );
}
