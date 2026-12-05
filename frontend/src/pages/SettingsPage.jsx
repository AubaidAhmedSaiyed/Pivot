import { useEffect, useState } from 'react';
import {
  ShieldCheck,
  Server,
  Database,
  Cpu,
  UserCheck,
  RefreshCw,
  LogOut,
  AlertCircle,
} from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import CardContainer from '../components/common/CardContainer';
import Button from '../components/common/Button';
import { useAuth } from '../contexts/useAuth';
import { apiRequest } from '../services/apiClient';

export default function SettingsPage() {
  const navigate = useNavigate();
  const { user, logout } = useAuth();
  const [profile, setProfile] = useState(user);
  const [dbHealth, setDbHealth] = useState(null);
  const [mlMetrics, setMlMetrics] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const fetchDiagnostics = async () => {
    const [meRes, dbRes, mlRes] = await Promise.all([
      apiRequest('/api/auth/me'),
      apiRequest('/health/db'),
      apiRequest('/api/ml/metrics'),
    ]);
    return { meRes, dbRes, mlRes };
  };

  const loadDiagnostics = async () => {
    setLoading(true);
    setError('');
    try {
      const { meRes, dbRes, mlRes } = await fetchDiagnostics();
      setProfile(meRes);
      setDbHealth(dbRes);
      setMlMetrics(mlRes);
    } catch (err) {
      setError(err.message || 'Failed to load workspace diagnostics.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    let active = true;
    fetchDiagnostics()
      .then(({ meRes, dbRes, mlRes }) => {
        if (!active) return;
        setProfile(meRes);
        setDbHealth(dbRes);
        setMlMetrics(mlRes);
      })
      .catch((err) => {
        if (!active) return;
        setError(err.message || 'Failed to load workspace diagnostics.');
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const handleSignOut = () => {
    logout();
    navigate('/', { replace: true });
  };

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl sm:text-3xl font-bold text-white tracking-tight">
            Workspace Settings
          </h1>
          <p className="text-sm text-slate-400 mt-1">
            Verified account session, backend database health, and ML model diagnostics.
          </p>
        </div>
        <Button
          variant="secondary"
          size="sm"
          iconLeft={RefreshCw}
          onClick={loadDiagnostics}
          disabled={loading}
        >
          {loading ? 'Refreshing...' : 'Refresh Status'}
        </Button>
      </div>

      {error && (
        <div role="alert" className="flex items-start gap-2.5 p-4 rounded-xl bg-rose-950/50 border border-rose-500/30 text-sm text-rose-200">
          <AlertCircle className="w-4 h-4 mt-0.5 shrink-0 text-rose-400" />
          <span>{error}</span>
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <CardContainer className="p-6 space-y-4">
          <div className="flex items-center gap-2.5">
            <UserCheck className="w-5 h-5 text-indigo-400" />
            <h2 className="text-base font-semibold text-white">Authenticated Account</h2>
          </div>

          <dl className="space-y-3 text-sm">
            <div className="flex items-center justify-between py-2 border-b border-slate-800/80">
              <dt className="text-slate-400">Name</dt>
              <dd className="text-slate-100 font-medium truncate max-w-56">{profile?.name || '—'}</dd>
            </div>
            <div className="flex items-center justify-between py-2 border-b border-slate-800/80">
              <dt className="text-slate-400">Email</dt>
              <dd className="text-slate-100 font-medium truncate max-w-56">{profile?.email || '—'}</dd>
            </div>
            <div className="flex items-center justify-between py-2 border-b border-slate-800/80">
              <dt className="text-slate-400">User ID</dt>
              <dd className="text-slate-200 font-mono">#{profile?.id ?? '—'}</dd>
            </div>
            <div className="flex items-center justify-between py-2">
              <dt className="text-slate-400">Role</dt>
              <dd className="px-2 py-0.5 rounded bg-indigo-500/15 border border-indigo-500/30 text-indigo-300 text-xs font-mono uppercase">
                {profile?.role || 'USER'}
              </dd>
            </div>
          </dl>

          <div className="pt-2">
            <Button variant="secondary" size="sm" iconLeft={LogOut} onClick={handleSignOut}>
              Sign Out of Session
            </Button>
          </div>
        </CardContainer>

        <CardContainer className="p-6 space-y-4">
          <div className="flex items-center gap-2.5">
            <Server className="w-5 h-5 text-emerald-400" />
            <h2 className="text-base font-semibold text-white">Infrastructure & Engine</h2>
          </div>

          <dl className="space-y-3 text-sm">
            <div className="flex items-center justify-between py-2 border-b border-slate-800/80">
              <dt className="text-slate-400 flex items-center gap-1.5">
                <Database className="w-4 h-4 text-slate-500" />
                Database
              </dt>
              <dd className={`font-mono text-xs px-2 py-0.5 rounded border ${
                dbHealth?.status === 'healthy'
                  ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-300'
                  : 'bg-rose-500/10 border-rose-500/30 text-rose-300'
              }`}>
                {dbHealth ? `${dbHealth.status} (${dbHealth.database})` : 'checking...'}
              </dd>
            </div>
            <div className="flex items-center justify-between py-2 border-b border-slate-800/80">
              <dt className="text-slate-400 flex items-center gap-1.5">
                <Cpu className="w-4 h-4 text-slate-500" />
                ML Classifier
              </dt>
              <dd className="text-slate-200 font-mono text-xs">
                {mlMetrics?.model_name || '—'}
              </dd>
            </div>
            <div className="flex items-center justify-between py-2">
              <dt className="text-slate-400 flex items-center gap-1.5">
                <ShieldCheck className="w-4 h-4 text-slate-500" />
                Test Accuracy
              </dt>
              <dd className="text-emerald-300 font-mono text-xs">
                {mlMetrics?.test_accuracy != null
                  ? `${(mlMetrics.test_accuracy * 100).toFixed(2)}% (${mlMetrics.feature_count} features)`
                  : '—'}
              </dd>
            </div>
          </dl>
        </CardContainer>
      </div>
    </div>
  );
}
