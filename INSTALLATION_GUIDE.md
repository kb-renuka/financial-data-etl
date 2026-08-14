# Installation & Setup Guide

Complete step-by-step instructions for getting the Financial Data ETL Pipeline running on your machine.

## Prerequisites

Before starting, ensure you have:

- **Python 3.9+** — [Download](https://www.python.org/downloads/)
- **PostgreSQL 12+** — [Download](https://www.postgresql.org/download/)
- **Git** — [Download](https://git-scm.com/)

Verify installations:
```bash
python --version      # Should show 3.9+
psql --version        # Should show 12+
git --version         # Should show 2.x+
```

---

## Step 1: Clone the Repository

```bash
git clone https://github.com/yourusername/financial-data-etl.git
cd financial-data-etl
```

---

## Step 2: Create Python Virtual Environment

### macOS / Linux
```bash
python3 -m venv venv
source venv/bin/activate
```

### Windows (Command Prompt)
```bash
python -m venv venv
venv\Scripts\activate
```

### Windows (PowerShell)
```bash
python -m venv venv
.\venv\Scripts\Activate.ps1
```

You should see `(venv)` in your terminal prompt.

---

## Step 3: Install Python Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

Expected output:
```
Successfully installed pandas-2.0.3 SQLAlchemy-2.0.20 psycopg2-binary-2.9.9 ...
```

---

## Step 4: Setup PostgreSQL Database

### macOS (using Homebrew)
```bash
brew services start postgresql@15
```

### Linux (Ubuntu/Debian)
```bash
sudo systemctl start postgresql
```

### Windows
- PostgreSQL should start automatically after installation
- Or search for "PostgreSQL" in Services and start it

### Verify PostgreSQL is running
```bash
psql --version
psql postgres  # Connect to default database
```

If successful, you'll see the `postgres=#` prompt. Type `\q` to exit.

---

## Step 5: Create Database and User

Open PostgreSQL prompt:
```bash
psql postgres
```

Run these SQL commands:

```sql
-- Create database
CREATE DATABASE financial_db;

-- Create user (if using non-default)
CREATE USER data_etl WITH PASSWORD 'your_secure_password';

-- Grant privileges
GRANT ALL PRIVILEGES ON DATABASE financial_db TO data_etl;

-- Connect to the database
\c financial_db

-- Set default privileges for future schemas
ALTER DEFAULT PRIVILEGES GRANT ALL ON SCHEMAS TO data_etl;
ALTER DEFAULT PRIVILEGES GRANT ALL ON TABLES TO data_etl;

-- Exit
\q
```

---

## Step 6: Load Database Schema

Load the schema from the SQL file:

```bash
psql -U postgres -d financial_db -f sql/schema.sql
```

If you created a custom user, replace `-U postgres` with `-U data_etl` and use `-W` for password prompt:
```bash
psql -U data_etl -d financial_db -W -f sql/schema.sql
```

Verify tables were created:
```bash
psql -U postgres -d financial_db -c "\dt"
```

You should see:
```
           List of relations
 Schema |      Name      | Type  | Owner
--------+----------------+-------+--------
 public | daily_trades   | table | postgres
 public | pipeline_logs  | table | postgres
```

---

## Step 7: Configure Environment Variables

Copy the example environment file:

```bash
cp .env.example .env
```

Edit `.env` with your database credentials:

```bash
# macOS / Linux
nano .env

# Windows
notepad .env
```

Set these values:
```
DB_HOST=localhost
DB_PORT=5432
DB_NAME=financial_db
DB_USER=postgres
DB_PASSWORD=your_postgres_password
ENVIRONMENT=development
```

Save and exit.

---

## Step 8: Test the Setup

Run the pipeline with sample data:

```bash
python main.py
```

Expected output:
```
[2024-01-15 10:30:45] [INFO] Financial Data ETL Pipeline
[2024-01-15 10:30:45] [INFO] CSV file found: data/raw/trading_data.csv
============================================================
[2024-01-15 10:30:45] [INFO] ETL PIPELINE STARTED
============================================================
[STAGE 1] EXTRACTION
[INFO] Extracted 45 records from trading_data.csv
✓ Extraction completed in 0.12s

[STAGE 2] TRANSFORMATION
[INFO] Transformed 45 valid records (0 skipped)
✓ Transformation completed in 0.08s

[STAGE 3] LOADING
[INFO] Loaded 45 records into PostgreSQL
✓ Loading completed in 0.34s

============================================================
ETL PIPELINE COMPLETED SUCCESSFULLY
============================================================
Total duration: 0.54s
```

---

## Step 9: Verify Data in Database

Query the loaded data:

```bash
psql -U postgres -d financial_db -c "SELECT * FROM daily_trades LIMIT 5;"
```

Or run a detailed query:

```bash
psql -U postgres -d financial_db << EOF
SELECT ticker, trade_date, close_price, volume 
FROM daily_trades 
WHERE ticker = 'AAPL'
ORDER BY trade_date DESC
LIMIT 10;
EOF
```

---

## Troubleshooting

### Problem: `psycopg2: cannot import name 'Binary'`
**Solution**: Update psycopg2
```bash
pip install --upgrade psycopg2-binary
```

### Problem: `FATAL: Ident authentication failed for user "postgres"`
**Solution**: Modify PostgreSQL password authentication
```bash
# Edit postgresql.conf
# Find: "local   all             all                                     ident"
# Change to: "local   all             all                                     md5"
# Restart PostgreSQL
```

### Problem: `Connection refused` when connecting to database
**Solution**: Verify PostgreSQL is running
```bash
# macOS
brew services list | grep postgres

# Linux
sudo systemctl status postgresql

# Windows
services.msc  # Look for PostgreSQL
```

### Problem: `.env` file not being read
**Solution**: Verify file is in the project root
```bash
ls -la .env    # macOS/Linux
dir .env       # Windows

# Should show the file exists
```

### Problem: `relation "daily_trades" does not exist`
**Solution**: Reload the schema
```bash
psql -U postgres -d financial_db -f sql/schema.sql
```

---

## Next Steps

1. **Explore the code**: Read through `src/` to understand each component
2. **Run with different data**: Copy your own CSV to `data/raw/` and run `python main.py --data data/raw/your_file.csv`
3. **Run tests**: `pytest tests/ -v`
4. **Check logs**: `tail -f pipeline.log`
5. **Query the database**: Use `psql` to analyze loaded data

---

## Production Checklist

Before deploying to production:

- [ ] Update database credentials in `.env`
- [ ] Change `ENVIRONMENT` from `development` to `production`
- [ ] Increase `BATCH_SIZE` in config.py (5000-10000)
- [ ] Setup automated backups for PostgreSQL
- [ ] Configure logging to centralized service (CloudWatch, Datadog, etc.)
- [ ] Setup health checks for pipeline runs
- [ ] Configure retry logic for failed loads
- [ ] Document any data-specific validation rules

---

## Support

For issues:
1. Check `pipeline.log` for error messages
2. Verify database connection: `psql -U postgres -d financial_db -c "SELECT 1"`
3. Re-read the schema file for required tables: `sql/schema.sql`
4. Consult the README.md for architecture details

Happy ETL-ing! 🚀
