import { useState, useEffect } from 'react';
import { api } from '../../services/api';
import RecommendationCard from './RecommendationCard';

export default function AIRecommendations({ newRec }) {
  const [recs, setRecs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState('ALL');

  const load = async () => {
    try {
      const data = await api.getRecommendations(50);
      setRecs(data);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  // Prepend freshly generated recommendation(s)
  useEffect(() => {
    if (!newRec) return;
    if (Array.isArray(newRec)) {
      // bulk analyse-all result — just reload
      load();
    } else if (newRec.recommendation) {
      const merged = { ...newRec.recommendation, id: newRec.id, ticker: newRec.ticker, auto_executed: newRec.auto_executed };
      setRecs((prev) => [merged, ...prev.filter((r) => r.id !== newRec.id)]);
    }
  }, [newRec]);

  const filtered = filter === 'ALL' ? recs : recs.filter((r) => r.signal === filter);

  return (
    <div className="space-y-4">
      {/* Filter tabs */}
      <div className="flex gap-2">
        {['ALL', 'BUY', 'HOLD', 'SELL'].map((f) => (
          <button
            key={f}
            onClick={() => setFilter(f)}
            className={`px-3 py-1.5 rounded-lg text-sm font-medium transition-colors ${
              filter === f ? 'bg-purple-700 text-white' : 'bg-gray-700 text-gray-300 hover:bg-gray-600'
            }`}
          >
            {f}
            <span className="ml-1.5 text-xs opacity-70">
              {f === 'ALL' ? recs.length : recs.filter((r) => r.signal === f).length}
            </span>
          </button>
        ))}
        <button onClick={load} className="ml-auto p-1.5 text-gray-400 hover:text-white">
          <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" /></svg>
        </button>
      </div>

      {loading ? (
        <div className="text-gray-400 text-center py-8">Loading recommendations…</div>
      ) : filtered.length === 0 ? (
        <div className="text-center text-gray-500 py-8">No {filter !== 'ALL' ? filter : ''} recommendations yet — analyse stocks from the Watchlist tab</div>
      ) : (
        <div className="space-y-3">
          {filtered.map((rec) => (
            <RecommendationCard key={rec.id} rec={rec} onDecided={load} />
          ))}
        </div>
      )}
    </div>
  );
}
