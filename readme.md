# BillSplita

## Product Requirement Document

What : a bill splitting app based of module 5, splits bills equally between friends, allows currency conversion to Naira, an extra feture that automatically saves each bill split history.  We will call this app "BillSplita"
Who : a group of friends that goes out to eat and wants to split the bill equally
Key features :
- take in number of people, total order, tip percentage, card charge percent (if paying through card)
- return an output - amount to be paid by each person
- automatic currency conversion from USD (Dollar) to NGN (Naira)
- save each bill split history

## Setup

```bash
cd capstone
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env and set FAST_FOREX_API_KEY (same key as module_5 if you have one)
```

## Run

From the `capstone/` directory:

```bash
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/ for the UI, or http://127.0.0.1:8000/docs for the API.

## Tests

```bash
cd capstone
python3 -m unittest discover -s tests -v
```

## API

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/` | BillSplita UI |
| `GET` | `/api` | API welcome payload |
| `POST` | `/split-bill` | Split bill, convert USD→NGN, auto-save history |
| `POST` | `/convert-currency` | Standalone USD→NGN conversion |
| `GET` | `/history` | Newest-first split history (`?limit=20`) |

History is stored in SQLite at `data/billsplita.db`.

Changelog

- Added .gitignore file