import asyncio
import threading
import logging
from typing import Optional

logger = logging.getLogger(__name__)

try:
    from ib_insync import IB, Stock, MarketOrder, LimitOrder, util
    IB_AVAILABLE = True
except ImportError:
    IB_AVAILABLE = False
    logger.warning("ib_insync not available — broker will run in simulation mode")


class IBKRBroker:
    def __init__(self):
        self._loop: asyncio.AbstractEventLoop = asyncio.new_event_loop()
        self._thread = threading.Thread(target=self._start_loop, daemon=True, name="ibkr-loop")
        self._ib: Optional[object] = None
        self._connected = False
        self._account: Optional[str] = None
        self._thread.start()

        if IB_AVAILABLE:
            fut = asyncio.run_coroutine_threadsafe(self._create_ib(), self._loop)
            fut.result(timeout=5)

    def _start_loop(self):
        asyncio.set_event_loop(self._loop)
        self._loop.run_forever()

    async def _create_ib(self):
        util.patchAsyncio()
        self._ib = IB()

    def _run(self, coro, timeout: int = 15):
        fut = asyncio.run_coroutine_threadsafe(coro, self._loop)
        return fut.result(timeout=timeout)

    def connect(self, host: str = "127.0.0.1", port: int = 4002, client_id: int = 1) -> bool:
        if not IB_AVAILABLE:
            logger.info("Simulation mode: pretending to connect")
            self._connected = True
            self._account = "SIMULATED"
            return True
        try:
            self._run(self._ib.connectAsync(host, port, clientId=client_id))
            self._connected = self._ib.isConnected()
            if self._connected:
                accounts = self._ib.managedAccounts()
                self._account = accounts[0] if accounts else None
                logger.info(f"Connected to IBKR, account: {self._account}")
            return self._connected
        except Exception as e:
            logger.error(f"IBKR connection failed: {e}")
            self._connected = False
            return False

    def disconnect(self):
        if IB_AVAILABLE and self._ib and self._connected:
            self._run(self._ib.disconnectAsync())
        self._connected = False

    @property
    def is_connected(self) -> bool:
        if not IB_AVAILABLE:
            return self._connected
        return self._ib.isConnected() if self._ib else False

    def get_cash(self) -> float:
        if not IB_AVAILABLE:
            return 100_000.0  # simulated cash
        try:
            vals = self._ib.accountValues(self._account)
            for v in vals:
                if v.tag == "CashBalance" and v.currency == "BASE":
                    return float(v.value)
        except Exception:
            pass
        return 0.0

    def get_total_value(self) -> float:
        if not IB_AVAILABLE:
            return 100_000.0
        try:
            vals = self._ib.accountValues(self._account)
            for v in vals:
                if v.tag == "NetLiquidation" and v.currency == "BASE":
                    return float(v.value)
        except Exception:
            pass
        return 0.0

    def get_portfolio(self) -> list[dict]:
        if not IB_AVAILABLE:
            return []
        try:
            items = self._ib.portfolio(self._account)
            return [
                {
                    "symbol": item.contract.symbol,
                    "qty": item.position,
                    "avg_cost": item.averageCost,
                    "market_value": item.marketValue,
                    "unrealized_pnl": item.unrealizedPNL,
                    "unrealized_pnl_pct": (
                        (item.unrealizedPNL / (item.averageCost * item.position) * 100)
                        if item.averageCost and item.position else 0
                    ),
                }
                for item in items
                if item.position != 0
            ]
        except Exception as e:
            logger.error(f"get_portfolio error: {e}")
            return []

    def place_order(self, symbol: str, action: str, qty: int,
                    price: float = None, exchange: str = "SMART") -> str:
        """Place market or limit order. Returns order ID or raises."""
        if not IB_AVAILABLE:
            sim_id = f"SIM-{symbol}-{action}-{qty}"
            logger.info(f"Simulation order: {sim_id}")
            return sim_id

        contract = Stock(symbol, exchange, "USD")
        order = LimitOrder(action, qty, price) if price else MarketOrder(action, qty)

        try:
            trade = self._run(self._place_order_async(contract, order))
            return str(trade.order.orderId)
        except Exception as e:
            logger.error(f"Place order error: {e}")
            raise

    async def _place_order_async(self, contract, order):
        await self._ib.qualifyContractsAsync(contract)
        trade = self._ib.placeOrder(contract, order)
        await asyncio.sleep(1)  # allow order acknowledgement
        return trade


# Singleton — created on import, connected lazily
broker = IBKRBroker()
