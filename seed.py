from app.models.store import seed_city
from app.utils.config import database_path

if __name__ == "__main__":
    path = database_path()
    seed_city(path)
    print(f"City ready at {path}")
