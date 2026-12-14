import sqlite3
import random
from datetime import datetime, timedelta

def create_database():
    conn = sqlite3.connect("fin_data.db")
    cursor = conn.cursor()

    cursor.executescript("""
    DROP TABLE IF EXISTS transactions;
    DROP TABLE IF EXISTS holdings;
    DROP TABLE IF EXISTS portfolios;
    DROP TABLE IF EXISTS clients;

    CREATE TABLE clients (
        client_id INTEGER PRIMARY KEY,
        client_name TEXT NOT NULL,
        sector TEXT NOT NULL,
        risk_tier TEXT CHECK(risk_tier IN ('Low', 'Moderate', 'High')),
        country TEXT NOT NULL,
        onboarded_date DATE NOT NULL
    );

    CREATE TABLE portfolios (
        portfolio_id INTEGER PRIMARY KEY,
        client_id INTEGER NOT NULL,
        portfolio_name TEXT NOT NULL,
        aum_usd REAL NOT NULL,
        benchmark_index TEXT NOT NULL,
        FOREIGN KEY (client_id) REFERENCES clients(client_id)
    );

    CREATE TABLE holdings (
        holding_id INTEGER PRIMARY KEY,
        portfolio_id INTEGER NOT NULL,
        ticker TEXT NOT NULL,
        asset_class TEXT NOT NULL,
        quantity INTEGER NOT NULL,
        avg_buy_price REAL NOT NULL,
        current_price REAL NOT NULL,
        FOREIGN KEY (portfolio_id) REFERENCES portfolios(portfolio_id)
    );

    CREATE TABLE transactions (
        tx_id INTEGER PRIMARY KEY,
        portfolio_id INTEGER NOT NULL,
        ticker TEXT NOT NULL,
        tx_type TEXT CHECK(tx_type IN ('BUY', 'SELL', 'DIVIDEND')),
        amount_usd REAL NOT NULL,
        tx_date DATE NOT NULL,
        status TEXT CHECK(status IN ('SETTLED', 'PENDING', 'FLAGGED')),
        FOREIGN KEY (portfolio_id) REFERENCES portfolios(portfolio_id)
    );
    """)

    clients = [
        (1, "Apex Pension Fund", "Institutional", "Low", "USA", "2021-03-15"),
        (2, "Vanguardia Sovereign Wealth", "Government", "Low", "Singapore", "2020-07-22"),
        (3, "Meridian Hedge Partners", "Asset Management", "High", "UK", "2022-01-10"),
        (4, "Bharath Infrastructure Trust", "Infrastructure", "Moderate", "India", "2023-05-18"),
        (5, "Nordic Green Endowment", "Endowment", "Low", "Norway", "2021-11-02"),
        (6, "Horizon Quantitative Capital", "Hedge Fund", "High", "USA", "2023-08-30"),
        (7, "Deccan Commercial Bank", "Banking", "Moderate", "India", "2022-09-14"),
        (8, "Helvetia Private Banking", "Banking", "Low", "Switzerland", "2020-02-28"),
    ]
    cursor.executemany("INSERT INTO clients VALUES (?, ?, ?, ?, ?, ?)", clients)

    portfolios = [
        (101, 1, "US Core Fixed Income", 45000000.00, "Bloomberg US Agg"),
        (102, 2, "Global Tech Growth", 120000000.00, "NASDAQ-100"),
        (103, 3, "Alpha Macro Strategy", 32000000.00, "S&P 500"),
        (104, 4, "Asia Infra Yield", 18500000.00, "MSCI Asia"),
        (105, 5, "ESG Sovereign Bonds", 64000000.00, "FTSE WGBI"),
        (106, 6, "StatArb Equities", 27500000.00, "Russell 2000"),
        (107, 7, "India Treasury Liquidity", 41000000.00, "NIFTY 50"),
        (108, 8, "European Blue Chip", 89000000.00, "EURO STOXX 50"),
    ]
    cursor.executemany("INSERT INTO portfolios VALUES (?, ?, ?, ?, ?)", portfolios)

    holdings = [
        (1, 101, "US10Y", "Fixed Income", 40000, 98.5, 101.2),
        (2, 102, "NVDA", "Equities", 25000, 110.0, 142.5),
        (3, 102, "MSFT", "Equities", 18000, 380.0, 425.0),
        (4, 103, "GLD", "Commodities", 15000, 185.0, 238.0),
        (5, 103, "TSLA", "Equities", 12000, 240.0, 215.0),
        (6, 104, "INFY", "Equities", 50000, 16.5, 22.4),
        (7, 105, "DE10Y", "Fixed Income", 55000, 100.0, 102.8),
        (8, 106, "AMD", "Equities", 20000, 155.0, 138.0),
        (9, 107, "HDFCBANK", "Equities", 35000, 60.0, 66.5),
        (10, 108, "ASML", "Equities", 8000, 720.0, 810.0),
    ]
    cursor.executemany("INSERT INTO holdings VALUES (?, ?, ?, ?, ?, ?, ?)", holdings)

    random.seed(42)
    tickers = ["NVDA", "MSFT", "GLD", "TSLA", "INFY", "AMD", "HDFCBANK", "ASML", "US10Y"]
    tx_types = ["BUY", "SELL", "DIVIDEND"]
    statuses = ["SETTLED", "SETTLED", "SETTLED", "PENDING", "FLAGGED"]
    base_date = datetime(2026, 1, 1)

    transactions = []
    for tx_id in range(1, 61):
        p_id = random.randint(101, 108)
        tkr = random.choice(tickers)
        t_type = random.choice(tx_types)
        amt = round(random.uniform(25000, 2500000), 2)
        dt = (base_date + timedelta(days=random.randint(0, 330))).strftime("%Y-%m-%d")
        st = random.choice(statuses)
        transactions.append((tx_id, p_id, tkr, t_type, amt, dt, st))

    cursor.executemany("INSERT INTO transactions VALUES (?, ?, ?, ?, ?, ?, ?)", transactions)
    conn.commit()
    conn.close()
    print("✅ Financial database 'fin_data.db' created successfully!")

if __name__ == "__main__":
    create_database()
