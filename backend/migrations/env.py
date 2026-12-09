from alembic import context
from app.core.db import Base, engine
from app import models  # noqa: registers tables
target_metadata = Base.metadata
def run_migrations_online():
    with engine.connect() as c:
        context.configure(connection=c, target_metadata=target_metadata, compare_type=True)
        with context.begin_transaction(): context.run_migrations()
run_migrations_online()
