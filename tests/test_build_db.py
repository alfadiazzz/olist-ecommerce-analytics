def test_tables_loaded(con):
    names = {r[0] for r in con.sql("SHOW TABLES").fetchall()}
    assert {"orders", "order_items", "customers", "products", "product_category_name_translation"} <= names


def test_orders_base_window(con):
    ids = {r[0] for r in con.sql("SELECT order_id FROM orders_base").fetchall()}
    assert ids == {"o1", "o2", "o3", "o4", "o7"}  # o5 (2016-12) and o6 (2018-09) excluded


def test_items_base_delivered_english(con):
    rows = con.sql("SELECT category, SUM(price) FROM items_base GROUP BY 1 ORDER BY 1").fetchall()
    assert rows == [("computers_accessories", 250.0), ("health_beauty", 200.0), ("unknown", 10.0)]


def test_unique_customer_used(con):
    assert con.execute("SELECT customer_unique_id FROM orders_base WHERE order_id='o2'").fetchone()[0] == "u1"
