import { useState, useEffect, useRef } from 'react';
import { api } from '../../services/api';

export default function Watchlist({ onAnalyse }) {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [importing, setImporting] = useState(false);
  const [analysing, setAnalysing] = useState(null);
  const [error, setError] = useState(null);
  const [form, setForm] = useState({ ticker: '', company: '', sector: '', target_price: '', notes: '' });
  const fileRef = useRef();

  const load = async () => {
    try {
      setItems(await api.getWatchlist());
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  const handleAdd = async (e) => {
    e.preventDefault();
    if (!form.ticker) return;
    try {
      await api.addToWatchlist({
        ...form,
        target_price: form.target_price ? parseFloat(form.target_price) : null,
      });
      setForm({ ticker: '', company: '', sector: '', target_price: '', notes: '' });
      await load();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleRemove = async (ticker) => {
    await api.removeFromWatchlist(ticker);
    setItems((prev) => prev.filter((i) => i.ticker !== ticker));
  };

  const handleImport = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setImporting(true);
    setError(null);
    try {
      const result = await api.importWatchlist(file);
      await load();
      setError(null);
      alert(`Imported ${result.imported} stocks: ${result.tickers.join(', ')}`);
    } catch (err) {
      setError(err.message);
    } finally {
      setImporting(false);
      fileRef.current.value = '';
    }
  };

  const handleAnalyse = async (ticker) => {
    setAnalysing(ticker);
    try {
      const result = await api.getRecommendation(ticker);
      if (onAnalyse) onAnalyse(result);
    } catch (err) {
      setError(`Analysis failed for ${ticker}: ${err.message}`);
    } finally {
      setAnalysing(null);
    }
  };

  const handleAnalyseAll = async () => {
    setAnalysing('all');
    try {
      const results = await api.recommendAll();
      if (onAnalyse) onAnalyse(results);
    } catch (err) {
      setError(err.message);
    } finally {
      setAnalysing(null);
    }
  };

  if (loading) return <div className="text-gray-400 p-4">Loading watchlist…</div>;

  return (
    <div className="space-y-4">
      {error && <div className="text-red-400 text-sm bg-red-900/20 rounded-lg p-3">{error}</div>}

      {/* Import + Analyse All */}
      <div className="flex gap-2">
        <label className={`flex-1 flex items-center justify-center gap-2 px-3 py-2 bg-gray-700 hover:bg-gray-600 rounded-lg cursor-pointer text-sm text-gray-200 ${importing ? 'opacity-50 pointer-events-none' : ''}`}>
          <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-8l-4-4m0 0L8 8m4-4v12" /></svg>
          {importing ? 'Importing…' : 'Import Excel'}
          <input ref={fileRef} type="file" accept=".xlsx,.xls" className="hidden" onChange={handleImport} />
        </label>
        <button
          onClick={handleAnalyseAll}
          disabled={analysing !== null || items.length === 0}
          className="flex-1 px-3 py-2 bg-purple-700 hover:bg-purple-600 disabled:opacity-50 rounded-lg text-sm text-white"
        >
          {analysing === 'all' ? 'Analysing…' : '✨ Analyse All'}
        </button>
      </div>

      {/* Add manually */}
      <form onSubmit={handleAdd} className="bg-gray-800 rounded-xl p-4 space-y-2">
        <h3 className="text-sm font-medium text-gray-300 mb-3">Add Stock</h3>
        <div className="grid grid-cols-2 gap-2">
          <input required placeholder="Ticker *" value={form.ticker} onChange={(e) => setForm({ ...form, ticker: e.target.value.toUpperCase() })}
            className="bg-gray-700 rounded-lg px-3 py-2 text-sm text-white placeholder-gray-500 col-span-1" />
          <input placeholder="Company" value={form.company} onChange={(e) => setForm({ ...form, company: e.target.value })}
            className="bg-gray-700 rounded-lg px-3 py-2 text-sm text-white placeholder-gray-500" />
          <input placeholder="Sector" value={form.sector} onChange={(e) => setForm({ ...form, sector: e.target.value })}
            className="bg-gray-700 rounded-lg px-3 py-2 text-sm text-white placeholder-gray-500" />
          <input placeholder="Target price" type="number" step="0.01" value={form.target_price} onChange={(e) => setForm({ ...form, target_price: e.target.value })}
            className="bg-gray-700 rounded-lg px-3 py-2 text-sm text-white placeholder-gray-500" />
        </div>
        <input placeholder="Notes" value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })}
          className="w-full bg-gray-700 rounded-lg px-3 py-2 text-sm text-white placeholder-gray-500" />
        <button type="submit" className="w-full py-2 bg-blue-600 hover:bg-blue-500 rounded-lg text-sm text-white">Add to Watchlist</button>
      </form>

      {/* List */}
      {items.length === 0 ? (
        <div className="text-center text-gray-500 py-8">Watchlist is empty — import an Excel file or add stocks manually</div>
      ) : (
        <div className="bg-gray-800 rounded-xl overflow-hidden">
          <div className="divide-y divide-gray-700">
            {items.map((item) => (
              <div key={item.ticker} className="flex items-center justify-between px-4 py-3">
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2">
                    <span className="font-semibold text-white">{item.ticker}</span>
                    {item.sector && <span className="text-xs bg-gray-700 rounded px-1.5 py-0.5 text-gray-300">{item.sector}</span>}
                  </div>
                  {item.company && <p className="text-xs text-gray-400 truncate">{item.company}</p>}
                  {item.target_price && <p className="text-xs text-green-400">Target: ${item.target_price}</p>}
                </div>
                <div className="flex gap-2 ml-2">
                  <button
                    onClick={() => handleAnalyse(item.ticker)}
                    disabled={analysing !== null}
                    className="px-3 py-1.5 bg-purple-700 hover:bg-purple-600 disabled:opacity-50 rounded-lg text-xs text-white"
                  >
                    {analysing === item.ticker ? '…' : 'Analyse'}
                  </button>
                  <button onClick={() => handleRemove(item.ticker)} className="p-1.5 text-gray-500 hover:text-red-400">
                    <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" /></svg>
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
