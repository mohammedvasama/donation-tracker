import sqlite3

def fix_addresses():
    conn = sqlite3.connect('donations.db')
    c = conn.cursor()
    
    # 1. Update campaigns
    c.execute("UPDATE campaigns SET wallet_address = LOWER(wallet_address) WHERE wallet_address LIKE '0x%'")
    c.execute("UPDATE campaigns SET wallet_address = '0x28c6c06298d514db089934071355e5743bf21d60' WHERE wallet_address = 'dddd'")
    
    # 2. Update users
    c.execute("UPDATE users SET wallet_address = LOWER(wallet_address) WHERE wallet_address LIKE '0x%'")
    
    conn.commit()
    
    print("Cleaned Campaigns:")
    for row in c.execute("SELECT id, title, wallet_address FROM campaigns").fetchall():
        print(row)
        
    print("\nCleaned Users:")
    for row in c.execute("SELECT id, name, role, wallet_address FROM users").fetchall():
        print(row)
        
    conn.close()

if __name__ == "__main__":
    fix_addresses()
