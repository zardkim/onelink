from alembic import context

from app import models  # noqa: F401  (모델을 메타데이터에 등록)
from app.db import Base, engine


def run(connection):
    context.configure(connection=connection, target_metadata=Base.metadata, render_as_batch=True)
    with context.begin_transaction():
        context.run_migrations()


shared = context.config.attributes.get("connection")
if shared is not None:
    run(shared)
else:
    with engine.connect() as conn:
        run(conn)
