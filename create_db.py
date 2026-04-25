"""
create_db.py  --  Run ONCE before first launch.
Creates all tables and seeds the default admin account.

Usage:
    python create_db.py
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from database.db_manager import DatabaseManager

def main():
    db = DatabaseManager()          # _init_db() + _seed_admin() run automatically
    print()
    print("  [OK] Database ready   :", db.db_path)
    print("  [OK] Tables           : admins, students, face_encodings")
    print()
    print("  Default admin credentials:")
    print("    Username : admin")
    print("    Password : admin123")
    print()
    print("  Now run:  python main.py")
    print()

if __name__ == "__main__":
    main()
