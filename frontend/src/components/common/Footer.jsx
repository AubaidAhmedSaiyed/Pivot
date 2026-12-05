import { Terminal, Shield, Cpu } from 'lucide-react';
import { Link } from 'react-router-dom';

export default function Footer() {
  return (
    <footer className="border-t border-slate-800/80 bg-[#070b14] relative z-10 text-slate-400 font-sans">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-14">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-10">
          {/* Brand Col */}
          <div className="md:col-span-2 space-y-4">
            <Link to="/" className="inline-flex items-center no-underline">
              <span className="font-display text-2xl font-bold tracking-tight text-white">
                Pivot<span className="text-amber-400">_</span>
              </span>
            </Link>
            <p className="text-sm text-slate-400 leading-relaxed max-w-sm">
              Deterministic MySQL to PostgreSQL schema analysis, AST-verified DDL generation,
              ML complexity &amp; effort prediction, and readiness scoring.
            </p>
            <div className="flex items-center gap-3 pt-1 text-xs font-mono text-slate-400">
              <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded bg-slate-900 border border-slate-800">
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
                FastAPI + SQLGlot + Scikit-Learn
              </span>
            </div>
          </div>

          {/* Access Col */}
          <div>
            <h4 className="text-xs font-mono font-bold uppercase tracking-wider text-slate-300 mb-4">
              Product Access
            </h4>
            <ul className="space-y-2.5 text-sm">
              <li>
                <Link to="/" className="text-slate-400 hover:text-slate-200 transition-colors no-underline">
                  Overview
                </Link>
              </li>
              <li>
                <Link to="/signup" className="text-slate-400 hover:text-slate-200 transition-colors no-underline">
                  Create Account
                </Link>
              </li>
              <li>
                <Link to="/login" className="text-slate-400 hover:text-slate-200 transition-colors no-underline">
                  Sign In
                </Link>
              </li>
            </ul>
          </div>

          {/* Engine Col */}
          <div>
            <h4 className="text-xs font-mono font-bold uppercase tracking-wider text-slate-300 mb-4">
              Migration Engine
            </h4>
            <ul className="space-y-2.5 text-sm">
              <li className="flex items-center gap-2 text-slate-400">
                <Terminal className="w-3.5 h-3.5 text-amber-400 shrink-0" />
                <span>MySQL 8.0 DDL Parser</span>
              </li>
              <li className="flex items-center gap-2 text-slate-400">
                <Cpu className="w-3.5 h-3.5 text-indigo-400 shrink-0" />
                <span>PostgreSQL 16 Output</span>
              </li>
              <li className="flex items-center gap-2 text-slate-400">
                <Shield className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
                <span>Readiness &amp; Risk Audit</span>
              </li>
            </ul>
          </div>
        </div>

        <div className="mt-10 pt-6 border-t border-slate-800/80 flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-slate-500">
          <p>© {new Date().getFullYear()} PIVOT — MySQL to PostgreSQL schema migration platform.</p>
          <p className="font-mono text-slate-500">AST-Verified • Deterministic + ML</p>
        </div>
      </div>
    </footer>
  );
}
