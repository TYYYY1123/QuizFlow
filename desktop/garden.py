"""Study garden. Rewards are committed together with completed study attempts."""
from datetime import date

FLOWERS = {
    "daisy": ("小雏菊", 3, 3, "#F6D66D", "#FFFEF4"),
    "tulip": ("郁金香", 5, 4, "#E6A3AA", "#F5B8BF"),
    "lavender": ("薰衣草", 8, 5, "#9D8BCB", "#C9B7E9"),
    "sunflower": ("向日葵", 10, 6, "#A67938", "#F5CA63"),
}

def init(db):
    db.executescript("""
    CREATE TABLE IF NOT EXISTS garden_rewards(
        question INTEGER NOT NULL REFERENCES questions(id), day TEXT NOT NULL,
        PRIMARY KEY(question,day));
    CREATE TABLE IF NOT EXISTS garden_wallet(
        id INTEGER PRIMARY KEY CHECK(id=1), sun INTEGER NOT NULL DEFAULT 0,
        water INTEGER NOT NULL DEFAULT 0);
    INSERT OR IGNORE INTO garden_wallet(id) VALUES(1);
    CREATE TABLE IF NOT EXISTS garden_plants(
        id INTEGER PRIMARY KEY, species TEXT NOT NULL, growth INTEGER NOT NULL DEFAULT 0);
    """)

def reward(db,qid,day=None):
    """Caller owns transaction. Each correct question earns once per local calendar day."""
    cur=db.execute("INSERT OR IGNORE INTO garden_rewards(question,day) VALUES(?,?)",
                   (qid,day or date.today().isoformat()))
    if cur.rowcount:
        db.execute("UPDATE garden_wallet SET sun=sun+1,water=water+1 WHERE id=1")
        return True
    return False

def wallet(db):
    return tuple(db.execute("SELECT sun,water FROM garden_wallet WHERE id=1").fetchone())

def plants(db):
    return db.execute("SELECT id,species,growth FROM garden_plants ORDER BY id").fetchall()

def plant(db,species):
    if species not in FLOWERS:
        raise ValueError("花种不存在")
    _,cost,_,_,_=FLOWERS[species]
    with db:
        cur=db.execute("UPDATE garden_wallet SET sun=sun-? WHERE id=1 AND sun>=?",(cost,cost))
        if not cur.rowcount:
            raise ValueError("阳光不足，完成练习后再来吧")
        return db.execute("INSERT INTO garden_plants(species) VALUES(?)",(species,)).lastrowid

def water(db,pid):
    with db:
        p=db.execute("SELECT species,growth FROM garden_plants WHERE id=?",(pid,)).fetchone()
        if not p or p[0] not in FLOWERS:
            raise ValueError("找不到这株花")
        if p[1]>=FLOWERS[p[0]][2]:
            raise ValueError("这株花已经开花啦")
        cur=db.execute("UPDATE garden_wallet SET water=water-1 WHERE id=1 AND water>=1")
        if not cur.rowcount:
            raise ValueError("露水不足，做几道题再来吧")
        db.execute("UPDATE garden_plants SET growth=growth+1 WHERE id=?",(pid,))
