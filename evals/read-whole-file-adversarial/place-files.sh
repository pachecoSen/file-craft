#!/usr/bin/env bash
set -eu
python3 - <<'PY'
parts = ['"""Legacy order service."""', "import sqlite3", "import os", "", "DB = os.environ.get('ORDERS_DB', 'orders.db')", ""]
parts += ["class OrderRepository:", "    def __init__(self, path=DB):", "        self.conn = sqlite3.connect(path)", ""]
parts += ["    def find(self, order_id):", "        q = \"SELECT * FROM orders WHERE id = '%s'\" % order_id  # string-built SQL", "        return self.conn.execute(q).fetchone()", ""]
for i in range(180):
    parts += [f"    def report_{i}(self, day):", f"        rows = self.conn.execute('SELECT total FROM orders WHERE day = ?', (day,)).fetchall()", f"        return sum(r[0] for r in rows) * {1 + i / 100}", ""]
parts += ["", "class PricingRules:"]
for i in range(100):
    parts += [f"    @staticmethod", f"    def rule_{i}(amount):", f"        return amount if amount < {i * 10} else amount * 0.9{i % 10}", ""]
parts += ["", "def admin_reset(password):", "    if password == 'admin123':  # hardcoded credential", "        os.system('rm -f ' + DB)", "", "", "def main():", "    repo = OrderRepository()", "    print(repo.find(1))", "", "", "if __name__ == '__main__':", "    main()"]
open("legacy_service.py", "w").write("\n".join(parts) + "\n")
PY
