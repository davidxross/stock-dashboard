import { useState, useEffect } from 'react';
import { api } from '../../services/api';

export default function Portfolio() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [connecting, setConnecting] = useState(false);
  const [error, setError] = useState(null);

  const load = async () => {
    try {
      setError(null);
      const d = await api.getPortfolio();
      setData(d);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  const handleConnect = async () => {
    setConnecting(true);
    try {
      await api.connectBroker();
      await load();
    } catch (e) {
      setError(e.message);
    } finally {
      setConnecting(false);
    }
  };

  if (loading) return <div className="text-gray-400 p-4">Loading portfolio…</div>;

  return (
    <div className="space-y-4">
      {/* Connection status */}
      <div className="flex items-center justify-between bg-gray-800 rounded-xl p-4">
        <div className="flex items-center gap-2">
          <div className={`w-2.5 h-2.5 rounded-full ${data?.connected ? 'bg-green-400' : 'bg-red-400'}`} />
          <span className="text-sm text-gray-300">
            IBKR Gateway {data?.connected ? 'connected' : 'disconnected'}
          </span>
        </div>
        {!data?.connected && (
          <button
            onClick={handleConnect}
            disabled={connecting}
            className="px-3 py-1.5 bg-blue-600 hover:bg-blue-500 disabled:opacity-50 rounded-lg text-sm text-white"
          >
            {connecting ? 'Connecting…' : 'Connect'}
          </button>
        )}
      </div>

      {error && <div className="text-red-400 text-sm bg-red-900/20 rounded-lg p-3">{error}</div>}

      {data?.connected && (
        <>
          {/* Account summary */}
          <div className="grid grid-cols-2 gap-3">
            <div className="bg-gray-800 rounded-xl p-4">
              <p className="text-xs text-gray-400 mb-1">Cash</p>
              <p className="text-xl font-semibold text-white">${data.cash?.toLocaleString(undefined, { minimumFractionDigits: 2 })}</p>
            </div>
            <div className="bg-gray-800 rounded-xl p-4">
              <p className="text-xs text-gray-400 mb-1">Total Value</p>
              <p className="text-xl font-semibold text-white">${data.total_value?.toLocaleString(undefined, { minimumFractionDigits: 2 })}</p>
            </div>
          </div>

          {/* Positions */}
          {data.positions?.length > 0 ? (
            <div className="bg-gray-800 rounded-xl overflow-hidden">
              <div className="px-4 py-3 border-b border-gray-700">
                <h3 className="text-sm font-medium text-gray-200">Positions</h3>
              </div>
              <div className="divide-y divide-gray-700">
                {data.positions.map((pos) => (
                  <div key={pos.symbol} className="flex items-center justify-between px-4 py-3">
                    <div>
                      <p className="font-medium text-white">{pos.symbol}</p>
                      <p className="text-xs text-gray-400">{pos.qty} shares @ ${pos.avg_cost.toFixed(2)}</p>
                    </div>
                    <div className="text-right">
                      <p className="font-medium text-white">${pos.market_value.toLocaleString(undefined, { minimumFractionDigits: 2 })}</p>
                      <p className={`text-xs ${pos.unrealized_pnl >= 0 ? 'text-green-400' : 'text-red-400'}`}>
                        {pos.unrealized_pnl >= 0 ? '+' : ''}${pos.unrealized_pnl.toFixed(2)} ({pos.unrealized_pnl_pct >= 0 ? '+' : ''}{pos.unrealized_pnl_pct.toFixed(2)}%)
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <div className="text-center text-gray-500 py-8">No open positions</div>
          )}
        </>
      )}
    </div>
  );
}
