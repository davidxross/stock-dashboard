import { useState } from 'react';
import { api } from '../../services/api';

const SIGNAL_STYLES = {
  BUY:  { bg: 'bg-green-900/40', border: 'border-green-500/50', text: 'text-green-400', badge: 'bg-green-500' },
  SELL: { bg: 'bg-red-900/40',  border: 'border-red-500/50',   text: 'text-red-400',   badge: 'bg-red-500' },
  HOLD: { bg: 'bg-yellow-900/30', border: 'border-yellow-500/50', text: 'text-yellow-400', badge: 'bg-yellow-500' },
};

export default function RecommendationCard({ rec, onDecided }) {
  const [deciding, setDeciding] = useState(false);
  const [modQty, setModQty] = useState(rec.suggested_qty || '');
  const [note, setNote] = useState('');
  const [decided, setDecided] = useState(rec.auto_executed ? 'auto' : null);
  const [error, setError] = useState(null);

  const styles = SIGNAL_STYLES[rec.signal] || SIGNAL_STYLES.HOLD;
  const confidence = Math.round((rec.confidence || 0) * 100);

  const decide = async (action) => {
    setDeciding(true);
    setError(null);
    try {
      await api.decide(rec.id, {
        action,
        modified_qty: action !== 'REJECT' ? parseInt(modQty) || rec.suggested_qty : undefined,
        note: note || undefined,
      });
      setDecided(action);
      if (onDecided) onDecided(rec.id, action);
    } catch (e) {
      setError(e.message);
    } finally {
      setDeciding(false);
    }
  };

  return (
    <div className={`rounded-xl border p-4 space-y-3 ${styles.bg} ${styles.border}`}>
      {/* Header */}
      <div className="flex items-start justify-between">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-lg font-bold text-white">{rec.ticker}</span>
            <span className={`px-2 py-0.5 rounded text-xs font-semibold text-white ${styles.badge}`}>
              {rec.signal}
            </span>
            {rec.auto_executed && (
              <span className="px-2 py-0.5 bg-blue-600 rounded text-xs text-white">Auto-executed</span>
            )}
          </div>
          <p className="text-xs text-gray-400 mt-0.5">{rec.time_horizon} horizon</p>
        </div>
        <div className="text-right">
          <p className={`text-2xl font-bold ${styles.text}`}>{confidence}%</p>
          <p className="text-xs text-gray-400">confidence</p>
        </div>
      </div>

      {/* Confidence bar */}
      <div className="w-full bg-gray-700 rounded-full h-1.5">
        <div className={`h-1.5 rounded-full ${styles.badge}`} style={{ width: `${confidence}%` }} />
      </div>

      {/* Price info */}
      <div className="grid grid-cols-3 gap-2 text-center">
        {rec.suggested_price && (
          <div className="bg-gray-800/60 rounded-lg p-2">
            <p className="text-xs text-gray-400">Entry</p>
            <p className="text-sm font-semibold text-white">${rec.suggested_price?.toFixed(2)}</p>
          </div>
        )}
        {rec.price_target && (
          <div className="bg-gray-800/60 rounded-lg p-2">
            <p className="text-xs text-gray-400">Target</p>
            <p className="text-sm font-semibold text-green-400">${rec.price_target?.toFixed(2)}</p>
          </div>
        )}
        {rec.stop_loss && (
          <div className="bg-gray-800/60 rounded-lg p-2">
            <p className="text-xs text-gray-400">Stop Loss</p>
            <p className="text-sm font-semibold text-red-400">${rec.stop_loss?.toFixed(2)}</p>
          </div>
        )}
      </div>

      {/* Reasoning */}
      <p className="text-sm text-gray-300 leading-relaxed">{rec.reasoning}</p>

      {/* Catalysts */}
      {rec.key_catalysts?.length > 0 && (
        <div>
          <p className="text-xs font-medium text-gray-400 mb-1">Key Catalysts</p>
          <ul className="space-y-0.5">
            {rec.key_catalysts.map((c, i) => (
              <li key={i} className="text-xs text-green-300 flex items-start gap-1.5">
                <span className="mt-0.5">▲</span>{c}
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Risk factors */}
      {rec.risk_factors?.length > 0 && (
        <div>
          <p className="text-xs font-medium text-gray-400 mb-1">Risk Factors</p>
          <ul className="space-y-0.5">
            {rec.risk_factors.map((r, i) => (
              <li key={i} className="text-xs text-red-300 flex items-start gap-1.5">
                <span className="mt-0.5">▼</span>{r}
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Decision panel */}
      {decided ? (
        <div className="rounded-lg bg-gray-800/60 p-3 text-center">
          <p className="text-sm text-gray-300">
            {decided === 'auto' ? '✅ Auto-executed' : decided === 'APPROVE' ? '✅ Approved & submitted' : decided === 'REJECT' ? '❌ Rejected' : `✅ ${decided}`}
          </p>
        </div>
      ) : (
        <div className="space-y-2 pt-1">
          <div className="flex gap-2">
            <div className="flex-1">
              <label className="text-xs text-gray-400">Qty</label>
              <input
                type="number"
                value={modQty}
                onChange={(e) => setModQty(e.target.value)}
                className="w-full bg-gray-700 rounded-lg px-3 py-1.5 text-sm text-white mt-0.5"
              />
            </div>
            <div className="flex-1">
              <label className="text-xs text-gray-400">Note (optional)</label>
              <input
                value={note}
                onChange={(e) => setNote(e.target.value)}
                className="w-full bg-gray-700 rounded-lg px-3 py-1.5 text-sm text-white mt-0.5"
              />
            </div>
          </div>
          {error && <p className="text-red-400 text-xs">{error}</p>}
          <div className="flex gap-2">
            <button
              onClick={() => decide('APPROVE')}
              disabled={deciding}
              className="flex-1 py-2 bg-green-700 hover:bg-green-600 disabled:opacity-50 rounded-lg text-sm text-white font-medium"
            >
              {deciding ? '…' : '✓ Approve'}
            </button>
            <button
              onClick={() => decide('MODIFY')}
              disabled={deciding}
              className="flex-1 py-2 bg-yellow-700 hover:bg-yellow-600 disabled:opacity-50 rounded-lg text-sm text-white font-medium"
            >
              {deciding ? '…' : '✎ Modify'}
            </button>
            <button
              onClick={() => decide('REJECT')}
              disabled={deciding}
              className="flex-1 py-2 bg-red-800 hover:bg-red-700 disabled:opacity-50 rounded-lg text-sm text-white font-medium"
            >
              {deciding ? '…' : '✕ Reject'}
            </button>
          </div>
        </div>
      )}

      <p className="text-xs text-gray-600">{rec.created_at}</p>
    </div>
  );
}
