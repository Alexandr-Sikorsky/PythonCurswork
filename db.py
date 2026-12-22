import os

import psycopg

url = os.environ["DB_URL"]
addr = os.environ["NODE_URL"]
peer = os.getenv("IPFS_PEER")


def init():
    with psycopg.connect(url) as con:
        con.execute("select pg_advisory_xact_lock(1)")
        con.execute("""
            create table if not exists peers (
                addr text primary key,
                seen timestamptz not null
            )
        """)
        con.execute("""
            create table if not exists blocks (
                node text, cid text, data bytea not null,
                primary key (node, cid)
            )
        """)
        con.execute("""
            create table if not exists manifests (
                node text, cid text, data bytea not null,
                primary key (node, cid)
            )
        """)


def register():
    with psycopg.connect(url) as con:
        con.execute("""
            insert into peers values (%s, now())
            on conflict (addr) do update set seen = now()
        """, (addr,))


def peers():
    with psycopg.connect(url) as con:
        rows = con.execute("""
            select addr from peers
            where seen > now() - interval '15 seconds' and addr <> %s
            order by addr
        """, (addr,)).fetchall()
    urls = [row[0] for row in rows]
    if peer and peer != addr and peer not in urls:
        urls.append(peer)
    return urls


def save(con, table, key, data):
    con.execute(f"insert into {table} values (%s, %s, %s) on conflict do nothing",
                (addr, key, data))


def read(table, key):
    with psycopg.connect(url) as con:
        row = con.execute(f"select data from {table} where node = %s and cid = %s",
                          (addr, key)).fetchone()
    if row:
        return row[0]
