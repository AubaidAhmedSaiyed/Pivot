import { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import {
  ArrowRight,
  Layers,
  UploadCloud,
  FileDiff,
  FileText,
  Settings,
  LogOut,
  Menu,
  X,
  FolderKanban,
  Plus,
} from 'lucide-react';
import { useAuth } from '../../contexts/useAuth';
import { useProjects } from '../../contexts/useProjects';

const NAV_GROUPS = [
  {
    label: 'Workspace',
    items: [
      { label: 'Dashboard', path: '/dashboard', icon: Layers },
    ],
  },
  {
    label: 'Migration Pipeline',
    items: [
      { label: 'Schema Upload', path: '/upload', icon: UploadCloud },
      { label: 'Review & Diff', path: '/review', icon: FileDiff },
      { label: 'Reports & SQL', path: '/reports', icon: FileText },
    ],
  },
  {
    label: 'Account',
    items: [
      { label: 'Settings', path: '/settings', icon: Settings },
    ],
  },
];

export default function AppLayout({ children }) {
  const location = useLocation();
  const navigate = useNavigate();
  const { user, logout } = useAuth();
  const { activeProject } = useProjects();
  const [mobileDrawerOpen, setMobileDrawerOpen] = useState(false);

  const isActive = (path) => location.pathname.startsWith(path);

  const handleLogout = () => {
    setMobileDrawerOpen(false);
    navigate('/', { replace: true });
    setTimeout(() => {
      logout();
    }, 0);
  };

  const renderNavLinks = (onNavigate) => (
    <nav aria-label="Application navigation" className="space-y-6">
      {NAV_GROUPS.map((group) => (
        <div key={group.label}>
          <p className="px-3 mb-2 text-[11px] font-mono font-semibold uppercase tracking-wider text-slate-500">
            {group.label}
          </p>
          <div className="space-y-1">
            {group.items.map((item) => {
              const active = isActive(item.path);
              const Icon = item.icon;
              return (
                <Link
                  key={item.path}
                  to={item.path}
                  onClick={onNavigate}
                  className={`flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm font-medium transition-colors no-underline ${
                    active
                      ? 'bg-indigo-600/15 text-white border border-indigo-500/30'
                      : 'text-slate-400 hover:text-slate-100 hover:bg-slate-900/70 border border-transparent'
                  }`}
                >
                  <Icon className={`w-4 h-4 shrink-0 ${active ? 'text-indigo-400' : 'text-slate-500'}`} />
                  <span>{item.label}</span>
                </Link>
              );
            })}
          </div>
        </div>
      ))}
    </nav>
  );

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col lg:flex-row">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:flex lg:w-64 lg:flex-col lg:fixed lg:inset-y-0 border-r border-slate-800/80 bg-[#070b14]">
        <div className="h-16 px-5 flex items-center justify-between border-b border-slate-800/80">
          <Link to="/dashboard" className="flex items-center no-underline">
            <span className="font-display text-2xl font-bold tracking-tight text-white">
              Pivot
            </span>
            <span className="text-amber-400 font-mono text-2xl font-bold leading-none">_</span>
          </Link>
          <span className="px-2 py-0.5 rounded text-[10px] font-mono uppercase bg-slate-900 border border-slate-800 text-slate-400">
            {user?.role || 'USER'}
          </span>
        </div>

        <div className="flex-1 overflow-y-auto px-3 py-5 space-y-6">
          <Link
            to="/upload"
            className="flex items-center justify-center gap-2 w-full px-3 py-2.5 rounded-lg text-sm font-semibold bg-amber-500 hover:bg-amber-400 text-slate-950 transition-colors no-underline shadow-sm"
          >
            <Plus className="w-4 h-4" />
            <span>New Migration</span>
          </Link>

          {renderNavLinks(undefined)}
        </div>

        {/* Account Footer */}
        <div className="p-4 border-t border-slate-800/80 space-y-3">
          {activeProject && (
            <div className="px-3 py-2 rounded-lg bg-slate-900/80 border border-slate-800">
              <p className="text-[10px] font-mono uppercase text-slate-500">Active Project</p>
              <p className="text-xs font-medium text-slate-200 truncate flex items-center gap-1.5 mt-0.5">
                <FolderKanban className="w-3.5 h-3.5 text-amber-400 shrink-0" />
                <span className="truncate">{activeProject.name}</span>
              </p>
            </div>
          )}

          <div className="flex items-center justify-between gap-2 px-1">
            <div className="min-w-0">
              <p className="text-xs font-medium text-slate-200 truncate">
                {user?.name || user?.email || 'Authenticated User'}
              </p>
              <p className="text-[11px] text-slate-500 truncate">
                {user?.name ? user.email : 'Workspace session'}
              </p>
            </div>
            <button
              type="button"
              onClick={handleLogout}
              title="Sign Out"
              aria-label="Sign Out"
              className="p-2 rounded-lg text-slate-400 hover:text-white hover:bg-slate-900 border border-transparent hover:border-slate-800 transition-colors"
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="flex-1 lg:pl-64 flex flex-col min-w-0">
        {/* Top Bar (Mobile + Context Header) */}
        <header className="sticky top-0 z-40 h-16 border-b border-slate-800/80 bg-[#070b14]/90 backdrop-blur-md px-4 sm:px-6 lg:px-8 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3 min-w-0">
            <button
              type="button"
              aria-label="Open workspace menu"
              onClick={() => setMobileDrawerOpen(true)}
              className="lg:hidden p-2 rounded-lg text-slate-300 hover:text-white hover:bg-slate-800 border border-slate-800"
            >
              <Menu className="w-5 h-5" />
            </button>

            <Link to="/dashboard" className="lg:hidden flex items-center no-underline">
              <span className="font-display text-xl font-bold text-white">
                Pivot<span className="text-amber-400 font-mono">_</span>
              </span>
            </Link>

            <div className="hidden sm:flex items-center gap-2 px-2.5 py-1 rounded-full bg-slate-900/90 border border-slate-800 text-[11px] font-mono text-slate-400">
              <span className="flex items-center gap-1.5 text-amber-300 font-medium">
                <span className="w-1.5 h-1.5 rounded-full bg-amber-400" />
                MySQL 8.0
              </span>
              <ArrowRight className="w-3 h-3 text-slate-600" />
              <span className="flex items-center gap-1.5 text-indigo-300 font-medium">
                <span className="w-1.5 h-1.5 rounded-full bg-indigo-400" />
                PostgreSQL 16
              </span>
            </div>
          </div>

          <div className="flex items-center gap-3">
            {activeProject && (
              <span className="hidden md:inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-slate-900 border border-slate-800 text-xs text-slate-300 max-w-52 truncate">
                <FolderKanban className="w-3.5 h-3.5 text-amber-400 shrink-0" />
                <span className="truncate">{activeProject.name}</span>
              </span>
            )}
            <span className="hidden sm:inline text-xs text-slate-400 truncate max-w-44">
              {user?.email}
            </span>
            <button
              type="button"
              onClick={handleLogout}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold text-slate-300 hover:text-white hover:bg-slate-900 border border-slate-800 transition-colors"
            >
              <LogOut className="w-3.5 h-3.5" />
              <span className="hidden sm:inline">Sign Out</span>
            </button>
          </div>
        </header>

        {/* Page Content */}
        <main className="flex-1 min-w-0">
          {children}
        </main>
      </div>

      {/* Mobile Slide-Over Drawer */}
      {mobileDrawerOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div
            className="fixed inset-0 bg-slate-950/80 backdrop-blur-sm"
            onClick={() => setMobileDrawerOpen(false)}
          />
          <div className="relative w-72 max-w-[85vw] bg-[#070b14] border-r border-slate-800 flex flex-col h-full z-10">
            <div className="h-16 px-4 flex items-center justify-between border-b border-slate-800">
              <Link
                to="/dashboard"
                onClick={() => setMobileDrawerOpen(false)}
                className="font-display text-xl font-bold text-white no-underline"
              >
                Pivot<span className="text-amber-400 font-mono">_</span>
              </Link>
              <button
                type="button"
                aria-label="Close workspace menu"
                onClick={() => setMobileDrawerOpen(false)}
                className="p-2 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="flex-1 overflow-y-auto p-4 space-y-6">
              <Link
                to="/upload"
                onClick={() => setMobileDrawerOpen(false)}
                className="flex items-center justify-center gap-2 w-full px-3 py-2.5 rounded-lg text-sm font-semibold bg-amber-500 hover:bg-amber-400 text-slate-950 no-underline"
              >
                <Plus className="w-4 h-4" />
                <span>New Migration</span>
              </Link>
              {renderNavLinks(() => setMobileDrawerOpen(false))}
            </div>

            <div className="p-4 border-t border-slate-800 space-y-3">
              <p className="text-xs text-slate-400 truncate">{user?.email}</p>
              <button
                type="button"
                onClick={handleLogout}
                className="flex items-center justify-center gap-2 w-full px-3 py-2 rounded-lg text-xs font-semibold text-slate-200 bg-slate-900 border border-slate-800 hover:bg-slate-800"
              >
                <LogOut className="w-3.5 h-3.5" />
                <span>Sign Out</span>
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
