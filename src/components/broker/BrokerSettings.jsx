import { useState, useEffect } from 'react';
import { api } from '../../services/api';

const SETTINGS_META = [
  {
    key: 'auto_confidence_threshold',
    label: 'Auto-execute confidence threshold',
    description: 'Minimum AI confidence (0–1) for automatic trade execution',
    type: 'number',
    step: 0.05,
    min: 0,
    max: 1,
  },
  {
    key: 'auto_max_trade_value',
    label: 'Auto-execute max trade value ($)',
    description: 'Maximum USD value per auto-executed trade',
    type: 'number',
    step: 100,
    min: 0,
  },
  {
    key: 'auto_max_daily_trades',
    label: 'Max auto-executed trades per day',
    description: 'Daily limit on automatic executions (0 = disabled)',
    type: 'number',
    step: 1,
    min: 0,
  },
];

export default function BrokerSettings() {
  const [values, setValues] = useState({});
  const [saved, setSaved] = useState({});
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    api.getSettings().then((s) => {
      setValues(s);
      setLoading(false);
    }).catch((e) => {
      setError(e.message);
      setLoading(false);
    });
  }, []);

  const handleSave = async (key) => {
    setSaving(key);
    setError(null);
    try {
      await api.updateSetting(key, values[key]);
      setSaved((prev) => ({ ...prev, [key]: true }));
      setTimeout(() => setSaved((prev) => ({ ...prev, [key]: false })), 2000);
    } catch (e) {
      setError(e.message);
    } finally {
      setSaving(null);
    }
  };

  if (loading) return <div className="text-gray-400 p-4">Loading settings…</div>;

  return (
    <div className="space-y-4">
      <div className="bg-blue-900/20 border border-blue-500/30 rounded-xl p-4">
        <h3 className="text-sm font-semibold text-blue-300 mb-1">Semi-auto execution</h3>
        <p className="text-xs text-blue-200/70">
          When a recommendation meets all thresholds below (confidence, trade value, and daily limit), it will be automatically submitted to IBKR. All others are queued for your approval in the Recommendations tab.
        </p>
      </div>

      {error && <div className="text-red-400 text-sm bg-red-900/20 rounded-lg p-3">{error}</div>}

      {SETTINGS_META.map((meta) => (
        <div key={meta.key} className="bg-gray-800 rounded-xl p-4">
          <label className="block text-sm font-medium text-gray-200 mb-0.5">{meta.label}</label>
          <p className="text-xs text-gray-400 mb-3">{meta.description}</p>
          <div className="flex gap-2">
            <input
              type={meta.type}
              step={meta.step}
              min={meta.min}
              max={meta.max}
              value={values[meta.key] ?? ''}
              onChange={(e) => setValues((prev) => ({ ...prev, [meta.key]: e.target.value }))}
              className="flex-1 bg-gray-700 rounded-lg px-3 py-2 text-white text-sm"
            />
            <button
              onClick={() => handleSave(meta.key)}
              disabled={saving === meta.key}
              className="px-4 py-2 bg-blue-600 hover:bg-blue-500 disabled:opacity-50 rounded-lg text-sm text-white"
            >
              {saved[meta.key] ? '✓ Saved' : saving === meta.key ? '…' : 'Save'}
            </button>
          </div>
        </div>
      ))}
    </div>
  );
}
