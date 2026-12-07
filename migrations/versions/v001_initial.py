"""Initial schema for one database bind."""


def upgrade(connection, metadata):
    metadata.create_all(bind=connection)
