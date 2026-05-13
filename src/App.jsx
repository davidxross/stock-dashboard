import { useState } from 'react';
import { StockProvider } from './context/StockContext';
import Header from './components/Header';
import SearchBar from './components/SearchBar';
import StockList from './components/StockList';
import StockChart from './components/StockChart';
import Watchlist from './components/broker/Watchlist';
import AIRecommendations from './components/broker/AIRecommendations';
import Portfolio from './components/broker/Portfolio';
import BrokerSettings from './components/broker/BrokerSettings';

const TABS = [
  { id: 'stocks', label: 'Stocks' },
  { id: 'watchlist', label: 'AI Watchlist' },
  { id: 'recommendations', label: 'Recommendations' },
  { id: 'portfolio', label: 'Portfolio' },
  { id: 'settings', label: 'Settings' },
];

export default function App() {
  const [tab, setTab] = useState('stocks');
  const [latestRec, setLatestRec] = useState(null);

  const handleAnalyse = (result) => {
    setLatestRec(result);
    setTab('recommendations');
  };

  return (
    <StockProvider>
      <div className="min-h-screen bg-slate-900 text-white">
        <Header />

        {/* Tab bar */}
        <div className="border-b border-gray-800">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="flex gap-1 overflow-x-auto">
              {TABS.map((t) => (
                <button
                  key={t.id}
                  onClick={() => setTab(t.id)}
                  className={`px-4 py-3 text-sm font-medium whitespace-nowrap border-b-2 transition-colors ${
                    tab === t.id
                      ? 'border-purple-500 text-white'
                      : 'border-transparent text-gray-400 hover:text-gray-200'
                  }`}
                >
                  {t.label}
                </button>
              ))}
            </div>
          </div>
        </div>

        <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          {/* Stocks tab — existing UI */}
          {tab === 'stocks' && (
            <>
              <div className="mb-8">
                <SearchBar />
              </div>
              <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
                <div className="lg:col-span-2">
                  <h2 className="text-lg font-semibold text-white mb-4">Your Watchlist</h2>
                  <StockList />
                </div>
                <div className="lg:col-span-1">
                  <h2 className="text-lg font-semibold text-white mb-4">Price History</h2>
                  <StockChart />
                </div>
              </div>
            </>
          )}

          {/* AI Watchlist tab */}
          {tab === 'watchlist' && (
            <div className="max-w-2xl mx-auto">
              <h2 className="text-lg font-semibold text-white mb-4">AI Watchlist</h2>
              <Watchlist onAnalyse={handleAnalyse} />
            </div>
          )}

          {/* Recommendations tab */}
          {tab === 'recommendations' && (
            <div className="max-w-2xl mx-auto">
              <h2 className="text-lg font-semibold text-white mb-4">AI Recommendations</h2>
              <AIRecommendations newRec={latestRec} />
            </div>
          )}

          {/* Portfolio tab */}
          {tab === 'portfolio' && (
            <div className="max-w-2xl mx-auto">
              <h2 className="text-lg font-semibold text-white mb-4">IBKR Portfolio</h2>
              <Portfolio />
            </div>
          )}

          {/* Settings tab */}
          {tab === 'settings' && (
            <div className="max-w-2xl mx-auto">
              <h2 className="text-lg font-semibold text-white mb-4">Broker Settings</h2>
              <BrokerSettings />
            </div>
          )}
        </main>

        <footer className="mt-auto py-4 text-center text-sm text-gray-600">
          Data: Finnhub · AI: Claude Opus · Broker: IBKR Gateway
        </footer>
      </div>
    </StockProvider>
  );
}
